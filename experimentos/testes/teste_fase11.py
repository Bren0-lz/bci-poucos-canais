"""Testes da Fase 11 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase11.py <PASTA_NOVA> [<ARQUIVO_TXT>]"""
import io
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase11_sinal as a                                 # antes do numpy: fixa 1 thread
import fase11_dados as d
import numpy as np
from scipy.io import savemat
from scipy.signal import butter, sosfilt

pasta, linhas = sys.argv[1], []


def confere(nome, ok, extra=""):
    linhas.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(linhas[-1], flush=True)


def ruido(g, c, n):
    k = np.maximum(np.fft.rfftfreq(n, 1 / 250), 0.5) ** 0.5
    x = np.fft.irfft(np.fft.rfft(g.normal(size=(c + 1, n))) / k, n)
    return 8 * (0.9 * x[1:] + 0.4 * x[:1]) / x.std()


def gerar(q):
    """mu: ritmo de 11 Hz que cai na imaginação. duplo: 11 Hz cai e 22 Hz sobe, na mesma medida, em 8-30 Hz.
    lateral: a fonte só aparece em C5/C1. pausa: entre tentativas há movimento forte, com outra topografia, que muda a cada dia. nada: sem efeito."""
    cen, base, s = q
    S = {}
    for ses in range(3):
        g = np.random.default_rng([s, ses, ["mu", "duplo", "lateral", "pausa", "nada"].index(cen), len(base)])
        topo, G, nt = np.random.default_rng([s, 7]).uniform(0.6, 1.4, 16), [], 0
        topo[7:] *= 0.3
        if cen == "lateral":
            topo[:7], topo[7:9], topo[9:] = 0.02, 1.2, 0.02
        for _ in range(3):
            t0 = 500 + 3500 * np.arange(20)
            tm, n = t0 + 1500, 500 + 3500 * 20 + 1000
            t, amp, x = np.arange(n) / 250, np.ones(n), ruido(g, 16, n)
            for m in tm:
                amp[m + 60:m + 1250] -= dict(nada=0, pausa=0.15).get(cen, 0.45)
            s1 = np.sin(2 * np.pi * 11 * t + g.uniform(0, 6))
            if cen == "duplo":
                sos = butter(4, (8, 30), "bandpass", fs=250, output="sos")
                y = amp * s1 + (1.55 - amp) * np.sin(2 * np.pi * 22 * t)
                x += 9 * np.outer(topo, y) / sosfilt(sos, y).std() * 0.7
            else:
                x += 9 * np.outer(topo, amp * s1)
            if cen == "pausa":
                v = 14 * g.normal(size=16)               # movimento nas pausas, com topografia própria de cada dia
                for m in tm:
                    k = min(950, n - m - 1300)
                    x[:, m + 1300:m + 1300 + k] += np.outer(v, g.normal(size=k))
            G.append((x * [1, 2.5, 0.5][ses], d.pares(t0, tm, 250, 3.0, 1.0, nt)))
            nt += 20
        S[ses] = d.montar(G, 250, d.CANAIS)
    d.gravar(f"{pasta}/{cen}/{base}_s{s:02d}.npz", S, d.CANAIS)


