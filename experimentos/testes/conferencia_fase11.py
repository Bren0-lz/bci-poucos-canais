"""Conferência independente da Fase 11. Não importa código do projeto.

    python experimentos/testes/conferencia_fase11.py decisoes <COVS> <POR_PESSOA_CSV>    refaz o teste principal das covariâncias, um exemplo por vez
    python experimentos/testes/conferencia_fase11.py leitura  <sub-XXX.zip> <COVS>       refaz as covariâncias de uma pessoa da base da mão afetada, do sinal bruto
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

SETE = "FC3 FC4 C3 Cz C4 CP3 CP4".split()


def branco(R):
    w, V = linalg.eigh(R)
    return V @ np.diag(w ** -.5) @ V.T


def limitar(Ms):
    """Cada matriz contida em 3 vezes a mediana de todas."""
    t = 3 * np.median([np.trace(m) for m in Ms])
    return [m * min(1, t / np.trace(m)) for m in Ms]


def ver(d, nomes, canais, faixas):
    i = [nomes.index(c) for c in canais]
    C, G = d["C"][:, faixas].astype(float)[:, :, :, i][..., i], d["G"][:, faixas].astype(float)[:, :, i][..., i]
    return C, G, d["bom"][:, i].all(1) & np.isfinite(C).reshape(len(C), -1).all(1), d["y"], d["antes"], d["tentativa"]


def media(C, G, ok, tarefa):
    return [np.mean(limitar([C[e, b, 0] for e in np.flatnonzero(ok)] if tarefa else list(G[:, b])), 0) for b in range(C.shape[1])]


def linhas(C, y, es, R):
    A = [branco(r) for r in R]
    return [([a @ C[e, b, j] @ a for b, a in enumerate(A)], y[e]) for e in es for j in (0, 2)]


def treinar(L):
    y = np.array([q[1] for q in L])
    W = []
    for b in range(len(L[0][0])):
        X = np.array([q[0][b] for q in L])
        a0, a1 = X[y == 0].mean(0), X[y == 1].mean(0)
        V = linalg.eigh(a0, a0 + a1)[1]
        W.append(V[:, [0, 1, 2, -3, -2, -1]])
    f = lambda ms: np.concatenate([np.log([w @ m @ w for w in Wb.T]) for m, Wb in zip(ms, W)])
    m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit(np.array([f(q[0]) for q in L]), y)
    return lambda ms: float(m.decision_function(f(ms)[None])[0])


def pessoa(a):
    b, s, var = a
    P, nomes = B[b], NOMES[b]
    novo = var == "escolhido"
    ruins = {c for c in nomes for d in P[s].values() if d["bom"][:, nomes.index(c)].mean() < .8}
    canais, fx = [c for c in (nomes if novo else SETE) if c not in ruins], [0, 1] if novo else [0]
    F = []
    for o in P:
        if o != s and all(P[o][0]["bom"][:, nomes.index(c)].mean() >= .8 for c in canais):
            C, G, ok, y, *_ = ver(P[o][0], nomes, canais, fx)
            F.append(linhas(C, y, np.flatnonzero(ok), media(C, G, ok, novo)))
    C, G, ok, y, an, _ = ver(P[s][0], nomes, canais, fx)
    q = np.flatnonzero(ok)[:80]
    so = np.zeros(len(y), bool)
    so[q] = True
    R0 = media(C, G[:an[q[-1]] + 3], so, novo)
    P0 = linhas(C, y, q, R0)
    f = treinar([l for x in F for l in x] + P0 * max(1, round(16 * np.mean([len(x) for x in F]) / len(P0))))
    acc, ac, nn = [], 0, 0
    for ses, d in P[s].items():
        if ses == 0:
            continue
        C, G, ok, y, an, te = ver(d, nomes, canais, fx)
        S, T, k, certo, n = [10 * r for r in R0], [[] for _ in fx], 0, 0, 0
        for e in range(len(y)):
            if not novo:                                 # entra tudo o que já se encerrou no registro
                while k < an[e]:
                    T[0].append(np.trace(G[k, 0]))
                    S[0] = S[0] + G[k, 0] * min(1, 3 * np.median(T[0]) / T[0][-1])
                    k += 1
            if ok[e]:
                if te[e] >= 20:
                    A = [branco(x / (10 + k)) for x in S]
                    certo += (np.mean([f([w @ C[e, i, j] @ w for i, w in enumerate(A)]) for j in range(3)]) > 0) == y[e]
                    n += 1
                if novo:                                 # só depois de decidir, o próprio exemplo entra
                    for i in range(len(fx)):
                        T[i].append(np.trace(C[e, i, 0]))
                        S[i] = S[i] + C[e, i, 0] * min(1, 3 * np.median(T[i]) / T[i][-1])
                    k += 1
        if n:
            acc.append(100 * certo / n)
            ac, nn = ac + certo, nn + n
    return dict(base=b, sujeito=s, variante=var, acc2=np.mean(acc) if acc else np.nan, acertos2=ac, n2=nn)


def leitura(arq, covs):
    s = int(re.search(r"sub-(\d+)", os.path.basename(arq))[1])
    z, N = zipfile.ZipFile(arq), np.load(f"{covs}/mao_s{s:02d}.npz")
    ordem = "FC3 FC4 C3 Cz C4 CP3 CP4 F3 F4 P3 P4 FCz".split()
    pior = {}
    for ses, k in (("first", 0), ("last", 1)):
        C, y = [], []
        for fdt in sorted(n for n in z.namelist() if n.endswith("_eeg.fdt") and f"ses-{ses}" in n and "__MACOSX" not in n):
            can = pd.read_csv(io.BytesIO(z.read(fdt.replace("_eeg.fdt", "_channels.tsv"))), sep="\t")["name"].tolist()
            ev = pd.read_csv(io.BytesIO(z.read(fdt.replace("_eeg.fdt", "_events.tsv"))), sep="\t")
            x = np.frombuffer(z.read(fdt), dtype="<f4").reshape((len(can), -1), order="F")
            x = x[[can.index(c) for c in ordem]].astype(float)
            F = [signal.sosfilt(signal.butter(4, q, btype="band", fs=250, output="sos"), x - x[:, :1], axis=1) for q in ([8, 30], [4, 8])]
            am, v = ev["sample"].to_numpy(), ev["value"].to_numpy()
            for i in np.flatnonzero(v == 1):
                m, ant = am[i], am[i - 1] if i else -10 ** 9
                res = next((am[j] for j in range(i + 1, len(v)) if v[j] != 1), None)
                if m < 1750 or m - 1250 - ant < 125 or (res is not None and res - m < 875) or m + 1000 > x.shape[1]:
                    continue
                for ini, c in ((m - 1250, 0), (m + 250, 1)):
                    y.append(c)
                    C.append([[oas((w := f[:, ini + 62 * j + (j == 2):ini + 62 * j + (j == 2) + 500].T) - w.mean(0), assume_centered=True)[0] for j in range(3)] for f in F])
        C, D = np.array(C), N[f"{k}/C"][:, :2]
        a = np.array_equal(y, N[f"{k}/y"])
        esp = np.array([[ordem.index({"3": c[:-1] + "4", "4": c[:-1] + "3"}.get(c[-1], c)) for c in ordem]])[0]
        E = C[..., esp, :][..., esp]
        r = [np.abs(q[:, :, [0, 2]] - D[:, :, [0, 2]]).max() / np.abs(D).max() for q in (C, E)]
        pior[ses] = (len(y), a, min(r), "espelhado" if r[1] < r[0] else "direto")
    print(f"leitura, mão afetada {s}: (exemplos, classes iguais, maior diferença relativa nas janelas de treino, lado) {pior}")


if __name__ == "__main__":
    if sys.argv[1] == "leitura":
        leitura(*sys.argv[2:4])
        sys.exit()
    P, B, NOMES = pd.read_csv(sys.argv[3]), {}, {}
    for v in P[["base", "sujeito"]].drop_duplicates().itertuples(index=False):
        with np.load(f"{sys.argv[2]}/{v.base}_s{v.sujeito:02d}.npz") as z:
            NOMES[v.base], D = [str(c) for c in z["canais"]], {}
            for k in z.files:
                if "/" in k and k.split("/")[1] in ("C", "G", "y", "bom", "antes", "tentativa"):
                    D.setdefault(int(k.split("/")[0]), {})[k.split("/")[1]] = z[k]
        B.setdefault(v.base, {})[v.sujeito] = dict(sorted(D.items()))
    with get_context("fork").Pool(4) as p:
        R = pd.DataFrame(p.map(pessoa, [(b, s, v) for v in ("partida", "escolhido") for b in B for s in B[b]], chunksize=1))
    M = R.merge(P, on=["base", "sujeito", "variante"], how="left")
    for v, g in M.groupby("variante"):
        print(f"{v}: {len(g)} pessoas; acertos diferem em {int((g.acertos != g.acertos2).sum())}, número de exemplos em {int((g.n != g.n2).sum())}; média daqui {g.acc2.mean():.4f}, do projeto {g.acc.mean():.4f}")
