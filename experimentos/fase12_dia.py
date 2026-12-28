"""
Fase 12, exploratória: calibrar no começo de cada dia. Plano: resultados/agente/fase12/protocolo.md.

    python experimentos/fase12_dia.py relatar <COVS_DESENVOLVIMENTO_FASE_11> <COVS_NOVAS_FASE_11> <SAIDA>
"""
import os
import sys

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd

from fase6_neutro import auc
from fase8_avc import ic
from fase9_dias import _D, holm, paralelo
import fase11_sinal as f11
from fase11_sinal import CANAIS, FAIXAS_DE, N_CALIB, PESO, SEM_ALVO, SEM_FONTE, Dia, Modelo, bons, empilhar, recentrar

LONGAS, KS, MIN_TESTE, BLOCOS = ("rehand", "sexto", "hs"), (20, 40, 80), 20, 5
FX, TREINO = FAIXAS_DE["larga"], [0, 2]
NOMES = dict(liu="Liu2025", rehand="ReHand", sexto="sexto dedo", hs="HS-Stroke", mao="mão afetada")


def treinar(partes, pesos):
    """partes: [(X, y)]; pesos: quantas vezes cada parte entra."""
    return Modelo("csp", np.concatenate([np.repeat(x, k, 0) for (x, _), k in zip(partes, pesos)]), np.concatenate([np.repeat(y, k) for (_, y), k in zip(partes, pesos)]))


def notar(m, d, R):
    return m.nota(np.moveaxis(d.alinhado(R, [0, 1, 2]), 2, 1)).mean(1)


def opcoes(fontes, antiga, R0, d, emb=lambda y: y):
    """Notas de todos os exemplos do dia, por opção. fontes: [(X, y)]; antiga: (X, y) da calibração antiga; R0: referência dela."""
    n, y = len(d.y), emb(d.y)
    passado = np.array(d.referencias("atualiza", R0))
    inteira = d.base("atualiza")
    tam = np.mean([len(q[1]) for q in fontes])
    peso = lambda p: max(1, round(PESO * tam / len(p[1])))
    ontem = treinar([*fontes, antiga], [1] * len(fontes) + [peso(antiga)])
    r = {"ontem": notar(ontem, d, passado), "ontem, sessão inteira": notar(ontem, d, inteira)}
    r["ontem, recentrado"] = recentrar(r["ontem"], d.ok)
    for k in KS:
        c = np.zeros(n, bool)
        c[np.flatnonzero(d.ok)[np.flatnonzero(d.ok) < k]] = True
        if n <= k or len(np.unique(y[c])) < 2:
            continue
        hoje = empilhar(d.alinhado(passado[k], TREINO), y, c)       # referência como estava ao fim da calibração
        r[f"hoje + ontem ({k})"] = notar(treinar([*fontes, antiga, hoje], [1] * len(fontes) + [peso(antiga), peso(hoje)]), d, passado)
        r[f"só hoje ({k})"] = notar(treinar([hoje], [1]), d, passado)
        r[f"só hoje, sem alinhar ({k})"] = notar(treinar([empilhar(d.alinhado(inteira, TREINO), y, c)], [1]), d, inteira)
    bl = np.searchsorted(np.quantile(d.tentativa, np.arange(1, BLOCOS) / BLOCOS), d.tentativa)
    for nome, R in (("teto, alinhamento real", passado), ("teto", inteira)):
        v = np.full(n, np.nan)
        for b in np.unique(bl):
            c = d.ok & (bl != b)
            if len(np.unique(y[c])) == 2:
                v[bl == b] = notar(treinar([empilhar(d.alinhado(R, TREINO), y, c)], [1]), d, R)[bl == b]
        r[nome] = v
    return r


def _pessoa(a):
    base, s, sorteio = a
    B, r = _D["a"][0][base], []
    canais = bons(B[s], CANAIS[:7])
    g = None if sorteio is None else np.random.default_rng([sorteio, s, len(base)])
    emb = (lambda y: y) if g is None else g.permutation
    F = []
    for o in B:
        if o != s and o not in SEM_FONTE.get(base, ()) and set(bons({0: B[o][0]}, canais)) == set(canais):
            q = Dia(B[o][0], canais, FX)
            F.append(empilhar(q.alinhado(q.base("atualiza"), TREINO), emb(q.y), q.ok))
    c = Dia(B[s][0], canais, FX, N_CALIB)
    R0 = c.base("atualiza")
    antiga = empilhar(c.alinhado(R0, TREINO), emb(c.y), c.ok)
    for ses, d in B[s].items():
        if ses == 0:
            continue
        d = Dia(d, canais, FX)
        notas = None
        for corte in (40, 80):
            v = d.ok & (np.arange(len(d.y)) >= corte)
            if (corte == 80 and base not in LONGAS) or v.sum() < MIN_TESTE or len(np.unique(d.y[v])) < 2:
                continue
            notas = opcoes(F, antiga, R0, d, emb) if notas is None else notas
            for nome, n in notas.items():
                if "(80)" in nome and corte == 40:
                    continue
                r.append(dict(base=base, sujeito=s, sessao=ses, teste_de=corte, opcao=nome, n=int(v.sum()), acertos=int(((n[v] > 0) == d.y[v]).sum()),
                              acc=100 * ((n[v] > 0) == d.y[v]).mean(), auc=auc(n[v & (d.y == 1)], n[v & (d.y == 0)])))
    return r