if __name__ == "__main__":
    os.makedirs(pasta)
    g = np.random.default_rng(0)
    # ------------------------------------------------------------ leitores das bases novas
    ordem = ["FC3", "FC4", "C5", "C3", "C1", "Cz", "C2", "C4", "C6", "CP3", "CP4"]
    x, b = g.normal(size=(11, 4352, 5)), io.BytesIO()
    savemat(b, dict(EEGdata=x, EEGdatalabel=np.array([[1, 2, 2, 1, 2]])))
    y, l = d.ler_hs(b.getvalue())
    confere("HS-Stroke: tentativas, canais e rótulos", y.shape == (5, 11, 4352) and np.array_equal(y[3, d.ONZE.index("Cz")], x[ordem.index("Cz"), :, 3]) and list(l) == [1, 2, 2, 1, 2])
    e = d.exemplos_mao([(30.0, 5.0, 34.6), (50.0, 44.9, 55.0), (70.0, 60.0, 73.0), (90.0, 80.0, None), (200.0, 90.0, 206.0)], 203)
    confere("mão afetada: repouso antes do aviso, imaginação antes do robô, casos curtos fora", [q[3] for q in e] == [0, 0, 3, 3] and e[0][:3] == (6250, 6250, 0) and e[1][:3] == (7750, 7500, 1), str(e))
    confere("espelho troca os lados", [d.DOZE[i] for i in d.espelho(d.DOZE)] == ["FC4", "FC3", "C4", "Cz", "C3", "CP4", "CP3", "F4", "F3", "P4", "P3", "FCz"])
    z = g.normal(size=(16, 250 * 60))
    w = z.copy()
    w[:, 250 * 40:] += 30
    w[12, 250 * 45:] = 3
    ex = [(250 * k, 250 * k, k % 2, k) for k in range(5, 55, 5)]
    A, C = d.montar([(z, ex)], 250, d.CANAIS), d.montar([(w, ex)], 250, d.CANAIS)
    q = np.array([e[0] for e in ex]) <= 250 * 37
    confere("covariâncias: o futuro não muda o passado; canal parado é marcado", np.array_equal(A["C"][q], C["C"][q]) and C["bom"][:, 12].sum() < A["bom"][:, 12].sum() and C["bom"][:, :7].all())
    # ------------------------------------------------------------ cada mudança ajuda onde deveria
    T = [(c, b, s) for c, b in (("mu", "liu"), ("duplo", "liu"), ("lateral", "liu"), ("pausa", "liu"), ("nada", "liu")) for s in range(1, 7)]
    for c in dict.fromkeys(t[0] for t in T):
        os.makedirs(f"{pasta}/{c}")
    with get_context("fork").Pool(4) as p:
        p.map(gerar, T, chunksize=1)
    B = {c: a.carregar(f"{pasta}/{c}", ("liu",)) for c in dict.fromkeys(t[0] for t in T)}
    m = lambda c, n=80, **k: a.medias(a.rodar(B[c], {**a.PARTIDA, **k}, n)).mean()
    r = {c: m(c) for c in B}
    confere("ponto de partida: acha o efeito; sem efeito, acaso", r["mu"] > 80 and abs(r["nada"] - 50) < 6, str({k: round(v) for k, v in r.items()}))
    for nome, cen, k in (("banco de faixas", "duplo", dict(faixas="banco")), ("mais eletrodos", "lateral", dict(canais="11")), ("recentrar o corte", "pausa", dict(corte="recentrado"))):
        v = m(cen, **k)
        confere(f"{nome} ajuda no caso feito para ele", v > r[cen] + 5, f"{r[cen]:.0f} -> {v:.0f}")
    confere("alinhar só com a tarefa funciona, com o corte recentrado", m("pausa", alinhamento="tarefa", corte="recentrado") > 90)
    n, ok = g.normal(size=50), g.random(50) > 0.1
    n2 = n.copy()
    n2[30:] += 5
    confere("recentrar: média só dos anteriores válidos; o futuro não entra", np.allclose(a.recentrar(n, ok)[45], n[45] - n[:45][ok[:45]][-20:].mean()) and np.array_equal(a.recentrar(n, ok)[:30], a.recentrar(n2, ok)[:30]))
    v = {k: m("pausa", **k_) for k, k_ in (("sem", {}), ("com", dict(escala=True)))}
    confere("escala do dia conserta a mudança de ganho", v["com"] > v["sem"] + 5, f"{v['sem']:.0f} -> {v['com']:.0f}")
    X, R0 = np.stack([np.cov(g.normal(size=(7, 50))) for _ in range(40)]), np.cov(g.normal(size=(7, 50)))
    ref = a.correr(X, np.arange(41), R0, True)
    confere("escala do dia: não depende da amplitude da calibração, nem do futuro", np.allclose(ref[1:], a.correr(X, np.arange(41), R0 * 1e4, True)[1:]) and np.array_equal(
        ref[:21], a.correr(np.concatenate([X[:20], X[20:] * 9]), np.arange(41), R0, True)[:21]))
    confere("fixo perde quando o ganho muda de dia", m("mu", alinhamento="fixo") < r["mu"] - 5)
    v = [m("nada", **k) for k in (dict(faixas="banco"), dict(canais="16"), dict(classificador="tangente"), dict(faixas="banco", canais="16", classificador="tangente", alinhamento="tarefa", corte="recentrado"))]
    confere("sem efeito, nenhuma variante sai do acaso", max(abs(q - 50) for q in v) < 6, str([round(q, 1) for q in v]))
    confere("espaço tangente acha o efeito; sem calibração também", m("mu", classificador="tangente") > 80 and m("mu", 0) > 80)
    # ------------------------------------------------------------ vazamento
    S = B["duplo"]["liu"]
    a._D["a"] = (B["duplo"],)
    guarda = S[1]
    for alin, corte in (("atualiza", "recentrado"), ("tarefa", "zero"), ("fixo", "zero")):
        cfg = {**a.PARTIDA, "faixas": "banco", "alinhamento": alin, "corte": corte}
        ref = a.pessoa(("liu", 1, cfg, 80, None))
        S[1] = {k: ({**v, "y": 1 - v["y"]} if k else v) for k, v in guarda.items()}
        inv = a.pessoa(("liu", 1, cfg, 80, None))
        z = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in guarda[0].items()}
        z["C"][82:], z["G"][z["antes"][81] + 5:], z["y"][82:] = z["C"][82:][::-1] * 3, z["G"][z["antes"][81] + 5:] * 9, 1 - z["y"][82:]
        S[1] = {**guarda, 0: z}
        cor = a.pessoa(("liu", 1, cfg, 80, None))
        S[1] = guarda
        confere(f"{alin}: rótulos do teste só mudam a conta; o resto da calibração não entra", all(p["n"] - p["acertos"] == q["acertos"] for p, q in zip(inv, ref)) and [q["acertos"] for q in cor] == [q["acertos"] for q in ref])
        D, R0 = a.Dia(guarda[1], d.CANAIS[:7], [0]), a.Dia(guarda[0], d.CANAIS[:7], [0]).base(alin)
        R = np.array(D.referencias(alin, R0))
        D.C[60:], D.G[D.antes[60]:] = D.C[60:] * 5, D.G[D.antes[60]:] * 5
        Q = D.referencias(alin, R0)
        confere(f"{alin}: o futuro não muda a referência passada", np.array_equal(R[:61], Q[:61]) and (alin == "fixo" or not np.allclose(R[70:], Q[70:])))
    confere("20 primeiras tentativas fora da conta", all(q["n"] == 80 for q in ref))
    # ------------------------------------------------------------ Parte 2, com bases sintéticas de 11 e 12 canais
    os.makedirs(f"{pasta}/novas")
    for b, canais in (("hs", d.ONZE), ("mao", d.DOZE)):
        for s in range(1, 7):
            S = {k: {c: v for c, v in q.items() if c != "nomes"} for k, q in B["duplo"]["liu"][s].items()}
            i = [d.CANAIS.index(c) for c in canais]
            for k, q in S.items():
                w = np.random.default_rng([s, k, len(b)])
                q["C"], q["G"], q["bom"] = q["C"][..., i, :][..., i] * w.uniform(0.9, 1.1), q["G"][..., i, :][..., i], q["bom"][:, i].copy()
                q["amostra"] = w.normal(size=q["amostra"].shape).astype(np.float32)
                if b == "hs":
                    q["lado"] = np.repeat(w.integers(0, 2, len(q["y"]) // 2), 2)
                elif s == 3 and k == 1:
                    q["bom"][:, canais.index("F4")] = False
            d.gravar(f"{pasta}/novas/{b}_s{s:02d}.npz", S, canais)
    t, para = a.integridade(f"{pasta}/novas")
    confere("integridade segue; canal parado em uma sessão é listado", not para and "mao 3: canais ruins ['F4']" in t, t.strip().split("\n")[-1])
    N = a.abrir_novas(f"{pasta}/novas")
    N["hs"][5][2]["amostra"] = N["hs"][2][1]["amostra"].copy()
    confere("cópia plantada entre pessoas é achada", a.copias(N)[1] == [("hs", 2), ("hs", 5)])
    t, T = a.relatorio(f"{pasta}/novas")
    confere("relatório completo; lado sorteado fica no acaso", T.variante.nunique() == 13 and "esquerda x direita, escolhido" in t and all(abs(float(l.split(": ")[1].split(" ")[0]) - 50) < 10 for l in t.split("\n") if "esquerda x direita" in l))
    if "-v" in sys.argv:
        print(t)
    fim = f"{sum(s.startswith('OK') for s in linhas)} de {len(linhas)} testes passaram"
    print(fim)
    if len(sys.argv) > 2 and sys.argv[2] != "-v":
        open(sys.argv[2], "w", encoding="utf-8").write("\n".join(linhas) + f"\n{fim}\n")
