"""Testes da Fase 15 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase15.py <PASTA_NOVA> [<ARQUIVO_TXT>]"""
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase15_tela as a                                  # antes do numpy: fixa 1 thread
import fase15_dados as d
import numpy as np
from scipy.io import savemat

pasta, linhas = sys.argv[1], []
NOMES = [c.upper() for c in d.SETE + d.TESTA + d.TRAS]
CENARIOS = ("tarefa", "posicao", "resto", "nada")


def confere(nome, ok, extra=""):
    linhas.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(linhas[-1], flush=True)


def tentativa(g, onde, alvo, ant, topo, topo_t):
    """Força do 11 Hz nos motores conforme o cenário; nos olhos, um desvio lento sempre proporcional à posição vertical (menos em 'nada' e 'resto')."""
    n, t = 5000, np.arange(5000) / 1000
    k = np.maximum(np.fft.rfftfreq(n, 1e-3), 0.5) ** 0.5
    x = np.fft.irfft(np.fft.rfft(g.normal(size=(len(NOMES) + 1, n))) / k, n)
    x = 8 * (0.9 * x[1:] + 0.4 * x[:1]) / x.std()
    vert, depois = {3: 1, 4: 0}.get(alvo, 0.5), t >= 2.2
    forca = {"tarefa": float(alvo != 4), "posicao": vert, "resto": 0, "nada": 0}[onde]
    amp = np.ones(n) - 0.35 * forca * depois
    if onde == "resto" and ant:
        amp = amp - 0.4 * (ant == 4)                      # sobra da tentativa anterior, o tempo todo
    x[:7] += 12 * np.outer(topo, amp * np.sin(2 * np.pi * 11 * t + g.uniform(0, 6)))
    if onde in ("tarefa", "posicao"):
        x[7:14] += 12 * np.outer(topo_t, (1 + 1.5 * vert * depois) * np.sin(2 * np.pi * 2 * t + g.uniform(0, 6)))
    return x.astype(np.float32)


def sessao(g, onde):
    T, topo, topo_t, ant = [], g.uniform(0.3, 1.6, 7), g.uniform(0.3, 1.6, 7), 0
    for tarefa in (2, 3, 2, 3):
        alvos = np.concatenate([g.permutation([3, 4] if tarefa == 2 else [1, 2, 3, 4]) for _ in range(38)])[:75]
        for v in alvos:
            T.append((tentativa(g, onde, int(v), ant, topo, topo_t), tarefa, int(v)))
            ant = int(v)
    return T


def gerar(q):
    onde, s, k = q
    return onde, s, {f"{k}/{c}": v for c, v in d.preparar(sessao(np.random.default_rng([s, k, len(onde)]), onde), NOMES).items()}


