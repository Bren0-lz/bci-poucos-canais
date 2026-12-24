"""Conferência independente da Fase 7. Não importa código do projeto: refaz, do sinal bruto, filtro, correlação canônica, notas, limiares e
regra de ação de limiar_confirma e concorre, 6 canais, nas duas bases, um trecho por vez.

Uso: python experimentos/testes/conferencia_fase7.py <SINAIS> <POR_PESSOA_CSV>
"""
import os
os.environ["OMP_NUM_THREADS"] = "1"
import sys
from multiprocessing import get_context

import numpy as np
import pandas as pd
from scipy import linalg, signal

LEE, KAL = (5.45, 6.67, 8.57, 12.0), (13.0, 17.0, 21.0)


def correlacao(w, f, fs):
    """Raiz do maior autovalor de Cxx^-1 Cxy Cyy^-1 Cyx."""
    t = np.arange(w.shape[1]) / fs
    y = np.array([np.cos(2 * np.pi * f * t), np.sin(2 * np.pi * f * t), np.cos(4 * np.pi * f * t), np.sin(4 * np.pi * f * t)])
    x, y = w - w.mean(1, keepdims=True), y - y.mean(1, keepdims=True)
    M = linalg.solve(x @ x.T, x @ y.T) @ linalg.solve(y @ y.T, y @ x.T)
    return np.sqrt(np.max(linalg.eigvals(M).real))


