"""Diagnóstico EXPLORATÓRIO e posterior ao resultado da Fase 5: a EEGNet retreinada longe da pista,
ou sem a faixa de 4-8 Hz, ainda supera o CSP+LDA?

Não importa o código das fases: alinhamento, rede e CSP+LDA são escritos de novo aqui. Não altera nem
refaz a rodada única. 7 canais, 6 grupos de pessoas, 1 semente nova por grupo, sem ajuste fino na pessoa.
As redes já treinadas ficam em <SAIDA>; rodar de novo continua de onde parou.

Uso: python diagnostico_retreino_fase5.py <DADOS_WBCIC> <DADOS_LEE_7> <SAIDA> <condição> [<condição> ...]
Condição: base:atraso:corte_baixo:corte_alto, por exemplo wbcic:1:4:40 (janela 1 s mais tarde, rede em 4-40 Hz).
O CSP+LDA usa sempre 8-30 Hz e a mesma janela da rede.
"""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import sys
import time
from multiprocessing import get_context

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy import stats
from scipy.linalg import eigh, inv, sqrtm
from scipy.signal import butter, resample_poly, sosfiltfilt
from sklearn.covariance import oas
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA

FORMA = {"wbcic": (51, 3), "lee": (54, 2)}   # pessoas, dias
GRUPOS, PROCESSOS = 6, 4


def isqrt(R):
    return inv(np.real(sqrtm(R)))


def covs(x):
    return np.stack([oas((e - e.mean(1, keepdims=True)).T, assume_centered=True)[0] for e in x])


def filtra(x, lo, hi):
    return sosfiltfilt(butter(4, (lo, hi), "bandpass", fs=250, output="sos"), x)


def ler(a):
    pasta, s, d, atraso, lo, hi = a
    z = np.load(f"{pasta}/s{s:02d}_d{d}.npz")
    if str(z["invalida"]):
        return (s, d), None
    ep, y = z["ep"][z["valida"]].astype(float), z["y"][z["valida"]].astype(int)
    m = int(z["margem"]) + 250 * atraso
    i = m * 64 // 125
    x = resample_poly(filtra(ep, lo, hi), 64, 125, axis=-1)[..., i:i + 256]          # 2 s a 128 Hz
    return (s, d), (x.astype(np.float32), covs(x), y, covs(filtra(ep, 8, 30)[..., m:m + 500]))


class Rede(nn.Module):
    """EEGNet-8,2 escrita com convoluções de uma dimensão."""

    def __init__(self, c=7):
        super().__init__()
        self.c = c
        self.t = nn.Conv1d(1, 8, 32, bias=False)
        self.b1 = nn.BatchNorm2d(8, eps=1e-3, momentum=.01)
        self.w = nn.Parameter(torch.empty(16, c))
        nn.init.xavier_uniform_(self.w)
        self.b2 = nn.BatchNorm1d(16, eps=1e-3, momentum=.01)
        self.d = nn.Conv1d(16, 16, 16, groups=16, bias=False)
        self.p = nn.Conv1d(16, 16, 1, bias=False)
        self.b3 = nn.BatchNorm1d(16, eps=1e-3, momentum=.01)
        self.o = nn.Linear(128, 2)
        for m in (self.t, self.d, self.p, self.o):
            nn.init.xavier_uniform_(m.weight)
        nn.init.zeros_(self.o.bias)

    def forward(self, x):
        n = len(x)
        h = self.t(F.pad(x.reshape(n * self.c, 1, 256), (15, 16))).reshape(n, self.c, 8, 256).transpose(1, 2)
        h = torch.einsum("nfct,fdc->nfdt", self.b1(h), self.w.reshape(8, 2, self.c)).reshape(n, 16, 256)
        h = F.dropout(F.avg_pool1d(F.elu(self.b2(h)), 4), .25, self.training)
        h = self.b3(self.p(self.d(F.pad(h, (7, 8)))))
        h = F.dropout(F.avg_pool1d(F.elu(h), 8), .25, self.training)
        return self.o(h.flatten(1))


def causal(C, R, n0):
    """Referência atualizada a cada tentativa, só com o passado e a atual."""
    c = np.cumsum(C, 0)
    return [(n0 * R + c[t]) / (n0 + t + 1) for t in range(len(C))]


def abre(arq):
    return np.load(arq, allow_pickle=True)["D"].item()     # arquivo criado por este script


def treina(a):
    cond, g, arq, saida = a
    if os.path.exists(saida):
        return
    torch.set_num_threads(1)
    D, semente = abre(arq), 900 + g
    P, ult = sorted({s for s, _ in D}), max(d for _, d in D)
    teste = [s for s in P if (s - 1) % GRUPOS == g]
    ordem = np.random.default_rng(semente).permutation([s for s in P if s not in teste])
    valid, treino = ordem[:5], ordem[5:]

    def chaves(Q):
        return [k for k in D if k[0] in set(Q)]

    def junta(Q):
        X = np.concatenate([isqrt(D[k][1].mean(0)) @ D[k][0] for k in chaves(Q)])
        return torch.tensor(X, dtype=torch.float32), torch.tensor(np.concatenate([D[k][2] for k in chaves(Q)])).long()

    X, y = junta(treino)
    Xv, yv = junta(valid)
    torch.manual_seed(semente)
    n = Rede()
    op = torch.optim.Adam(n.parameters(), 1e-3)
    melhor, t0 = (9e9, None, 0), time.time()
    for ep in range(200):
        n.train()
        for i in torch.randperm(len(y)).split(64):
            op.zero_grad()
            F.cross_entropy(n(X[i]), y[i]).backward()
            op.step()
            with torch.no_grad():
                n.w.data = torch.renorm(n.w.data, 2, 0, 1.)
                n.o.weight.data = torch.renorm(n.o.weight.data, 2, 0, .25)
        n.eval()
        with torch.no_grad():
            perda = F.cross_entropy(n(Xv), yv).item()
        if perda < melhor[0]:
            melhor = (perda, {k: v.clone() for k, v in n.state_dict().items()}, ep)
        elif ep - melhor[2] >= 30:
            break
    n.load_state_dict(melhor[1])
    n.eval()
    R0, linhas = np.concatenate([D[k][1] for k in chaves(treino)]).mean(0), []
    for s in teste:
        if (s, ult) not in D:
            continue
        E, C, yy, _ = D[s, ult]
        q = [s]
        for R, n0 in ((R0, 10), (D[s, 1][1][:40].mean(0) if (s, 1) in D else None, 40)):
            if R is None:
                q.append(np.nan)
                continue
            Z = np.stack([isqrt(M) @ e for M, e in zip(causal(C, R, n0), E)])
            with torch.no_grad():
                q.append((n(torch.tensor(Z, dtype=torch.float32)).argmax(1).numpy() == yy).mean())
        linhas.append(q)
    print(cond, "grupo", g, "melhor época", melhor[2] + 1, f"{time.time() - t0:.0f} s", flush=True)
    np.save(saida, np.array(linhas, float))


