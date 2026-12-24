"""Testes da Fase 7 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase7.py <PASTA_NOVA> [<ARQUIVO_TXT>]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase7_ssvep as n7                                 # antes do numpy: fixa 1 thread
import fase7_dados as d7
import numpy as np
from multiprocessing import get_context
from sklearn.cross_decomposition import CCA

pasta, saida = sys.argv[1], []


def confere(nome, ok, extra=""):
    saida.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(saida[-1], flush=True)


def sintetico(s, d, base, ganho, tentativas, bloco=False):
    """Ruído rosa, alfa de 10 Hz, resposta à luz olhada nos canais occipitais (com fase sorteada) e luzes apagadas nos intervalos."""
    g = np.random.default_rng([s, d, base["fs"]])
    fs, nl, kal = base["fs"], len(base["luzes"]), base["intervalo"] is None
    y = g.permutation(np.repeat(np.arange(nl), tentativas // nl))
    if kal:
        y = np.r_[np.full(8, -1), y] if bloco else g.permutation(np.r_[np.full(8, -1), y])
    passo, dur = (7.0, 6.0) if kal else (10.5, 4.0)
    am = np.round((5 + passo * np.arange(len(y))) * fs).astype(int)
    n = am[-1] + 12 * fs
    t = np.arange(n) / fs
    nc = 6 if kal else 8
    rosa = np.fft.irfft(np.fft.rfft(g.normal(size=(nc, n))) / np.maximum(np.fft.rfftfreq(n, 1 / fs), 1) ** 0.5, n)
    x = 10 * rosa / rosa.std() + 4 * np.sin(2 * np.pi * 10 * t + g.uniform(0, 6)) * g.uniform(0.3, 1, (nc, 1))
    for a, k in zip(am, y):
        if k >= 0:
            q = slice(a, a + int(dur * fs))
            x[:6, q] += ganho * np.sin(2 * np.pi * base["luzes"][k] * t[q] + g.uniform(0, 6)) * np.linspace(1, 0.5, 6)[:, None]
    return x.astype(np.float32), am, y


def tarefa(a):
    nome, s, ganho = a
    os.makedirs(f"{pasta}/{nome}", exist_ok=True)
    for d in (1, 2):
        x, am, y = sintetico(s, d, d7.LEE, ganho, 40)
        f = f"{pasta}/{nome}/lee_s{s:02d}_d{d}.npz"
        np.savez(f, n=1, x0=x, am0=am, y0=y)
        d7._preparar((f, f"{pasta}/{nome}_n/lee_s{s:02d}_d{d}.npz", d7.LEE))
    r = dict(n=2)
    for i in (0, 1):
        r[f"x{i}"], r[f"am{i}"], r[f"y{i}"] = sintetico(s, 10 + i, d7.KAL, ganho, 24, bloco=i == 0)
    f = f"{pasta}/{nome}/kal_s{s:02d}.npz"
    np.savez(f, **r)
    d7._preparar((f, f"{pasta}/{nome}_n/kal_s{s:02d}.npz", d7.KAL))


if __name__ == "__main__":
    os.makedirs(pasta, exist_ok=False)
    # ------------------------------------------------------------ regra de ação, à mão
    um = lambda e, f, l, seg=5: tuple(int(v[0]) for v in n7.comandos(np.array([e]), np.array([f], float), l, seg))
    confere("confirma: 5 seguidas da mesma luz", um([1, 1, 2, 2, 2, 2, 2, 1, 1], [9] * 9, 1) == (1, 6, 2))
    confere("confirma: 4 não bastam", um([1, 1, 1, 1, 2, 2, 2, 2, 1], [9] * 9, 1) == (0, -1, -1))
    confere("confirma: força no limiar não passa", um([1] * 9, [1] * 9, 1) == (0, -1, -1))
    confere("direto: dois comandos em 2 s", um([0] * 9, [0] * 9, -np.inf, 1) == (2, 0, 0))
    z = np.array([[[3, 1, 0, 0.]], [[0, 1, 0, 3.]], [[2, 1.8, 0, 0]]])
    com = np.array([1, 1, 1, 0], bool)
    e, f = n7.decidir(z, com, "concorre")
    confere("concorre: a luz neutra que vence impede", e[:, 0].tolist() == [0, -1, 0] and np.allclose(f[:, 0], [2, 2, 0.2]))
    confere("limiar_confirma: ignora a luz neutra", n7.decidir(z, com, "limiar_confirma")[0][:, 0].tolist() == [0, 1, 0])
    g = np.random.default_rng(0)
    iguais = True
    for K in (9, 15):
        e, f = g.integers(-1, 2, (4000, K)), g.uniform(0, 3, (4000, K))
        e = np.where(g.random((4000, 1)) < 0.7, e[:, :1], e)
        for l in (0, 0.5, 1.0):
            iguais &= np.array_equal(n7.comandos(e, f, l)[0], (n7.pico(e, f) > l).astype(int))
    confere("pico da força equivale à máquina de estados", iguais)
    # ------------------------------------------------------------ sinal
    W = g.normal(size=(3, 6, 500)) + 0.5 * np.sin(2 * np.pi * 8.57 * np.arange(500) / 250 + 1)
    Y = np.stack([h(2 * np.pi * m * 8.57 * np.arange(500) / 250) for m in (1, 2) for h in (np.sin, np.cos)]).T
    ref = [np.corrcoef(*(v[:, 0] for v in CCA(1, tol=1e-12, max_iter=5000).fit_transform(w.T, Y)))[0, 1] for w in W]
    confere("CCA igual à do scikit-learn", np.allclose(d7.cca(W, [8.57], 250)[:, 0], ref, atol=1e-4))
    x = g.normal(size=(2, 9000))
    v = x.copy()
    v[:, 6000:] += 40
    confere("filtro: o futuro não muda o passado", np.array_equal(d7.filtrar(x, 1000)[:, :6000], d7.filtrar(v, 1000)[:, :6000]))
    n7.PESSOAS_LEE = n7.PESSOAS_KAL = range(1, 7)
    for k in ("com", "sem"):
        os.makedirs(f"{pasta}/{k}_n")
    with get_context("fork").Pool(4) as p:
        p.map(tarefa, [(k, s, a) for k, a in (("com", 6.0), ("sem", 0.0)) for s in range(1, 7)], chunksize=1)
    med = lambda T, v, c: n7.media(T).loc[v][c].mean()
    for k in ("com", "sem"):
        L = n7.rodar_lee(f"{pasta}/{k}_n", "seis", ["direto", "limiar_confirma", "concorre", "treinada"], 2)
        K = n7.rodar_kalunga(f"{pasta}/{k}_n", "seis", ["direto", "concorre"])
        if k == "com":
            confere("sinal forte: acerta e fica parado", all(med(L, v, "corretos") > 80 and med(L, v, "falsos_min") < 3 and med(L, v, "falsos_int") < 3 for v in ("limiar_confirma", "concorre", "treinada")),
                    str({v: [round(med(L, v, c), 1) for c in ("corretos", "falsos_min", "falsos_int")] for v in ("limiar_confirma", "concorre", "treinada")}))
            confere("sinal forte, Kalunga2016", med(K, "concorre", "corretos") > 80 and med(K, "concorre", "falsos_min") < 3, f"{med(K, 'concorre', 'corretos'):.0f}%")
            confere("direto: 60 falsos/min", med(L, "direto", "falsos_min") == 60 and med(K, "direto", "falsos_min") == 60)
        else:
            confere("sem sinal: 4 luzes no acaso", abs(med(L, "direto", "luzes4") - 25) < 7, f"{med(L, 'direto', 'luzes4'):.0f}%")
            confere("sem sinal: quase não age, sem acertar", med(L, "concorre", "corretos") < 5 and med(L, "treinada", "corretos") < 10)
    T = n7.rodar_lee(f"{pasta}/com_n", "testa", ["concorre"], 2)
    confere("canais da testa, sem resposta: acaso", abs(med(T, "concorre", "luzes4") - 25) < 7, f"{med(T, 'concorre', 'luzes4'):.0f}%")
    texto = n7.relatorio(f"{pasta}/com_n")[0]
    confere("relatório completo é gerado", "SUCESSO" in texto and "LIMIARES" in texto)
    # ------------------------------------------------------------ vazamento
    a = n7.rodar_lee(f"{pasta}/com_n", "seis", ["concorre", "treinada"], 2)
    q = f"{pasta}/com_n/lee_s03_d2.npz"
    orig = dict(np.load(q))
    np.savez(q, **{**orig, "T_seis": orig["T_seis"][::-1], "I_seis": orig["I_seis"][::-1], "y": orig["y"][::-1]})
    b = n7.rodar_lee(f"{pasta}/com_n", "seis", ["concorre", "treinada"], 2)
    np.savez(q, **orig)
    o = a.sujeito != 3
    confere("dia 2 de uma pessoa não muda limiar nenhum nem resultado das outras", np.array_equal(a.limiar, b.limiar) and np.array_equal(a.corretos[o], b.corretos[o]))
    q = f"{pasta}/com_n/lee_s03_d1.npz"
    orig = dict(np.load(q))
    np.savez(q, **{**orig, "T_seis": g.permutation(orig["T_seis"]), "I_seis": orig["I_seis"] * 0.5})
    b = n7.rodar_lee(f"{pasta}/com_n", "seis", ["concorre"], 2)
    np.savez(q, **orig)
    s3 = lambda T: T[(T.sujeito == 3) & (T.variante == "concorre")][["limiar", "corretos", "falsos_min"]].to_numpy()
    confere("concorre: o dia 1 da própria pessoa não entra no limiar nem na nota dela", np.array_equal(s3(a), s3(b)))
    x, am, y = sintetico(1, 2, d7.LEE, 6.0, 40)
    v = x.copy()
    v[:, am[20] + 3000:] = g.normal(size=v[:, am[20] + 3000:].shape) * 50
    A, B = (d7.correlacoes(d7.filtrar(w, 1000), am, d7.LEE["tentativa"], d7.LEE, range(6)) for w in (x, v))
    confere("sinal futuro trocado: janelas já encerradas idênticas", np.array_equal(A[:20], B[:20]) and np.array_equal(A[20, :5], B[20, :5]) and not np.allclose(A[20, 5:], B[20, 5:]))
    txt = "\n".join(saida) + f"\n{sum(s.startswith('OK') for s in saida)} de {len(saida)} testes passaram\n"
    print(txt.splitlines()[-1])
    if len(sys.argv) > 2:
        open(sys.argv[2], "w", encoding="utf-8").write(txt)
    sys.exit(any(s.startswith("FALHA") for s in saida))
