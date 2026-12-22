"""
Testes de sanidade da Fase 2, pelo pipeline inteiro (prever_pessoa).
    python experimentos/testes/teste_fase2.py <CACHE> [arquivo_de_saida]
"""
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402
import fase2_riemann as f2  # noqa: E402
import numpy as np  # noqa: E402

SAIDA = []
PESSOAS, SEMENTES = (1, 27, 54), 10


def diz(nome, ok, detalhe):
    SAIDA.append(f"[{'PASSA' if ok else 'FALHA'}] {nome}: {detalhe}")
    print(SAIDA[-1], flush=True)
    return bool(ok)


def trocar(D, alvo, sessao, C=None, y=None):
    D2 = dict(D)
    C0, y0 = D[alvo][sessao]
    D2[alvo] = {**D[alvo], sessao: (C0 if C is None else C, y0 if y is None else y)}
    return D2


def dados():
    global _D
    if "_D" not in globals():
        v3 = comum.importar_v3(sys.argv[1])
        _D = v3, comum.carregar(sys.argv[1], v3)
    return _D


def teste_funcoes(D):
    from pyriemann.classification import MDM, TSClassifier
    from pyriemann.geometry.distance import distance_riemann
    from pyriemann.transfer import TLScale, encode_domains
    C, y = D[1]["T"]
    M = f2.mean_riemann(C)
    e1 = abs(f2.dist2(C, M) - distance_riemann(C, M, squared=True)).max()
    _, ye = encode_domains(C, y, np.array(["a"] * 100))
    Cc = f2.centrar(C, M)
    e2 = abs(f2.pot(Cc, 1 / np.sqrt(f2.dist2(C, M).mean())) - TLScale("a", centered_data=False).fit_transform(Cc, ye)).max()
    X, _ = D[2]["E"]
    ig = np.array_equal(f2.treinar_mdm(C, y)(X), MDM().fit(C, y).predict(X))
    ig &= np.array_equal(f2.treinar_ts_lr(C, y, [])(X), TSClassifier().fit(C, y).predict(X))
    ok = diz("funções próprias x pyRiemann", max(e1, e2) < 1e-8 and ig,
             f"distância {e1:.0e}, escala {e2:.0e}, MDM e TS+LR iguais: {ig}")
    # rotação conhecida: girar os próprios dados tem de ser desfeito. O otimizador da biblioteca é lento perto do ótimo,
    # daí o limite relativo: resíduo abaixo de 1% da distância entre as médias das duas classes
    Q = np.linalg.qr(np.random.default_rng(0).normal(size=(8, 8)))[0]
    res = []
    for s in (1, 2, 3, 10, 20, 30, 54):
        C, y = D[s]["T"]
        Cc = f2.centrar(C, f2.mean_riemann(C))
        G = Q @ Cc @ Q.T
        U = f2.rotacao(Cc, y, G, y)
        a, b = [np.stack([f2.mean_riemann(Z[y == k]) for k in (0, 1)]) for Z in (Cc, G)]
        res.append(np.linalg.norm(U @ a @ U.T - b) / np.linalg.norm(b[0] - b[1]))
    return ok & diz("rotação conhecida é desfeita", max(res) < 0.01,
                    f"resíduo máximo de {100 * max(res):.2f}% do contraste entre classes, 7 pessoas")


def teste_fontes(covs):
    achados = certos = n = 0
    acusou = 0
    for cfg, D in covs.items():
        marca = {s: np.concatenate([D[s][e][0][:, 0, 0] for e in "TE"]) for s in D}
        for alvo in sorted(D):
            for k in (0, 40):
                fontes, Cn, yn = f2.separar(D, alvo, k)
                v = np.concatenate([C[:, 0, 0] for C, _ in fontes])
                achados += np.isin(v, marca[alvo]).any()
                certos += np.array_equal(v, np.concatenate([marca[s] for s in sorted(D) if s != alvo])) \
                    and np.array_equal(Cn, D[alvo]["T"][0][:k])
                n += 1
            D2 = {**D, 99: D[alvo]}                       # controle positivo: cópia do alvo com outro número
            v = np.concatenate([C[:, 0, 0] for C, _ in f2.separar(D2, alvo, 0)[0]])
            acusou += np.isin(v, marca[alvo]).any()
    return diz("pessoa-alvo fora das fontes", achados == 0 and certos == n and acusou == 162,
               f"{n} conjuntos (54 pessoas, 3 montagens, 0 e 40 tentativas): {achados} com dados do alvo, {certos} exatamente "
               f"as outras 53 pessoas; controle positivo acusado em {acusou} de 162")


