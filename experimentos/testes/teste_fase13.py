"""Testes da Fase 13 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase13.py <PASTA_NOVA> [<ARQUIVO_TXT>]"""
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase13_confirma as a                              # antes do numpy: fixa 1 thread
import fase13_dados as d
import numpy as np
from scipy.io import savemat

pasta, linhas = sys.argv[1], []
NOMES = [c.upper() for c in d.SETE + d.TESTA + d.TRAS] + [f"X{i}" for i in range(4)]


def confere(nome, ok, extra=""):
    linhas.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(linhas[-1], flush=True)


def ruido(g, c, n):
    k = np.maximum(np.fft.rfftfreq(n, 1e-3), 0.5) ** 0.5
    x = np.fft.irfft(np.fft.rfft(g.normal(size=(c + 1, n))) / k, n)
    return 8 * (0.9 * x[1:] + 0.4 * x[:1]) / x.std()


def sessao(g, onde, n=110):
    """onde: 'motor' (11 Hz cai ao imaginar, com topografia nova a cada dia), 'olhos' (desvio lento na testa), 'nada',
    ou 'resto': nada na tarefa, mas a tentativa inteira guarda um resto da anterior. Ordem em pares, como na base."""
    topo, T, ant = g.uniform(0, 1.6, 7), [], 0
    for y in np.concatenate([g.permutation(2) for _ in range(n // 2)]):
        m = 6500
        t, x = np.arange(m) / 1000, ruido(g, len(NOMES), m)
        amp = np.ones(m)
        if onde == "motor":
            amp[2300:] -= 0.25 * y
        if onde == "resto":
            amp -= 0.5 * ant
        ant = y
        x[:7] += 11 * np.outer(topo, amp * np.sin(2 * np.pi * 11 * t + g.uniform(0, 6)))
        if onde == "olhos":
            x[7:14, 2300:] += 40 * y * np.sin(2 * np.pi * 1.5 * t[2300:])
        T.append((x.astype(np.float32), int(y)))
    return T


def gerar(q):
    onde, s = q
    g, r = np.random.default_rng([s, len(onde)]), {}
    ordem = {}
    for k in range(3):
        T = sessao(g, onde)
        r.update({f"{k}/{c}": v for c, v in {**d.preparar(T, NOMES), "fora": np.array(1)}.items()})
        ordem[str(k)] = np.stack([np.full(len(T), 2), np.arange(len(T)) // 25, [4 - y for _, y in T], np.full(len(T), 6000)]).astype(float)
    np.savez(f"{pasta}/{onde}/ordem_s{s:02d}.npz", **ordem)
    np.savez(f"{pasta}/{onde}/stieger_s{s:02d}.npz", canais=np.array(d.SETE), datas=np.array(["20170102", "20170109", "20170120"]), **r)


if __name__ == "__main__":
    os.makedirs(pasta)
    g = np.random.default_rng(0)
    # ------------------------------------------------------------ leitor
    X, trial = [g.normal(size=(len(NOMES), n)) for n in (8000, 9000, 6000, 8500, 9000)], []
    for x, (tarefa, alvo, fim) in zip(X, ((2, 3, 7000), (1, 1, 8000), (2, 4, 5000), (2, 4, 7500), (2, 3, np.nan))):
        trial.append(dict(tasknumber=tarefa, targetnumber=alvo, resultind=fim, triallength=1.0, artifact=0))
    o = lambda L: (lambda v: [v.__setitem__(i, q) for i, q in enumerate(L)] and v)(np.empty(len(L), object))
    savemat(f"{pasta}/t.mat", dict(BCI=dict(data=o(X), time=o([np.arange(x.shape[1]) - 2000 for x in X]), TrialData=o(trial), SRATE=1000, chaninfo=dict(label=o(NOMES)), metadata=dict(date="20170102"))))
    T, nomes, fora, data = d.ler(f"{pasta}/t.mat")
    confere("leitor: só cima/baixo, sem as curtas, classe e corte certos", len(T) == 2 and [y for _, y in T] == [1, 0] and fora == 2 and nomes == NOMES and np.allclose(T[1][0], X[3][:, :7500], atol=1e-5) and data == "20170102")
    x = sessao(g, "motor", 4)
    z = [(q.copy(), y) for q, y in x]
    for q, _ in z:
        q[:, 5510:] += 500
    A, C = d.preparar(x, NOMES), d.preparar(z, NOMES)
    confere("janelas: nada depois de 3,5 s do alvo entra; 'antes' só usa os 2 s anteriores", all(np.array_equal(A[k], C[k]) for k in ("C", "C_testa", "C_tras", "C_antes")) and A["C"].shape[2] == 3)
    q = [(np.concatenate([v[:, :2000], v[:, 2000:] * 3], 1), y) for v, y in x]
    confere("controle antes do alvo não enxerga o alvo", np.array_equal(A["C_antes"], d.preparar(q, NOMES)["C_antes"]))
    # ------------------------------------------------------------ cenários
    for c in ("motor", "olhos", "nada", "resto"):
        os.makedirs(f"{pasta}/{c}")
    with get_context("fork").Pool(4) as p:
        p.map(gerar, [(c, s) for c in ("motor", "olhos", "nada", "resto") for s in range(1, 9)], chunksize=1)
    B = a.carregar(f"{pasta}/resto")
    v = []
    for S in B[a.BASE].values():
        for k in (1, 2):
            n = a.simples(S[k]["C_antes"], S[k]["y"])
            v.append(100 * ((n[40:] > 0) == S[k]["y"][40:]).mean())
    m = a.controle(B, "C_antes").acc.mean()
    confere("resto da tentativa anterior, ordem em pares: a conta comum é enganada; a equilibrada, não", np.mean(v) > 58 and abs(m - 50) < 4, f"{np.mean(v):.0f} -> {m:.0f}")
    y, ant = g.integers(0, 2, 400), g.integers(0, 2, 400)
    q = a.equilibrada(np.where(ant == 1, -1.0, 1.0), np.where(g.random(400) < 0.8, 1 - ant, ant), ant, np.ones(400, bool))
    confere("adivinhar só pela anterior dá exatamente 50%", abs(q[0] - 50) < 1e-9 and abs(q[1] - 0.5) < 1e-9)
    t, para = a.integridade(f"{pasta}/motor")
    confere("integridade segue com dados bons; antes do alvo no acaso", not para, [l for l in t.split("\n") if "antes do alvo" in l][0])
    r = {c: a.relatorio(f"{pasta}/{c}") for c in ("motor", "olhos", "nada")}
    m = lambda c, o: r[c][1].query("teste_de == 40 and opcao == @o").acc.mean()
    confere("topografia nova por dia: só hoje acha o efeito", m("motor", a.SO_HOJE) > 65 and m("motor", "teto") >= m("motor", a.SO_HOJE) - 3, f"{m('motor', 'ontem'):.0f} -> {m('motor', a.SO_HOJE):.0f}")
    confere("sem efeito, tudo no acaso", all(abs(m("nada", o) - 50) < 6 for o in ("ontem", a.SO_HOJE, "hoje + ontem (40)", "teto")))
    B = {c: a.carregar(f"{pasta}/{c}") for c in ("motor", "olhos")}
    confere("controles: olhos só na testa, motor só nos motores", a.controle(B["olhos"], "C_testa").acc.mean() > 85 and abs(m("olhos", a.SO_HOJE) - 50) < 6 and abs(a.controle(B["motor"], "C_testa").acc.mean() - 50) < 6)
    v = pd = a.controle({a.BASE: {s: {k: {**q, "C_m": q["C"][:, 0]} for k, q in S.items()} for s, S in B["motor"][a.BASE].items()}}, "C_m").acc
    confere("a conta simples dá o mesmo que a da Fase 12", np.allclose(v, r["motor"][1].query("teste_de == 40 and opcao == @a.SO_HOJE").groupby("sujeito").acc.mean(), atol=1e-9))
    B = a.carregar(f"{pasta}/motor")
    n = {a.BASE: {s: {k: {**q, "anterior": np.zeros(len(q["y"]), int)} for k, q in S.items()} for s, S in B[a.BASE].items()}}
    confere("sessão sem as quatro combinações sai", len(a._D.__setitem__("a", (n,)) or a._controle((1, "C_antes", None))) == 0)
    confere("intervalo em dias sem mostrar datas", "mediana 7 (7 a 7)" in r["motor"][0] and "2017" not in r["motor"][0])
    confere("relatório completo", "T1" in r["motor"][0] and "parte de trás" in r["motor"][0] and "teto" in r["motor"][0])
    if "-v" in sys.argv:
        print(r["motor"][0])
    fim = f"{sum(s.startswith('OK') for s in linhas)} de {len(linhas)} testes passaram"
    print(fim)
    if len(sys.argv) > 2 and sys.argv[2] != "-v":
        open(sys.argv[2], "w", encoding="utf-8").write("\n".join(linhas) + f"\n{fim}\n")
    sys.exit(any(s.startswith("FALHA") for s in linhas))
