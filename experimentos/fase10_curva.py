"""
Fase 10: quanto dá para encurtar a calibração em pacientes. Protocolo: resultados/agente/fase10/protocolo.md.

    python experimentos/fase10_curva.py ajustar     <COVS_FASE_9> <SAIDA>       regra escolhida só com o Liu2025 (já usado)
    python experimentos/fase10_curva.py integridade <COVS> <SAIDA>              cópias e rótulos embaralhados
    python experimentos/fase10_curva.py relatar     <COVS> <SAIDA>              pontuação, uma única vez
"""
import glob
import os
import re
import sys

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd

from fase6_neutro import referencia_dia1
from fase8_avc import cinquenta, contra, ic
from fase9_dias import DECISAO, FORA_FONTE, TREINO, _D, alinhar, carregar, exemplos, fonte, holm, paralelo, pontuar, por_pessoa, referencias, treinar

QUANTAS = (0, 10, 20, 40, 60, 80)
PESOS = (1, 4, 16, None)                                 # peso da pessoa, em pessoas-fonte; None = só ela


def cortar(d, n, duracao=5):
    """As n primeiras tentativas válidas e as janelas de alinhamento encerradas até o fim da última. Como se a calibração tivesse parado ali."""
    q = np.flatnonzero(d["valida"])[:n]
    ate = d["antes"][q[-1]] + int(np.ceil(duracao / 2))
    r = {k: (v[:ate] if k.startswith("G_") or k == "gravacao_grade" else v[q]) for k, v in d.items() if k not in ("metades", "amostra", "fs")}
    assert len(np.unique(r["y"])) == 2
    return r


def notas_dia(d, m, R0, sinal="motor", janelas=DECISAO):
    return m.nota(alinhar(d["C_" + sinal][:, janelas], referencias(d["G_" + sinal], d["antes"], R0), 0)), (d["gravacao"] > 0) & d["valida"]


def _pessoa(s):
    D = _D["a"][0]
    P, r = D["pre"], []
    F = [fonte(P[o], "motor") for o in P if o not in (s, *FORA_FONTE)]
    for n in QUANTAS:
        if n:
            c = cortar(P[s], n)
            R0 = referencia_dia1(c["G_motor"])[0]
            e = [exemplos(c["C_motor"], c["y"], c["valida"], R0, 0, TREINO)]
        else:
            R0, e = np.mean([referencia_dia1(P[o]["G_motor"])[0] for o in P if o not in (s, *FORA_FONTE)], 0), []
        for p in PESOS if n else (1,):
            m = treinar(F, e, p)
            for ses in ("post", "follow"):
                if s in D[ses]:
                    N, v = notas_dia(D[ses][s], m, R0)
                    r.append(dict(sujeito=s, avaliacao=ses, n_calib=n, peso=str(p), **pontuar(N, D[ses][s]["y"], v)))
    return r


def ajustar(covs):
    D, S = carregar(covs)
    T = pd.DataFrame(sum(paralelo(_pessoa, S, D), []))
    A = {k: por_pessoa(g).acc for k, g in T.groupby(["n_calib", "peso"])}
    r = [f"Liu2025, já usado. {len(S)} pessoas. Calibra com as primeiras tentativas da primeira avaliação; testa nas duas seguintes, sem recalibrar.",
         "Linhas: tentativas de calibração. Colunas: peso da pessoa, em pessoas-fonte (None = só ela).", ""]
    M = pd.DataFrame({p: {n: A[n, p].mean() for n in QUANTAS if (n, p) in A} for p in map(str, PESOS)})
    r.append(M.round(1).to_string())
    r.append("\nmenos as 80 tentativas, só a própria pessoa:")
    for n in QUANTAS:
        for p in map(str, PESOS):
            if (n, p) in A and (n, p) != (80, "None"):
                d, q = contra(A[n, p], A[80, "None"])
                r.append(f"  {n:2d}, peso {p:4s}: {A[n, p].mean():.2f}; {ic(d)}; p {q:.3f}; contra 50%: p {cinquenta(A[n, p]):.4f}")
    return "\n".join(r) + "\n"


