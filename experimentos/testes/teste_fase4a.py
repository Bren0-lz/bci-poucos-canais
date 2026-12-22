"""
Testes de sanidade da Fase 4a. A causalidade é testada trocando o SINAL BRUTO, pelo pipeline inteiro.
    python experimentos/testes/teste_fase4a.py <CACHE> <BRUTO> <PASTA_COV> [arquivo_de_saida]
"""
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402
import fase4a_fbcsp as f4  # noqa: E402
import numpy as np  # noqa: E402

SAIDA, PESSOAS, SEMENTES, _D = [], (1, 27, 54), 10, {}


def diz(nome, ok, detalhe):
    SAIDA.append(f"[{'PASSA' if ok else 'FALHA'}] {nome}: {detalhe}")
    print(SAIDA[-1], flush=True)
    return bool(ok)


def dados(cfg):
    if cfg not in _D:
        _D.clear()
        v3 = comum.importar_v3(sys.argv[1])
        _D[cfg] = v3, f4.carregar_bandas(v3, sys.argv[3], cfg)
    return _D[cfg]


def trocar(B, alvo, e, C=None, y=None):
    """Nova sessão do alvo em todas as bandas; C é {banda: covariâncias}."""
    r = {}
    for b, D in B.items():
        C0, y0 = D[alvo][e]
        r[b] = {**D, alvo: {**D[alvo], e: (C0 if C is None else C[b], y0 if y is None else y)}}
    return r


def teste_selecao(v3, B):
    rng = np.random.default_rng(0)
    y = np.concatenate([B["8-12"][s]["T"][1] for s in range(1, 9)])
    X = []
    for b in f4.BANCO:                                    # dados reais, 800 tentativas
        C = np.concatenate([v3.alinhar(B[b][s]["T"][0], B[b][s]["T"][0].mean(0)) for s in range(1, 9)])
        X.append(v3.atributos(C, f4.filtros(C, y, 2)))
    X = np.concatenate(X, 1)
    mi = [np.array([f4.informacao(X[:, j], y, f) for j in range(36)]) for f in (f4.parzen_grade, f4.parzen_direto)]
    igual = np.array_equal(f4.mibif(X, y, 4), f4.mibif(X, y, 4, parzen=f4.parzen_direto))
    Z, yz = rng.normal(size=(2000, 36)), rng.integers(0, 2, 2000)      # SINTÉTICO: só o atributo 13 (banda 16-20) informa
    Z[:, 13] += yz
    sel = f4.mibif(Z, yz, 4)
    ok = diz("MIBIF em grade igual ao cálculo direto", igual and abs(mi[0] - mi[1]).max() < 1e-4,
             f"mesma seleção; maior diferença de informação {abs(mi[0] - mi[1]).max():.0e} bit")
    ok &= diz("banda plantada é escolhida (sintético)", 13 in sel and 14 in sel, f"atributo 13 e o par 14 entre os escolhidos {sel.tolist()}")
    p = f4.nbpw(Z[:1500][:, [13, 14]], yz[:1500], Z[1500:][:, [13, 14]])
    q = (Z[1500:, 13] > .5).astype(int)                   # regra ótima conhecida
    return ok & diz("NBPW aprende a regra conhecida (sintético)", (p == q).mean() > .9, f"concorda com a regra ótima em {100 * (p == q).mean():.0f}%")


def teste_fontes(v3, B):
    achados = certos = acusou = 0
    D = B["8-30"]
    marca = {s: np.concatenate([v3.alinhar(D[s][e][0], D[s][e][0].mean(0))[:, 0, 0] for e in "TE"]) for s in D}
    orig, visto = v3.treinar, []
    v3.treinar = lambda C, y: (visto.append(C), orig(C, y))[1]
    try:
        for alvo in range(1, 55):
            f4.prever_pessoa(v3, B, alvo, 0, variantes=["base"])
            v = visto.pop()[:, 0, 0]
            achados += np.isin(v, marca[alvo]).any()
            certos += np.array_equal(v, np.concatenate([marca[s] for s in range(1, 55) if s != alvo]))
            f4.prever_pessoa(v3, {"8-30": {**D, 99: D[alvo]}}, alvo, 0, variantes=["base"])
            acusou += np.isin(visto.pop()[:, 0, 0], marca[alvo]).any()
    finally:
        v3.treinar = orig
    return diz("pessoa-alvo fora das fontes", achados == 0 and certos == 54 and acusou == 54,
               f"treino capturado em 54 pessoas: {achados} com dados do alvo, {certos} exatamente as outras 53; controle positivo acusado em {acusou} de 54")