if __name__ == "__main__":
    os.makedirs(pasta)
    g = np.random.default_rng(0)
    # ------------------------------------------------------------ leitor e janelas
    o = lambda L: (lambda v: [v.__setitem__(i, q) for i, q in enumerate(L)] and v)(np.empty(len(L), object))
    X = [g.normal(size=(len(NOMES), n)) for n in (5041, 9000, 4041, 7000)]
    trial = [dict(tasknumber=t, targetnumber=v) for t, v in ((2, 4), (1, 1), (3, 2), (3, 3))]
    savemat(f"{pasta}/t.mat", dict(BCI=dict(data=o(X), time=o([np.arange(x.shape[1]) - 2000 for x in X]), TrialData=o(trial), SRATE=1000, chaninfo=dict(label=o(NOMES)))))
    T, _ = d.ler(f"{pasta}/t.mat")
    confere("leitor: tarefas 2 e 3, alvos certos, a mais curta possível", [q[1:] for q in T] == [(2, 4), (3, 2), (3, 3)] and np.allclose(T[1][0], X[2], atol=1e-5))
    x = sessao(g, "tarefa")[60:90]
    muda = lambda i: [(np.concatenate([q[:, :i], q[:, i:] * 3 + 50], 1), t, v) for q, t, v in x]
    A, C, E = d.preparar(x, NOMES), d.preparar(muda(4000), NOMES), d.preparar(muda(2000), NOMES)
    confere("nada depois do começo do cursor entra, salvo nas janelas longas", all(np.array_equal(A[f"{s}_{j}"], C[f"{s}_{j}"]) for s in d.SINAIS for j in ("tarefa", "antes")) and not np.allclose(A["motor_longa"], C["motor_longa"]))
    confere("controle antes do alvo não enxerga o alvo", all(np.array_equal(A[f"{s}_antes"], E[f"{s}_antes"]) for s in d.SINAIS) and not np.allclose(A["motor_tarefa"], E["motor_tarefa"]))
    # ------------------------------------------------------------ medida
    alvo, n = np.tile([1, 2, 3, 4], 10), np.tile([1.0, 1.0, 1.0, -1.0], 10) + g.normal(size=40) * 1e-3
    q = dict(tarefa=np.full(40, 3), alvo=alvo, primeira=np.ones(40, bool))
    m = a.medir(n, q)
    confere("lados iguais ao alto: índice perto de +0,5", m["lados_baixo"] == 1 and abs(m["alto_lados"] - 0.5) < 0.25 and m["imagina_baixo"] == 0)
    m = a.medir(np.tile([0.0, 0.0, 1.0, -1.0], 10) + g.normal(size=40) * 1e-3, q)
    confere("lados no meio: índice zero; lados iguais ao baixo: negativo", m["indice"] == 0 and a.medir(np.tile([-1.0, -1.0, 1.0, -1.0], 10) + g.normal(size=40) * 1e-3, q)["indice"] < -0.25)
    # ------------------------------------------------------------ cenários
    P = {}
    with get_context("fork").Pool(4) as p:
        for onde, s, r in p.imap_unordered(gerar, [(c, s, k) for c in CENARIOS for s in range(1, 9) for k in d.SESSOES], chunksize=1):
            P.setdefault((onde, s), {}).update(r)
    for (c, s), r in P.items():
        os.makedirs(f"{pasta}/{c}", exist_ok=True)
        np.savez(f"{pasta}/{c}/s{s:02d}.npz", **r)
    B = {c: a.carregar(f"{pasta}/{c}") for c in CENARIOS}
    e = B["nada"][1][2]
    confere("primeira do quarteto recomeça a cada bloco de 75; quartetos completos", e["primeira"][e["tarefa"] == 3][[0, 4, 72, 75, 79]].all() and e["primeira"][e["tarefa"] == 3].sum() == 38 and d.quartetos_completos(e) == 1)
    M = {c: a.rodar(B[c])[0] for c in CENARIOS}
    i = lambda c, s: M[c].loc[s].indice.mean()
    confere("sinal da tarefa: índice motor alto e acima do da testa", i("tarefa", "motor") > 0.25 and i("tarefa", "motor") - i("tarefa", "testa") > 0.2, f"{i('tarefa', 'motor'):.2f}, testa {i('tarefa', 'testa'):.2f}")
    confere("sinal da posição: índice motor perto de zero, com alto x baixo claro", abs(i("posicao", "motor")) < 0.12 and M["posicao"].loc["motor"].alto_baixo.mean() > 0.8, f"{i('posicao', 'motor'):.2f}")
    confere("sem efeito: tudo no acaso", all(abs(i("nada", s)) < 0.08 and abs(M["nada"].loc[s].alto_baixo.mean() - 0.5) < 0.08 for s in d.SINAIS))
    t = a.rodar(B["resto"], ("motor",), so_primeira=False)[0].indice.mean()
    confere("resto da anterior: a primeira do quarteto fica no acaso", abs(i("resto", "motor")) < 0.08, f"{i('resto', 'motor'):.2f}; com todas {t:.2f}")
    t, para = a.integridade(f"{pasta}/nada")
    confere("integridade segue sem efeito nenhum", not para, [l for l in t.split("\n") if "T1" in l][0])
    Q = {s: {k: {**q, "motor_antes": q["motor_tarefa"]} for k, q in S.items()} for s, S in B["tarefa"].items()}
    confere("se o alvo vazasse antes, o controle acusaria", a.testes(a.rodar(Q, ("motor", "testa"), "antes")[0])[2][0] < 0.05)
    t, _ = a.relatorio(f"{pasta}/tarefa")
    u, _ = a.relatorio(f"{pasta}/posicao")
    confere("leitura final: tarefa em um cenário, não no outro", "MAIS A TAREFA" in t and "MAIS A TAREFA" not in u)
    if "-v" in sys.argv:
        print(t)
    fim = f"{sum(s.startswith('OK') for s in linhas)} de {len(linhas)} testes passaram"
    print(fim)
    if len(sys.argv) > 2 and sys.argv[2] != "-v":
        open(sys.argv[2], "w", encoding="utf-8").write("\n".join(linhas) + f"\n{fim}\n")
    sys.exit(any(s.startswith("FALHA") for s in linhas))
