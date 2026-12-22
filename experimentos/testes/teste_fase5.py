"""
Testes do pipeline da Fase 5 no Lee2019 (dados reais) e de ponta a ponta com base SINTÉTICA de 3 dias.
    python experimentos/testes/teste_fase5.py <BRUTO_LEE> <SINAIS_LEE_7> <REDES_4B> [arquivo_de_saida]
"""
import os
import shutil
import sys
import tempfile
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402
import fase4b_eegnet as fb  # noqa: E402
import fase5_confirmacao as fc  # noqa: E402
import fase5_dados as fd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402

SAIDA = []


def diz(nome, ok, detalhe):
    SAIDA.append(f"[{'PASSA' if ok else 'FALHA'}] {nome}: {detalhe}")
    print(SAIDA[-1], flush=True)
    return bool(ok)


def teste_regressao(v3):
    """8 canais e margem de 3 s: tem de dar o que as Fases 1, 4a e 4b deram."""
    with tempfile.TemporaryDirectory() as tmp:
        fd.lee(sys.argv[1], f"{tmp}/d", fb.OITO, 750)
        fc.fazer_sinais(f"{tmp}/d", f"{tmp}/s")
        D = fc.carregar(f"{tmp}/s")
    P = {s: fc.prever_base(v3, D, s) for s in D}
    ac = lambda k: np.array([(P[s][k] == D[s][2]["y"]).mean() for s in sorted(D)])
    q = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase4a/por_pessoa.csv")
    q = q[(q.metodo == "base") & (q.canais == 8)]
    d = max(abs(ac(f"base_{n}_2") - q[q.n_calib == n].sort_values("sujeito").acc.values).max() for n in (0, 40))
    ok = diz("regressão: base igual à da Fase 4a", d < 1e-9, f"54 pessoas, 0 e 40 tentativas, maior diferença {100 * d:.4f} ponto")
    f = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase1/por_pessoa.csv")
    f = f[(f.metodo == "fixo") & (f.canais == 8) & (f.n_calib == 40)].acc.mean()
    ok &= diz("regressão: fixo próximo do cache (Fase 1)", abs(ac("fixo_40_2").mean() - f) < .005, f"{100 * ac('fixo_40_2').mean():.2f} x {100 * f:.2f}")
    dif = n = 0
    for g in range(6):
        for m in fc.SEMENTES:
            z = np.load(f"{sys.argv[3]}/g{g}s{m}.npz")
            te, tr, va = fc.divisao(sorted(D), g, m)
            assert te == z["alvos"].tolist() and tr == z["treino"].tolist() and va == z["val"].tolist()
            rede = fb.EEGNet()
            rede.load_state_dict(torch.load(f"{sys.argv[3]}/g{g}s{m}.pt"))
            R = fc.referencia_fontes(D, tr)
            for s in te:
                r = fc.prever_rede(rede, *fc.entrada_alvo(D, s), R, int(z["epocas_ajuste"]), 1000 * m + s)
                dif += (r["0_2"].argmax(1) != z[f"zero_{s}"].argmax(1)).sum() + (r["40_2"].argmax(1) != z[f"ajuste_{s}"].argmax(1)).sum()
                n += 200
    return ok & diz("regressão: previsões das redes da Fase 4b", dif / n < 1e-3, f"{dif} de {n} previsões diferem, com ajuste refeito e a mesma divisão de pessoas")


def tres_dias(D):
    """Só para testar propriedades: o 'dia 3' de cada um é o dia 2 de outra pessoa. Não gera resultado."""
    p = sorted(D)
    return {s: {**D[s], 3: D[p[(i + 7) % len(p)]][2]} for i, s in enumerate(p)}


