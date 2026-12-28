"""Conferência independente da Fase 12: refaz as três opções das comparações principais, um exemplo por vez. Não importa código do projeto.

Uso: python experimentos/testes/conferencia_fase12.py <COVS_DESENVOLVIMENTO> <COVS_NOVAS> <POR_PESSOA_CSV>"""
import os
os.environ["OMP_NUM_THREADS"] = "1"
import sys
from multiprocessing import get_context

import numpy as np
import pandas as pd
from scipy import linalg
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

SETE = "FC3 FC4 C3 Cz C4 CP3 CP4".split()
FORA = dict(liu={24}, sexto={2, 21, 22})


def branco(R):
    w, V = linalg.eigh(R)
    return V @ np.diag(w ** -.5) @ V.T


def media(G):
    t = [np.trace(g) for g in G]
    return np.mean([g * min(1, 3 * np.median(t) / x) for g, x in zip(G, t)], 0)


def ler(arq):
    D = {}
    with np.load(arq) as z:
        i = [[str(c) for c in z["canais"]].index(c) for c in SETE]
        for k in z.files:
            if "/" in k:
                s, c = k.split("/")
                if c in ("C", "G"):
                    D.setdefault(int(s), {})[c] = z[k][:, 0].astype(float)[..., i, :][..., i]
                elif c in ("y", "antes"):
                    D.setdefault(int(s), {})[c] = z[k]
                elif c == "bom":
                    D.setdefault(int(s), {})[c] = z[k][:, i].all(1)
    return D


def linhas(d, es, R):
    A = branco(R)
    return [(A @ d["C"][e, j] @ A, d["y"][e]) for e in es for j in (0, 2)]


def treinar(L):
    X, y = np.array([a for a, _ in L]), np.array([b for _, b in L])
    a, b = X[y == 0].mean(0), X[y == 1].mean(0)
    W = linalg.eigh(a, a + b)[1][:, [0, 1, 2, 4, 5, 6]]
    f = lambda C: np.log([[w @ c @ w for w in W.T] for c in C])
    m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit(f(X), y)
    return lambda C: m.decision_function(f(C)).mean() > 0


def pessoa(q):
    b, s = q
    P = B[b]
    F = [linhas(P[o][0], np.flatnonzero(P[o][0]["bom"]), media(P[o][0]["G"])) for o in P if o != s and o not in FORA.get(b, ())]
    c = P[s][0]
    u = np.flatnonzero(c["bom"])[:80]
    R0 = media(c["G"][:c["antes"][u[-1]] + 3])
    velha, tam = linhas(c, u, R0), np.mean([len(x) for x in F])
    vezes = lambda L: max(1, round(16 * tam / len(L)))
    fonte = [l for x in F for l in x] + velha * vezes(velha)
    f, acc = treinar(fonte), {k: [] for k in ("ontem", "ontem, sessão inteira", "hoje + ontem (40)")}
    for ses, d in P[s].items():
        te = [e for e in range(40, len(d["y"])) if d["bom"][e]]
        if ses == 0 or len(te) < 20 or len({d["y"][e] for e in te}) < 2:
            continue
        def ref(k):
            S, t = 10 * R0, []
            for g in d["G"][:k]:
                t.append(np.trace(g))
                S = S + g * min(1, 3 * np.median(t) / t[-1])
            return S / (10 + k)
        hoje = linhas(d, [e for e in range(40) if d["bom"][e]], ref(d["antes"][40]))
        h, Ri = treinar(fonte + hoje * vezes(hoje)), branco(media(d["G"]))
        A = {e: branco(ref(d["antes"][e])) for e in te}
        for nome, m, w in (("ontem", f, A), ("ontem, sessão inteira", f, None), ("hoje + ontem (40)", h, A)):
            acc[nome].append(np.mean([m([(w[e] if w else Ri) @ c_ @ (w[e] if w else Ri) for c_ in d["C"][e]]) == bool(d["y"][e]) for e in te]) * 100)
    return [dict(base=b, sujeito=s, opcao=k, acc2=np.mean(v), sessoes2=len(v)) for k, v in acc.items() if v]


if __name__ == "__main__":
    P = pd.read_csv(sys.argv[3])
    P, B = P[P.teste_de == 40], {}
    for b in P.base.unique():
        pasta = sys.argv[2] if b in ("hs", "mao") else sys.argv[1]
        B[b] = {s: ler(f"{pasta}/{b}_s{s:02d}.npz") for s in range(1, 40) if os.path.exists(f"{pasta}/{b}_s{s:02d}.npz")}
    alvo = list(P[["base", "sujeito"]].drop_duplicates().itertuples(index=False, name=None))
    if len(sys.argv) > 4:                                # amostra das sessões do ReHand e da HS-Stroke, para caber em poucos minutos
        alvo = [q for i, q in enumerate(alvo) if i % int(sys.argv[4]) == 0]
    with get_context("fork").Pool(4) as p:
        R = pd.DataFrame(sum(p.map(pessoa, alvo, chunksize=1), []))
    M = R.merge(P, on=["base", "sujeito", "opcao"], how="left")
    for k, g in M.groupby("opcao"):
        print(f"{k}: {len(g)} pessoas; acerto difere em {int((abs(g.acc - g.acc2) > 1e-3).sum())}, sessões em {int((g.sessoes != g.sessoes2).sum())}; média daqui {g.acc2.mean():.4f}, do projeto {g.acc.mean():.4f}")