def csp_lda(a):
    s, arq = a
    D = abre(arq)
    ult = max(d for _, d in D)
    if (s, ult) not in D:
        return [s, np.nan, np.nan]

    def alinha(C, R):
        A = isqrt(R)
        return A @ C @ A

    def atributos(C, W):
        v = np.einsum("ik,nij,jk->nk", W, C, W)
        return np.log(v / v.sum(1)[:, None])

    K = [k for k in D if k[0] != s]
    T0, y0 = np.concatenate([alinha(D[k][3], D[k][3].mean(0)) for k in K]), np.concatenate([D[k][2] for k in K])
    E, yy = D[s, ult][3], D[s, ult][2]
    casos = [(np.concatenate([D[k][3] for k in K]).mean(0), 10, T0, y0)]
    if (s, 1) in D:
        Cc, yc = D[s, 1][3][:40], D[s, 1][2][:40]
        R, w = Cc.mean(0), round(len(y0) // len({k[0] for k in K}) / 40)
        casos.append((R, 40, np.concatenate([T0, np.repeat(alinha(Cc, R), w, 0)]), np.concatenate([y0, np.repeat(yc, w)])))
    r = [s]
    for R, n0, T, y in casos:
        Z = np.concatenate([alinha(E[t:t + 1], M) for t, M in enumerate(causal(E, R, n0))])
        a0, a1 = T[y == 0].mean(0), T[y == 1].mean(0)
        _, V = eigh(a0, a0 + a1)
        W = V[:, [0, 1, 2, -3, -2, -1]]
        r.append((LDA(solver="lsqr", shrinkage="auto").fit(atributos(T, W), y).predict(atributos(Z, W)) == yy).mean())
    return r + [np.nan] * (3 - len(r))


def dif(a, b):
    d = (a - b).dropna().round(9)
    h = stats.t.ppf(.975, len(d) - 1) * d.std() / len(d) ** .5
    return (f"{100 * d.mean():+.2f} [{100 * (d.mean() - h):+.2f}; {100 * (d.mean() + h):+.2f}] "
            f"p {stats.wilcoxon(d).pvalue:.3g}, {(d > 0).sum()} melhoram, {(d < 0).sum()} pioram, n {len(d)}")


if __name__ == "__main__":
    pastas, saida, conds = {"wbcic": sys.argv[1], "lee": sys.argv[2]}, sys.argv[3], sys.argv[4:]
    os.makedirs(saida, exist_ok=True)
    fork, nome = get_context("spawn"), lambda c: f"{saida}/{c.replace(':', '_')}"
    fila = []
    for c in conds:
        b, atraso, lo, hi = c.split(":")
        N, dias = FORMA[b]
        if not os.path.exists(nome(c) + ".npz"):
            itens = [(pastas[b], s, d, int(atraso), int(lo), int(hi)) for s in range(1, N + 1) for d in range(1, dias + 1)]
            with fork.Pool(PROCESSOS) as p:
                D = {k: v for k, v in p.imap_unordered(ler, itens, 4) if v}
            np.savez(nome(c) + ".tmp.npz", D=np.array(dict(sorted(D.items())), dtype=object))
            os.replace(nome(c) + ".tmp.npz", nome(c) + ".npz")
        if not os.path.exists(nome(c) + "_base.csv"):
            with fork.Pool(PROCESSOS) as p:
                pd.DataFrame(p.map(csp_lda, [(s, nome(c) + ".npz") for s in range(1, N + 1)]),
                             columns=["pessoa", "base_zero", "base_40"]).to_csv(nome(c) + "_base.csv", index=False)
        fila += [(c, g, nome(c) + ".npz", f"{nome(c)}_g{g}.npy") for g in range(GRUPOS)]
    with fork.Pool(PROCESSOS, maxtasksperchild=1) as p:
        p.map(treina, fila, chunksize=1)
    for c in conds:
        L = np.concatenate([np.load(f"{nome(c)}_g{g}.npy") for g in range(GRUPOS)])
        T = pd.DataFrame(L, columns=["pessoa", "rede_zero", "rede_40"]).astype({"pessoa": int})
        T = pd.read_csv(nome(c) + "_base.csv").merge(T, how="left", on="pessoa")
        T.to_csv(nome(c) + "_por_pessoa.csv", index=False)
        print("##", c, (100 * T.drop(columns="pessoa").mean()).round(2).to_dict(), "| zero", dif(T.rede_zero, T.base_zero),
              "| 40", dif(T.rede_40, T.base_40), flush=True)
