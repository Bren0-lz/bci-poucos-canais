"""Conferência independente da Fase 14. Não importa código do projeto.

    python experimentos/testes/conferencia_fase14.py controle <COVS>                         só o controle antes do alvo
    python experimentos/testes/conferencia_fase14.py decisoes <COVS> <POR_PESSOA_CSV>        os dois testes principais
    python experimentos/testes/conferencia_fase14.py leitura  <SX_Session_Y.mat> <COVS>      covariâncias de uma sessão, do arquivo bruto
"""
import os
os.environ["OMP_NUM_THREADS"] = "1"
import re
import sys
from multiprocessing import get_context

import numpy as np
import pandas as pd
from scipy import linalg, signal, stats
from scipy.io import loadmat
from sklearn.covariance import oas
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis


def branco(R):
    w, V = linalg.eigh(R)
    return V @ np.diag(w ** -.5) @ V.T


def media(G):
    t = [np.trace(g) for g in G]
    return np.mean([g * min(1, 3 * np.median(t) / x) for g, x in zip(G, t)], 0)


def treinar(L):
    X, y = np.array([a for a, _ in L]), np.array([b for _, b in L])
    a, b = X[y == 0].mean(0), X[y == 1].mean(0)
    W = linalg.eigh(a, a + b)[1][:, [0, 1, 2, 4, 5, 6]]
    f = lambda C: np.log([[w @ c @ w for w in W.T] for c in C])
    m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit(f(X), y)
    return lambda C: m.decision_function(f(C)).mean() > 0


def acerto(m, C, y, A=lambda e: np.eye(7)):
    """Só a primeira de cada par: posição par dentro do bloco de 75, da 41ª tentativa em diante. Média das duas classes."""
    q = {0: [], 1: []}
    for e in range(40, len(y)):
        if (e % 75) % 2 == 0:
            B = A(e)
            q[int(y[e])].append(m([B @ c @ B for c in C[e]]) == bool(y[e]))
    return 50 * (np.mean(q[0]) + np.mean(q[1]))


def linhas(C, y, es, A):
    return [(A @ C[e, j] @ A, y[e]) for e in es for j in (0, 2)]


def ler(covs, s, chave):
    with np.load(f"{covs}/stieger_s{s:02d}.npz") as z:
        r = [dict(C=(z[f"{k}/{chave}"][:, 0] if chave == "C" else z[f"{k}/{chave}"]).astype(float), G=z[f"{k}/G"][:, 0].astype(float), y=z[f"{k}/y"]) for k in range(3)]
        assert all(z[f"{k}/bom"].all() for k in range(3)), s
    return r


def pessoa(s):
    F = [linhas(P[o][0]["C"], P[o][0]["y"], range(len(P[o][0]["y"])), branco(media(P[o][0]["G"]))) for o in P if o != s]
    c = P[s][0]
    R0 = media(c["G"][:4 * 79 + 2 + 3])
    velha, tam = linhas(c["C"], c["y"], range(80), branco(R0)), np.mean([len(x) for x in F])
    k = lambda L: max(1, round(16 * tam / len(L)))
    fonte = [l for x in F for l in x] + velha * k(velha)
    f, r = treinar(fonte), {"ontem": [], "hoje + ontem (40)": [], "só hoje, sem alinhar (40)": []}
    for d in P[s][1:]:
        S, t, refs = 10 * R0, [], [R0]
        for n, g in enumerate(d["G"], 1):
            t.append(np.trace(g))
            S = S + g * min(1, 3 * np.median(t) / t[-1])
            refs.append(S / (10 + n))
        A = lambda e: branco(refs[4 * e + 2])
        hoje = linhas(d["C"], d["y"], range(40), A(40))
        r["ontem"].append(acerto(f, d["C"], d["y"], A))
        r["hoje + ontem (40)"].append(acerto(treinar(fonte + hoje * k(hoje)), d["C"], d["y"], A))
        r["só hoje, sem alinhar (40)"].append(acerto(treinar(linhas(d["C"], d["y"], range(40), np.eye(7))), d["C"], d["y"]))
    return [dict(sujeito=s, opcao=o, acc2=np.mean(v)) for o, v in r.items()]


if __name__ == "__main__":
    if sys.argv[1] == "leitura":
        s, ses = map(int, re.search(r"S(\d+)_Session_(\d+)", sys.argv[2]).groups())
        b = loadmat(sys.argv[2], simplify_cells=True, variable_names=["BCI"])["BCI"]
        nomes = [str(c).upper() for c in b["chaninfo"]["label"]]
        i, sos = [nomes.index(c.upper()) for c in "FC3 FC4 C3 Cz C4 CP3 CP4".split()], signal.butter(4, [8, 30], btype="band", fs=1000, output="sos")
        C, y = [], []
        for x, t in zip(b["data"], b["TrialData"]):
            if t["tasknumber"] == 2:
                x = x[i, :5000].astype(np.float32).astype(float)
                f = signal.sosfilt(sos, x - x[:, :1], axis=1)
                y.append(int(t["targetnumber"] == 3))
                C.append([oas((w := f[:, k:k + 1000:4].T) - w.mean(0), assume_centered=True)[0] for k in (2500, 2750, 3000)])
        with np.load(f"{sys.argv[3]}/stieger_s{s:02d}.npz") as z:
            k = {3: 0, 5: 1, 6: 2}[ses]
            D = z[f"{k}/C"][:, 0]
            print(f"leitura, pessoa {s}, sessão {ses}: {len(y)} tentativas; classes iguais {np.array_equal(y, z[f'{k}/y'])}; maior diferença relativa {np.abs(np.array(C) - D).max() / np.abs(D).max():.1e}")
        sys.exit()
    covs = sys.argv[2]
    if sys.argv[1] == "controle":
        v = []
        for s in range(1, 63):
            D = ler(covs, s, "C_antes")
            v.append(np.mean([acerto(treinar(linhas(d["C"], d["y"], range(40), np.eye(7))), d["C"], d["y"]) for d in D[1:]]))
        v = np.array(v)
        print(f"antes do alvo: {len(v)} pessoas, {v.mean():.2f}; Wilcoxon contra 50%: p {stats.wilcoxon((v - 50).round(9)).pvalue:.4g}")
        sys.exit()
    T = pd.read_csv(sys.argv[3])
    T = T[T.teste_de == 40]
    P = {s: ler(covs, s, "C") for s in T.sujeito.unique()}
    with get_context("fork").Pool(4) as p:
        R = pd.DataFrame(sum(p.map(pessoa, list(P), chunksize=1), []))
    M = R.merge(T, on=["sujeito", "opcao"], how="left")
    for o, g in M.groupby("opcao"):
        print(f"{o}: {len(g)} pessoas; acerto difere em {int((abs(g.acc - g.acc2) > 1e-3).sum())}; média daqui {g.acc2.mean():.4f}, do projeto {g.acc.mean():.4f}")
