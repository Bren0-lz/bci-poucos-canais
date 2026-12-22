"""
Testes de sanidade da Fase 3.
    python experimentos/testes/teste_fase3.py <CACHE> [arquivo_de_saida]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402
import fase3_perfis as f3  # noqa: E402
import numpy as np  # noqa: E402

SAIDA = []


def diz(nome, ok, detalhe):
    SAIDA.append(f"[{'PASSA' if ok else 'FALHA'}] {nome}: {detalhe}")
    print(SAIDA[-1], flush=True)
    return bool(ok)


def teste_blocos():
    ok = True
    for n, tam, mar in ((100, 20, 2), (40, 8, 1)):
        B = f3.blocos(n, tam, mar)
        ok &= np.array_equal(np.sort(np.concatenate([te for _, te in B])), np.arange(n))
        ok &= all(np.abs(tr[:, None] - te[None]).min() == mar + 1 for tr, te in B)
        ok &= all(np.array_equal(te, np.arange(te[0], te[0] + tam)) for _, te in B)
    return diz("blocos contíguos, sem vizinhas no treino", ok,
               f"treino de {sorted({len(tr) for tr, _ in f3.blocos(100, 20, 2)})} tentativas (100) e {sorted({len(tr) for tr, _ in f3.blocos(40, 8, 1)})} (40)")


def teste_vazamento(v3, covs):
    ok_dados = ok_rot = ok_rapido = ok_fontes = True
    controle = 0
    for alvo in (1, 27, 54):
        D = covs["8 canais"]
        F = f3.Fontes(v3, D, alvo)
        ok_fontes &= len(F.y) == 10600 and not np.isin(F.C[:, 0, 0], np.concatenate(
            [v3.alinhar(D[alvo][e][0], D[alvo][e][0].mean(0))[:, 0, 0] for e in "TE"])).any()
        for e in "TE":
            C, y = D[alvo][e]
            base = f3.dentro(v3, F, C, y, f3.preparar_sessao(v3, C, 20, 2))
            tr = f3.blocos(100, 20, 2)[1][0]
            A = v3.alinhar(C[tr], C[tr].mean(0))
            W, l = F.treinar(A, y[tr])
            W0, l0 = v3.treinar(*v3.conjunto_treino("transf", (F.C, F.y, 200), A, y[tr]))
            ok_rapido &= np.allclose(np.abs(W), np.abs(W0), rtol=1e-7) and np.array_equal(v3.prever((W, l), A), v3.prever((W0, l0), A))
            for ini in (0, 40, 80):                       # bloco testado: ini..ini+19; observa-se a tentativa ini
                C2, y2 = C.copy(), y.copy()
                C2[ini + 1:ini + 20] = 7 * D[2]["E"][0][ini + 1:ini + 20]
                r = f3.dentro(v3, F, C2, y, f3.preparar_sessao(v3, C2, 20, 2))
                ok_dados &= all(a[ini] == b[ini] for a, b in zip(base, r))
                y2[ini:ini + 20] = 1 - y2[ini:ini + 20]
                r = f3.dentro(v3, F, C, y2, f3.preparar_sessao(v3, C, 20, 2))
                ok_rot &= all(np.array_equal(a[ini:ini + 20], b[ini:ini + 20]) for a, b in zip(base, r))
                y3 = 1 - y                                 # controle positivo: rótulos do treino trocados
                y3[ini:ini + 20] = y[ini:ini + 20]
                r = f3.dentro(v3, F, C, y3, f3.preparar_sessao(v3, C, 20, 2))
                controle += any((a[ini:ini + 20] != b[ini:ini + 20]).any() for a, b in zip(base, r))
    k = diz("pessoa-alvo fora das fontes", ok_fontes, "pessoas 1, 27 e 54")
    k &= diz("treino rápido igual a treinar()", ok_rapido, "filtros e previsões, pessoas 1, 27 e 54, dois dias")
    k &= diz("resto do bloco testado não muda a previsão", ok_dados, "dados trocados, 18 casos, própria e transf")
    k &= diz("rótulos do bloco testado não mudam a previsão", ok_rot, "18 casos")
    return k & diz("controle positivo: rótulos do treino mudam a previsão", controle == 18, f"{controle} de 18 casos")


def teste_perfis():
    casos = [((True, .001, .001, .001), 0), ((False, .01, .5, .5), 1), ((False, .5, .01, .01), 2), ((False, .5, .5, .3), 3), ((False, .5, .01, .5), 4), ((False, .5, .1, .5), 4)]
    ok = all(f3.perfil(*c) == f3.PERFIS[i] for c, i in casos)
    ok &= f3.perfil(False, .01, .01, .01) == f3.PERFIS[1] and f3.perfil(False, .01, .01, .01, True) == f3.PERFIS[2]
    n = np.array([.5, .6, .6, .7])
    ok &= np.allclose(f3.p_nulo(n), [1, .75, .75, .25]) and np.isclose(f3.p_obs(n, .6), 4 / 5)
    x, r = np.array([1., 2, 3, 4, 5, 6]), np.array([1, 1, 1, 0, 0, 0], bool)
    ok &= f3.auc(x, r) == 1 and f3.auc(-x, r) == 0
    return diz("regra dos perfis, p e AUC em casos construídos", ok, "um caso por perfil, mais a precedência alternativa")


if __name__ == "__main__":
    v3 = comum.importar_v3(sys.argv[1])
    covs = comum.carregar(sys.argv[1], v3)
    res = [teste_blocos(), teste_perfis(), teste_vazamento(v3, covs)]
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write("\n".join(SAIDA) + "\n")
    sys.exit(0 if all(res) else 1)
