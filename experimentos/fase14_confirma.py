"""
Fase 14: calibração no próprio dia, pontuando só tentativas imprevisíveis. Protocolo: resultados/agente/fase14/protocolo.md.

    python experimentos/fase14_confirma.py integridade <COVS> <SAIDA>
    python experimentos/fase14_confirma.py relatar     <COVS> <SAIDA>       pontuação, uma única vez
"""
import os
import re
import sys

import fase13_confirma as f13                            # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd

import fase12_dia as f12
from fase6_neutro import auc
from fase8_avc import cinquenta, ic
from fase9_dias import _D, holm, paralelo
from fase11_sinal import CANAIS, N_CALIB, Dia, bons, carregar as carregar11, copias, empilhar
from fase14_dados import pares_completos

BASE, K, SO_HOJE, MINIMO = "stieger", 40, "só hoje, sem alinhar (40)", 5
OPCOES_REAIS = ("ontem", "hoje + ontem (40)", SO_HOJE)


def carregar(covs, fora=()):
    B = {s: S for s, S in carregar11(covs, (BASE,))[BASE].items() if s not in fora}
    B = {s: {k: d for k, d in S.items() if k == 0 or pares_completos(d) >= 0.95} for s, S in B.items()}
    return {BASE: {s: S for s, S in B.items() if len(S) > 1}}


def equilibrada(n, y, v):
    """(média do acerto nas duas classes, AUC), só nas tentativas v."""
    v = v & np.isfinite(n)
    c = [v & (y == b) for b in (0, 1)]
    if min(q.sum() for q in c) < MINIMO:
        return None
    return 100 * np.mean([((n[q] > 0) == y[q]).mean() for q in c]), auc(n[c[1]], n[c[0]])


def _avaliar(a):
    s, chave, qual, sorteio = a
    P, r = _D["a"][0][BASE], []
    canais = bons(P[s], CANAIS[:7])
    g = None if sorteio is None else np.random.default_rng([sorteio, s])
    emb = (lambda y: y) if g is None else g.permutation
    ver = lambda d, n=None: Dia(d if chave == "C" else {**d, "C": d[chave][:, None]}, canais, f12.FX, n)
    F = []
    for o in P:
        if o != s and set(bons({0: P[o][0]}, canais)) == set(canais):
            q = ver(P[o][0])
            F.append(empilhar(q.alinhado(q.base("atualiza"), f12.TREINO), emb(q.y), q.ok))
    c = ver(P[s][0], N_CALIB)
    R0 = c.base("atualiza")
    antiga = empilhar(c.alinhado(R0, f12.TREINO), emb(c.y), c.ok)
    for ses, b in P[s].items():
        if ses:
            d = ver(b)
            for nome, n in f12.opcoes(F, antiga, R0, d, emb).items():
                for corte in (40, 80):
                    if "(80)" in nome and corte == 40:
                        continue
                    q = equilibrada(n, d.y, d.ok & (np.arange(len(d.y)) >= corte) & (b["primeira"] == (qual == "primeira")))
                    if q:
                        r.append(dict(sujeito=s, sessao=ses, teste_de=corte, opcao=nome, acc=q[0], auc=q[1]))
    return r


def rodar(B, chave="C", qual="primeira", sorteio=None):
    return pd.DataFrame(sum(paralelo(_avaliar, [(s, chave, qual, sorteio) for s in B[BASE]], B), []))


def _controle(a):
    s, chave = a
    r = []
    for ses, d in _D["a"][0][BASE][s].items():
        if ses:
            q = equilibrada(f13.simples(d[chave], d["y"]), d["y"], (np.arange(len(d["y"])) >= K) & d["primeira"])
            if q:
                r.append(dict(sujeito=s, acc=q[0], auc=q[1]))
    return r


def controle(B, chave):
    """Só hoje (40), sem alinhar, com outra janela ou outros eletrodos."""
    return pd.DataFrame(sum(paralelo(_controle, [(s, chave) for s in B[BASE]], B), [])).groupby("sujeito")[["acc", "auc"]].mean()


def integridade(covs):
    T = carregar11(covs, (BASE,))[BASE]
    r = ["Só controles. Nenhum acerto principal foi calculado aqui.", ""]
    L, fora = copias({BASE: T})
    fora = [s for _, s in fora]
    r += [*L, f"pessoas fora por cópia: {fora or 'nenhuma'}"]
    p = [pares_completos(d) for S in T.values() for d in S.values()]
    r.append(f"{len(T)} pessoas; tentativas por sessão {sorted({len(d['y']) for S in T.values() for d in S.values()})}; pares com as duas classes: média {100 * np.mean(p):.1f}%, menor {100 * min(p):.1f}%")
    t = np.concatenate([(d["y"][1:] != d["y"][:-1])[(d["primeira"] & (np.arange(len(d["y"])) % 75 > 0))[1:]] for S in T.values() for d in S.values()])
    r.append(f"primeira do par, troca em relação à anterior: {100 * t.mean():.1f}% de {len(t)}")
    r.append(f"tentativas com canal motor parado: {sum((~d['bom'].all(1)).sum() for S in T.values() for d in S.values())}")
    B = carregar(covs, fora)
    a = controle(B, "C_antes").acc
    q = cinquenta(a)
    r.append(f"antes do alvo: {len(a)} pessoas, {ic(a)}, p {q:.3f}")
    m = [rodar(B, sorteio=k).query("teste_de == 40").groupby(["opcao", "sujeito"]).acc.mean().groupby("opcao").mean() for k in range(1, 6)]
    m = sum(m) / len(m)
    r.append("rótulos embaralhados, 5 sorteios: " + "; ".join(f"{o} {m[o]:.1f}" for o in m.index))
    para = q < 0.05 or len(fora) > 3 or abs(m[SO_HOJE] - 50) > 3
    r.append(f"\nintegridade: {'PARA' if para else 'SEGUE'}")
    return "\n".join(r) + "\n", para


