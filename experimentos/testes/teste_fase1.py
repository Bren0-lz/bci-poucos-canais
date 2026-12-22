"""
Testes de sanidade da Fase 1. Todos, menos o das fórmulas, passam por prever_pessoa(), o pipeline inteiro.
    python experimentos/testes/teste_fase1.py <CACHE> [arquivo_de_saida]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402
import fase1_realinhamento as f1  # noqa: E402
import numpy as np  # noqa: E402

SAIDA = []
PESSOAS, CFGS = (1, 27, 54), f1.CFGS


def diz(nome, ok, detalhe):
    SAIDA.append(f"[{'PASSA' if ok else 'FALHA'}] {nome}: {detalhe}")
    print(SAIDA[-1], flush=True)
    return bool(ok)


def trocar(D, alvo, sessao, C=None, y=None):
    D2 = dict(D)
    C0, y0 = D[alvo][sessao]
    D2[alvo] = {**D[alvo], sessao: (C0 if C is None else C, y0 if y is None else y)}
    return D2


def teste_formulas(v3):
    from pyriemann.geometry.geodesic import geodesic_riemann
    rng = np.random.default_rng(0)                        # matrizes SINTÉTICAS, só para conferir a álgebra
    X = rng.normal(size=(101, 8, 30))
    C = X @ X.transpose(0, 2, 1) / 30
    R0, CE = C[0], C[1:]
    e1 = max(abs(f1.referencias(CE, R0, n0=n0)[t] - (n0 * R0 + CE[:t + 1].sum(0)) / (n0 + t + 1)).max()
             for n0 in (10.0, 40.0) for t in (0, 50, 99))
    a, R, e2, e3 = 1 - np.exp(-1 / 64), R0, 0, 0
    ew, ri = f1.referencias(CE, R0, memoria=64.0), f1.referencias(CE, R0, n0=40.0, riemann=True)
    for t in range(100):
        e2 = max(e2, abs(ew[t] - ((1 - a) ** (t + 1) * R0 + sum(a * (1 - a) ** (t - i) * CE[i] for i in range(t + 1)))).max())
        R = geodesic_riemann(R, CE[t], 1 / (41 + t))
        e3 = max(e3, abs(ri[t] - R).max())
    return diz("fórmulas (sintético)", max(e1, e2, e3) < 1e-10,
               f"erro máximo: cumulativo {e1:.0e}, ewma64 {e2:.0e}, riemann x pyRiemann {e3:.0e}")


def teste_causalidade(v3, covs):
    mudou_passado, mudou_futuro, casos = {}, {}, 0
    rot = calib = zero = True
    for cfg in CFGS:
        D = covs[cfg]
        for alvo in PESSOAS:
            CE, yE = D[alvo]["E"]
            CT, yT = D[alvo]["T"]
            outro = D[2]["E"][0]
            for n in (0, 40):
                P = f1.prever_pessoa(v3, D, alvo, n)
                for t in (1, 25, 50, 90):
                    CE2 = CE.copy()
                    # futuro muito diferente: outra pessoa, com um canal 50 vezes mais forte
                    g = np.ones(CE.shape[1]); g[0] = 50
                    CE2[t:] = outro[t:] * np.outer(g, g)
                    P2 = f1.prever_pessoa(v3, trocar(D, alvo, "E", C=CE2), alvo, n)
                    for v in P:
                        mudou_passado[v] = mudou_passado.get(v, 0) + int((P[v][:t] != P2[v][:t]).any())
                        mudou_futuro[v] = mudou_futuro.get(v, 0) + int((P[v][t:] != P2[v][t:]).any())
                    casos += n == 0
                for y2 in (1 - yE, np.zeros_like(yE)):
                    P2 = f1.prever_pessoa(v3, trocar(D, alvo, "E", y=y2), alvo, n)
                    rot &= all(np.array_equal(P[v], P2[v]) for v in P)
                CT2, yT2 = CT.copy(), yT.copy()
                CT2[n:], yT2[n:] = 5 * outro[n:], 1 - yT[n:]
                P2 = f1.prever_pessoa(v3, trocar(D, alvo, "T", C=CT2, y=yT2), alvo, n)
                igual = all(np.array_equal(P[v], P2[v]) for v in P)
                if n:
                    calib &= igual
                else:
                    zero &= igual
    causais = [v for v in mudou_passado if v not in f1.NAO_CAUSAIS]
    esc = f"pessoas {PESSOAS}, 3 montagens"
    ok = diz("futuro do dia 2 não muda previsões passadas", all(mudou_passado[v] == 0 for v in causais) and len(causais) == 7,
             f"{casos} trocas por variante ({esc}, t = 1, 25, 50, 90); passado mudou em {({v: mudou_passado[v] for v in causais})}; "
             f"o futuro mudou em pelo menos {min(mudou_futuro.values())} trocas")
    ok &= diz("controle positivo: o teste acusa os tetos", all(mudou_passado[v] > 0 for v in f1.NAO_CAUSAIS),
              f"passado mudou em {({v: mudou_passado[v] for v in sorted(f1.NAO_CAUSAIS)})} de {casos} trocas")
    ok &= diz("rótulos do dia 2 não mudam previsões", rot, f"invertidos e zerados; todas as variantes; {esc}")
    ok &= diz("dia 1 do alvo não entra nas variantes zero_*", zero, f"dia 1 inteiro trocado; {esc}")
    ok &= diz("futuro da calibração não entra", calib, f"dia 1 trocado depois de 40 tentativas; {esc}")
    return ok


def teste_embaralhado(v3, covs):
    D, accs = covs["8 canais"], {}
    for alvo in sorted(D):
        for sem in range(3):
            rng = np.random.default_rng([1, sem, alvo])
            for n in (0, 40):
                for v, p in f1.prever_pessoa(v3, D, alvo, n, misturar=rng.permutation).items():
                    accs.setdefault(v, []).append((p == D[alvo]["E"][1]).mean())
    ok = True
    for v, a in accs.items():
        r = comum.descrever(np.reshape(a, (54, 3)).mean(1))
        ok &= diz(f"rótulos embaralhados, {v}", 48 <= r["media"] <= 52,
                  f"{r['media']:.2f}% [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}], 54 pessoas x 3 sementes")
    return ok


if __name__ == "__main__":
    v3 = comum.importar_v3(sys.argv[1])
    covs = comum.carregar(sys.argv[1], v3)
    res = [teste_formulas(v3), teste_causalidade(v3, covs), teste_embaralhado(v3, covs)]
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write("\n".join(SAIDA) + "\n")
    sys.exit(0 if all(res) else 1)