# ------------------------------------------------------------------ bases novas
REGRA = {10: 4, 20: 16, 40: 16, 80: None, 160: None}     # peso conforme os exemplos de calibração, fixado com o Liu2025
QUANTAS_NOVAS, JAN_TREINO, MARGEM, AQUECE = (10, 20, 40, 80, 160), (0, 2), 3.0, 40
CONHECIDAS = {("sexto", 2), ("sexto", 21), ("sexto", 22)}  # Emenda 2
SIMULADO = (3, 5, 6, 9, 13, 15, 16, 17, 19)       # grupo em que o robô agia ao acaso (planilha dos autores)
SEMANAS = [(1, 5), (6, 10), (11, 15), (16, 20), (21, 25), (26, 30)]


def abrir_nova(covs, base, sinal="motor"):
    """{pessoa: {sessão: dados}}; a sessão 0 é a calibração. Sai a sessão com mais de 20% de exemplos inválidos."""
    R = {}
    for f in sorted(glob.glob(f"{covs}/{base}_s??.npz")):
        S = {}
        with np.load(f) as z:
            for k in z.files:
                ses, c = k.split("/")
                S.setdefault(int(ses), {})[c] = z[k]
        S = {k: {**d, "C_motor": d["C_" + sinal]} for k, d in sorted(S.items()) if d["valida"].mean() >= 0.8 and (k == 0 or len(d["y"]) > AQUECE)}
        if 0 in S and len(S) > 1:
            R[int(re.search(r"_s(\d+)", f)[1])] = S
    return R


def fonte_nova(d, y=None):
    return exemplos(d["C_motor"], d["y"] if y is None else y, d["valida"], referencia_dia1(d["G_motor"])[0], 0, JAN_TREINO)


def _nova(a):
    """Uma pessoa: cada quantidade e peso, em todas as sessões seguintes. As 20 primeiras tentativas da sessão só servem para o alinhamento."""
    base, s, plano, sorteio = a
    B, r = _D["a"][0][base], []
    g = None if sorteio is None else np.random.default_rng([sorteio, s, base == "rehand"])
    emb = lambda y: y if g is None else g.permutation(y)
    F = [fonte_nova(B[o][0], emb(B[o][0]["y"])) for o in B if o != s]
    cal = {**B[s][0], "y": emb(B[s][0]["y"])} if g is not None else B[s][0]
    for n, p, fixo in plano:
        if n:
            c = cortar(cal, n, 5)
            R0 = referencia_dia1(c["G_motor"])[0]
            e = [exemplos(c["C_motor"], c["y"], c["valida"], R0, 0, JAN_TREINO)]
        else:
            R0, e = np.mean([referencia_dia1(B[o][0]["G_motor"])[0] for o in B if o != s], 0), []
        m = treinar(F, e, p)
        for ses, d in B[s].items():
            if ses:
                R = R0 if fixo else referencias(d["G_motor"], d["antes"], R0)
                N = m.nota(alinhar(d["C_motor"], R, 0))
                v = d["valida"] & (np.arange(len(d["y"])) >= AQUECE)
                q = dict(base=base, sujeito=s, sessao=ses, n_calib=n, peso=str(p), fixo=fixo, **pontuar(N, d["y"], v))
                if (n, p, fixo) == (80, None, False) and base == "rehand" and np.isfinite(d["robo"]).any():
                    i = v & (d["y"] == 1) & np.isfinite(d["robo"][:, 0])
                    q.update(com_robo=(N[i & (d["robo"][:, 0] == 1)].mean(1) > 0).mean() * 100 if (d["robo"][i, 0] == 1).any() else np.nan,
                             sem_robo=(N[i & (d["robo"][:, 0] == 0)].mean(1) > 0).mean() * 100 if (d["robo"][i, 0] == 0).any() else np.nan)
                r.append(q)
    return r


def rodar_nova(B, plano, sorteio=None):
    return pd.DataFrame(sum(paralelo(_nova, [(b, s, plano, sorteio) for b in B for s in B[b]], B), []))


def medias(T):
    """Acerto por pessoa: média das sessões."""
    return {k: g.groupby(["base", "sujeito"]).acc.mean() for k, g in T.groupby(["n_calib", "peso", "fixo"])}


