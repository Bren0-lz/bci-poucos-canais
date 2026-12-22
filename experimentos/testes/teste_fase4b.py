"""
Testes de sanidade da Fase 4b (EEGNet).
    python experimentos/testes/teste_fase4b.py <BRUTO> <PASTA_SINAIS> [arquivo_de_saida]
"""
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402
import fase4b_eegnet as fb  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402

SAIDA = []


def diz(nome, ok, detalhe):
    SAIDA.append(f"[{'PASSA' if ok else 'FALHA'}] {nome}: {detalhe}")
    print(SAIDA[-1], flush=True)
    return bool(ok)


def teste_divisao(D):
    comuns = tam = acusou = 0
    todos = []
    for g in range(6):
        for s in fb.SEMENTES:
            te, tr, va = fb.divisao(g, s)
            comuns += len(set(te) & set(tr)) + len(set(te) & set(va)) + len(set(tr) & set(va))
            tam += (len(te), len(tr), len(va)) == (9, 40, 5)
            # pelos dados: nenhuma tentativa do grupo de teste no treino, na validação ou na referência
            marca = np.concatenate([D[p][e][1][:, 0, 0] for p in te for e in "TE"])
            v = np.concatenate([D[p][e][1][:, 0, 0] for p in tr + va for e in "TE"])
            comuns += np.isin(v, marca).sum()
            acusou += np.isin(np.concatenate([v, D[te[0]]["E"][1][:, 0, 0]]), marca).any()
        todos += te
    return diz("alvo e grupo de teste fora de treino, validação e referência", comuns == 0 and tam == 18 and acusou == 18 and sorted(todos) == list(range(1, 55)),
               f"18 redes, 9/40/5 pessoas, {comuns} em comum (por número e por dados); alvo posto de propósito acusado em {acusou} de 18")


def teste_reproducao(D):
    X, y = fb.fontes_alinhadas(D, [2, 3, 4, 5])
    Xv, yv = fb.fontes_alinhadas(D, [6])
    a, b, c = [fb.treinar_rede(X, y, Xv, yv, s, 2)[0].state_dict() for s in (7, 7, 8)]
    ok = all(torch.equal(a[k], b[k]) for k in a) and not all(torch.equal(a[k], c[k]) for k in a)
    r = fb.EEGNet()
    r.load_state_dict(a)
    w1, w2 = r.espacial.weight.square().sum((1, 2, 3)).sqrt().max().item(), r.saida.weight.norm(dim=1).max().item()
    ok &= w1 <= 1 + 1e-5 and w2 <= .25 + 1e-5
    return diz("reprodutibilidade", ok, f"mesma semente, pesos idênticos; outra semente, pesos diferentes; normas máximas {w1:.2f} e {w2:.2f}")