def _causal(args):
    cfg, alvo = args
    v3, B = dados(cfg)
    z = np.load(f"{sys.argv[2]}/sujeito_{alvo:02d}_s2.npz")
    ix, V = f4.indices(v3, z["canais"])[cfg], f4.VARIANTES
    r = dict(passado=dict.fromkeys(V, 0), futuro=dict.fromkeys(V, 0), teto=0, n=0, rot=True, calib=True, refeito=True)
    yE, yT = B["8-30"][alvo]["E"][1], B["8-30"][alvo]["T"][1]
    for n in (0, 40):
        P = f4.prever_pessoa(v3, B, alvo, n)
        T = f4.prever_pessoa(v3, B, alvo, n, dia2_inteiro=True)
        for t in (1, 25, 50, 90):
            x = z["x"].astype(float)
            ini = z["t"][t] - f4.ANTES                    # tudo a partir da margem da tentativa t vira outro sinal
            x[:, ini:] = np.random.default_rng(t).normal(size=x[:, ini:].shape).cumsum(1) * 5
            ep = f4.recortar(x, z["t"])
            B2 = trocar(B, alvo, "E", C={b: f4.covariancias(ep, ix, b) for b in f4.BANDAS})
            r["refeito"] &= all(np.array_equal(B2[b][alvo]["E"][0][:t], B[b][alvo]["E"][0][:t]) for b in B)
            P2, T2 = f4.prever_pessoa(v3, B2, alvo, n), f4.prever_pessoa(v3, B2, alvo, n, dia2_inteiro=True)
            for v in V:
                r["passado"][v] += int((P[v][:t] != P2[v][:t]).any())
                r["futuro"][v] += int((P[v][t:] != P2[v][t:]).any())
            r["teto"] += int(any((T[v][:t] != T2[v][:t]).any() for v in V))
            r["n"] += 1
        for y2 in (1 - yE, np.zeros_like(yE)):
            P2 = f4.prever_pessoa(v3, trocar(B, alvo, "E", y=y2), alvo, n)
            r["rot"] &= all(np.array_equal(P[v], P2[v]) for v in V)
        C2, y2 = {}, yT.copy()
        for b in B:
            C2[b] = B[b][alvo]["T"][0].copy()
            C2[b][n:] = 5 * B[b][2]["E"][0][n:]
        y2[n:] = 1 - y2[n:]
        P2 = f4.prever_pessoa(v3, trocar(B, alvo, "T", C=C2, y=y2), alvo, n)
        r["calib"] &= all(np.array_equal(P[v], P2[v]) for v in V)
    return r


def teste_causalidade(pool):
    rs = pool.map(_causal, [(c, a) for c in f4.CFGS for a in PESSOAS], chunksize=1)
    soma = lambda k: {v: sum(r[k][v] for r in rs) for v in f4.VARIANTES}
    n, esc = sum(r["n"] for r in rs), f"pessoas {PESSOAS}, 3 montagens, 0 e 40 tentativas"
    ok = diz("futuro do dia 2 (sinal bruto) não muda previsões passadas", not any(soma("passado").values()) and all(soma("futuro").values())
             and all(r["refeito"] for r in rs), f"{n} trocas por variante; passado mudou em {soma('passado')}; futuro mudou em {soma('futuro')}; {esc}")
    ok &= diz("controle positivo: acusa o alinhamento pelo dia 2 inteiro", sum(r["teto"] for r in rs) > 0, f"passado mudou em {sum(r['teto'] for r in rs)} de {n} trocas")
    ok &= diz("rótulos do dia 2 não mudam previsões", all(r["rot"] for r in rs), f"invertidos e zerados; {esc}")
    return ok & diz("calibração não usada não muda previsões", all(r["calib"] for r in rs), f"dia 1 trocado depois da tentativa n; {esc}")


def _acaso(alvo):
    v3, B = dados("8 canais")
    r = {}
    for sem in range(SEMENTES):
        for n in (0, 40):
            rng = np.random.default_rng([4, sem, alvo, n])
            for v, p in f4.prever_pessoa(v3, B, alvo, n, misturar=rng.permutation).items():
                r.setdefault((n, v), []).append((p == B["8-30"][alvo]["E"][1]).mean())
    return {k: np.mean(a) for k, a in r.items()}


def teste_embaralhado(pool):
    rs, ok = pool.map(_acaso, range(1, 55), chunksize=1), True
    for n, v in rs[0]:
        r = comum.descrever([x[n, v] for x in rs])
        ok &= diz(f"rótulos embaralhados, {v}, {n} tentativas", 48 <= r["media"] <= 52,
                  f"{r['media']:.2f}% [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}], 54 pessoas x {SEMENTES} sementes")
    return ok


if __name__ == "__main__":
    v3, B = dados("8 canais")
    res = [teste_selecao(v3, B), teste_fontes(v3, B)]
    with get_context("spawn").Pool(4) as pool:
        res += [teste_causalidade(pool), teste_embaralhado(pool)]
    if len(sys.argv) > 4:
        with open(sys.argv[4], "w", encoding="utf-8") as f:
            f.write("\n".join(SAIDA) + "\n")
    sys.exit(0 if all(res) else 1)
