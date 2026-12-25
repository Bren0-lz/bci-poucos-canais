"""Testes da Fase 10 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase10.py <PASTA_NOVA> [<ARQUIVO_TXT>]"""
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase10_curva as a10                               # antes do numpy: fixa 1 thread
import fase10_dados as d10
import numpy as np
from scipy.io import savemat

pasta, linhas = sys.argv[1], []


def confere(nome, ok, extra=""):
    linhas.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(linhas[-1], flush=True)


def ruido(g, c, n, fs):
    k = np.maximum(np.fft.rfftfreq(n, 1 / fs), 0.5) ** 0.5
    x = np.fft.irfft(np.fft.rfft(g.normal(size=(c + 1, n))) / k, n)
    return 8 * (0.9 * x[1:] + 0.4 * x[:1]) / x.std()


def gerar(a):
    """Ritmo de 11 Hz que cai na imaginação. forte=0: nada muda. Ganho diferente em cada sessão."""
    cen, forte, base, s, nses = a
    fs, rep, ima, tot = (256, 0, 4, 19) if base == "rehand" else (250, 0, 8, 16)
    r = {}
    for ses in range(nses + 1):
        g = np.random.default_rng([s, ses, base == "rehand", int(forte * 100)])
        topo, G = np.random.default_rng([s, 7]).uniform(0.6, 1.4, 7), []
        for _ in range(4):
            t0 = (2 + tot * np.arange(20)) * fs
            tm = t0 + ima * fs
            n = t0[-1] + (tot + 3) * fs
            amp = np.ones(n)
            for m in tm:
                amp[m + fs // 4:m + 5 * fs] -= forte
            x = ruido(g, 7, n, fs) + 10 * np.outer(topo, amp * np.sin(2 * np.pi * 11 * np.arange(n) / fs + g.uniform(0, 6)))
            G.append((x * [1, 3, 0.4, 1.7][ses % 4], t0, tm, g.integers(0, 2, (20, 2)).astype(float) if base == "rehand" and ses else None))
        r.update({f"{ses}/{k}": v for k, v in d10.montar(G, fs, base, s % 2 == 0).items()})
    np.savez(f"{pasta}/{cen}/{base}_s{s:02d}.npz", **r)


if __name__ == "__main__":
    os.makedirs(pasta)
    g = np.random.default_rng(0)
    # ------------------------------------------------------------ leitores
    n, x = 256 * 19 * 3, None
    x = g.normal(size=(16, 256 * 57)).round(5)
    per = [("Rs", 4), ("MI", 5), ("Rl", 5), ("Rn", 5)]
    rot = [f"T{t}_{p}_L" for t in (1, 2, 3) for p, q in per for _ in range(q * 256)]
    marca, robo = [""] * len(rot), [""] * len(rot)
    for t in range(3):
        for k in range(1, 9):
            robo[t * 19 * 256 + k * 256] = str(int(k in (5, 8)))
    junta = lambda L: ",".join(L)
    texto = "\n".join([junta(rot), junta(marca), junta(robo)] + [junta(map(str, l)) for l in x]) + "\n"
    y, t0, tm, rb, mao = d10.ler_csv(texto.encode())
    confere("CSV do ReHand: canais, tempos, robô e mão", np.array_equal(y, x[[1, 10, 3, 8, 12, 5, 14]]) and list(t0) == [0, 4864, 9728] and np.all(tm - t0 == 1024) and np.all(rb == [1, 0]) and mao == "L")
    y, *_, rb, _ = d10.ler_csv("\n".join(texto.split("\n")[:2] + texto.split("\n")[3:]).encode())
    confere("CSV da sessão 0, sem a linha do robô", np.array_equal(y[0], x[1]) and rb is None)
    nomes = ["Fpz", "FC3", "FC4", "C3", "CZ", "C4", "CP3", "CP4", "O1"]
    z = g.normal(size=(9, 250 * 40)).astype(np.float32)
    z.T.tofile(f"{pasta}/t.fdt")
    ev = [(1, 1), (3, 2001), (1, 3501), (2, 5501), (1, 7001), (1, 7501), (2, 9501)]
    savemat(f"{pasta}/t.set", dict(EEG=dict(setname="t", nbchan=9, trials=1, pnts=z.shape[1], srate=250.0, xmin=0.0, xmax=z.shape[1] / 250, data="t.fdt", datfile="t.fdt", icawinv=[], icaweights=[], icasphere=[],
                                            chanlocs=np.array([(c,) for c in nomes], dtype=[("labels", object)]), epoch=[], ref="common",
                                            event=np.array([(float(a), float(l), 0.0) for a, l in ev], dtype=[("type", object), ("latency", object), ("duration", object)]))), appendmat=False)
    y, t0, tm, _ = d10.ler_set(f"{pasta}/t.set")
    confere("arquivo .set: canais, escala e pares repouso-imaginação", np.allclose(y, z[1:8], atol=1e-3) and list(t0) == [0, 3500, 7500] and list(tm) == [2000, 5500, 9500])
    # ------------------------------------------------------------ efeito conhecido
    for c in ("forte", "fraco", "nada"):
        os.makedirs(f"{pasta}/{c}")
    with get_context("fork").Pool(4) as p:
        p.map(gerar, [(c, f, b, s, 3 if b == "rehand" else 2) for c, f in (("forte", 0.6), ("fraco", 0.22), ("nada", 0)) for b in ("rehand", "sexto") for s in range(1, 7)], chunksize=1)
    B = {c: {b: a10.abrir_nova(f"{pasta}/{c}", b) for b in ("rehand", "sexto")} for c in ("forte", "fraco", "nada")}
    m = {c: {k: v.mean() for k, v in a10.medias(a10.rodar_nova(B[c], [(80, None, False), (80, None, True), (10, None, False), (10, 4, False), (0, 1, False)])).items()} for c in B}
    confere("efeito forte é achado; sem efeito, acaso", m["forte"][80, "None", False] > 90 and all(abs(v - 50) < 4 for v in m["nada"].values()), str({k: round(v, 1) for k, v in m["nada"].items()}))
    confere("sem atualizar o alinhamento, o ganho diferente derruba o acerto", m["forte"][80, "None", True] < m["forte"][80, "None", False] - 10)
    confere("efeito fraco: mais calibração ajuda, e os outros ajudam quando há pouca", m["fraco"][80, "None", False] > m["fraco"][10, "None", False] + 2 and m["fraco"][10, "4", False] > m["fraco"][10, "None", False] + 2,
            str({k[:2]: round(v, 1) for k, v in m["fraco"].items()}))
    # ------------------------------------------------------------ vazamento
    S = B["fraco"]["rehand"]
    a10._D["a"] = (B["fraco"],)
    plano = [(10, 4, False), (40, 16, False), (80, None, False)]
    ref = [q["acertos"] for q in a10._nova(("rehand", 1, plano, None))]
    guarda = S[1]
    c0 = {k: v.copy() for k, v in guarda[0].items()}
    c0["C_motor"][80:], c0["y"][80:] = c0["C_motor"][80:][::-1] * 2, 1 - c0["y"][80:]
    c0["G_motor"][c0["antes"][79] + 3:] *= 9
    S[1] = {**guarda, 0: c0}
    confere("o que vem depois da calibração curta não entra", [q["acertos"] for q in a10._nova(("rehand", 1, plano, None))] == ref)
    S[1] = {k: ({**d, "y": 1 - d["y"]} if k else d) for k, d in guarda.items()}
    inv = a10._nova(("rehand", 1, plano, None))
    confere("rótulos das sessões de teste só mudam a conta", [q["n"] - q["acertos"] for q in inv] == ref)
    S[1] = {k: ({**d, "C_motor": np.concatenate([d["C_motor"][:41], d["C_motor"][41:] * 0 + np.eye(7)])} if k else d) for k, d in guarda.items()}
    confere("só pontua depois das 20 primeiras tentativas de cada sessão", all(q["n"] == 120 for q in inv))
    S[1] = guarda
    d = guarda[2]
    R0 = a10.referencia_dia1(guarda[0]["G_motor"])[0]
    G = d["G_motor"].copy()
    G[d["antes"][60]:] *= 7
    R = a10.referencias(d["G_motor"], d["antes"], R0)
    confere("alinhamento: o futuro não muda o passado", np.array_equal(R[:61], a10.referencias(G, d["antes"], R0)[:61]))
    e = a10.montar_espelho = d10.montar([(g.normal(size=(7, 256 * 60)), np.array([512]), np.array([1536]), None)], 256, "rehand", False)
    confere("espelho troca os lados e mantém Cz", d10.ESPELHO[3] == 3 and sorted(d10.ESPELHO) == list(range(7)) and [d10.MOTOR[i] for i in d10.ESPELHO] == ["FC4", "FC3", "C4", "Cz", "C3", "CP4", "CP3"])
    # ------------------------------------------------------------ integridade e relatório
    t, para = a10.integridade(f"{pasta}/fraco")
    confere("integridade segue com dados bons", not para, t.strip().split("\n")[-1])
    B["fraco"]["sexto"][6][1]["amostra"] = B["fraco"]["sexto"][2][2]["amostra"].copy()
    confere("cópia plantada entre pessoas é achada", a10.copias_novas(B["fraco"])[1] == [("sexto", 2), ("sexto", 6)])
    t, T = a10.relatorio(f"{pasta}/fraco")
    confere("relatório completo", "T3" in t and "controle do tempo" in t and "semana" in t)
    if "-v" in sys.argv:
        print(t)
    fim = f"{sum(s.startswith('OK') for s in linhas)} de {len(linhas)} testes passaram"
    print(fim)
    if len(sys.argv) > 2 and sys.argv[2] != "-v":
        open(sys.argv[2], "w", encoding="utf-8").write("\n".join(linhas) + f"\n{fim}\n")
