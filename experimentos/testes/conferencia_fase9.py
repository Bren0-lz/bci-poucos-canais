"""Conferência independente da Fase 9. Não importa código do projeto: refaz, do sinal, os acertos dos quatro testes, uma tentativa por vez.

Uso: python experimentos/testes/conferencia_fase9.py <SINAIS_FASE_8> <SINAIS> <POR_PESSOA_CSV>"""
import os
os.environ["OMP_NUM_THREADS"] = "1"
import glob
import re
import sys
from multiprocessing import get_context

import numpy as np
import pandas as pd
from scipy import linalg, signal
from sklearn.covariance import oas
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

FS, INI, DEC = 1000, (1, 2, 3), [1 + .25 * k for k in range(9)]


def cov(f, i):
    w = f[:, i:i + 2 * FS:4].T
    return oas(w - w.mean(0), assume_centered=True)[0]


def ler(arq):
    """[(tentativas [(y, válida, {início: (cov 7, cov 13)}, janelas da grade antes)], grade 7, grade 13)] por gravação"""
    z, r = np.load(arq), []
    sos = signal.butter(4, [8, 30], btype="band", fs=FS, output="sos")
    for g in range(int(z["n"])):
        x = np.vstack([z[f"x{g}"], z[f"v{g}"][:6]]).astype(float)
        f, T = signal.sosfilt(sos, x - x[:, :1], axis=1), []
        for m, y in zip(z[f"am{g}"], z[f"y{g}"]):
            m = int(m)
            w = x[:, max(0, m - 4 * FS):m + 5 * FS]
            ok = m + 5 * FS <= x.shape[1] and (w.max(1) > w.min(1)).all()
            T.append((int(y), ok, {s: (cov(f[:7], m + int(s * FS)), cov(f, m + int(s * FS))) for s in DEC} if ok else None, m // (2 * FS)))
        q = range(0, f.shape[1] - 2 * FS + 1, 2 * FS)
        r.append((T, [cov(f[:7], i) for i in q], [cov(f, i) for i in q]))
    return os.path.basename(arq)[:-4], r


def espaco(R, tipo):
    """motor7 | sobra da motora | sobra de trás"""
    if tipo == "m":
        P = np.eye(7)
    else:
        a, b = (range(7), range(7, 13)) if tipo == "ms" else (range(7, 13), range(7))
        P = np.zeros((len(a), 13))
        P[range(len(a)), list(a)] = 1
        P[:, list(b)] = -linalg.solve(R[np.ix_(b, b)], R[np.ix_(b, a)]).T
    return linalg.inv(linalg.sqrtm(P @ R @ P.T)).real @ P


def media_contida(G):
    t = 3 * np.median([np.trace(g) for g in G])
    return np.mean([g * min(1, t / np.trace(g)) for g in G], 0)


def linhas(T, A, k):
    return [(A @ C[s][k] @ A.T, y) for y, ok, C, _ in T if ok for s in INI]


def classificador(L):
    X, y = np.array([a for a, _ in L]), np.array([b for _, b in L])
    a, b = X[y == 0].mean(0), X[y == 1].mean(0)
    V = linalg.eigh(a, a + b)[1]
    W = V[:, [0, 1, 2, -3, -2, -1]]
    f = lambda C: np.log(np.array([np.diag(W.T @ c @ W) for c in C]))
    m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit(f(X), y)
    return lambda C: m.decision_function(f(C)).mean()


def tarefa(a):
    s, ses, var = a
    pre, novo = D[f"marcha_s{s:02d}"], D[f"{ses}_s{s:02d}"]
    tipo = {"motor_sem_tras": "ms", "tras_sem_motor": "sm"}.get(var, "m")
    k = 0 if tipo == "m" else 1
    R0 = media_contida([g for r in pre for g in r[1 + k]])
    A0 = espaco(R0, tipo)
    P = [q for r in pre for q in linhas(r[0], A0, k)]
    passado, R = [], R0                                  # janelas já encerradas, cada uma contida pela mediana até ela
    potencia, refs = [], []
    for T, *G in novo:
        base = len(passado)
        for g in G[k]:
            potencia.append(np.trace(g))
            passado.append(g * min(1, 3 * np.median(potencia) / potencia[-1]))
        refs.append((base, len(passado)))
    ref = lambda n: (10 * R0 + (np.sum(passado[:n], 0) if n else 0)) / (10 + n)
    if var == "peso_1":
        F = []
        for o in range(1, 28):
            if o not in (s, 24):
                q = D[f"marcha_s{o:02d}"]
                Ao = espaco(media_contida([g for r in q for g in r[1]]), "m")
                F.append([l for r in q for l in linhas(r[0], Ao, 0)])
        L = [l for f in F for l in f] * 4 + P * max(1, round(4 * np.mean([len(f) for f in F]) / len(P)))
    elif var == "recalibra":
        N = linhas(novo[0][0], espaco(ref(refs[0][1]), tipo), k)
        L = P * max(1, round(4 * max(len(P), len(N)) / len(P))) + N * max(1, round(4 * max(len(P), len(N)) / len(N)))
    else:
        L = P * 4
    f, certo, n = classificador(L), 0, 0
    for (T, *_), (base, _) in list(zip(novo, refs))[1:]:
        for y, ok, C, j in T:
            if ok:
                A = espaco(ref(base + j), tipo)
                certo += (f([A @ C[q][k] @ A.T for q in DEC]) > 0) == y
                n += 1
    return dict(sujeito=s, avaliacao=ses, variante=var, n2=n, acertos2=certo)


if __name__ == "__main__":
    P = pd.read_csv(sys.argv[3])
    with get_context("fork").Pool(4) as p:
        D = dict(p.imap_unordered(ler, sorted(glob.glob(f"{sys.argv[1]}/marcha_s??.npz")) + sorted(glob.glob(f"{sys.argv[2]}/*_s??.npz"))))
    P = P[P.variante.isin(["atualiza", "peso_1", "recalibra", "motor_sem_tras", "tras_sem_motor"])]
    with get_context("fork").Pool(4) as p:
        R = pd.DataFrame(p.map(tarefa, list(P[["sujeito", "avaliacao", "variante"]].itertuples(index=False, name=None)), chunksize=2))
    M = P.merge(R, on=["sujeito", "avaliacao", "variante"], how="outer")
    for v, g in M.groupby("variante"):
        q = (100 * g.acertos2 / g.n2).groupby(g.sujeito).mean().mean()
        print(f"{v}: {len(g)} linhas; acertos diferem em {int((g.acertos != g.acertos2).sum())}, tentativas em {int((g.n != g.n2).sum())}; "
              f"média daqui {q:.4f}, do projeto {g.acc.groupby(g.sujeito).mean().mean():.4f}")
