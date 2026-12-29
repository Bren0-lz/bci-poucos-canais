"""Conferência independente do controle que parou a Fase 13. Não importa código do projeto e não calcula nenhum acerto principal.

Uso: python experimentos/testes/conferencia_controle_fase13.py <COVS>"""
import sys

import numpy as np
from scipy import linalg, stats
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

R = {"comum": [], "equilibrada": []}
for s in range(1, 63):
    a, o = np.load(f"{sys.argv[1]}/stieger_s{s:02d}.npz"), np.load(f"{sys.argv[1]}/ordem_s{s:02d}.npz")
    c, e = [], []
    for k in ("1", "2"):
        X, y, ant, bloco, ultima = a[f"{k}/C_antes"][:, 0].astype(float), a[f"{k}/y"], [], None, -1
        for tarefa, corrida, alvo, fim in o[k].T:
            if tarefa == 2:
                bloco, ultima = (corrida, -1) if corrida != bloco else (bloco, ultima)
                if fim >= 5500:
                    ant.append(ultima)
                ultima = int(alvo == 3)
        ant = np.array(ant)
        S0, S1 = X[:40][y[:40] == 0].mean(0), X[:40][y[:40] == 1].mean(0)
        W = linalg.eigh(S0, S0 + S1)[1][:, [0, 1, 2, 4, 5, 6]]
        f = np.log(np.einsum("ij,nik,kj->nj", W, X, W))
        m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit(f[:40], y[:40])
        certo = (m.decision_function(f) > 0) == y
        c.append(certo[40:].mean())
        i = np.arange(len(y)) >= 40
        q = [certo[i & (ant == p) & (y == z)] for p in (0, 1) for z in (0, 1)]
        if min(map(len, q)) >= 3:
            e.append(np.mean([v.mean() for v in q]))
    R["comum"].append(100 * np.mean(c))
    if e:
        R["equilibrada"].append(100 * np.mean(e))
for n, v in R.items():
    v = np.array(v)
    print(f"antes do alvo, conta {n}: {len(v)} pessoas, {v.mean():.2f}; Wilcoxon contra 50%: p {stats.wilcoxon((v - 50).round(9)).pvalue:.4g}")