def teste_divisao(D):
    ok, acusou = True, 0
    for pessoas in (list(range(1, 55)), list(range(1, 52))):
        todos = []
        for g in range(6):
            for m in fc.SEMENTES:
                te, tr, va = fc.divisao(pessoas, g, m)
                ok &= not (set(te) & set(tr + va)) and not set(tr) & set(va) and len(va) == 5 and sorted(te + tr + va) == pessoas
                R0 = fc.referencia_fontes(D, tr)
                X, _ = fc.fontes_alinhadas(D, tr)
                D2 = {**D, te[0]: {d: {**q, "X": q["X"] * 3, "C": q["C"] * 9, "Cb": q["Cb"] * 9} for d, q in D[te[0]].items()}}
                ok &= np.array_equal(R0, fc.referencia_fontes(D2, tr)) and np.array_equal(X, fc.fontes_alinhadas(D2, tr)[0]) if m == 0 else True
                acusou += m == 0 and not np.array_equal(R0, fc.referencia_fontes(D2, tr + te[:1]))
            todos += te
        ok &= sorted(todos) == pessoas
    return diz("alvo e grupo fora de treino, validação e referência", ok and acusou == 12, f"54 e 51 pessoas, 36 divisões; alvo posto de propósito acusado em {acusou} de 12")


def teste_causalidade(v3, D):
    D = tres_dias(D)
    te, tr, va = fc.divisao(sorted(D), 0, 0)
    rede, _, _ = fb.treinar_rede(*fc.fontes_alinhadas(D, tr[:10]), *fc.fontes_alinhadas(D, va[:2]), 0, 4)
    R = fc.referencia_fontes(D, tr[:10])

    def tudo(D, s):
        P = fc.prever_base(v3, D, s)
        P.update({f"rede_{k}": z.argmax(1) for k, z in fc.prever_rede(rede, *fc.entrada_alvo(D, s), R, 10, 0).items()})
        return P

    def lote(D, s):                                       # NÃO causal: batch norm com estatísticas do lote
        r = fb.EEGNet(7)
        r.load_state_dict(rede.state_dict())
        r.train()
        [m.eval() for m in r.modules() if isinstance(m, torch.nn.Dropout)]
        with torch.no_grad():
            return r(fb.ten(fb.alinhar_dia2(D[s][3]["X"], D[s][3]["C"], R, 10.0))).numpy().argmax(1)
    teto = lambda D, s: fb.notas(rede, fb.brancos(D[s][3]["X"], D[s][3]["C"].mean(0))).argmax(1)
    passado = futuro = n = pt = pl = 0
    outro_dia = rot = calib = True
    chaves = None
    for s in te[:3]:
        P = tudo(D, s)
        chaves = sorted(P)
        q = D[s][3]
        for t in (1, 25, 50, 90):
            ep = np.random.default_rng(t).normal(size=(100, 7, 1500)).cumsum(-1) * 5      # futuro trocado desde o recorte
            X, C, Cb, _ = fc.preparar(ep, 500)
            D2 = {**D, s: {**D[s], 3: dict(y=q["y"], **{k: np.concatenate([q[k][:t], v[t:]]) for k, v in (("X", X), ("C", C), ("Cb", Cb))})}}
            P2 = tudo(D2, s)
            for k in P:
                if k.endswith("_3"):
                    passado += (P[k][:t] != P2[k][:t]).any()
                    futuro += (P[k][t:] != P2[k][t:]).any()
                    n += 1
                else:
                    outro_dia &= np.array_equal(P[k], P2[k])       # trocar o dia 3 não muda o dia 2
            pt += (teto(D, s)[:t] != teto(D2, s)[:t]).any()
            pl += (lote(D, s)[:t] != lote(D2, s)[:t]).any()
        D2 = {**D, s: {**D[s], 2: D[te[4]][2]}}            # trocar o dia 2 não muda o dia 3
        P2 = tudo(D2, s)
        outro_dia &= all(np.array_equal(P[k], P2[k]) for k in P if k.endswith("_3")) and any((P[k] != P2[k]).any() for k in P if k.endswith("_2"))
        D2 = {**D, s: {1: D[s][1], **{d: {**D[s][d], "y": 1 - D[s][d]["y"]} for d in (2, 3)}}}
        rot &= all(np.array_equal(P[k], v) for k, v in tudo(D2, s).items())
        d1 = {k: v.copy() for k, v in D[s][1].items()}
        for k in ("X", "C", "Cb"):
            d1[k][40:] = D[te[5]][1][k][40:]
        d1["y"][40:] = 1 - d1["y"][40:]
        calib &= all(np.array_equal(P[k], v) for k, v in tudo({**D, s: {**D[s], 1: d1}}, s).items())
    ok = diz("futuro do dia de teste não muda previsões passadas", passado == 0 and futuro > .9 * n, f"passado mudou em {passado} e futuro em {futuro} de {n} casos; {len(chaves)} previsões por pessoa: base, fixo e rede, 0 e 40, dias 2 e 3")
    ok &= diz("controles positivos", pt > 0 and pl > 0, f"R do dia inteiro acusado em {pt} e batch norm de treino em {pl}, de 12")
    ok &= diz("um dia de teste não usa o outro", outro_dia, "trocar o dia 3 não muda o dia 2, e vice-versa")
    ok &= diz("rótulos dos dias de teste não mudam previsões", rot, "dias 2 e 3 invertidos")
    return ok & diz("dia 1 depois da tentativa 40 não é usado", calib, "sinal e rótulos trocados")


