"""Conferência independente da Fase 10. Não importa código do projeto.

    python experimentos/testes/conferencia_fase10.py decisoes <COVS> <POR_PESSOA_CSV>     refaz os acertos dos três testes, um exemplo por vez
    python experimentos/testes/conferencia_fase10.py leitura  <ARQUIVO_PXX.zip> <COVS>    refaz as covariâncias de uma pessoa do ReHand, do CSV bruto
"""
import os
os.environ["OMP_NUM_THREADS"] = "1"
import glob
import io
import re
import sys
import zipfile
from multiprocessing import get_context

import numpy as np
import pandas as pd
from scipy import linalg, signal
from sklearn.covariance import oas
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis


def branco(R):
    w, V = linalg.eigh(R)
    return V @ np.diag(w ** -.5) @ V.T


def media_contida(G):
    t = 3 * np.median([np.trace(g) for g in G])
    return np.mean([g * min(1, t / np.trace(g)) for g in G], 0)


def linhas(C, y, ok, A):
    return [(A @ C[i, k] @ A, y[i]) for i in range(len(y)) if ok[i] for k in (0, 2)]


def pessoa(a):
    base, s = a
    D = B[base]
    F = {o: linhas(D[o][0]["C_motor"], D[o][0]["y"], D[o][0]["valida"], branco(media_contida(D[o][0]["G_motor"]))) for o in D if o != s}
    tam, r = np.mean([len(f) for f in F.values()]), []
    c = D[s][0]
    for n, peso in ((10, 4), (10, None), (80, None), (80, 1), (40, 16)):
        q = np.flatnonzero(c["valida"])[:n]
        R0 = media_contida(c["G_motor"][:c["antes"][q[-1]] + 3])
        P = linhas(c["C_motor"][q], c["y"][q], np.ones(n, bool), branco(R0))
        L = P * 4 if peso is None else [l for f in F.values() for l in f] * 4 + P * max(1, round(4 * peso * tam / len(P)))
        X, y = np.array([l[0] for l in L]), np.array([l[1] for l in L])
        a0, a1 = X[y == 0].mean(0), X[y == 1].mean(0)
        W = linalg.eigh(a0, a0 + a1)[1][:, [0, 1, 2, 4, 5, 6]]
        f = lambda Z: np.log(np.array([[w @ z @ w for w in W.T] for z in Z]))
        m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit(f(X), y)
        acc = []
        for ses, d in D[s].items():
            if ses == 0:
                continue
            t, soma, somas = [], 10 * R0, [10 * R0]
            for g in d["G_motor"]:
                t.append(np.trace(g))
                soma = soma + g * min(1, 3 * np.median(t) / t[-1])
                somas.append(soma)
            certo = [(m.decision_function(f([A @ z @ A for z in d["C_motor"][i]])).mean() > 0) == d["y"][i]
                     for i in range(40, len(d["y"])) if d["valida"][i] for A in [branco(somas[d["antes"][i]] / (10 + d["antes"][i]))]]
            acc.append((sum(certo), len(certo)))
        r.append(dict(base=base, sujeito=s, n_calib=n, peso=str(peso), acertos2=sum(q[0] for q in acc), n2=sum(q[1] for q in acc), acc2=np.mean([100 * q[0] / q[1] for q in acc])))
    return r


def leitura(arq, covs):
    s = int(re.search(r"P(\d+)", os.path.basename(arq))[1])
    z, novo, pior, quantos = zipfile.ZipFile(arq), np.load(f"{covs}/rehand_s{s:02d}.npz"), 0, 0
    ordem = "F3 FC3 C5 C3 C1 CP3 P3 FCz Cz F4 FC4 C6 C4 C2 CP4 P4".split()
    sos = signal.butter(4, [8, 30], btype="band", fs=256, output="sos")
    for ses in (0, 1, 15, 28):
        nomes = sorted(n for n in z.namelist() if re.search(rf"_S{ses}_R\d+\.csv$", n))
        C, soma, antes = [], 0, []
        for nome in nomes:
            T = pd.read_csv(io.BytesIO(z.read(nome)), header=None, dtype=str, low_memory=False)
            rot = T.iloc[0].fillna("").str.strip().to_numpy()
            x = T.iloc[-16:].astype(float).to_numpy()
            canais = "FC3 FC4 C3 Cz C4 CP3 CP4" if rot[0].endswith("R") else "FC4 FC3 C4 Cz C3 CP4 CP3"
            x = x[[ordem.index(c) for c in canais.split()]]
            x = x[:, :np.flatnonzero(rot != "")[-1] + 1]
            f = signal.sosfilt(sos, x - x[:, :1], axis=1)
            for t in dict.fromkeys(q.split("_")[0] for q in rot if q):
                r0, m0 = np.flatnonzero(np.char.startswith(rot.astype(str), t + "_Rs"))[0], np.flatnonzero(np.char.startswith(rot.astype(str), t + "_MI"))[0]
                for ini, ref in ((r0 + 128, r0), (m0 + 256, m0)):
                    antes.append(soma + ref // 512)
                    for k in (0, 64, 128):
                        w = f[:, ini + k:ini + k + 512].T
                        C.append(oas(w - w.mean(0), assume_centered=True)[0] if len(w) == 512 else np.full((7, 7), np.nan))
            soma += x.shape[1] // 512
        C = np.array(C).reshape(-1, 3, 7, 7)
        D = novo[f"{ses}/C_motor"]
        assert C.shape == D.shape and np.array_equal(antes, novo[f"{ses}/antes"])
        pior, quantos = max(pior, np.nanmax(np.abs(C - D) / np.abs(D).max((2, 3), keepdims=True))), quantos + len(C)
    print(f"leitura, ReHand P{s}, sessões 0, 1, 15 e 28: {quantos} exemplos; maior diferença relativa nas covariâncias {pior:.1e}")


if __name__ == "__main__":
    if sys.argv[1] == "leitura":
        leitura(*sys.argv[2:4])
        sys.exit()
    P, B = pd.read_csv(sys.argv[3]), {}
    for f in sorted(glob.glob(f"{sys.argv[2]}/*_s??.npz")):
        base, s = re.search(r"(\w+)_s(\d+)\.npz", os.path.basename(f)).groups()
        D = {}
        with np.load(f) as z:
            for k in z.files:
                ses, c = k.split("/")
                if c in ("C_motor", "G_motor", "y", "valida", "antes"):
                    D.setdefault(int(ses), {})[c] = z[k]
        B.setdefault(base, {})[int(s)] = {k: d for k, d in sorted(D.items()) if d["valida"].mean() >= .8 and (k == 0 or len(d["y"]) > 40)}
    B = {b: {s: d for s, d in x.items() if 0 in d and len(d) > 1 and (b, s) not in {("sexto", 2), ("sexto", 21), ("sexto", 22)}} for b, x in B.items()}      # cópias
    with get_context("fork").Pool(4) as p:
        R = pd.DataFrame(sum(p.map(pessoa, [(b, s) for b in B for s in B[b]], chunksize=1), []))
    P = P[~P.fixo].fillna({"peso": "None"})
    M = R.merge(P.assign(peso=P.peso.astype(str).str.replace(".0", "")), on=["base", "sujeito", "n_calib", "peso"], how="left")
    for (n, q), g in M.groupby(["n_calib", "peso"]):
        print(f"{n} exemplos, peso {q}: {len(g)} pessoas; acertos diferem em {int((g.acertos != g.acertos2).sum())}, número de exemplos em {int((g.n != g.n2).sum())}; média daqui {g.acc2.mean():.4f}, do projeto {g.acc.mean():.4f}")
