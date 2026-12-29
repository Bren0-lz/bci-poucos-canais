"""Conferência independente da Fase 15. Não importa código do projeto.

    python experimentos/testes/conferencia_fase15.py controle  <COVS>
    python experimentos/testes/conferencia_fase15.py decisoes  <COVS> <POR_PESSOA_CSV>
    python experimentos/testes/conferencia_fase15.py leitura   <SX_Session_Y.mat> <COVS>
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
from sklearn.metrics import roc_auc_score


def chance(maior, menor):
    return roc_auc_score([1] * len(maior) + [0] * len(menor), maior + menor)


def sessao(z, k, sinal, janela):
    """(alto x baixo, lados x baixo, alto x lados), tentativa por tentativa."""
    tarefa, alvo, ok = z[f"{k}/tarefa"], z[f"{k}/alvo"], z[f"{k}/{sinal}_ok"]
    T, N = z[f"{k}/{sinal}_tarefa"].astype(float), z[f"{k}/{sinal}_{janela}"].astype(float)
    X, y, quatro = [], [], []
    for e in range(len(alvo)):
        if tarefa[e] == 3:
            quatro.append(e)
        elif ok[e]:
            X += [T[e, 0], T[e, 2]]
            y += [int(alvo[e] == 3)] * 2
    X, y = np.array(X), np.array(y)
    a, b = X[y == 0].mean(0), X[y == 1].mean(0)
    V = linalg.eigh(a, a + b)[1]
    W = np.hstack([V[:, :3], V[:, -3:]])
    f = lambda C: np.log([[w @ c @ w for w in W.T] for c in C])
    m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit(f(X), y)
    blocos = [quatro[i:i + 75] for i in range(0, len(quatro), 75)]
    bons = [sorted(alvo[b[i:i + 4]]) == [1, 2, 3, 4] for b in blocos for i in range(0, 72, 4)]
    if np.mean(bons) < 0.95:
        return None
    n = {1: [], 2: [], 3: [], 4: []}
    for b in blocos:
        for e in b[::4]:                                   # só a primeira de cada quarteto
            if ok[e]:
                n[int(alvo[e])].append(m.decision_function(f(N[e])).mean())
    if min(map(len, n.values())) < 3:
        return None
    lados = n[1] + n[2]
    return chance(n[3], n[4]), chance(lados, n[4]), chance(n[3], lados)


def pessoa(a):
    arq, janela = a
    r = {}
    with np.load(arq) as z:
        for sinal in ("motor", "testa"):
            v = [q for k in (2, 4, 7) if (q := sessao(z, k, sinal, janela))]
            if v:
                r[sinal] = np.mean(v, 0)
    return int(arq[-6:-4]), r


def todos(covs, janela):
    A = [f"{covs}/{a}" for a in sorted(os.listdir(covs)) if a.endswith(".npz")]
    with get_context("fork").Pool(4) as p:
        return dict(p.map(pessoa, [(a, janela) for a in A], chunksize=1))


def principais(R):
    m = np.array([r["motor"][1] - r["motor"][2] for r in R.values() if "motor" in r])
    d = np.array([(r["motor"][1] - r["motor"][2]) - (r["testa"][1] - r["testa"][2]) for r in R.values() if len(r) == 2])
    for n, v in (("T1", m), ("T2", d)):
        print(f"  {n}: {len(v)} pessoas, média {v.mean():.4f}, Wilcoxon p {stats.wilcoxon(v.round(9)).pvalue:.4g}")


if __name__ == "__main__":
    if sys.argv[1] == "leitura":
        s, ses = map(int, re.search(r"S(\d+)_Session_(\d+)", sys.argv[2]).groups())
        b = loadmat(sys.argv[2], simplify_cells=True, variable_names=["BCI"])["BCI"]
        nomes = [str(c).upper() for c in b["chaninfo"]["label"]]
        i, sos = [nomes.index(c.upper()) for c in "FC3 FC4 C3 Cz C4 CP3 CP4".split()], signal.butter(4, [8, 30], btype="band", fs=1000, output="sos")
        C, alvo = [], []
        for x, t in zip(b["data"], b["TrialData"]):
            if t["tasknumber"] in (2, 3):
                x = x[i, :5000].astype(np.float32).astype(float)
                f = signal.sosfilt(sos, x - x[:, :1], axis=1)
                alvo.append(int(t["targetnumber"]))
                C.append([oas((w := f[:, k:k + 1000:4].T) - w.mean(0), assume_centered=True)[0] for k in (2500, 2750, 3000)])
        with np.load(f"{sys.argv[3]}/s{s:02d}.npz") as z:
            D = z[f"{ses}/motor_tarefa"]
            print(f"leitura, pessoa {s}, sessão {ses}: {len(alvo)} tentativas; alvos iguais {np.array_equal(alvo, z[f'{ses}/alvo'])}; maior diferença relativa {np.abs(np.array(C) - D).max() / np.abs(D).max():.1e}")
    elif sys.argv[1] == "controle":
        print("antes do alvo, refeito:")
        principais(todos(sys.argv[2], "antes"))
    else:
        R = todos(sys.argv[2], "tarefa")
        T = pd.read_csv(sys.argv[3]).set_index(["sinal", "sujeito"])
        for sinal in ("motor", "testa"):
            for i, c in enumerate(("alto_baixo", "lados_baixo", "alto_lados")):
                a, b = np.array([R[s][sinal][i] for s in R if sinal in R[s]]), np.array([T.loc[(sinal, s), c] for s in R if sinal in R[s]])
                print(f"{sinal}, {c}: {len(a)} pessoas; difere em {int((abs(a - b) > 2e-5).sum())}; média daqui {a.mean():.4f}, do projeto {b.mean():.4f}")
        principais(R)