def copias_novas(B, corte=0.9):
    r, fora = [], set()
    for b in B:
        N = [(s, ses, i) for s in B[b] for ses in B[b][s] for i in range(len(B[b][s][ses]["amostra"]))]
        t = min(B[b][s][ses]["amostra"].shape[2] for s in B[b] for ses in B[b][s])
        X = np.concatenate([B[b][s][ses]["amostra"][:, :, :t] for s in B[b] for ses in B[b][s]])
        X = X / np.maximum(np.linalg.norm(X, axis=2, keepdims=True), 1e-9)
        c = np.median(np.stack([X[:, k] @ X[:, k].T for k in range(X.shape[1])]), 0)
        i, j = np.triu_indices(len(N), 1)
        p = [(N[x], N[y], round(float(c[x, y]), 4)) for x, y in zip(i, j) if c[x, y] > corte]
        fora |= {(b, q[0]) for x, y, _ in p for q in (x, y)}
        r.append(f"{b}: {len(N)} gravações; pares acima de 0,9: {p or 'nenhum'}; maior correlação entre os demais {c[i, j][c[i, j] <= corte].max():.3f}")
    return r, sorted(fora)


def integridade(covs):
    B = {b: abrir_nova(covs, b) for b in ("rehand", "sexto")}
    r = ["Só controles. Nenhum acerto principal foi calculado aqui.", ""]
    L, fora = copias_novas(B)
    r += L + [f"pessoas fora por cópia: {fora or 'nenhuma'}"]
    for b in B:
        r.append(f"{b}: {len(B[b])} pessoas; sessões de teste {sum(len(S) - 1 for S in B[b].values())}; exemplos válidos "
                 f"{sum(d['valida'].sum() for S in B[b].values() for d in S.values())} de {sum(len(d['y']) for S in B[b].values() for d in S.values())}")
    B = {b: {s: d for s, d in x.items() if (b, s) not in fora} for b, x in B.items()}
    r.append(f"pessoas nos testes: {sum(len(x) for x in B.values())}")
    a = [medias(rodar_nova(B, [(80, 16, False)], k))[80, "16", False].mean() for k in range(1, 6)]
    r.append(f"rótulos embaralhados no treino, 5 sorteios: {np.mean(a):.2f} (de {min(a):.2f} a {max(a):.2f})")
    para = bool(set(fora) - CONHECIDAS) or abs(np.mean(a) - 50) > 3
    r.append(f"\nintegridade: {'PARA' if para else 'SEGUE'}")
    return "\n".join(r) + "\n", para


