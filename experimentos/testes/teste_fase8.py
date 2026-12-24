"""Testes da Fase 8 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase8.py <PASTA_NOVA> <DADOS_LEE_7> [<ARQUIVO_TXT>]"""
import glob
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase8_avc as a8                                   # antes do numpy: fixa 1 thread
import fase8_dados as d8
import numpy as np

pasta, lee, saida = sys.argv[1], sys.argv[2], []
IDS = dict(marcha=range(1, 7), mao=(1, 2, 3, 4, 11, 47, 5, 15, 49), hefmi=(1, 2, 3, 18, 19, 20))
COPIA = {5: 4, 15: 11, 49: 47}


def confere(nome, ok, extra=""):
    saida.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(saida[-1], flush=True)


def ruido(g, c, n, fs):
    """Ruído 1/f, com parte comum entre canais."""
    k = np.maximum(np.fft.rfftfreq(n, 1 / fs), 0.5) ** 0.5
    x = np.fft.irfft(np.fft.rfft(g.normal(size=(c + 1, n))) / k, n)
    x /= x.std(1, keepdims=True)
    return 8 * (0.8 * x[1:] + 0.6 * x[0])


def gerar(a):
    """efeito: 'motor' (ritmo de 11 Hz cai em C3/C4), 'olhos' (só o olho se mexe) ou 'nada'."""
    cen, nome, s = a
    b, fs = d8.BASES[nome], d8.BASES[nome]["fs"]
    g = np.random.default_rng([COPIA.get(s, s) if nome == "mao" else s, ["marcha", "mao", "hefmi"].index(nome)])
    passo, nr, nt = dict(marcha=(13, 4, 20), mao=(8, 1, 40), hefmi=(20, 2, 30))[nome]
    r = dict(n=nr)
    for i in range(nr):
        y = g.permutation(np.repeat([0, 1], nt // 2)) if nome == "marcha" else np.arange(nt) % 2
        am = np.round((5 + passo * np.arange(nt)) * fs).astype(int)
        n = am[-1] + 12 * fs
        t = np.arange(n) / fs
        x, amp, olho = ruido(g, 7, n, fs), np.ones((2, n)), np.zeros(n)
        for m, k in zip(am, y):
            q = slice(m + fs // 4, m + int(b["tarefa"] * fs))
            if cen == "motor":
                if nome == "marcha":
                    amp[:, q] -= 0.7 * k
                else:
                    amp[1 - k, q] -= 0.7                 # lado oposto à mão
            if cen == "olhos" and k:
                olho[q] = 40 * np.sin(2 * np.pi * 1.5 * t[q])
        for j, c in enumerate((2, 4)):                   # C3 e C4
            x[c] += 12 * amp[j] * np.sin(2 * np.pi * 11 * t + g.uniform(0, 6))
        r.update({f"x{i}": x.astype(np.float32), f"am{i}": am, f"y{i}": y})
        if nome == "marcha":
            v = ruido(g, 10, n, fs)
            v[6] += olho
            r[f"v{i}"] = v.astype(np.float32)
            f = np.zeros((len(d8.CENTRAIS), n))
            f[:] = d8.filtrar(ruido(g, len(d8.CENTRAIS), n, fs), 8, 30, fs)
            f[[d8.CENTRAIS.index(c) for c in d8.MOTOR]] = d8.filtrar(x, 8, 30, fs)
            r[f"m{i}"] = np.stack([d8.covs(f, am + round(k * fs), 2.5, fs, 4) for k in (0, 2.5)], 1)
    os.makedirs(f"{pasta}/{cen}", exist_ok=True)
    arq = f"{pasta}/{cen}/{nome}_s{s:02d}.npz"
    np.savez(arq, **r)
    os.makedirs(f"{pasta}/{cen}_c", exist_ok=True)
    d8._preparar((arq, f"{pasta}/{cen}_c/{nome}_s{s:02d}.npz", nome))


if __name__ == "__main__":
    os.makedirs(pasta, exist_ok=False)
    x = np.random.default_rng(0).normal(size=(7, 20000))
    z = x.copy()
    z[:, 12000:] += 50
    confere("filtro: o futuro não muda o passado", np.array_equal(d8.filtrar(x, 8, 30, 1000)[:, :12000], d8.filtrar(z, 8, 30, 1000)[:, :12000]))
    confere("mínimo para superar o acaso", [a8.minimo_acaso(n) for n in (40, 60)] == [26, 37])
    with get_context("fork").Pool(4) as p:
        p.map(gerar, [("motor", n, s) for n in IDS for s in IDS[n]] + [(c, "marcha", s) for c in ("olhos", "nada") for s in IDS["marcha"]], chunksize=1)
    D = {c: a8.abrir(f"{pasta}/{c}_c", "marcha") for c in ("motor", "olhos", "nada")}
    H = a8.abrir(f"{pasta}/motor_c", "mao")
    m = {c: a8.rodar(D[c], "marcha").acc.mean() for c in D}
    confere("efeito motor é detectado; sem efeito, acaso", m["motor"] > 85 and abs(m["nada"] - 50) < 8, str({k: round(v, 1) for k, v in m.items()}))
    v = {c: a8.rodar(D[c], "marcha", sinal="visual").acc.mean() for c in ("motor", "olhos")}
    confere("sinal só nos olhos: aparece no controle visual e não no motor", v["olhos"] > 85 and abs(m["olhos"] - 50) < 8 and abs(v["motor"] - 50) < 8, str({k: round(x, 1) for k, x in v.items()}))
    confere("janela antes da pista: acaso", abs(a8.rodar(D["motor"], "marcha", treino=a8.ANTES, janelas=a8.ANTES).acc.mean() - 50) < 8)
    confere("esquerda x direita sem calibrar", a8.rodar(H, "mao").acc.mean() > 85, f"{a8.rodar(H, 'mao').acc.mean():.1f}")
    confere("cópias conhecidas ficam fora", sorted(H) == [1, 2, 3, 4, 11, 47])
    p, _ = a8.copias(f"{pasta}/motor", "mao")
    confere("cópias plantadas são achadas, e só elas", sorted((a[0], b[0]) for a, b, _ in p) == [(4, 5), (11, 15), (47, 49)] and a8.copias(f"{pasta}/motor", "marcha")[0] == [], str(p))
    g = np.random.default_rng(3)
    # -------------------------------------------------------- vazamento
    d = D["motor"][1]
    F = [a8.como_fonte(D["motor"][o], "motor", a8.TREINO["marcha"], False) for o in range(2, 7)]
    ref, teste = a8.notas(d, F, "marcha")
    e = {k: q.copy() for k, q in d.items()}
    e["y"][d["gravacao"] > 0] = 1 - e["y"][d["gravacao"] > 0]
    confere("rótulos do teste não mudam nada", np.array_equal(a8.notas(e, F, "marcha")[0][teste], ref[teste]))
    e = {k: q.copy() for k, q in d.items()}
    j = 50                                               # troca tudo depois do começo da tentativa 50
    e["C_motor"][j + 1:] = e["C_motor"][j + 1:][::-1] * 3
    e["G_motor"][d["antes"][j]:] *= 5
    n = a8.notas(e, F, "marcha")[0]
    confere("futuro trocado: decisões até a tentativa 50 idênticas; as seguintes mudam", np.array_equal(n[20:j + 1], ref[20:j + 1]) and not np.allclose(n[j + 1:], ref[j + 1:]))
    e = H[1]
    F = [a8.como_fonte(H[o], "motor", a8.TREINO["mao"], True, zero=True) for o in H if o != 1]
    ref = a8.notas(e, F, "mao")[0]
    k = {q: v.copy() for q, v in e.items()}
    k["y"][:] = 0
    k["G_motor"][e["antes"][20]:] = k["G_motor"][e["antes"][20]:][::-1]
    n = a8.notas(k, F, "mao")[0]
    confere("sem calibração: nem rótulos nem futuro entram", np.array_equal(n[:21], ref[:21]) and not np.allclose(n[25:], ref[25:]))
    b = a8.rodar(D["motor"], "marcha")
    q = []
    for k in range(12):
        h = np.random.default_rng(k)
        q.append(a8.rodar({s: {**x, "y": np.concatenate([h.permutation(x["y"][x["gravacao"] == i]) for i in range(4)])} for s, x in D["nada"].items()}, "marcha").acc.mean())
    confere("rótulos sorteados de novo, 12 vezes: média no acaso", abs(np.mean(q) - 50) < 2, f"{np.mean(q):.1f}")
    b = a8.rodar(D["nada"], "marcha")
    c = a8.rodar({q: v for q, v in D["nada"].items() if q != 1}, "marcha")
    confere("outras pessoas mudam o treino", len(c) == 5 and not np.allclose(b.auc.loc[c.index], c.auc))
    e = [a8._rodar(({**D["nada"], 99: D["nada"][s]}, s, "marcha", {}))["acc"] for s in IDS["marcha"]]
    confere("uma cópia da pessoa no treino infla o acerto sem sinal nenhum", np.mean(e) > m["nada"] + 4, f"{m['nada']:.1f} -> {np.mean(e):.1f}")
    # -------------------------------------------------------- auditoria e relatório
    A = a8._auditoria((D["nada"][1], 1)) + a8._auditoria((D["nada"][2], 2)) + a8._auditoria((D["nada"][3], 3))
    q = {k: np.mean([x[k] for x in A]) for k in "abcd"}
    confere("auditoria sem efeito: avaliações honestas no acaso", abs(q["c"] - 50) < 10 and abs(q["b"] - 50) < 10, str({k: round(v, 1) for k, v in q.items()}))
    os.makedirs(f"{pasta}/lee")
    for f in sorted(glob.glob(f"{lee}/s0[1-4]_d?.npz")):
        os.symlink(f, f"{pasta}/lee/{os.path.basename(f)}")
    texto, T, A = a8.relatorio(f"{pasta}/motor_c", f"{pasta}/lee")
    confere("relatório completo é gerado", "T3" in texto and "AUDITORIA" in texto and len(A) == 12)
    t2, para = a8.integridade(f"{pasta}/motor", f"{pasta}/motor_c")
    confere("integridade segue com dados bons", not para, t2.strip().split("\n")[-1])
    if "-v" in sys.argv:
        print(texto, t2)
    txt = "\n".join(saida) + f"\n{sum(s.startswith('OK') for s in saida)} de {len(saida)} testes passaram\n"
    print(txt.splitlines()[-1])
    if len(sys.argv) > 3 and sys.argv[3] != "-v":
        open(sys.argv[3], "w", encoding="utf-8").write(txt)
    sys.exit(any(s.startswith("FALHA") for s in saida))