def rodar(B, sorteio=None):
    return pd.DataFrame(sum(paralelo(_pessoa, [(b, s, sorteio) for b in B for s in B[b] if s not in SEM_ALVO.get(b, ())], B), []))


def relatorio(B):
    T = rodar(B)
    M = T.groupby(["teste_de", "opcao", "base", "sujeito"])[["acc", "auc"]].mean()
    a = lambda o, c=40: M.loc[c, o].acc
    testes = [("hoje + ontem (40) - ontem", a("hoje + ontem (40)") - a("ontem")), ("ontem, sessão inteira - ontem", a("ontem, sessão inteira") - a("ontem"))]
    ps = [est.wil(d.round(9)) for _, d in testes]
    r = [f"EXPLORATÓRIO. {len(a('ontem'))} pessoas: " + ", ".join(f"{NOMES[b]} {a('ontem')[b].size}" for b in B) + ". Teste do exemplo 41 em diante.", "", "COMPARAÇÕES PRINCIPAIS (Holm, m = 2)"]
    for (n, d), p, h in zip(testes, ps, holm(ps)):
        r.append(f"  {n}: {ic(d)}; dp {d.std():.1f}; melhor em {(d > 0).sum()}, pior em {(d < 0).sum()}; p {p:.3g}, Holm {h:.3g}")
        r.append("      " + "; ".join(f"{NOMES[b]} {ic(d[b])}" for b in B))
    for c in (40, 80):
        L = M.loc[c]
        bs = [b for b in B if b in L.index.get_level_values("base")]
        r += ["", f"TODAS AS OPÇÕES, teste do exemplo {c + 1} em diante ({', '.join(NOMES[b] for b in bs)}): acerto [IC95]; AUC; acerto por base"]
        for o in dict.fromkeys(T[T.teste_de == c].opcao):
            q = L.loc[o]
            r.append(f"  {o:34s} {ic(q.acc)}; AUC {q.auc.mean():.3f}; " + "; ".join(f"{NOMES[b]} {q.acc[b].mean():.1f}" for b in bs))
    r += ["", "OUTRAS DIFERENÇAS (descritivas)"]
    for x, y, c in (("hoje + ontem (20)", "ontem", 40), ("só hoje (40)", "ontem", 40), ("hoje + ontem (40)", "só hoje (40)", 40), ("ontem, recentrado", "ontem", 40), ("só hoje, sem alinhar (40)", "só hoje (40)", 40), ("só hoje, sem alinhar (40)", "ontem", 40),
                    ("teto, alinhamento real", "só hoje (40)", 40), ("teto", "teto, alinhamento real", 40), ("teto", "ontem", 40), ("hoje + ontem (80)", "ontem", 80), ("hoje + ontem (80)", "hoje + ontem (40)", 80), ("só hoje (80)", "ontem", 80)):
        d = a(x, c) - a(y, c)
        r.append(f"  [{x}] - [{y}], do {c + 1} em diante: {ic(d)}; p {est.wil(d.round(9)):.3g}; " + "; ".join(f"{NOMES[b]} {d[b].mean():+.1f}" for b in d.index.get_level_values(0).unique()))
    return "\n".join(r) + "\n", T


def carregar(desenv, novas):
    return {**f11.carregar(desenv, f11.DESENV), **f11.carregar(novas, f11.NOVAS)}


if __name__ == "__main__":
    assert sys.argv[1] == "relatar"
    B, saida = carregar(*sys.argv[2:4]), sys.argv[4]
    texto, T = relatorio(B)
    e = [rodar(B, k) for k in (1, 2)]
    m = [q[q.teste_de == 40].groupby(["opcao", "base", "sujeito"]).acc.mean().groupby("opcao").mean() for q in e]
    texto += "\nRÓTULOS EMBARALHADOS no treino, 2 sorteios, por opção: " + "; ".join(f"{o} {(m[0][o] + m[1][o]) / 2:.1f}" for o in m[0].index) + "\n"
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write(texto)
    T.groupby(["teste_de", "opcao", "base", "sujeito"]).agg(sessoes=("sessao", "size"), n=("n", "sum"), acertos=("acertos", "sum"), acc=("acc", "mean"), auc=("auc", "mean")).round(4).reset_index().to_csv(f"{saida}/por_pessoa.csv", index=False)
    print(texto)