def relatorio(covs, fora=()):
    B = {b: {s: d for s, d in abrir_nova(covs, b).items() if (b, s) not in fora} for b in ("rehand", "sexto")}
    plano = [(0, 1, False)] + [(n, p, False) for n in QUANTAS_NOVAS for p in PESOS] + [(80, None, True)]
    T = rodar_nova(B, plano)
    A = medias(T)
    a = lambda n, p, fixo=False: A[n, str(p), fixo]
    testes = [("T1 10 exemplos: com os outros (peso 4) - só a própria pessoa", a(10, 4) - a(10, None), 0), ("T2 80 exemplos: só a própria pessoa - peso 1", a(80, None) - a(80, 1), 0),
              ("T3 40 exemplos (peso 16) - 80 exemplos, margem de 3 pontos", a(40, 16) - a(80, None), MARGEM)]
    ps = [est.wil((d + m).round(9)) for _, d, m in testes]
    r = [f"TESTES PRINCIPAIS, {len(a(80, None))} pessoas (ReHand {len(B['rehand'])}, sexto dedo {len(B['sexto'])}); Holm, m = 3"]
    for (nome, d, m), p, h in zip(testes, ps, holm(ps)):
        r.append(f"  {nome}: {ic(d)}; dp {d.std():.1f}; acima de {-m:g} em {(d > -m).sum()} de {len(d)}; p {p:.4g}, Holm {h:.4g} -> {'PASSA' if (d + m).mean() > 0 and h < 0.05 else 'não passa'}")
        for b in B:
            r.append(f"      {b}: {ic(d[b])}; p {est.wil((d[b] + m).round(9)):.3g}")
    r += ["", "SECUNDÁRIOS (descritivos, sem correção)", "  acerto por exemplos de calibração (linhas) e peso da própria pessoa (colunas):"]
    for b in (None, "rehand", "sexto"):
        q = lambda v: v if b is None else v[b]
        M = pd.DataFrame({p: {n: q(A[n, p, False]).mean() for n in (0, *QUANTAS_NOVAS) if (n, p, False) in A} for p in map(str, PESOS)})
        r += [f"  {b or 'as duas bases'}", "    " + M.round(1).to_string().replace("\n", "\n    ")]
    ref = a(80, None)
    r.append("  pela regra, menos os 80 exemplos:")
    for n, p in [(0, 1), *REGRA.items()]:
        if n != 80:
            d, q = contra(a(n, p), ref)
            r.append(f"    {n}: {ic(a(n, p))}; diferença {ic(d)}; p {q:.3g}")
    r.append(f"    80: {ic(ref)}")
    d, q = contra(a(10, 4), a(0, 1))
    r.append(f"  10 exemplos (regra) - nenhum: {ic(d)}; p {q:.3g}")
    d, q = contra(ref, a(80, None, True))
    r.append(f"  80 exemplos, alinhamento atualizado - fixo: {ic(d)}; p {q:.3g}")
    X = T[(T.n_calib == 80) & (T.peso == "None") & ~T.fixo]
    H = X[X.base == "rehand"]
    r.append("  ReHand, acerto com a calibração da sessão 0 (80 exemplos), por semana de terapia: " + "; ".join(
        f"{i}: {ic(H[H.sessao.between(x, y)].groupby('sujeito').acc.mean())}" for i, (x, y) in enumerate(SEMANAS, 1)))
    inc = H.groupby("sujeito")[["sessao", "acc"]].apply(lambda g: np.polyfit(g.sessao, g.acc, 1)[0] * 10)
    r.append(f"    inclinação, em pontos a cada 10 sessões: {ic(inc)}; p {est.wil(inc.round(9)):.3g}")
    P = H.groupby("sujeito")[["com_robo", "sem_robo"]].mean().dropna()
    P = P[P.index.isin(SIMULADO)]
    d, q = contra(P.com_robo, P.sem_robo)
    r.append(f"  ReHand, grupo com robô aleatório, {len(P)} pessoas: imaginação reconhecida com robô ligado aos 5 s {P.com_robo.mean():.1f} x desligado {P.sem_robo.mean():.1f}; {ic(d)}; p {q:.3g}")
    C = {"sexto": {s: d for s, d in abrir_nova(covs, "sexto", "tempo").items() if ("sexto", s) not in fora}}
    k = medias(rodar_nova(C, [(80, None, False)]))[80, "None", False]
    r.append(f"  sexto dedo, controle do tempo, começo x fim do repouso: {ic(k)}; contra 50%: p {cinquenta(k):.3g}")
    return "\n".join(r) + "\n", T


if __name__ == "__main__":
    if sys.argv[1] == "ajustar":
        texto = ajustar(sys.argv[2])
        with open(f"{sys.argv[3]}/ajuste.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
    elif sys.argv[1] == "integridade":
        texto, para = integridade(sys.argv[2])
        with open(f"{sys.argv[3]}/integridade.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
        sys.exit(int(para))
    elif sys.argv[1] == "relatar":
        assert not os.path.exists(f"{sys.argv[3]}/numeros.txt"), "já pontuado: a rodada é única"
        with open(f"{sys.argv[3]}/integridade.txt", encoding="utf-8") as f:
            q = f.read()
        assert "integridade: SEGUE" in q
        fora = [(b, int(s)) for b, s in re.findall(r"\('(\w+)', (\d+)\)", re.search(r"pessoas fora por cópia: (.*)", q)[1])]
        texto, T = relatorio(sys.argv[2], fora)
        with open(f"{sys.argv[3]}/numeros.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        T.groupby(["base", "sujeito", "n_calib", "peso", "fixo"]).agg(sessoes=("sessao", "size"), n=("n", "sum"), acertos=("acertos", "sum"), acc=("acc", "mean")).round(4).reset_index().to_csv(
            f"{sys.argv[3]}/por_pessoa.csv", index=False)
        print(texto)
