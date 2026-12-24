"""Testes da Fase 6 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase6.py <PASTA_NOVA> [<ARQUIVO_TXT>]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase6_neutro as n6                                # antes do numpy: fixa 1 thread
import fase6_dados as d6
import numpy as np
from sklearn.covariance import oas

pasta, saida = sys.argv[1], []
os.makedirs(pasta, exist_ok=False)


def confere(nome, ok, extra=""):
    saida.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(saida[-1], flush=True)


# ---------------------------------------------------------------- regra de ação, à mão
H, B = 9.0, -9.0                                         # logitos altos e baixos
um = lambda l, m, v, t: tuple(int(x[0]) for x in n6.comandos(np.array([l], float), np.array([m], float), v, t))
confere("direto: dois comandos em 2 s", um([H] * 9, [B] * 9, "direto", np.nan) == (2, 0, 1))
confere("limiar: age na 3ª decisão, pausa de 2 s", um([.1, .1, B, B, B, B, B, B, B], [B] * 9, "limiar", 0.9) == (1, 2, 0))
confere("confirma: precisa de 5 seguidas do mesmo lado", um([H, H, B, B, B, B, B, H, H], [B] * 9, "limiar_confirma", 0.9) == (1, 6, 0))
confere("confirma: 4 seguidas não bastam", um([H, H, H, H, B, B, B, B, H], [H] * 9, "limiar_confirma", 0.9) == (0, -1, -1))
confere("repouso_confirma: 'mão' baixa impede", um([H] * 9, [B] * 9, "repouso_confirma", 0.5) == (0, -1, -1))
confere("repouso_confirma: conta só enquanto 'mão' passa", um([H] * 9, [H, H, B, H, H, H, H, H, H], "repouso_confirma", 0.5) == (1, 7, 1))
confere("repouso_confirma: troca de lado reinicia", um([H, H, B, B, B, B, B, B, B], [H] * 9, "repouso_confirma", 0.5) == (1, 6, 0))
l = np.array([[1.0] * 9] * 6 + [[3.0] * 9] * 4)          # p = 0,73 e 0,95; todos corretos
t, c = n6.escolher_limiar(l, l, np.ones(10, int), "limiar_confirma")
confere("limiar: o maior com 60% de corretos", (t, c) == (0.73, 1.0), f"({t}, {c})")
t, c = n6.escolher_limiar(l, l, np.r_[np.ones(4, int), np.zeros(6, int)], "limiar_confirma")
confere("limiar: sem chegar a 60%, o que acerta mais", (t, c) == (0.73, 0.4), f"({t}, {c})")
y, v = np.array([2, 2, 2, 0, 1, 1, 0, 3]), np.array([1, 1, 0, 1, 1, 1, 1, 1], bool)
m = n6.medir(np.array([2, 0, 5, 1, 1, 0, 1, 1]), np.array([0, -1, 0, 4, 4, -1, 6, 4]), np.array([1, -1, 1, 0, 0, -1, 0, 1]), y, v, 2.0, 3.0)
confere("métricas à mão", (m["repousos"], m["falsos_min"], m["corretos"], m["trocados"], m["perdidos"], m["tempo"]) == (2, 30.0, 50.0, 25.0, 25.0, 4.25), str(m["falsos_min"]))

# ---------------------------------------------------------------- sinal
r = np.random.default_rng(0)
w = r.normal(size=(6, 8, 500)) * r.uniform(1, 9, (1, 8, 1))
confere("OAS igual ao scikit-learn", max(np.abs(d6.oas(w)[i] - oas((w[i] - w[i].mean(1, keepdims=True)).T, assume_centered=True)[0]).max() for i in range(6)) < 1e-10)
x = r.normal(size=(8, 20000))
z = x.copy()
z[:, 12000:] += 50
confere("filtro: o futuro não muda o passado", np.array_equal(d6.filtrar(x, 8, 30)[:, :12000], d6.filtrar(z, 8, 30)[:, :12000]))


def sintetico(s, d, efeito, tentativas=120, semente=0):
    """Ruído, ritmo de 11 Hz que cai em C3/C4 conforme a mão e piscadas; 2 gravações."""
    g = np.random.default_rng([semente, s, d])
    y = np.concatenate([g.permutation(np.repeat([0, 1, 2, 3], 10)) for _ in range(tentativas // 40)])
    xs, ev, corta = [], [], np.array_split(np.arange(tentativas), 2)
    ganho = g.uniform(0.7, 1.4, (10, 1))
    for k, q in enumerate(corta):
        n = 5000 + 4500 * len(q) + 2500
        t = np.arange(n) / 500
        x = g.normal(size=(10, n)) * 3
        amp = np.ones((2, n))
        for j, i in enumerate(q):
            a = 5000 + 4500 * j
            ev.append((k, a, y[i]))
            if y[i] < 2:
                amp[:, a + 250:a + 2500] -= 0.4 * efeito
                amp[1 - y[i], a + 250:a + 2500] -= 0.5 * efeito
        for c, canal in enumerate((2, 4)):                                       # C3 e C4
            x[canal] += 12 * amp[c] * np.sin(2 * np.pi * 11 * t + g.uniform(0, 6) + np.cumsum(g.normal(size=n)) * 0.02)
        xs.append((x * ganho).astype(np.float32))
    return np.array(ev), xs


def guardar(p, s, d, ev, xs):
    os.makedirs(p, exist_ok=True)
    np.savez(f"{p}/s{s:02d}_d{d}.npz", eventos=ev, n=len(xs), **{f"x{i}": x for i, x in enumerate(xs)})


n6.PESSOAS, n6.DIAS = range(1, 6), range(2, 4)
for nome, efeito in (("com", 1.0), ("sem", 0.0)):
    for s in n6.PESSOAS:
        for d in (1, 2, 3):
            guardar(f"{pasta}/{nome}", s, d, *sintetico(s, d, efeito))
            os.makedirs(f"{pasta}/{nome}_c", exist_ok=True)
            d6._preparar((f"{pasta}/{nome}", f"{pasta}/{nome}_c", s, d))
rodar = lambda c, s: (os.makedirs(f"{c}_r", exist_ok=True), n6._pessoa((c, f"{c}_r", s)), __import__("pickle").load(open(f"{c}_r/s{s:02d}.pkl", "rb")))[2]
com, sem = ({s: rodar(f"{pasta}/{k}_c", s) for s in n6.PESSOAS} for k in ("com", "sem"))
D = lambda R, c="principal": n6.desempenho(R, c, n6.CONDICOES[c][2]).mean()
confere("efeito conhecido é decodificado", D(com).auc > 0.95 and D(com).lado > 0.95, f"AUC {D(com).auc:.3f}, lado {D(com).lado:.3f}")
confere("sem efeito, acaso", abs(D(sem).auc - 0.5) < 0.05 and abs(D(sem).lado - 0.5) < 0.06, f"AUC {D(sem).auc:.3f}, lado {D(sem).lado:.3f}")
confere("olhos sem informação, acaso", abs(D(com, "so_olhos").auc - 0.5) < 0.05, f"AUC {D(com, 'so_olhos').auc:.3f}")
a = n6.desempenho(com, "principal", [0]).auc.mean()
confere("janela toda antes da pista, acaso", abs(a - 0.5) < 0.05, f"AUC {a:.3f}")
T = n6.pontuar(com)
g = T[T.condicao == "principal"].groupby("variante")[["falsos_min", "corretos"]].mean()
confere("com efeito forte, a principal quase não dispara em repouso", g.falsos_min["repouso_confirma"] < 3 and g.corretos["repouso_confirma"] > 50 and g.falsos_min["direto"] == 60,
        g.round(1).to_dict("index").__str__())
q = n6.relatorio({s: {**r, "dias": {**r["dias"], 4: r["dias"][2], 5: r["dias"][3]}} for s, r in com.items()})[0]
confere("relatório completo é gerado", "SUCESSO" in q and "nan" not in q.split("TODAS")[0])

# ---------------------------------------------------------------- vazamento, do sinal bruto até a decisão
base = f"{pasta}/com_c"
ev, xs = sintetico(1, 2, 1.0)
for corte in (30, 75):                                   # troca tudo o que vem 5 s depois da pista da tentativa `corte`
    k, i, _ = ev[corte]
    ys = [x.copy() for x in xs]
    ys[k][:, i + 2500:] = r.normal(size=ys[k][:, i + 2500:].shape) * 40
    for m in range(k + 1, len(ys)):
        ys[m] = r.normal(size=ys[m].shape).astype(np.float32) * 40
    p = f"{pasta}/futuro{corte}"
    guardar(p, 1, 2, ev, ys)
    os.makedirs(p + "_c")
    os.link(f"{base}/s01_d1.npz", f"{p}_c/s01_d1.npz")
    d6._preparar((p, p + "_c", 1, 2))
    cal = n6.calibrar(n6.abrir(base, 1, 1), [n6.exemplos_fonte(base, f, "principal") for f in range(2, 6)], "principal")
    A, Z = n6.abrir(base, 1, 2), n6.abrir(p + "_c", 1, 2)
    for D_ in (A, Z):
        D_.pop("y")                                      # notas() não pode precisar dos rótulos
    dec = n6.CONDICOES["principal"][2]
    a, b = n6.notas(A, cal, "principal"), n6.notas(Z, cal, "principal")
    iguais = all(np.array_equal(u[:corte + 1, dec], w[:corte + 1, dec]) for u, w in zip(a, b))
    confere(f"futuro trocado depois da tentativa {corte}: decisões até ela idênticas; as seguintes mudam; sem rótulos", iguais and not np.allclose(a[1][corte + 1:, dec], b[1][corte + 1:, dec]))
D1 = n6.abrir(base, 1, 1)
c = int(D1["calib"])
D2 = {k: x.copy() for k, x in D1.items()}
D2["y"][c:] = r.permutation(D2["y"][c:])
for k in D2:
    if k.startswith("C_"):
        D2[k][c:] = D2[k][c:][::-1]
    if k.startswith("G_"):
        D2[k][int(D1["grade_calib"]):] *= 7
f = [n6.exemplos_fonte(base, q, "principal") for q in range(2, 6)]
a, b = n6.calibrar(D1, f, "principal"), n6.calibrar(D2, f, "principal")
confere("resto do dia 1 não muda a calibração", a["limiares"] == b["limiares"] and np.array_equal(a["R0"], b["R0"]) and all(np.array_equal(u.lda.coef_, w.lda.coef_) for u, w in zip(a["modelos"], b["modelos"])))
confere("alvo fora das fontes", all(s not in n6.fontes_de(base, s) and len(n6.fontes_de(base, s)) == 4 for s in n6.PESSOAS))
txt = "\n".join(saida) + f"\n{sum(s.startswith('OK') for s in saida)} de {len(saida)} testes passaram\n"
print(txt.splitlines()[-1])
if len(sys.argv) > 2:
    open(sys.argv[2], "w", encoding="utf-8").write(txt)
sys.exit(any(s.startswith("FALHA") for s in saida))