def _acaso(g):
    torch.set_num_threads(2)
    v3, D = comum.importar_v3("sem_cache"), fc.carregar(sys.argv[2])
    te, tr, va = fc.divisao(sorted(D), g, 0)
    m = np.random.default_rng([6, g]).permutation
    rede, _, _ = fb.treinar_rede(*fc.fontes_alinhadas(D, tr, m), *fc.fontes_alinhadas(D, va, m), g, 5)
    n_aj, _ = fc.escolher_epocas(rede, D, va, 0, m)
    R, r = fc.referencia_fontes(D, tr), []
    for s in te:
        cal, dias = fc.entrada_alvo(D, s)
        P = {k: z.argmax(1) for k, z in fc.prever_rede(rede, (*cal[:2], m(cal[2])), dias, R, max(n_aj, 10), s).items()}
        P.update(fc.prever_base(v3, D, s, m))
        r.append({k: (p == D[s][2]["y"]).mean() for k, p in P.items()})
    return r


def teste_embaralhado(pool):
    r, ok = pd.DataFrame(sum(pool.map(_acaso, range(6), chunksize=1), [])), True
    for k in r:
        q = comum.descrever(r[k])
        ok &= diz(f"rótulos embaralhados, {k if k[0] in 'bf' else 'eegnet_' + k}", 47 <= q["media"] <= 53, f"{q['media']:.2f}% [{q['ic_inf']:.2f}, {q['ic_sup']:.2f}], 54 pessoas, 1 semente")
    return ok


