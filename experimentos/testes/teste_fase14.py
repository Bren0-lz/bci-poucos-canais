"""Testes da Fase 14 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase14.py <PASTA_NOVA> [<ARQUIVO_TXT>]"""
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase14_confirma as a                              # antes do numpy: fixa 1 thread
import fase14_dados as d
import numpy as np
from scipy.io import savemat

pasta, linhas = sys.argv[1], []
NOMES = [c.upper() for c in d.SETE + d.TESTA + d.TRAS]


def confere(nome, ok, extra=""):
    linhas.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(linhas[-1], flush=True)


def ruido(g, c, n):
    k = np.maximum(np.fft.rfftfreq(n, 1e-3), 0.5) ** 0.5
    x = np.fft.irfft(np.fft.rfft(g.normal(size=(c + 1, n))) / k, n)
    return 8 * (0.9 * x[1:] + 0.4 * x[:1]) / x.std()


def sessao(g, onde, n=150):
    """'motor': 11 Hz cai ao imaginar, com topografia nova por dia. 'resto': nada na tarefa, mas sobra algo das DUAS tentativas anteriores.
    'cursor': a classe só aparece depois de 2 s, quando o cursor se move. 'nada'."""
    topo, T, ant = g.uniform(0, 1.6, 7), [], [0, 0]
    ys = np.concatenate([np.r_[np.concatenate([g.permutation(2) for _ in range(37)]), g.integers(2)] for _ in range(n // 75)])
    for y in ys:
        t, x, amp = np.arange(5000) / 1000, ruido(g, len(NOMES), 5000), np.ones(5000)
        if onde == "motor":
            amp[2200:] -= 0.3 * y
        if onde == "resto":
            amp -= 0.35 * ant[-1] + 0.2 * ant[-2]
        if onde == "cursor":
            amp[4000:] -= 0.8 * y
        ant.append(y)
        x[:7] += 12 * np.outer(topo, amp * np.sin(2 * np.pi * 11 * t + g.uniform(0, 6)))
        T.append((x.astype(np.float32), int(y)))
    return T


def gerar(q):
    onde, s = q
    g, r = np.random.default_rng([s, len(onde)]), {}
    for k in range(3):
        r.update({f"{k}/{c}": v for c, v in d.preparar(sessao(g, onde), NOMES).items()})
    np.savez(f"{pasta}/{onde}/stieger_s{s:02d}.npz", canais=np.array(d.SETE), datas=np.array(["20170102", "20170109", "20170111"]), **r)


if __name__ == "__main__":
    os.makedirs(pasta)
    g = np.random.default_rng(0)
    # ------------------------------------------------------------ leitor e janelas
    X = [g.normal(size=(len(NOMES), n)) for n in (5041, 9000, 7000)]
    o = lambda L: (lambda v: [v.__setitem__(i, q) for i, q in enumerate(L)] and v)(np.empty(len(L), object))
    trial = [dict(tasknumber=t, targetnumber=v, resultind=4041) for t, v in ((2, 4), (1, 1), (2, 3))]
    savemat(f"{pasta}/t.mat", dict(BCI=dict(data=o(X), time=o([np.arange(x.shape[1]) - 2000 for x in X]), TrialData=o(trial), SRATE=1000, chaninfo=dict(label=o(NOMES)), metadata=dict(date="20170102"))))
    T, nomes, _ = d.ler(f"{pasta}/t.mat")
    confere("leitor: todas as de cima/baixo, inclusive a mais curta possível", [y for _, y in T] == [0, 1] and T[0][0].shape[1] == 5000 and np.allclose(T[1][0], X[2][:, :5000], atol=1e-5))
    x = sessao(g, "motor", 75)
    muda = lambda i: [(np.concatenate([q[:, :i], q[:, i:] * 3 + 50], 1), y) for q, y in x]
    A, C, E = d.preparar(x, NOMES), d.preparar(muda(4000), NOMES), d.preparar(muda(2000), NOMES)
    confere("nada depois do começo do cursor entra, salvo nas janelas longas", all(np.array_equal(A[k], C[k]) for k in ("C", "G", "C_antes", "C_testa", "C_tras")) and not np.allclose(A["C_longa"], C["C_longa"]) and np.isfinite(A["C_longa"]).all())
    confere("controle antes do alvo não enxerga o alvo", np.array_equal(A["C_antes"], E["C_antes"]) and not np.allclose(A["C"], E["C"]))
    confere("pares e primeira do par", d.pares_completos(A) == 1 and A["primeira"][:4].tolist() == [True, False, True, False] and A["primeira"][74] and d.pares_completos({"y": np.r_[0, A["y"][:74]]}) < 0.95)
    dois = d.preparar(sessao(g, "nada", 150), NOMES)
    confere("a contagem de pares recomeça no segundo bloco", dois["primeira"][75] and not dois["primeira"][76] and dois["G"].shape == (600, 1, 7, 7) and dois["antes"][3] == 14)
    # ------------------------------------------------------------ cenários
    C = ("motor", "resto", "cursor", "nada")
    for c in C:
        os.makedirs(f"{pasta}/{c}")
    with get_context("fork").Pool(4) as p:
        p.map(gerar, [(c, s) for c in C for s in range(1, 9)], chunksize=1)
    B = {c: a.carregar(f"{pasta}/{c}") for c in C}
    m = lambda c, o, **k: a.rodar(B[c], **k).query("teste_de == 40 and opcao == @o").acc.mean()
    v = [a.controle(B["resto"], "C_antes").acc.mean(), m("resto", a.SO_HOJE), m("resto", a.SO_HOJE, qual="segunda")]
    confere("resto das duas anteriores: primeira do par no acaso, antes e depois do alvo; a segunda é enganada", abs(v[0] - 50) < 4 and abs(v[1] - 50) < 4 and v[2] > 60, str([round(float(q)) for q in v]))
    v = [m("motor", o) for o in ("ontem", a.SO_HOJE, "teto")]
    confere("topografia nova por dia: só hoje supera ontem", v[1] > v[0] + 5 and v[2] > 80, str([round(float(q)) for q in v]))
    v = [m("cursor", "teto"), m("cursor", "teto", chave="C_longa")]
    confere("classe só no cursor: invisível nas janelas principais, visível nas longas", abs(v[0] - 50) < 4 and v[1] > 65, str([round(float(q)) for q in v]))
    confere("sem efeito, tudo no acaso", all(abs(m("nada", o) - 50) < 5 for o in (*a.OPCOES_REAIS, "teto")))
    # com 8 pessoas e efeito forte, rótulos embaralhados oscilam dezenas de pontos por pessoa; a parada é testada onde não há efeito
    t, para = a.integridade(f"{pasta}/nada")
    confere("integridade segue sem efeito nenhum", not para, [l for l in t.split("\n") if "antes do alvo" in l][0])
    confere("com efeito motor, antes do alvo continua no acaso", abs(a.controle(B["motor"], "C_antes").acc.mean() - 50) < 5)
    Q = {a.BASE: {s: {k: {**q, "C_antes": q["C"][:, 0]} for k, q in S.items()} for s, S in B["motor"][a.BASE].items()}}
    confere("se a classe vazasse antes do alvo, o controle acusaria", a.controle(Q, "C_antes").acc.mean() > 80)
    t, T = a.relatorio(f"{pasta}/motor")
    confere("relatório completo, sem datas", "T1" in t and "há sinal suficiente" in t and "sessão 6, mediana 9" in t and "2017" not in t)
    q = a.equilibrada(np.r_[np.ones(30), -np.ones(10)], np.r_[np.ones(20, int), np.zeros(20, int)], np.ones(40, bool))
    confere("média das duas classes", abs(q[0] - 75) < 1e-9)
    if "-v" in sys.argv:
        print(t)
    fim = f"{sum(s.startswith('OK') for s in linhas)} de {len(linhas)} testes passaram"
    print(fim)
    if len(sys.argv) > 2 and sys.argv[2] != "-v":
        open(sys.argv[2], "w", encoding="utf-8").write("\n".join(linhas) + f"\n{fim}\n")
    sys.exit(any(s.startswith("FALHA") for s in linhas))
