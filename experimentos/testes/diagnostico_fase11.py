"""Diagnóstico EXPLORATÓRIO, posterior ao resultado da Fase 11. Não muda nenhuma decisão.
Treino e teste na mesma sessão, em 5 blocos seguidos de tentativas: há sinal em cada base? E a qualidade do sinal explica o acerto entre pessoas e sessões?

Uso: python experimentos/testes/diagnostico_fase11.py <COVS_DESENVOLVIMENTO> <COVS_NOVAS>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase11_sinal as a
import numpy as np
import pandas as pd


def mesma(q):
    b, s, cfg = q
    S = a._D["a"][0][b][s]
    can = a.CONJUNTOS["7"] if cfg["canais"] == "7" else (a.ONZE if b == "hs" else a.DOZE)
    can, r = a.bons(S, can), []
    for ses, d in S.items():
        D = a.Dia(d, can, a.FAIXAS_DE[cfg["faixas"]])
        n, bl = np.full(len(D.y), np.nan), np.searchsorted(np.quantile(D.tentativa, [.2, .4, .6, .8]), D.tentativa)
        if D.ok.sum() < 40:
            continue
        R = D.base("tarefa" if cfg["alinhamento"] == "tarefa" else "atualiza")      # média da sessão toda, sem rótulos
        A = D.alinhado(R, [0, 1, 2])
        for k in np.unique(bl):
            x, y = a.empilhar(A[:, :, [0, 2]], D.y, D.ok & (bl != k))
            n[bl == k] = a.Modelo("csp", x, y).nota(np.moveaxis(A[bl == k], 2, 1)).mean(1)
        v = D.ok & np.isfinite(n)
        r.append(dict(base=b, sujeito=s, sessao=ses, acc=100 * ((n[v] > 0) == D.y[v]).mean(), uv=np.log10(np.median(np.trace(d["G"][:, 0, :7, :7], axis1=1, axis2=2) / 7) ** .5)))
    return r


if __name__ == "__main__":
    B = {**a.carregar(sys.argv[1], a.DESENV), **a.carregar(sys.argv[2], a.NOVAS)}
    B = {b: {s: d for s, d in B[b].items() if s not in a.SEM_ALVO.get(b, ())} for b in B}
    for n, c in (("partida", a.PARTIDA), ("escolhido", a.ESCOLHIDO)):
        T = pd.DataFrame(sum(a.paralelo(mesma, [(b, s, c) for b in B for s in B[b]], B), []))
        m = a.medias(T)
        for b in B:
            t = T[T.base == b]
            print(f"{n}, treino e teste na mesma sessão, {b}: {a.ic(m[b])}; pessoas com 60% ou mais {int((m[b] >= 60).sum())} de {len(m[b])}" +
                  (f"; Spearman amplitude x acerto entre sessões {t.uv.corr(t.acc, method='spearman'):.2f}; sessões até 15 µV {t[10 ** t.uv * 1e6 <= 15].acc.mean():.1f}, acima de 50 µV {t[10 ** t.uv * 1e6 > 50].acc.mean():.1f}" if b == "hs" else ""))
