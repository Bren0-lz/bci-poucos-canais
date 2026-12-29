"""
Fase 13: confirma a calibração no próprio dia em pessoas novas. Protocolo: resultados/agente/fase13/protocolo.md.

    python experimentos/fase13_confirma.py integridade <COVS> <SAIDA>
    python experimentos/fase13_confirma.py relatar     <COVS> <SAIDA>       pontuação, uma única vez
"""
import datetime
import os
import re
import sys

import fase12_dia as f12                                 # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd

from fase6_neutro import auc
from fase8_avc import cinquenta, ic
from fase9_dias import _D, holm, paralelo
from fase11_sinal import CANAIS, N_CALIB, Dia, Modelo, bons, carregar as carregar11, copias, empilhar
from fase13_dados import anteriores

BASE, K, MIN_TESTE = "stieger", 40, f12.MIN_TESTE
f12.LONGAS = (*f12.LONGAS, BASE)
f12.NOMES[BASE] = "Stieger2021"
SO_HOJE = "só hoje, sem alinhar (40)"


def carregar(covs, fora=()):
    B = carregar11(covs, (BASE,))[BASE]
    for s, S in B.items():
        with np.load(f"{covs}/ordem_s{s:02d}.npz") as z:
            for k, d in S.items():
                d["anterior"], y = anteriores(z[str(k)])
                assert np.array_equal(y, d["y"])
    return {BASE: {s: S for s, S in B.items() if s not in fora}}


def equilibrada(n, y, ant, v, minimo=3):
    """Emenda 1: (acerto, AUC) com o mesmo peso para as quatro combinações de tentativa anterior e atual. None se faltar exemplo em alguma."""
    v = v & np.isfinite(n) & (ant >= 0)
    c = [v & (ant == a) & (y == b) for a in (0, 1) for b in (0, 1)]
    if min(q.sum() for q in c) < minimo:
        return None
    return 100 * np.mean([((n[q] > 0) == y[q]).mean() for q in c]), np.mean([auc(n[c[2 * a + 1]], n[c[2 * a]]) for a in (0, 1)])


def _avaliar(a):
    """Todas as opções da Fase 12, com a conta equilibrada."""
    s, sorteio = a
    P, r = _D["a"][0][BASE], []
    canais = bons(P[s], CANAIS[:7])
    g = None if sorteio is None else np.random.default_rng([sorteio, s])
    emb = (lambda y: y) if g is None else g.permutation
    F = []
    for o in P:
        if o != s and set(bons({0: P[o][0]}, canais)) == set(canais):
            q = Dia(P[o][0], canais, f12.FX)
            F.append(empilhar(q.alinhado(q.base("atualiza"), f12.TREINO), emb(q.y), q.ok))
    c = Dia(P[s][0], canais, f12.FX, N_CALIB)
    R0 = c.base("atualiza")
    antiga = empilhar(c.alinhado(R0, f12.TREINO), emb(c.y), c.ok)
    for ses, b in P[s].items():
        if ses == 0:
            continue
        d = Dia(b, canais, f12.FX)
        notas = f12.opcoes(F, antiga, R0, d, emb)
        for corte in (40, 80):
            v = d.ok & (np.arange(len(d.y)) >= corte)
            if v.sum() < MIN_TESTE:
                continue
            for nome, n in notas.items():
                q = equilibrada(n, d.y, b["anterior"], v)
                if q and not ("(80)" in nome and corte == 40):
                    r.append(dict(sujeito=s, sessao=ses, teste_de=corte, opcao=nome, n=int((v & (b["anterior"] >= 0)).sum()), acc=q[0], auc=q[1]))
    return r


def rodar(B, sorteio=None):
    return pd.DataFrame(sum(paralelo(_avaliar, [(s, sorteio) for s in B[BASE]], B), []))


def simples(C, y, k=K):
    """Treina nos k primeiros exemplos e dá nota a todos, sem alinhar. C: (exemplo, janela, canais, canais)."""
    ok = np.isfinite(C).all((1, 2, 3)) & (np.trace(C, axis1=-2, axis2=-1) > 0).all(1)
    c = ok & (np.arange(len(y)) < k)
    j = [0, 2] if C.shape[1] > 1 else [0]
    m = Modelo("csp", C[c][:, j].reshape(-1, 1, *C.shape[2:]).astype(float), np.repeat(y[c], len(j)))
    return np.where(ok, m.nota(C[:, :, None].astype(float)).mean(1), np.nan)


