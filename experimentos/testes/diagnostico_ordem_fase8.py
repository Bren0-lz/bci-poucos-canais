"""Diagnóstico EXPLORATÓRIO, posterior ao resultado da Fase 8, para o artigo sobre as bases. Não muda nenhuma decisão.

1. O acerto antes da pista resiste a tirar os 0,25 s da tentativa anterior e à correção para as quatro bases?
2. O classificador treinado na imagética, aplicado antes da pista, aponta o lado anterior (resto) ou o próximo (preparo)?
3. Quanto uma pessoa repetida muda o acerto real, no Liu2025 e no Liu2024?
4. Com que frequência os lados alternam em cada base?

Uso: python experimentos/testes/diagnostico_ordem_fase8.py <SINAIS> <COVS> <DADOS_WBCIC> <DADOS_LEE>"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase8_avc as a8
import fase8_dados as d8
import numpy as np


def holm(ps):
    o, r, ant = np.argsort(ps), np.zeros(len(ps)), 0
    for i, j in enumerate(o):
        ant = r[j] = max(ant, min(1, ps[j] * (len(ps) - i)))
    return r


def alterna(ys):
    return 100 * np.mean(np.concatenate([np.diff(y) != 0 for y in ys]))


if __name__ == "__main__":
    sinais, covs, wbcic, lee = sys.argv[1:5]
    M, H, S = (a8.abrir(covs, n) for n in ("marcha", "mao", "hefmi"))
    B = [("Liu2025, ordem sorteada", M, "marcha"), ("Liu2024", H, "mao"), ("HEFMI saudáveis", {s: d for s, d in S.items() if s <= 17}, "hefmi"),
         ("HEFMI pacientes", {s: d for s, d in S.items() if s > 17 and d["gravacao"].max() > 0}, "hefmi")]
    A = [a8.rodar(D, n, treino=a8.ANTES, janelas=a8.ANTES).acc for _, D, n in B]
    ps = [a8.cinquenta(a) for a in A]
    print("1. Antes da pista (treino e teste na mesma janela), Holm para 4")
    for (r, D, _), a, p, h in zip(B, A, ps, holm(ps)):
        print(f"   {r}: n {len(D)}; {a8.ic(a)}; p {p:.2g}; Holm {h:.2g}; acima de 50% em {(a > 50).sum()}, abaixo em {(a < 50).sum()}")
    b = d8.BASES["mao"]                                  # mesma conta, com a janela de -4,0 a -2,0 s
    E = {}
    for s, d in H.items():
        z = np.load(f"{sinais}/mao_s{s:02d}.npz")
        f = d8.filtrar(np.nan_to_num(z["x0"]), 8, 30, b["fs"])
        E[s] = {**d, "C_motor": np.concatenate([d8.covs(f, z["am0"] - 4 * b["fs"], 2.0, b["fs"], b["pula"])[:, None], d["C_motor"][:, 1:]], 1)}
    a = a8.rodar(E, "mao", treino=a8.ANTES, janelas=a8.ANTES)
    print(f"   Liu2024, janela de -4,0 a -2,0 s: {a8.ic(a.acc)}; p {a8.cinquenta(a.acc):.2g}; tentativas usadas {a.n.sum()}")
    print("2. Treino na imagética, teste antes da pista: abaixo de 50% = parece o lado anterior; acima = parece o próximo")
    for r, D, n in B[1:]:
        a = a8.rodar(D, n, janelas=a8.ANTES).acc
        print(f"   {r}: {a8.ic(a)}; p {a8.cinquenta(a):.2g}")
    print("3. Pessoas repetidas: acerto de cada uma sem e com a cópia no treino")
    for r, n, pares, D in (("Liu2025", "marcha", [(23, 24)], M), ("Liu2024", "mao", [(4, 5), (11, 15), (47, 49)], H)):
        sem, com = a8.rodar(D, n).acc, a8.rodar(a8.abrir(covs, n, ()), n).acc
        print(f"   {r}: média sem cópias {sem.mean():.2f} (n {len(sem)}), com cópias {com.mean():.2f} (n {len(com)}); " +
              "; ".join(f"{p}: {sem[p]:.1f} -> {com[p]:.1f} (cópia {q}: {com[q]:.1f})" for p, q in pares))
    print("4. Trocas de classe entre tentativas seguidas (100% = sempre alterna; cerca de 50% = sorteio)")
    for n, D in (("Liu2025", M), ("Liu2024", H), ("HEFMI-ICH", S)):
        print(f"   {n}: {alterna([d['y'][d['gravacao'] == g] for d in D.values() for g in np.unique(d['gravacao'])]):.1f}%")
    for n, p in (("WBCIC-SHU", wbcic), ("Lee2019", lee)):
        print(f"   {n}: {alterna([np.load(f)['y'] for f in sorted(glob.glob(p + '/s*_d*.npz'))]):.1f}%")