def teste_ponta_a_ponta():
    """12 'pessoas' SINTÉTICAS, 3 dias de 60 tentativas, com uma sessão inválida e tentativas inválidas."""
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(f"{tmp}/d")
        t = np.arange(1500) / 250
        for s in range(1, 13):
            for d in (1, 2, 3):
                rng = np.random.default_rng([s, d])
                y = rng.permutation([0, 1] * 30)
                ep = rng.normal(size=(60, 7, 1500)) * 10
                for c, k in ((2, 1), (4, 0)):              # ritmo de 11 Hz mais forte em C3 ou C4 conforme a classe
                    ep[:, c] += np.where(y == k, 12, 4)[:, None] * np.sin(2 * np.pi * 11 * t + rng.uniform(0, 6, (60, 1)))
                v = np.ones(60, bool)
                if (s, d) == (5, 3):
                    v[:4] = False
                fd.gravar(f"{tmp}/d/s{s:02d}_d{d}.npz", ep, y, v, "motivo de teste" if (s, d) == (7, 3) else "")
        with open(f"{tmp}/d/s01_d1.npz.tmp.npz", "wb") as f:   # sobra de uma interrupção: tem de ser ignorada
            f.write(b"incompleto")
        fc.fazer_sinais(f"{tmp}/d", f"{tmp}/s")
        ok &= diz("arquivo parcial é ignorado", len(fc.carregar(f"{tmp}/s")) == 12, "sobra de gravação interrompida na pasta de dados")
        fc.bases(f"{tmp}/s", f"{tmp}/p")
        shutil.copytree(f"{tmp}/d", f"{tmp}/d2")
        fd.gravar(f"{tmp}/d2/s02_d2.npz", np.zeros((0, 7, 1500)), np.zeros(0, int), np.zeros(0, bool), "ilegível: ValueError")
        try:
            fc.fazer_sinais(f"{tmp}/d2", f"{tmp}/s2")
            parou = False
        except SystemExit as e:
            parou = "s02_d2" in str(e)
        ok &= diz("sessão ilegível para o programa depois de `sinais`", parou, "s02_d2 plantada")
        with open(f"{tmp}/ordem.csv", "w") as f:              # pessoas 1 a 4 fora da numeração; a 3 com a do meio no 1º dia
            f.write("sujeito,dia,ses,dias_desde_a_primeira\n" + "".join(
                f"{s},{d},{(3 - d) if s <= 4 else d - 1},{0 if (s, d) == (3, 2) else 2 * (d - 1)}\n" for s in range(1, 13) for d in (1, 2, 3)))
        try:
            fc.pontuar(f"{tmp}/s", f"{tmp}/p", f"{tmp}/r", "eegnet")
            recusou = False
        except FileNotFoundError:
            recusou = not os.path.exists(f"{tmp}/r")
        ok &= diz("pontuar recusa se faltar previsão", recusou, "redes ausentes")
        fc.treinar(f"{tmp}/s", f"{tmp}/p", 4)
        os.remove(f"{tmp}/p/rede_g3s1.npz")               # retomada: só a rede que falta é refeita, e dá o mesmo
        shutil.copy(f"{tmp}/p/rede_g3s1.pt", f"{tmp}/antes.pt")
        fc.treinar(f"{tmp}/s", f"{tmp}/p", 4)
        a, b = torch.load(f"{tmp}/antes.pt"), torch.load(f"{tmp}/p/rede_g3s1.pt")
        ok &= diz("retomada refaz só o que falta, com o mesmo resultado", all(torch.equal(a[k], b[k]) for k in a), "pesos idênticos")
        for p in ("eegnet", "cumulativo"):
            fc.pontuar(f"{tmp}/s", f"{tmp}/p", f"{tmp}/r_{p}", p, f"{tmp}/ordem.csv")
        with open(f"{tmp}/r_eegnet/numeros.txt", encoding="utf-8") as f:
            txt = f.read()
        ok &= diz("descritivo por numeração", "em [3]" in txt and "igual à data:" in txt and "], 7 pessoas" in txt and "], 4 pessoas" in txt and " p " not in txt.split("numeração igual")[1].split("\n")[0],
                  "8 pessoas em ordem (7 com dia 3 válido) e 4 fora; sem p")
        T = pd.read_csv(f"{tmp}/r_eegnet/por_pessoa.csv")
        n3 = T[(T.dia == 3) & (T.n_calib == 40) & (T.metodo == "base")]
        ok &= diz("sessão e tentativas inválidas", 7 not in set(n3.sujeito) and len(n3) == 11 and 7 in set(T[T.dia == 2].sujeito) and n3.set_index("sujeito").n_teste[5] == 56,
                  "a pessoa sem dia 3 sai do teste principal e fica no dia 2; 56 tentativas pontuadas na sessão com 4 inválidas")
        m = T[(T.dia == 3) & (T.n_calib == 40)].groupby("metodo").acc.mean()
        ok &= diz("sinal sintético plantado é aprendido", m["base"] > .8, f"base {100 * m['base']:.0f}% (sintético, só testa o programa)")
    return ok


if __name__ == "__main__":
    torch.set_num_threads(2)
    v3 = comum.importar_v3("sem_cache")
    res = [teste_ponta_a_ponta(), teste_regressao(v3)]
    D = fc.carregar(sys.argv[2])
    res += [teste_divisao(D), teste_causalidade(v3, D)]
    with get_context("spawn").Pool(2) as pool:
        res.append(teste_embaralhado(pool))
    if len(sys.argv) > 4:
        with open(sys.argv[4], "w", encoding="utf-8") as f:
            f.write("\n".join(SAIDA) + "\n")
    sys.exit(0 if all(res) else 1)
