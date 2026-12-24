"""Conferência independente da Fase 6. Não importa código do projeto: refaz filtro, covariâncias, alinhamento, CSP+LDA, limiares e
regra de ação do sinal bruto, uma tentativa por vez, para limiar_confirma e repouso_confirma na condição principal.

Uso: python experimentos/testes/conferencia_fase6.py <SINAIS> <DECISOES>
"""
import os
os.environ["OMP_NUM_THREADS"] = "1"
import pickle
import sys
from multiprocessing import get_context

import numpy as np
from scipy import linalg, signal
from sklearn.covariance import oas
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

SOS = signal.butter(4, [8, 30], btype="band", fs=500, output="sos")


def cov(f, i):
    w = f[:, i:i + 1000:2].T
    return oas(w - w.mean(0), assume_centered=True)[0]


def sessao(sinais, s, d):
    """Covariâncias das 9 decisões de cada tentativa boa, janelas da grade e quantas delas terminaram antes de cada pista."""
    z = np.load(f"{sinais}/s{s:02d}_d{d}.npz")
    ev, n, T, G, fim = z["eventos"], int(z["n"]), [], [], []
    for g in range(n):
        x = z[f"x{g}"][:8].astype(float)
        f = signal.sosfilt(SOS, x - x[:, :1], axis=1)                # equivale a partir do regime constante
        E, L = ev[ev[:, 0] == g], x.shape[1]
        jaantes = len(G)
        G += [cov(f, i) for i in range(0, L - 999, 1000)]
        fim += [(g, i + 1000) for i in range(0, L - 999, 1000)]
        for j, (_, a, y) in enumerate(E):
            vizinhos = [abs(a - b) for k, b in enumerate(E[:, 1]) if k != j]
            t = x[:, max(0, a - 1000):a + 2500]
            boa = a >= 1000 and a + 2500 <= L and min(vizinhos) >= 3000 and np.isfinite(t).all() and all(np.ptp(c) > 0 for c in t)
            C = np.array([cov(f, a + 500 + 125 * k) for k in range(9)]) if boa else None
            T.append((int(y), C, jaantes + a // 1000, (g, a)))
    return T, np.array(G), fim


def branco(R):
    return linalg.inv(linalg.sqrtm(R)).real


def limitar(G, teto):
    return np.array([g * min(1, teto / np.trace(g)) for g in G if np.trace(g) > 0])


def ajustar(C, y, rel):
    a, b = np.mean([c for c, k in zip(C, y) if k == 0], 0), np.mean([c for c, k in zip(C, y) if k == 1], 0)
    V = linalg.eigh(a, a + b)[1]
    W = V[:, [0, 1, 2, 5, 6, 7]]

    def atr(c):
        p = np.diag(W.T @ c @ W)
        return np.log(p / p.sum() if rel else p)
    m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[.5, .5]).fit([atr(c) for c in C], y)
    return lambda c: m.decision_function([atr(c)])[0]


def modelos(fontes, alvo):
    """fontes e alvo: listas de (y, 9 covariâncias alinhadas). Janelas a 1, 2 e 3 s: índices 0, 4 e 8."""
    r = []
    for usa, rel in (((0, 1), True), ((0, 1, 2), False)):
        cl = lambda y: y if rel else int(y < 2)
        CF = [(c[k], cl(y)) for F in fontes for y, c in F if y in usa for k in (0, 4, 8)]
        CA = [(c[k], cl(y)) for y, c in alvo if y in usa for k in (0, 4, 8)]
        tudo = CF + CA * max(1, round(len(CF) / len(fontes) / len(CA)))
        r.append(ajustar(*zip(*tudo), rel))
    return r


def agir(lado, mao, lim, com_mao):
    """Máquina de estados escrita tentativa a tentativa; em 2 s cabe um só comando."""
    seq, ant = 0, None
    for k in range(9):
        l = int(lado[k] > 0)
        p = 1 / (1 + np.exp(-(mao[k] if com_mao else abs(lado[k]))))
        if p > lim:
            seq = seq + 1 if l == ant else 1
            ant = l
        else:
            seq, ant = 0, None
        if seq == 5:
            return k, l
    return -1, -1


def pessoa(a):
    sinais, dec, s = a
    fontes = []
    for f in range(1, 21):
        if f != s:
            T, G, _ = sessao(sinais, f, 1)
            A = branco(limitar(G, 3 * np.median([np.trace(g) for g in G if np.trace(g) > 0])).mean(0))
            fontes.append([(y, [A @ c @ A for c in C]) for y, C, _, _ in T if C is not None and y < 3])
    T, G, fim = sessao(sinais, s, 1)
    maos = [i for i, t in enumerate(T) if t[0] < 2]
    ultimo = maos[39]
    g, am = T[ultimo][3]
    Gc = [x for x, (h, e) in zip(G, fim) if h < g or (h == g and e <= am + 2500)]
    teto = 3 * np.median([np.trace(x) for x in Gc if np.trace(x) > 0])
    Gc = limitar(Gc, teto)
    R0, n0, A = Gc.mean(0), len(Gc), branco(Gc.mean(0))
    cal = [(y, [A @ c @ A for c in C], min(3, sum(m < i for m in maos) // 10)) for i, (y, C, _, _) in enumerate(T[:ultimo + 1]) if C is not None and y < 3]
    notas = {}
    for b in range(4):
        m = modelos(fontes, [(y, c) for y, c, q in cal if q != b])
        notas.update({i: [[h(x) for x in c] for h in m] for i, (y, c, q) in enumerate(cal) if q == b and y < 2})
    lim = {}
    for com_mao in (False, True):
        gr = [k / 100 for k in range(0 if com_mao else 50, 100)]
        ac = [np.mean([agir(*notas[i], t, com_mao)[1] == cal[i][0] for i in notas]) for t in gr]
        bons = [t for t, c in zip(gr, ac) if c >= 0.6 - 1e-9] or [t for t, c in zip(gr, ac) if c == max(ac)]
        lim[com_mao] = bons[-1]
    m = modelos(fontes, [(y, c) for y, c, _ in cal])
    with open(f"{dec}/s{s:02d}.pkl", "rb") as f:                     # arquivo criado pelo projeto
        P = pickle.load(f)
    n = dif = 0
    linhas = []
    for d, u in P["dias"].items():
        T, G, _ = sessao(sinais, s, d)
        assert [t[1] is not None for t in T] == u["valida"].tolist()
        conta = {False: [0, 0, 0, 0], True: [0, 0, 0, 0]}
        for i, (y, C, antes, _) in enumerate(T):
            if C is None:
                continue
            passado = limitar(G[:antes], teto)
            A = branco((n0 * R0 + passado.sum(0)) / (n0 + len(passado)))
            l, h = ([q(A @ c @ A) for c in C] for q in m)
            for com_mao, var in ((False, "limiar_confirma"), (True, "repouso_confirma")):
                k, lado = agir(l, h, lim[com_mao], com_mao)
                q = u["comandos"]["principal", var]
                n += 1
                dif += (k, lado) != (int(q[1][i]), int(q[2][i]))
                c = conta[com_mao]
                c[0] += y == 2
                c[1] += y == 2 and k >= 0
                c[2] += y < 2
                c[3] += y < 2 and lado == y
        linhas.append([30 * conta[v][1] / conta[v][0] for v in (False, True)] + [100 * conta[v][3] / conta[v][2] for v in (False, True)])
    lp = P["calibracao"]["principal"]["limiares"]
    igual = lim[False] == lp["limiar_confirma"][0] and lim[True] == lp["repouso_confirma"][0]
    print(f"pessoa {s}: {dif} de {n} decisões diferem; limiares iguais: {igual}", flush=True)
    return [dif, n, igual, *np.mean(linhas, 0)]


if __name__ == "__main__":
    with get_context("spawn").Pool(4) as p:
        r = np.array(p.map(pessoa, [(*sys.argv[1:3], s) for s in range(1, 21)], chunksize=1), float)
    print(f"total: {int(r[:, 0].sum())} de {int(r[:, 1].sum())} decisões diferem; limiares iguais em {int(r[:, 2].sum())} de {len(r)} pessoas")
    print("médias simples dos dias, sem exclusões (falsos/min limiar_confirma, repouso_confirma; % corretos idem):", r[:, 3:].mean(0).round(3))
