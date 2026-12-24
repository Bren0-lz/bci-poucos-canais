"""Conferência independente da Fase 8. Não importa código do projeto: refaz, do sinal bruto, os acertos de T1, T2 e T3, uma tentativa por vez.

Uso: python experimentos/testes/conferencia_fase8.py <SINAIS> <POR_PESSOA_CSV> [--estrita]

Alterado depois do congelamento (não participa da pontuação): em 2 gravações, a primeira tentativa começa a menos de 4 s do início do registro.
O código congelado confere o trecho que existe e aceita a tentativa; com --estrita, ela é descartada, como na primeira versão deste arquivo.
"""
import glob
import os
os.environ["OMP_NUM_THREADS"] = "1"
import re
import sys
from multiprocessing import get_context

import numpy as np
import pandas as pd
from scipy import linalg, signal
from sklearn.covariance import oas
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

ESTRITA = "--estrita" in sys.argv
FORA = dict(mao=(5, 15, 49), marcha=(24,))


def passa(x, lo, hi, fs):
    return signal.sosfilt(signal.butter(4, [lo, hi], btype="band", fs=fs, output="sos"), x - x[:, :1], axis=1)


def cov(f, i, n, p):
    w = f[:, i:i + n:p].T
    return oas(w - w.mean(0), assume_centered=True)[0]


def ler(a):
    """[(gravação, tentativas [(y, válida, covariâncias por início, quantas janelas da grade antes)], grade)]"""
    arq, visual = a
    marcha = "marcha" in arq
    fs, p, dur, t0 = (1000, 4, 5, -4) if marcha else (500, 2, 4, 0)
    z, r = np.load(arq), []
    for g in range(int(z["n"])):
        x = z[f"x{g}"].astype(float)
        if visual:
            v = z[f"v{g}"].astype(float)
            o = np.array([v[6] - v[7], v[8] - v[9]])
            f = np.vstack([passa(v[:6], 8, 30, fs), passa(o, .5, 8, fs), passa(o, 8, 30, fs)])
        else:
            f = passa(x, 8, 30, fs)
        T = []
        for m, y in zip(z[f"am{g}"], z[f"y{g}"]):
            m = int(m)
            w = x[:, max(0, m + t0 * fs):m + dur * fs]
            ok = w.shape[1] == dur * fs + min(m, -t0 * fs) and (m + t0 * fs >= 0 or not ESTRITA) and np.isfinite(w).all() and (w.max(1) > w.min(1)).all()
            q = [1 + .25 * k for k in range(9 if marcha else 5)]
            T.append((int(y), ok, {s: cov(f, m + int(s * fs), 2 * fs, p) for s in q} if ok else None, m // (2 * fs)))
        r.append((T, [cov(f, i, 2 * fs, p) for i in range(0, f.shape[1] - 2 * fs + 1, 2 * fs)]))
    return int(re.search(r"_s(\d+)", arq)[1]), r


def meia(R):
    return linalg.inv(linalg.sqrtm(R)).real


def corta(G, teto):
    return [g * min(1, teto / np.trace(g)) for g in G]


def classificador(X, y, rel):
    X, y = np.array(X), np.array(y)
    a, b = X[y == 0].mean(0), X[y == 1].mean(0)
    V = linalg.eigh(a, a + b)[1]
    W = V[:, [0, 1, 2, -3, -2, -1]]

    def atr(C):
        P = np.array([np.diag(W.T @ c @ W) for c in C])
        return np.log(P / P.sum(1, keepdims=True) if rel else P)
    m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit(atr(X), y)
    return lambda C: m.decision_function(atr(C))


def pessoa(a):
    s, D, marcha = a
    ini, X, y, R0s = (1, 2, 3) if marcha else (1, 2), [], [], []
    for o, r in D.items():
        if o == s:
            continue
        G = [g for _, q in r for g in q]
        G = corta(G, 3 * np.median([np.trace(g) for g in G])) if marcha else [g / np.trace(g) for g in G]
        R0s.append(np.mean(G, 0))
        A = meia(R0s[-1])
        for T, _ in r:
            for yy, ok, C, _ in T:
                if ok:
                    X += [A @ C[t] @ A for t in ini]
                    y += [yy] * len(ini)
    certo = n = 0
    if marcha:
        T, G = D[s][0]
        teto = 3 * np.median([np.trace(g) for g in G])
        G0 = corta(G, teto)
        R0, n0, A = np.mean(G0, 0), len(G0), meia(np.mean(G0, 0))
        cal = [(A @ C[t] @ A, yy) for yy, ok, C, _ in T if ok for t in ini]
        rep = max(1, round(len(y) / (len(D) - 1) / len(cal)))
        for c, yy in cal:
            X += [c] * rep
            y += [yy] * rep
        teste, passado, soma = D[s][1:], 0, np.zeros_like(R0)
    else:
        R0, n0, teste, passado, soma = np.mean(R0s, 0), 10, D[s], 0, 0 * R0s[0]
    f = classificador(X, y, not marcha)
    for T, G in teste:
        G = corta(G, teto) if marcha else [g / np.trace(g) for g in G]
        for yy, ok, C, k in T:
            if ok:
                A = meia((n0 * R0 + soma + np.sum(G[:k], 0)) / (n0 + passado + k))
                certo += (np.mean(f([A @ c @ A for c in C.values()])) > 0) == yy
                n += 1
        soma, passado = soma + np.sum(G, 0), passado + len(G)
    return s, n, certo


if __name__ == "__main__":
    P = pd.read_csv(sys.argv[2])
    with get_context("fork").Pool(4) as p:
        for base, var, visual in (("marcha", "motor", False), ("marcha", "visual", True), ("mao", "motor", False)):
            arqs = [(f, visual) for f in sorted(glob.glob(f"{sys.argv[1]}/{base}_s??.npz")) if int(re.search(r"_s(\d+)", f)[1]) not in FORA[base]]
            D = dict(p.imap_unordered(ler, arqs))
            D = {s: r for s, r in sorted(D.items()) if np.mean([t[1] for T, _ in r for t in T]) >= .8}
            R = pd.DataFrame(p.map(pessoa, [(s, D, base == "marcha") for s in D], chunksize=1), columns=["sujeito", "n2", "acertos2"])
            M = P[(P.base == base) & (P.variante == var)].merge(R, on="sujeito", how="outer")
            print(f"{base} {var}: {len(M)} pessoas; acertos diferem em {int((M.acertos != M.acertos2).sum())}, número de tentativas em {int((M.n != M.n2).sum())}; "
                  f"média daqui {(100 * R.acertos2 / R.n2).mean():.4f}, do projeto {M.acc.mean():.4f}", flush=True)