def _controle(a):
    s, chave, sorteio = a
    r = []
    for ses, d in _D["a"][0][BASE][s].items():
        if ses == 0:
            continue
        y = d["y"] if sorteio is None else np.random.default_rng([sorteio, s, ses]).permutation(d["y"])
        n = simples(d[chave], y)
        v = np.isfinite(n) & (np.arange(len(n)) >= K)
        q = equilibrada(n, d["y"], d["anterior"], v) if v.sum() >= MIN_TESTE else None
        if q:
            r.append(dict(sujeito=s, sessao=ses, acc=q[0], auc=q[1]))
    return r


def controle(B, chave, sorteio=None):
    return pd.DataFrame(sum(paralelo(_controle, [(s, chave, sorteio) for s in B[BASE]], B), [])).groupby("sujeito")[["acc", "auc"]].mean()


def integridade(covs):
    B = carregar(covs)
    P = B[BASE]
    r = ["Só controles. Nenhum acerto principal foi calculado aqui.", ""]
    L, fora = copias(B)
    fora = [s for _, s in fora]
    r += [*L, f"pessoas fora por cópia: {fora or 'nenhuma'}"]
    n = [[len(P[s][k]["y"]) for s in P] for k in range(3)]
    r.append(f"{len(P)} pessoas; exemplos por sessão, mediana e extremos: " + "; ".join(f"{np.median(q):.0f} ({min(q)} a {max(q)})" for q in n) +
             f"; tentativas curtas fora: {sum(int(d['fora']) for S in P.values() for d in S.values())} de {sum(int(d['fora']) + len(d['y']) for S in P.values() for d in S.values())}")
    r.append(f"proporção de 'duas mãos': {np.mean([d['y'].mean() for S in P.values() for d in S.values()]):.3f}; trocas de classe entre tentativas seguidas: "
             f"{100 * np.mean(np.concatenate([np.diff(d['y']) != 0 for S in P.values() for d in S.values()])):.1f}%")
    U = [(d["anterior"], d["y"]) for S in P.values() for d in S.values()]
    t = np.concatenate([(a != y)[a >= 0] for a, y in U])
    r.append(f"entre os exemplos com tentativa anterior no mesmo bloco, contando as curtas, {100 * t.mean():.1f}% trocam de classe")
    r.append(f"exemplos com canal motor parado: {sum((~d['bom'].all(1)).sum() for S in P.values() for d in S.values())}")
    B = {BASE: {s: S for s, S in P.items() if s not in fora}}
    a = controle(B, "C_antes").acc
    p = cinquenta(a)
    r.append(f"antes do alvo, conta equilibrada pela tentativa anterior: {len(a)} pessoas, {ic(a)}, p {p:.3f}")
    q = [rodar(B, k).query("teste_de == 40").groupby(["opcao", "sujeito"]).acc.mean().groupby("opcao").mean() for k in range(1, 6)]
    m = sum(q) / len(q)
    r.append("rótulos embaralhados, 5 sorteios: " + "; ".join(f"{o} {m[o]:.1f}" for o in m.index))
    para = p < 0.05 or len(fora) > 3 or abs(m[SO_HOJE] - 50) > 3
    r.append(f"\nintegridade: {'PARA' if para else 'SEGUE'}")
    return "\n".join(r) + "\n", para