def relatorio(covs, fora=()):
    B = carregar(covs, fora)
    T = rodar(B)
    med = lambda t: t.groupby(["teste_de", "opcao", "sujeito"])[["acc", "auc"]].mean()
    M = med(T)
    a = lambda o, c=40, m=M: m.loc[c, o].acc
    testes = [("T1 só hoje (40), sem alinhar - ontem", SO_HOJE), ("T2 hoje (40) + ontem - ontem", "hoje + ontem (40)")]
    D = [a(o) - a("ontem") for _, o in testes]
    ps = [est.wil(d.round(9)) for d in D]
    teto = a("teto").mean()
    r = [f"TESTES PRINCIPAIS, {len(D[0])} pessoas, sessões 5 e 6, primeira de cada par, da 41ª tentativa em diante (Holm, m = 2)"]
    for (n, o), d, p, h in zip(testes, D, ps, holm(ps)):
        r.append(f"  {n}: {a(o).mean():.2f} x {a('ontem').mean():.2f}; diferença {ic(d)}; dp {d.std():.1f}; melhor em {(d > 0).sum()}, pior em {(d < 0).sum()}; p {p:.4g}, Holm {h:.4g} -> "
                 f"{'CONFIRMA' if d.mean() > 0 and h < 0.05 else 'não confirma'}; {'chega' if d.mean() >= 2 else 'não chega'} a 2 pontos")
    r.append(f"  condição: teto {ic(a('teto'))} -> {'há sinal suficiente' if teto >= 55 else 'NÃO HÁ SINAL SUFICIENTE para responder'}")
    r += ["", "SECUNDÁRIOS (descritivos, sem correção)"]
    for c in (40, 80):
        r.append(f"  todas as opções, da {c + 1}ª em diante: acerto [IC95]; AUC; sessão 5 / sessão 6; pessoas com 60% / 70% ou mais")
        for o in dict.fromkeys(T[T.teste_de == c].opcao):
            q, t = M.loc[c, o], T[(T.teste_de == c) & (T.opcao == o)]
            r.append(f"    {o:30s} {ic(q.acc)}; AUC {q.auc.mean():.3f}; {t[t.sessao == 1].acc.mean():.1f} / {t[t.sessao == 2].acc.mean():.1f}; {(q.acc >= 60).sum()} / {(q.acc >= 70).sum()} de {len(q)}")
    X = {"janelas de 2 s, até 3 s depois do alvo, com cursor": med(rodar(B, "C_longa")), "segunda do par, previsível": med(rodar(B, qual="segunda"))}
    for n, m in X.items():
        r.append(f"  {n}: " + "; ".join(f"{o} {ic(a(o, 40, m))}" for o in (*OPCOES_REAIS, "teto")))
        for o in (SO_HOJE, "hoje + ontem (40)"):
            d = a(o, 40, m) - a("ontem", 40, m)
            r.append(f"      [{o}] - [ontem]: {ic(d)}; p {est.wil(d.round(9)):.3g}")
    r.append("  de onde vem o sinal, só hoje (40), sem alinhar:")
    m = a(SO_HOJE)
    for n, k in (("testa, 0,5-8 Hz (olhos)", "C_testa"), ("parte de trás, 8-30 Hz", "C_tras")):
        q = controle(B, k)
        d = m - q.acc
        r.append(f"    {n}: {ic(q.acc)}; AUC {q.auc.mean():.3f}; motores menos este {ic(d)}; p {est.wil(d.round(9)):.3g}")
    r.append("  " + f13.intervalos(covs, B).replace("sessão 2,", "sessão 3,").replace("sessão 4,", "sessão 5,").replace("sessão 7,", "sessão 6,"))
    return "\n".join(r) + "\n", T


if __name__ == "__main__":
    covs, saida = sys.argv[2:4]
    if sys.argv[1] == "integridade":
        texto, para = integridade(covs)
        with open(f"{saida}/integridade.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
        sys.exit(int(para))
    assert sys.argv[1] == "relatar" and not os.path.exists(f"{saida}/numeros.txt"), "já pontuado: a rodada é única"
    with open(f"{saida}/integridade.txt", encoding="utf-8") as f:
        q = f.read()
    assert "integridade: SEGUE" in q
    texto, T = relatorio(covs, [int(s) for s in re.findall(r"\d+", re.search(r"pessoas fora por cópia: (.*)", q)[1])])
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write(texto)
    T.groupby(["teste_de", "opcao", "sujeito"]).agg(sessoes=("sessao", "size"), acc=("acc", "mean"), auc=("auc", "mean")).round(4).reset_index().to_csv(f"{saida}/por_pessoa.csv", index=False)
    print(texto)
