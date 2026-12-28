"""Testes da Fase 12 com sinal sintético de resposta conhecida. Uso: python experimentos/testes/teste_fase12.py [<ARQUIVO_TXT>]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase12_dia as a                                   # antes do numpy: fixa 1 thread
import numpy as np

linhas = []


def confere(nome, ok, extra=""):
    linhas.append(f"{'OK   ' if ok else 'FALHA'} {nome} {extra}")
    print(linhas[-1], flush=True)


def dia(g, mapa, efeito, ganho=1.0, n=120, ruido=0.25):
    """Covariâncias diretas: a 1ª fonte perde potência na imaginação; mapa leva fontes a canais."""
    y = np.tile([0, 1], n // 2)
    def cov(p):
        x = (mapa * np.sqrt(p)) @ g.normal(size=(7, 120))
        return ganho * np.cov(x)
    pot = lambda k: np.r_[2.0 * (1 - efeito * k) * np.exp(ruido * g.normal()), np.ones(6)]
    C = np.stack([np.stack([cov(p) for _ in range(3)]) for p in (pot(k) for k in y)])[:, None].astype(np.float32)
    G = np.stack([cov(pot(k)) for k in g.integers(0, 2, 5 * n)])[:, None].astype(np.float32)
    return dict(C=C, G=G, y=y, bom=np.ones((n, 7), bool), antes=5 * np.arange(n), tentativa=np.arange(n) // 2, nomes=a.CANAIS[:7])


def base(g, muda, efeito, ganho=(1, 1, 1)):
    """muda: a topografia de cada dia é nova; senão, é a mesma para todos os dias e pessoas."""
    comum_ = np.eye(7) + 0.3 * g.normal(size=(7, 7))
    return {"hs": {s: {k: dia(g, np.eye(7)[g.permutation(7)] + 0.3 * g.normal(size=(7, 7)) if muda else comum_, efeito, ganho[k]) for k in range(3)} for s in range(1, 7)}}


if __name__ == "__main__":
    g = np.random.default_rng(0)
    m = lambda B, **k: a.rodar(B, **k).query("teste_de == 40").groupby(["opcao", "sujeito"]).acc.mean().groupby("opcao").mean()
    r = {n: m(base(g, *q)) for n, q in dict(igual=(False, 0.6), muda=(True, 0.6), nada=(True, 0.0), ganho=(False, 0.6, (1, 30, 0.03))).items()}
    f = lambda q: str({k: round(float(v)) for k, v in q.items() if "(20)" not in k})
    confere("mesma topografia: a calibração antiga já basta", r["igual"]["ontem"] > 80 and abs(r["igual"]["hoje + ontem (40)"] - r["igual"]["ontem"]) < 5, f(r["igual"]))
    confere("topografia nova a cada dia: ontem cai, hoje recupera", r["muda"]["ontem"] < r["igual"]["ontem"] - 10 and r["muda"]["só hoje (40)"] > r["muda"]["ontem"] + 10 and r["muda"]["hoje + ontem (40)"] > r["muda"]["ontem"] + 5, f(r["muda"]))
    confere("ganho muda muito: a sessão inteira conserta", r["ganho"]["ontem, sessão inteira"] > r["ganho"]["ontem"] + 5, f(r["ganho"]))
    confere("sem efeito, todas no acaso", (r["nada"] - 50).abs().max() < 7, f(r["nada"]))
    confere("rótulos embaralhados, acaso", (m(base(g, False, 0.6), sorteio=1) - 50).abs().max() < 12)
    # ------------------------------------------------------------ vazamento
    B = base(g, True, 0.6)["hs"]
    F = []
    for o in range(2, 7):
        q = a.Dia(B[o][0], a.CANAIS[:7], a.FX)
        F.append(a.empilhar(q.alinhado(q.base("atualiza"), a.TREINO), q.y, q.ok))
    c = a.Dia(B[1][0], a.CANAIS[:7], a.FX, 80)
    R0 = c.base("atualiza")
    antiga = a.empilhar(c.alinhado(R0, a.TREINO), c.y, c.ok)
    ref = a.opcoes(F, antiga, R0, a.Dia(B[1][1], a.CANAIS[:7], a.FX))
    d = a.Dia(B[1][1], a.CANAIS[:7], a.FX)
    d.y = np.r_[d.y[:40], 1 - d.y[40:]]
    rot = a.opcoes(F, antiga, R0, d)
    d = a.Dia(B[1][1], a.CANAIS[:7], a.FX)
    d.C[90:], d.G[d.antes[90]:] = d.C[90:] * 4, d.G[d.antes[90]:] * 4
    fut = a.opcoes(F, antiga, R0, d)
    reais = ["ontem", "ontem, recentrado", "hoje + ontem (20)", "hoje + ontem (40)", "só hoje (20)", "só hoje (40)", "só hoje, sem alinhar (40)"]
    confere("opções possíveis em uso real: rótulos depois da calibração não entram", all(np.array_equal(ref[o], rot[o]) for o in reais))
    confere("opções possíveis em uso real: o futuro não entra", all(np.allclose(ref[o][:90], fut[o][:90], rtol=0, atol=1e-9) for o in reais))
    confere("ontem com sessão inteira e os tetos usam o futuro, como declarado", all(not np.allclose(ref[o][:80], fut[o][:80]) for o in ("ontem, sessão inteira", "teto")) and not np.allclose(ref["teto"], rot["teto"]))
    o = "só hoje, sem alinhar (40)"
    confere("só hoje com referência única não depende da referência: equivale a não alinhar", np.allclose(ref[o][:80], fut[o][:80]) and np.allclose(ref[o], rot[o]))
    fim = f"{sum(s.startswith('OK') for s in linhas)} de {len(linhas)} testes passaram"
    print(fim)
    if len(sys.argv) > 1:
        open(sys.argv[1], "w", encoding="utf-8").write("\n".join(linhas) + f"\n{fim}\n")
