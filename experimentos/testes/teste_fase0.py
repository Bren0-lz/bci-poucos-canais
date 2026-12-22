"""
Testes de sanidade da linha de base, com dados reais do cache.
    python experimentos/testes/teste_fase0.py <CACHE> [arquivo_de_saida]
Os testes exercitam as funções originais; só o teste de embaralhamento usa um atalho sem validação cruzada,
conferido contra trajetoria() no controle positivo.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402  (antes do numpy: fixa 1 thread)
import numpy as np  # noqa: E402

CFG, N = "8 canais", 40
SAIDA = []


def diz(nome, ok, detalhe):
    SAIDA.append(f"[{'PASSA' if ok else 'FALHA'}] {nome}: {detalhe}")
    print(SAIDA[-1], flush=True)
    return ok


def fontes(v3, D, alvo):
    outros = [s for s in sorted(D) if s != alvo]
    Cs = np.concatenate([v3.alinhar(D[s][e][0], D[s][e][0].mean(0)) for s in outros for e in "TE"])
    return Cs, np.concatenate([D[s][e][1] for s in outros for e in "TE"]), 200


def espiar(v3, nome, chamada):
    """Executa chamada() registrando (argumentos, retorno) de cada uso de v3.<nome>."""
    original, reg = getattr(v3, nome), []

    def espia(*a):
        r = original(*a)
        reg.append((a, r))
        return r

    setattr(v3, nome, espia)
    try:
        ret = chamada()
    finally:
        setattr(v3, nome, original)
    return ret, reg


def acc_curta(v3, cond, CT, yT, CE, yE, fonte):
    """Um ponto de trajetoria() (n = 40), sem validação cruzada."""
    C, y = CT[:N], yT[:N]
    if cond == "transf":
        R = C.mean(0)
        C, CE = v3.alinhar(C, R), v3.alinhar(CE, R)
    return (v3.prever(v3.treinar(*v3.conjunto_treino(cond, fonte, C, y)), CE) == yE).mean()


def teste_embaralhado(v3, covs):
    D = covs[CFG]
    A = {s: [v3.alinhar(D[s][e][0], D[s][e][0].mean(0)) for e in "TE"] for s in D}
    soma = {s: sum(D[s][e][0].sum(0) for e in "TE") for s in D}
    zero_ref = {l["sujeito"]: l["acc_E"] for l in comum.rodar_zero(v3, {CFG: D})}
    conds = ["intra", "transf", "zero"]
    accs = {c: np.zeros((54, 3)) for c in conds}
    ok, dif = True, 0.0
    for i, alvo in enumerate(sorted(D)):
        outros = [s for s in sorted(D) if s != alvo]
        Cs = np.concatenate([a for s in outros for a in A[s]])
        CT, yT = D[alvo]["T"]
        CE, yE = D[alvo]["E"]
        CEz = v3.alinhar(CE, sum(soma[s] for s in outros) / (200 * len(outros)))
        for sem in (None, 0, 1, 2):
            if sem is None:
                mist = lambda y: y
            else:
                rng = np.random.default_rng([sem, alvo])
                mist = rng.permutation
            ys = np.concatenate([mist(D[s][e][1]) for s in outros for e in "TE"])
            yc = mist(yT)
            r = {c: acc_curta(v3, c, CT, yc, CE, yE, (Cs, ys, 200)) for c in ("intra", "transf")}
            r["zero"] = (v3.prever(v3.treinar(Cs, ys), CEz) == yE).mean()
            if sem is None:                               # controle positivo
                dif = max(dif, abs(r["zero"] - zero_ref[alvo]))
                if alvo <= 5:
                    for c in ("intra", "transf"):
                        t = v3.trajetoria(c, CT, yT, CE, yE, (Cs, ys, 200), np.arange(N))
                        dif = max(dif, abs(t[-1]["acc_E"] - r[c]))
            else:
                for c in conds:
                    accs[c][i, sem] = r[c]
    ok &= diz("controle positivo", dif < 1e-12, f"maior diferença do atalho para trajetoria() (pessoas 1-5) e "
              f"rodar_zero() (54 pessoas): {dif:.1e}")
    for c in conds:
        r = comum.descrever(accs[c].mean(1))
        ok &= diz(f"rótulos embaralhados, {c}", 48 <= r["media"] <= 52,
                  f"{r['media']:.2f}% [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}], 54 pessoas x 3 sementes "
                  f"(por semente: {', '.join(f'{100 * m:.2f}' for m in accs[c].mean(0))})")
    return ok


def teste_causalidade(v3, covs):
    rng = np.random.default_rng(0)
    ok_dia2 = ok_calib = ok_rot = True
    contagem = 0
    for cfg, D in covs.items():
        for alvo in (1, 27, 54):
            CT, yT = D[alvo]["T"]
            CE, yE = D[alvo]["E"]
            f = fontes(v3, D, alvo)
            outro = D[2]["E"][0]
            for cond in ("intra", "transf"):
                def prev(CE_, yE_=yE, CT_=CT, yT_=yT):
                    lin, reg = espiar(v3, "prever", lambda: v3.trajetoria(cond, CT_, yT_, CE_, yE_, f, np.arange(100)))
                    return lin, np.array([r for a, r in reg if len(a[1]) == 100])
                base, P = prev(CE)
                assert P.shape == (len(base), 100)
                for t in (1, 40, 90):                     # troca o futuro do dia 2
                    CE2 = CE.copy()
                    CE2[t:] = 3 * outro[t:]
                    _, P2 = prev(CE2)
                    ok_dia2 &= (P2[:, :t] == P[:, :t]).all() and (P2[:, t:] != P[:, t:]).any()
                    contagem += 1
                for n in (40, 80):                        # troca o futuro da calibração
                    CT2, yT2 = CT.copy(), yT.copy()
                    CT2[n:], yT2[n:] = 3 * outro[n:], rng.permutation(yT[n:])
                    lin2, P2 = prev(CE, CT_=CT2, yT_=yT2)
                    k = sum(l["n"] <= n for l in base)
                    ok_calib &= [l["acc_E"] for l in lin2[:k]] == [l["acc_E"] for l in base[:k]]
                    ok_calib &= (P2[:k] == P[:k]).all() and (P2[k:] != P[k:]).any()
                inv, P3 = prev(CE, 1 - yE)                # rótulos do dia 2 só pontuam
                ok_rot &= (P3 == P).all() and all(
                    abs(a["acc_E"] + b["acc_E"] - 1) < 1e-12 and a["cv"] == b["cv"]
                    and np.array_equal(a["preq"], b["preq"], equal_nan=True) for a, b in zip(base, inv))
    esc = "3 pessoas, 3 montagens, intra e transf"
    a = diz("futuro do dia 2 não muda previsões passadas", ok_dia2, f"{contagem} trocas; {esc}; o futuro mudou de fato")
    b = diz("futuro da calibração não muda pontos anteriores", ok_calib, esc)
    c = diz("rótulos do dia 2 só entram na pontuação", ok_rot, f"rótulos invertidos dão 1 - acc_E; {esc}")
    return a and b and c


def teste_alvo_fora(v3, covs):
    """Captura o que rodar() e rodar_zero() de fato entregam ao treino."""
    import tempfile
    achados = invariantes = n = 0
    for cfg, D in covs.items():
        so = {cfg: D}
        antigas, v3.CONFIGS = v3.CONFIGS, {cfg: v3.CONFIGS[cfg]}
        vistos, traj = [], v3.trajetoria
        v3.trajetoria = lambda cond, CT, yT, CE, yE, fonte, ordem: (vistos.append((CT, CE, fonte)), [dict(n=100, acc_E=0.)])[1]
        try:
            with tempfile.TemporaryDirectory() as tmp:    # trajetoria trocada por um registro: nada é resultado
                v3.rodar(so, pasta_progresso=tmp)
        finally:
            v3.trajetoria, v3.CONFIGS = traj, antigas
        _, reg = espiar(v3, "treinar", lambda: comum.rodar_zero(v3, so))
        assert len(vistos) == 108 and len(reg) == 54
        # assinatura = primeiro elemento de cada covariância alinhada pela média da própria sessão
        assin = {s: np.concatenate([v3.alinhar(D[s][e][0], D[s][e][0].mean(0))[:, 0, 0] for e in "TE"]) for s in D}
        for i, alvo in enumerate(sorted(D)):
            assert vistos[2 * i][0] is D[alvo]["T"][0]
            brutas = np.concatenate([D[alvo][e][0][:, 0, 0] for e in "TE"])
            conjuntos = [vistos[2 * i][2][0], vistos[2 * i + 1][2][0], reg[i][0][0]]
            for Cs in conjuntos:
                v = Cs[:, 0, 0]
                esperado = np.concatenate([assin[s] for s in sorted(D) if s != alvo])
                achados += np.isin(v, assin[alvo]).any() or np.isin(v, brutas).any() or len(v) != 10600
                invariantes += np.array_equal(v, esperado)
                n += 1
    ok = diz("pessoa-alvo fora das fontes", achados == 0 and invariantes == n,
             f"{n} conjuntos (54 pessoas, 3 montagens, rodar() e rodar_zero()): {achados} com dados do alvo; "
             f"{invariantes} são exatamente as outras 53 pessoas")
    # trocar os dados do alvo: o modelo e a referência de zero tentativas não podem mudar
    D = covs[CFG]
    ok2 = True
    for alvo in (1, 27, 54):
        D2 = dict(D)
        D2[alvo] = {"T": (5 * D[3]["T"][0], 1 - D[3]["T"][1]), "E": (D[alvo]["E"][0], 1 - D[alvo]["E"][1])}
        _, a = espiar(v3, "prever", lambda: comum.rodar_zero(v3, {CFG: D}))
        _, b = espiar(v3, "prever", lambda: comum.rodar_zero(v3, {CFG: D2}))
        i = alvo - 1
        ok2 &= np.array_equal(a[i][0][1], b[i][0][1]) and np.array_equal(a[i][0][0][0], b[i][0][0][0]) \
            and np.array_equal(a[i][1], b[i][1])
    return ok & diz("zero tentativas ignora os dados do alvo", ok2,
                    "trocar o dia 1 e os rótulos do alvo não muda referência, modelo nem previsões; pessoas 1, 27 e 54")


if __name__ == "__main__":
    v3 = comum.importar_v3(sys.argv[1])
    covs = comum.carregar(sys.argv[1], v3)
    res = [teste_alvo_fora(v3, covs), teste_causalidade(v3, covs), teste_embaralhado(v3, covs)]
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write("\n".join(SAIDA) + "\n")
    sys.exit(0 if all(res) else 1)