def _causal(args):
    cfg, alvo = args
    v3, covs = dados()
    D = covs[cfg]
    CE, yE = D[alvo]["E"]
    CT, yT = D[alvo]["T"]
    outro = D[2]["E"][0]
    g = np.ones(CE.shape[1]); g[0] = 50
    r = dict(passado={}, futuro={}, casos={}, rot=True, calib=True)
    for n in (0, 40):
        P = f2.prever_pessoa(v3, D, alvo, n)
        for t in (1, 25, 50, 90):
            CE2 = CE.copy()
            CE2[t:] = outro[t:] * np.outer(g, g)
            P2 = f2.prever_pessoa(v3, trocar(D, alvo, "E", C=CE2), alvo, n)
            for v in P:
                for nome, fat in (("passado", slice(0, t)), ("futuro", slice(t, None))):
                    r[nome][v] = r[nome].get(v, 0) + int((P[v][fat] != P2[v][fat]).any())
                r["casos"][v] = r["casos"].get(v, 0) + 1
        for y2 in (1 - yE, np.zeros_like(yE)):
            P2 = f2.prever_pessoa(v3, trocar(D, alvo, "E", y=y2), alvo, n)
            r["rot"] &= all(np.array_equal(P[v], P2[v]) for v in P)
        CT2, yT2 = CT.copy(), yT.copy()
        CT2[n:], yT2[n:] = 5 * outro[n:], 1 - yT[n:]
        P2 = f2.prever_pessoa(v3, trocar(D, alvo, "T", C=CT2, y=yT2), alvo, n)
        r["calib"] &= all(np.array_equal(P[v], P2[v]) for v in P)
    return r


def teste_causalidade(pool):
    rs = pool.map(_causal, [(c, a) for c in f2.CFGS for a in PESSOAS], chunksize=1)
    soma = lambda nome: {v: sum(r[nome].get(v, 0) for r in rs) for v in f2.VARIANTES}
    passado, futuro, casos = soma("passado"), soma("futuro"), soma("casos")
    caus = [v for v in f2.VARIANTES if v not in f2.NAO_CAUSAIS]
    esc = f"pessoas {PESSOAS}, 3 montagens, 0 e 40 tentativas"
    ok = diz("futuro do dia 2 não muda previsões passadas", all(passado[v] == 0 for v in caus) and all(futuro.values()),
             f"trocas por variante {casos}; passado mudou em {({v: passado[v] for v in caus})}; futuro mudou em {futuro}; {esc}")
    ok &= diz("controle positivo: o teste acusa rpa_teto", passado["rpa_teto"] > 0,
              f"passado mudou em {passado['rpa_teto']} de {casos['rpa_teto']} trocas")
    ok &= diz("rótulos do dia 2 não mudam previsões", all(r["rot"] for r in rs), f"invertidos e zerados; todas as variantes; {esc}")
    ok &= diz("calibração não usada não muda previsões", all(r["calib"] for r in rs), f"dia 1 trocado depois da tentativa n; {esc}")
    return ok


def _acaso(alvo):
    v3, covs = dados()
    D = covs["8 canais"]
    r = {}
    for sem in range(SEMENTES):
        rng = np.random.default_rng([2, sem, alvo])
        for n in (0, 40):
            for v, p in f2.prever_pessoa(v3, D, alvo, n, misturar=rng.permutation).items():
                r.setdefault((n, v), []).append((p == D[alvo]["E"][1]).mean())
    return {k: np.mean(a) for k, a in r.items()}


def teste_embaralhado(pool):
    rs = pool.map(_acaso, range(1, 55), chunksize=1)
    ok = True
    for k in rs[0]:
        r = comum.descrever([x[k] for x in rs])
        ok &= diz(f"rótulos embaralhados, {k[1]}, {k[0]} tentativas", 48 <= r["media"] <= 52,
                  f"{r['media']:.2f}% [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}], 54 pessoas x {SEMENTES} sementes")
    return ok


if __name__ == "__main__":
    _, covs = dados()
    res = [teste_funcoes(covs["8 canais"]), teste_fontes(covs)]
    with get_context("fork").Pool(4) as pool:
        res += [teste_causalidade(pool), teste_embaralhado(pool)]
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write("\n".join(SAIDA) + "\n")
    sys.exit(0 if all(res) else 1)
