"""Testes da Fase 9 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase9.py <PASTA_NOVA> [<ARQUIVO_TXT>]"""
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase9_dias as a9                                  # antes do numpy: fixa 1 thread
import fase9_dados as d9
import numpy as np

pasta, linhas, IDS = sys.argv[1], [], (1, 2, 3, 4, 5, 23, 24)
CENARIOS = ("motor", "tras", "nada")


def confere(nome, ok, extra=""):
    linhas.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(linhas[-1], flush=True)


def ruido(g, c, n):
    k = np.maximum(np.fft.rfftfreq(n, 1e-3), 0.5) ** 0.5
    x = np.fft.irfft(np.fft.rfft(g.normal(size=(c + 1, n))) / k, n)
    x /= x.std(1, keepdims=True)
    return 8 * (0.9 * x[1:] + 0.4 * x[0])


def gerar(a):
    """Ritmo de 11 Hz que cai ao imaginar; a fonte fica na área motora ou atrás e vaza para a outra região. O ganho muda a cada dia."""
    cen, ses, s = a
    dono = 23 if s == 24 and ses == "pre" else s
    g = np.random.default_rng([dono, ("pre", "post", "follow").index(ses), CENARIOS.index(cen)])
    topo = np.random.default_rng([dono, 9]).uniform(0.7, 1.3, 13) * (1 + (0.4 * g.normal(size=13) if ses != "pre" else 0))
    ganho, r = {"pre": 1, "post": 2.5, "follow": 0.5}[ses], dict(n=4)
    perto, longe = np.r_[np.ones(7), 0.3 * np.ones(6)], np.r_[0.3 * np.ones(7), np.ones(6)]
    for i in range(4):
        y = g.permutation(np.repeat([0, 1], 10))
        am = 5000 + 13000 * np.arange(20)
        n = am[-1] + 12000
        t, amp = np.arange(n) / 1000, np.ones(n)
        for m, k in zip(am, y):
            amp[m + 250:m + 5000] -= 0.7 * k * (cen != "nada")
        x = ruido(g, 13, n) + 14 * np.outer(topo * (longe if cen == "tras" else perto), amp * np.sin(2 * np.pi * 11 * t + g.uniform(0, 6)))
        r.update({f"x{i}": (ganho * x[:7]).astype(np.float32), f"v{i}": np.concatenate([ganho * x[7:], ruido(g, 4, n)]).astype(np.float32), f"am{i}": am, f"y{i}": y})
    os.makedirs(f"{pasta}/{cen}", exist_ok=True)
    np.savez(f"{pasta}/{cen}/{ses}_s{s:02d}.npz", **r)
    d9._preparar((f"{pasta}/{cen}/{ses}_s{s:02d}.npz", f"{pasta}/{cen}_c/{ses}_s{s:02d}.npz"))


