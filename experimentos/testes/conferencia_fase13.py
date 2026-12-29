"""Conferência independente da Fase 13. Não importa código do projeto.

    python experimentos/testes/conferencia_fase13.py decisoes <COVS> <POR_PESSOA_CSV> [<UMA_A_CADA>]    refaz os dois testes principais
    python experimentos/testes/conferencia_fase13.py leitura  <SX_Session_Y.mat> <COVS>                 refaz as covariâncias de uma sessão, do arquivo bruto
"""
import os
os.environ["OMP_NUM_THREADS"] = "1"
import glob
import re
import sys
from multiprocessing import get_context

import numpy as np
import pandas as pd
from scipy import linalg, signal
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


def anterior(q):
    """Percorre a sessão tentativa por tentativa; devolve, para cada exemplo usado, a classe da anterior no mesmo bloco (-1 se não houver)."""
    r, bloco, ultima = [], None, -1
    for tarefa, corrida, alvo, fim in q.T:
        if tarefa != 2:
            continue
        if corrida != bloco:
            bloco, ultima = corrida, -1
        if fim == fim and fim >= 5500:
            r.append(ultima)
        ultima = int(alvo == 3)
    return np.array(r)


def linhas(d, es, A):
    return [(A @ d["C"][e, j] @ A, d["y"][e]) for e in es for j in (0, 2)]


def pessoa(s):
    F = [linhas(P[o][0], range(len(P[o][0]["y"])), branco(media(P[o][0]["G"]))) for o in P if o != s]
    c, r = P[s][0], {"ontem": [], "hoje + ontem (40)": [], "só hoje, sem alinhar (40)": []}
    u = min(80, len(c["y"]))
    R0 = media(c["G"][:c["antes"][u - 1] + 3])
    velha, tam = linhas(c, range(u), branco(R0)), np.mean([len(x) for x in F])
    k = lambda L: max(1, round(16 * tam / len(L)))
    fonte = [l for x in F for l in x] + velha * k(velha)
    f = treinar(fonte)
    for ses in (1, 2):
        d = P[s][ses]
        n = len(d["y"])
        if n < 60:
            continue
        def ref(q):
            S, t = 10 * R0, []
            for g in d["G"][:q]:
                t.append(np.trace(g))
                S = S + g * min(1, 3 * np.median(t) / t[-1])
            return S / (10 + q)
        hoje = linhas(d, range(40), branco(ref(d["antes"][40])))
        modelos = {"ontem": f, "hoje + ontem (40)": treinar(fonte + hoje * k(hoje)), "só hoje, sem alinhar (40)": treinar(linhas(d, range(40), np.eye(7)))}
        for nome, m in modelos.items():
            celas = {}                                  # acertos por (classe da tentativa anterior, classe atual)
            for e in range(40, n):
                if d["ant"][e] < 0:
                    continue
                A = np.eye(7) if "sem" in nome else branco(ref(d["antes"][e]))
                celas.setdefault((d["ant"][e], d["y"][e]), []).append(m([A @ x @ A for x in d["C"][e]]) == bool(d["y"][e]))
            if len(celas) == 4 and min(map(len, celas.values())) >= 3:
                r[nome].append(100 * np.mean([np.mean(v) for v in celas.values()]))
    return [dict(sujeito=s, opcao=o, acc2=np.mean(v)) for o, v in r.items() if v]


def leitura(arq, covs):
    s, ses = map(int, re.search(r"S(\d+)_Session_(\d+)", arq).groups())
    b = loadmat(arq, simplify_cells=True, variable_names=["BCI"])["BCI"]
    nomes = [str(c).upper() for c in b["chaninfo"]["label"]]
    i = [nomes.index(c.upper()) for c in "FC3 FC4 C3 Cz C4 CP3 CP4".split()]
    sos, C, y = signal.butter(4, [8, 30], btype="band", fs=1000, output="sos"), [], []
    for x, t in zip(b["data"], b["TrialData"]):
        if t["tasknumber"] == 2 and t["resultind"] >= 5500:
            x = x[i].astype(np.float32).astype(float)
            f = signal.sosfilt(sos, x - x[:, :1], axis=1)
            y.append(int(t["targetnumber"] == 3))
            C.append([oas((w := f[:, k:k + 2000:4].T) - w.mean(0), assume_centered=True)[0] for k in (3000, 3250, 3500)])
    with np.load(f"{covs}/stieger_s{s:02d}.npz") as z:
        k = {2: 0, 4: 1, 7: 2}[ses]
        D = z[f"{k}/C"][:, 0]
        print(f"leitura, pessoa {s}, sessão {ses}: {len(y)} exemplos; classes iguais {np.array_equal(y, z[f'{k}/y'])}; maior diferença relativa {np.abs(np.array(C) - D).max() / np.abs(D).max():.1e}")


if __name__ == "__main__":
    if sys.argv[1] == "leitura":
        leitura(*sys.argv[2:4])
        sys.exit()
    T, P = pd.read_csv(sys.argv[3]), {}
    T = T[T.teste_de == 40]
    for s in T.sujeito.unique():
        with np.load(f"{sys.argv[2]}/stieger_s{s:02d}.npz") as z:
            assert all(z[f"{k}/bom"].all() for k in range(3)), f"canal parado na pessoa {s}: esta conferência não trata"
            P[s] = {k: dict(C=z[f"{k}/C"][:, 0].astype(float), G=z[f"{k}/G"][:, 0].astype(float), y=z[f"{k}/y"], antes=z[f"{k}/antes"]) for k in range(3)}
        with np.load(f"{sys.argv[2]}/ordem_s{s:02d}.npz") as z:
            for k in range(3):
                P[s][k]["ant"] = anterior(z[str(k)])
                assert len(P[s][k]["ant"]) == len(P[s][k]["y"])
    with get_context("fork").Pool(4) as p:
        R = pd.DataFrame(sum(p.map(pessoa, list(P)[::int(sys.argv[4]) if len(sys.argv) > 4 else 1], chunksize=1), []))
    M = R.merge(T, on=["sujeito", "opcao"], how="left")
    for o, g in M.groupby("opcao"):
        print(f"{o}: {len(g)} pessoas; acerto difere em {int((abs(g.acc - g.acc2) > 1e-3).sum())}; média daqui {g.acc2.mean():.4f}, do projeto {g.acc.mean():.4f}")