def relatorio(covs, fora=()):
    B = carregar(covs, fora)
    T = rodar(B)
    M = T.groupby(["teste_de", "opcao", "sujeito"])[["acc", "auc"]].mean()
    a = lambda o, c=40: M.loc[c, o].acc
    testes = [("T1 só hoje (40), sem alinhar - ontem", SO_HOJE), ("T2 hoje (40) + ontem - ontem", "hoje + ontem (40)")]
    D = [a(o) - a("ontem") for _, o in testes]
    ps = [est.wil(d.round(9)) for d in D]
    r = [f"TESTES PRINCIPAIS, {len(D[0])} pessoas, sessões 4 e 7, do exemplo 41 em diante, conta equilibrada (Holm, m = 2)"]
    for (n, o), d, p, h in zip(testes, D, ps, holm(ps)):
        r.append(f"  {n}: {a(o).mean():.2f} x {a('ontem').mean():.2f}; diferença {ic(d)}; dp {d.std():.1f}; melhor em {(d > 0).sum()}, pior em {(d < 0).sum()}; p {p:.4g}, Holm {h:.4g} -> "
                 f"{'CONFIRMA' if d.mean() > 0 and h < 0.05 else 'não confirma'}; {'chega' if d.mean() >= 2 else 'não chega'} a 2 pontos")
    r += ["", "SECUNDÁRIOS (descritivos, sem correção)"]
    for c in (40, 80):
        r.append(f"  todas as opções, do exemplo {c + 1} em diante: acerto [IC95]; AUC; sessão 4 / sessão 7; pessoas com 60% / 70% ou mais")
        for o in dict.fromkeys(T[T.teste_de == c].opcao):
            q, t = M.loc[c, o], T[(T.teste_de == c) & (T.opcao == o)]
            r.append(f"    {o:30s} {ic(q.acc)}; AUC {q.auc.mean():.3f}; {t[t.sessao == 1].acc.mean():.1f} / {t[t.sessao == 2].acc.mean():.1f}; {(q.acc >= 60).sum()} / {(q.acc >= 70).sum()} de {len(q)}")
    for x, y, c in (("hoje + ontem (40)", SO_HOJE, 40), (SO_HOJE, "só hoje (40)", 40), ("ontem, sessão inteira", "ontem", 40), ("teto", SO_HOJE, 40), ("só hoje, sem alinhar (80)", "ontem", 80), ("só hoje, sem alinhar (80)", SO_HOJE, 80)):
        d = a(x, c) - a(y, c)
        r.append(f"  [{x}] - [{y}], do {c + 1} em diante: {ic(d)}; p {est.wil(d.round(9)):.3g}")
    r.append("  de onde vem o sinal, só hoje (40), sem alinhar:")
    m = a(SO_HOJE)
    for n, k in (("testa, 0,5-8 Hz (olhos)", "C_testa"), ("parte de trás, 8-30 Hz", "C_tras")):
        q = controle(B, k)
        d = m - q.acc
        r.append(f"    {n}: {ic(q.acc)}; AUC {q.auc.mean():.3f}; motores menos este {ic(d)}; p {est.wil(d.round(9)):.3g}; Spearman entre pessoas {m.corr(q.acc, method='spearman'):.2f}")
    r.append("  " + intervalos(covs, B))
    return "\n".join(r) + "\n", T


def intervalos(covs, B):
    """Só dias entre sessões; nenhuma data sai daqui."""
    D = []
    for s in B[BASE]:
        with np.load(f"{covs}/{BASE}_s{s:02d}.npz") as z:
            q = [re.sub(r"\D", "", str(x)) for x in z["datas"]]
        if all(len(x) == 8 for x in q):
            t = [datetime.date(int(x[:4]), int(x[4:6]), int(x[6:])) for x in q]
            D.append([(t[1] - t[0]).days, (t[2] - t[0]).days])
    if not D or np.ptp(np.array(D)) == 0:
        return f"intervalo entre sessões: datas ausentes ou iguais ({len(D)} pessoas com data)"
    D = np.array(D)
    return f"dias desde a sessão 2, {len(D)} pessoas: sessão 4, mediana {np.median(D[:, 0]):.0f} ({D[:, 0].min()} a {D[:, 0].max()}); sessão 7, mediana {np.median(D[:, 1]):.0f} ({D[:, 1].min()} a {D[:, 1].max()}); fora de ordem {(np.c_[D[:, 0], D[:, 1] - D[:, 0]] <= 0).any(1).sum()}"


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
    T.groupby(["teste_de", "opcao", "sujeito"]).agg(sessoes=("sessao", "size"), n=("n", "sum"), acc=("acc", "mean"), auc=("auc", "mean")).round(4).reset_index().to_csv(
        f"{saida}/por_pessoa.csv", index=False)
    print(texto)