def arquivo(a):
    """{'t': [(rótulo, 9 x luzes)], 'i': [15 x luzes]}, em arco-tangente hiperbólico; mais a fração válida."""
    nome, lee = a
    z, T, I, n = np.load(nome), [], [], 0
    fs, passo, luzes = (1000, 4, LEE) if lee else (256, 1, KAL)
    for g in range(int(z["n"])):
        x, am, y = z[f"x{g}"][:6].astype(float), z[f"am{g}"], z[f"y{g}"]
        f = signal.sosfilt(signal.butter(4, [3, 45], btype="band", fs=fs, output="sos"), x - x[:, :1], axis=1)
        jan = lambda i: [np.arctanh(correlacao(f[:, i:i + 2 * fs:passo], l, fs / passo)) for l in luzes]
        for j, m in enumerate(am):
            m, n = int(m), n + 1
            u = x[:, m:m + 4 * fs] if lee else x[:, m + 2 * fs:m + 6 * fs]
            if u.shape[1] < 4 * fs or not np.isfinite(u).all() or (u.max(1) == u.min(1)).any():
                continue
            ini = m if lee else m + 2 * fs
            T.append((int(y[j]), np.array([jan(ini + k * fs // 4) for k in range(9)])))
            fim = am[j + 1] if j + 1 < len(am) else x.shape[1]
            if lee and fim - m >= 10000:
                I.append(np.array([jan(m + 4500 + 250 * k) for k in range(15)]))
    return nome, dict(t=T, i=I, val=len(T) / n)


def agir(z, comandos, lim, concorre):
    """Primeiro comando de um trecho: (decisão, luz) ou None. Um trecho comporta um só comando confirmado."""
    seq, ant = 0, None
    for k, n in enumerate(z):
        ordem = np.argsort(n)[::-1]
        if concorre:
            l, forca = ordem[0], n[ordem[0]] - n[ordem[1]]
        else:
            l = next(o for o in ordem if o in comandos)
            forca = n[l]
        if l in comandos and forca > lim:
            seq = seq + 1 if l == ant else 1
            ant = l
        else:
            seq, ant = 0, None
        if seq == 5:
            return k, int(l)
    return None


def forca_maxima(z, comandos, concorre):
    """Maior limiar que ainda produziria comando, por busca nos valores possíveis de força."""
    v = np.sort(n := np.concatenate([np.sort(z, 1)[:, -1] - np.sort(z, 1)[:, -2], z.ravel()]))
    a, b = 0, len(v)                                    # agir() deixa de disparar a partir de algum valor
    if agir(z, comandos, -np.inf, concorre) is None:
        return -np.inf
    while a < b:
        m = (a + b) // 2
        if agir(z, comandos, v[m], concorre) is None:
            b = m
        else:
            a = m + 1
    return v[a]


def falsos(d, papeis, concorre):
    """Forças máximas por papel, em A (ou C) e em B."""
    r = []
    for neutra, com in papeis:
        alvo = -1 if neutra is None else neutra
        r.append(([forca_maxima(z, com, concorre) for y, z in d["t"] if y == alvo], [forca_maxima(z, com, concorre) for z in d["i"]]))
    return r


def pessoa(a):
    s, D, lee = a
    papeis = [(k, [j for j in range(4) if j != k]) for k in range(4)] if lee else [(None, [0, 1, 2])]
    outros = [D[o][0] for o in D if o != s]
    rep = np.concatenate([np.concatenate(d["i"]) if lee else np.concatenate([z for y, z in d["t"] if y == -1]) for d in outros])
    m, dp = rep.mean(0), np.sqrt(((rep - rep.mean(0)) ** 2).sum(0) / (len(rep) - 1))
    pad = lambda d: dict(t=[(y, (z - m) / dp) for y, z in d["t"]], i=[(z - m) / dp for z in d["i"]])
    outros, eu, L = [pad(d) for d in outros], pad(D[s][1]), []
    for concorre in (False, True):
        F = [falsos(d, papeis, concorre) for d in outros]
        lim = None
        for k in range(201):
            g = k * 0.05
            a_ = np.mean([np.mean([30 * np.mean(np.array(p[0]) > g) for p in f]) for f in F])
            b_ = np.mean([np.mean([60 / 3.5 * np.mean(np.array(p[1]) > g) for p in f]) for f in F]) if lee else 0
            if a_ <= 0.5 + 1e-9 and b_ <= 0.5 + 1e-9:
                lim = round(g, 2)
                break
        for neutra, com in papeis:
            q = [(y, agir(z, com, lim, concorre)) for y, z in eu["t"]]
            sem, cm = [c for y, c in q if y == (-1 if neutra is None else neutra)], [(y, c) for y, c in q if y in com]
            L.append(dict(sujeito=s, variante="concorre" if concorre else "limiar_confirma", neutra=neutra, limiar=lim, falsos=sum(c is not None for c in sem),
                          corretos=100 * np.mean([c is not None and c[1] == y for y, c in cm]), trocados=100 * np.mean([c is not None and c[1] != y for y, c in cm]),
                          falsos_int=60 / 3.5 * np.mean([agir(z, com, lim, concorre) is not None for z in eu["i"]]) if lee else np.nan))
    return L


if __name__ == "__main__":
    pasta, P = sys.argv[1], pd.read_csv(sys.argv[2])
    nomes = [(f"{pasta}/lee_s{s:02d}_d{d}.npz", True) for d in (1, 2) for s in range(1, 55)] + [(f"{pasta}/kal_s{s:02d}.npz", False) for s in range(1, 13)]
    with get_context("fork").Pool(4) as p:
        A = dict(p.imap_unordered(arquivo, nomes, chunksize=2))
        lee = {s: (A[f"{pasta}/lee_s{s:02d}_d1.npz"], A[f"{pasta}/lee_s{s:02d}_d2.npz"]) for s in range(1, 55) if A[f"{pasta}/lee_s{s:02d}_d1.npz"]["val"] >= 0.8}
        kal = {s: (A[f"{pasta}/kal_s{s:02d}.npz"],) * 2 for s in range(1, 13) if A[f"{pasta}/kal_s{s:02d}.npz"]["val"] >= 0.8}
        for nome, D in (("lee", lee), ("kalunga", kal)):
            R = pd.DataFrame(sum(p.imap_unordered(pessoa, [(s, D, nome == "lee") for s in D if D[s][1]["val"] >= 0.8]), []))
            Q = P[(P.base == nome) & (P.montagem == "seis") & P.variante.isin(["concorre", "limiar_confirma"])]
            M = R.assign(neutra=R.neutra.fillna(-1).astype(float)).merge(Q.assign(neutra=Q.neutra.fillna(-1).astype(float)), on=["sujeito", "variante", "neutra"], how="outer", suffixes=("", "_p"), indicator=True)
            col = ["limiar", "falsos", "corretos", "trocados"] + (["falsos_int"] if nome == "lee" else [])
            dif = np.column_stack([(M[c] - M[c + "_p"]).abs() > 1e-3 for c in col]).sum(0)
            print(f"{nome}: {len(M)} linhas, sem par: {(M._merge != 'both').sum()}; diferenças em {dict(zip(col, dif.tolist()))}", flush=True)