if __name__ == "__main__":
    os.makedirs(pasta)
    g = np.random.default_rng(1)
    nomes = [f"c{i}" for i in range(64)]
    for i, c in enumerate(d9.MOTOR + d9.OCCIP + d9.OLHOS):
        nomes[3 * i] = c
    b = g.normal(size=(64, 500)).astype("<f4")
    b.T.tofile(f"{pasta}/a.eeg")
    x, v = d9.ler_original(f"{pasta}/a.eeg", nomes)
    confere("leitor do arquivo original: canais e escala", np.allclose(x, b[[3 * i for i in range(7)]] * 0.1) and np.allclose(v, b[[3 * i for i in range(7, 17)]] * 0.1))
    with open(f"{pasta}/e.tsv", "w") as f:
        f.write("onset\tduration\ttrial_type\tvalue\tsample\n" + "".join(f"0\t0\t{q}\t{q}\t{k * 10}\n" for k, q in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])))
    am, y = d9.ler_eventos(f"{pasta}/e.tsv")
    confere("eventos: 3 é imaginar, 9 é repouso", list(am) == [20, 80] and list(y) == [1, 0])
    for c in CENARIOS:
        os.makedirs(f"{pasta}/{c}_c")
    with get_context("fork").Pool(4) as p:
        p.map(gerar, [(c, ses, s) for c in CENARIOS for ses in ("pre", "post", "follow") for s in IDS], chunksize=1)
    D, S = {}, None
    for c in CENARIOS:
        D[c], S = a9.carregar(f"{pasta}/{c}_c")
    confere("23 e 24 fora dos testes", S == [1, 2, 3, 4, 5])
    m = lambda c, **k: a9.por_pessoa(a9.rodar(D[c], S, **k)).acc.mean()
    R = {(c, q): m(c, sinal=q) for c in CENARIOS for q in ("motor", "motor_sem_tras", "tras_sem_motor")}
    txt = str({f"{c}/{q}": round(float(v)) for (c, q), v in R.items()})
    confere("outro dia, com ganho e topografia diferentes: efeito achado; sem efeito, acaso", R["motor", "motor"] > 80 and abs(R["nada", "motor"] - 50) < 8, txt)
    confere("T4 acerta de que lado está a fonte", R["motor", "motor_sem_tras"] > R["motor", "tras_sem_motor"] + 5 and R["tras", "motor_sem_tras"] < R["tras", "tras_sem_motor"] - 5)
    confere("fonte atrás: o que sobra na motora passa de 50%, por isso o T4 usa a diferença", R["tras", "motor_sem_tras"] > 52, f"{R['tras', 'motor_sem_tras']:.0f}")
    confere("ganho diferente: sem atualizar o alinhamento, o acerto cai", m("motor", opcao="nada") < R["motor", "motor"] - 5, f"{m('motor', opcao='nada'):.0f} x {R['motor', 'motor']:.0f}")
    confere("antes da pista: acaso", abs(m("motor", treino=a9.ANTES, janelas=a9.ANTES) - 50) < 8)
    # ------------------------------------------------------------ vazamento
    P, d = D["motor"]["pre"], D["motor"]["post"][1]
    F = [a9.fonte(P[o], "motor") for o in (2, 3, 4)]
    for op, peso in (("atualiza", None), ("atualiza", 1), ("recalibra", None), ("so_hoje", None), ("nada", None)):
        f = lambda q, **k: a9.outro_dia(P[1], q, F, "motor", op, peso, **k)[0]
        ref, teste = a9.outro_dia(P[1], d, F, "motor", op, peso)
        y = d["y"].copy()
        y[teste] = 1 - y[teste]
        j, e = 45, {k: v.copy() for k, v in d.items()}
        e["C_motor"][j + 1:], e["G_motor"][d["antes"][j]:] = e["C_motor"][j + 1:][::-1] * 3, e["G_motor"][d["antes"][j]:] * 5
        n, usa = f(e), op in ("recalibra", "so_hoje")
        w = d["y"].copy()
        w[~teste] = 1 - w[~teste]
        confere(f"{op}, peso {peso}: rótulos do teste e futuro não entram", np.array_equal(f(d, y_novo=y)[teste], ref[teste]) and np.array_equal(n[20:j + 1], ref[20:j + 1])
                and not np.allclose(n[j + 1:], ref[j + 1:]) and teste.sum() == 60)
        confere(f"{op}, peso {peso}: rótulos da primeira gravação do dia {'entram' if usa else 'não entram'}", np.array_equal(f(d, y_novo=w)[teste], ref[teste]) != usa)
    # ------------------------------------------------------------ integridade e relatório
    q = lambda c: {ses: f"{pasta}/{c}/{ses}_s??.npz" for ses in ("pre", "post", "follow")}
    pares, _ = a9.copias(q("motor"))
    confere("só a cópia plantada é achada", {(a[1], b[1]) for a, b, _ in pares} == {(23, 24)} and len(pares) == 4)
    t, para, fora = a9.integridade(q("motor"), f"{pasta}/motor_c")
    confere("integridade segue com dados bons", not para and fora == [], t.split("\n")[-3])
    t, T = a9.relatorio(f"{pasta}/motor_c")
    confere("relatório completo", "T4" in t and T.variante.nunique() == 12 and len(T) == 120)
    if "-v" in sys.argv:
        print(t)
    fim = f"{sum(s.startswith('OK') for s in linhas)} de {len(linhas)} testes passaram"
    print(fim)
    if len(sys.argv) > 2 and sys.argv[2] != "-v":
        open(sys.argv[2], "w", encoding="utf-8").write("\n".join(linhas) + f"\n{fim}\n")