def teste_causalidade(D):
    from fase4a_fbcsp import ANTES, recortar
    te, tr, va = fb.divisao(0, 0)
    rede, _, _ = fb.treinar_rede(*fb.fontes_alinhadas(D, tr[:15]), *fb.fontes_alinhadas(D, va[:2]), 0, 6)
    R = fb.referencia_fontes(D, tr[:15])
    passado, futuro, n = dict(zero=0, sem_ajuste=0, ajuste=0), dict(zero=0, sem_ajuste=0, ajuste=0), 0
    pos_R = pos_bn = 0
    refeito, um_a_um, rot, calib = True, 0.0, True, True
    for alvo in te[:3]:
        z = np.load(f"{sys.argv[1]}/sujeito_{alvo:02d}_s2.npz")
        ix = [list(z["canais"]).index(c) for c in fb.OITO]
        X, C, y = D[alvo]["E"]
        T = D[alvo]["T"]
        P = fb.prever_alvo(rede, T, X, C, R, 10, 0)

        def teto(X, C):
            return fb.notas(rede, fb.brancos(X, C.mean(0)))

        def bn_treino(X, C):                              # NÃO causal: batch norm com estatísticas do lote
            r = fb.EEGNet()
            r.load_state_dict(rede.state_dict())
            r.train()
            for m in r.modules():
                if isinstance(m, torch.nn.Dropout):
                    m.eval()
            with torch.no_grad():
                return r(fb.ten(fb.alinhar_dia2(X, C, R, 10.0))).numpy()
        for t in (1, 25, 50, 90):
            x = z["x"].astype(float)
            ini = z["t"][t] - ANTES
            x[:, ini:] = np.random.default_rng(t).normal(size=x[:, ini:].shape).cumsum(1) * 5
            X2, C2 = fb.preparar_sinal(recortar(x, z["t"])[:, ix])
            refeito &= np.array_equal(X2[:t], X[:t])
            P2 = fb.prever_alvo(rede, T, X2, C2, R, 10, 0)
            for k in P:
                passado[k] += int(abs(P[k][:t] - P2[k][:t]).max() > 1e-5 or (P[k][:t].argmax(1) != P2[k][:t].argmax(1)).any())
                futuro[k] += int((P[k][t:].argmax(1) != P2[k][t:].argmax(1)).any())
            pos_R += int((teto(X, C)[:t].argmax(1) != teto(X2, C2)[:t].argmax(1)).any())
            pos_bn += int((bn_treino(X, C)[:t].argmax(1) != bn_treino(X2, C2)[:t].argmax(1)).any())
            n += 1
        A = fb.alinhar_dia2(X, C, R, 10.0)
        um_a_um = max(um_a_um, abs(np.concatenate([fb.notas(rede, A[i:i + 1]) for i in range(100)]) - P["zero"]).max())
        X1, C1, y1 = [a.copy() for a in T]
        X1[40:], C1[40:], y1[40:] = X[40:] * 3, C[40:] * 9, 1 - y1[40:]
        P3 = fb.prever_alvo(rede, (X1, C1, y1), X, C, R, 10, 0)
        calib &= all(np.array_equal(P[k], P3[k]) for k in P)
        D2 = {**D, alvo: {**D[alvo], "E": (X, C, 1 - y)}}  # rótulos do dia 2 do alvo trocados no conjunto inteiro
        P4 = fb.prever_alvo(rede, D2[alvo]["T"], *D2[alvo]["E"][:2], fb.referencia_fontes(D2, tr[:15]), 10, 0)
        rot &= all(np.array_equal(P[k], P4[k]) for k in P)
    esc = f"pessoas {te[:3]}, t = 1, 25, 50, 90"
    ok = diz("futuro do dia 2 (sinal bruto) não muda previsões passadas", not any(passado.values()) and all(futuro.values()) and refeito,
             f"passado mudou em {passado} e futuro em {futuro}, de {n} trocas; {esc}")
    ok &= diz("controle positivo: R do dia 2 inteiro", pos_R > 0, f"acusado em {pos_R} de {n} trocas")
    ok &= diz("controle positivo: batch norm em modo de treino", pos_bn > 0, f"acusado em {pos_bn} de {n} trocas")
    ok &= diz("uma tentativa por vez igual ao lote", um_a_um < 1e-5, f"maior diferença nas notas {um_a_um:.0e}")
    ok &= diz("rótulos do dia 2 não mudam previsões", rot, "a função de previsão nem os recebe; conferido com eles invertidos")
    return ok & diz("calibração não usada não muda previsões", calib, "dia 1 trocado depois da tentativa 40")


def _acaso(g):
    torch.set_num_threads(2)
    D = fb.carregar_sinais(sys.argv[2])
    te, tr, va = fb.divisao(g, 0)
    rng = np.random.default_rng([5, g])
    m = rng.permutation
    rede, _, _ = fb.treinar_rede(*fb.fontes_alinhadas(D, tr, m), *fb.fontes_alinhadas(D, va, m), g, 5)
    n_aj, _ = fb.escolher_epocas(rede, D, va, 0, m)
    R, r = fb.referencia_fontes(D, tr), []
    for s in te:
        X, C, y = D[s]["T"]
        P = fb.prever_alvo(rede, (X, C, m(y)), *D[s]["E"][:2], R, max(n_aj, 10), s)      # ao menos 10 épocas, para exercitar o ajuste
        r.append([(P[k].argmax(1) == D[s]["E"][2]).mean() for k in ("zero", "sem_ajuste", "ajuste")])
    return r


def teste_embaralhado(pool):
    A, ok = np.concatenate(pool.map(_acaso, range(6), chunksize=1)), True
    for j, k in enumerate(("zero", "sem_ajuste", "ajuste")):
        r = comum.descrever(A[:, j])
        ok &= diz(f"rótulos embaralhados, {k}", 47 <= r["media"] <= 53, f"{r['media']:.2f}% [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}], 54 pessoas, 6 redes de 5 épocas, 1 semente")
    return ok


if __name__ == "__main__":
    torch.set_num_threads(2)
    D = fb.carregar_sinais(sys.argv[2])
    res = [teste_divisao(D), teste_reproducao(D), teste_causalidade(D)]
    with get_context("spawn").Pool(2) as pool:
        res.append(teste_embaralhado(pool))
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", encoding="utf-8") as f:
            f.write("\n".join(SAIDA) + "\n")
    sys.exit(0 if all(res) else 1)
