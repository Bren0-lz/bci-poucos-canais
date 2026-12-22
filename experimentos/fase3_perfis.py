"""
Fase 3: por que parte das gravações fica perto do acaso? Descritiva. Protocolo: resultados/agente/fase3/protocolo.md

    python experimentos/fase3_perfis.py rodar  <CACHE> <PASTA_NOVA> [--pessoas=2] [--perm=1000] [--retomar]
    python experimentos/fase3_perfis.py relatar <PASTA> <SAIDA>
"""
import os
import sys
import time
from multiprocessing import get_context

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd
from scipy import optimize, stats
from scipy.linalg import eigh

import fase1_realinhamento as f1
import fase2_riemann as f2

OITO, VINTE = "8 canais", "20 canais"
LISTA_B = ["ts_lr", "mdm", "rpa_sem_rot", "rpa_ts_lr"]
LISTA_A = ["cumulativo"] + LISTA_B
PERFIS = ["acerta no dia 2", "recuperada por outro método", "falha entre dias", "sem sinal detectado", "indefinido"]


# ------------------------------------------------------------------ medida 1
def blocos(n, tam, margem):
    """(treino, teste) de blocos contíguos; as `margem` tentativas vizinhas do bloco testado ficam fora dos dois."""
    i = np.arange(n)
    return [(i[(i < a - margem) | (i >= a + tam + margem)], i[a:a + tam]) for a in range(0, n, tam)]


def permutar_em_blocos(y, tam, rng):
    return np.concatenate([rng.permutation(y[a:a + tam]) for a in range(0, len(y), tam)])


class Fontes:
    """As outras 53 pessoas, já alinhadas por sessão, com as somas por classe prontas para as permutações."""

    def __init__(self, v3, D, alvo):
        ses, _, _ = f2.separar(D, alvo, 0)
        self.v3 = v3
        self.C = np.concatenate([v3.alinhar(C, C.mean(0)) for C, _ in ses])
        self.y = np.concatenate([y for _, y in ses])
        self.soma = [self.C[self.y == k].sum(0) for k in (0, 1)]
        self.n = [int((self.y == k).sum()) for k in (0, 1)]

    def treinar(self, C, y):
        """Igual a v3.treinar(*v3.conjunto_treino('transf', ...)), sem refazer a soma das fontes (conferido nos testes)."""
        rep = max(1, round(200 / len(y)))
        S0, S1 = [(self.soma[k] + rep * C[y == k].sum(0)) / (self.n[k] + rep * (y == k).sum()) for k in (0, 1)]
        _, V = eigh(S0, S0 + S1)
        k = min(6, len(S0) - len(S0) % 2) // 2
        W = np.concatenate([V[:, :k], V[:, -k:]], axis=1)
        X = np.concatenate([self.v3.atributos(self.C, W), np.repeat(self.v3.atributos(C, W), rep, 0)])
        return W, self.v3.LDA(solver="lsqr", shrinkage="auto").fit(X, np.concatenate([self.y, np.repeat(y, rep)]))


def preparar_sessao(v3, C, tam, margem):
    """Alinhamento de cada divisão pela média só das tentativas de treino. Não depende de rótulos."""
    return [(tr, te, v3.alinhar(C[tr], C[tr].mean(0)), v3.alinhar(C[te], C[tr].mean(0))) for tr, te in blocos(len(C), tam, margem)]


def dentro(v3, fontes, C, y, prep):
    """Previsões dentro da sessão: (própria, transferência)."""
    pr, tf = np.empty(len(y), int), np.empty(len(y), int)
    for tr, te, Atr, Ate in prep:
        pr[te] = v3.prever(v3.treinar(C[tr], y[tr]), C[te])
        tf[te] = v3.prever(fontes.treinar(Atr, y[tr]), Ate)
    return pr, tf


# ------------------------------------------------------------------ medida 5
def separacao(nota, y):
    a, b = nota[y == 1], nota[y == 0]
    s2 = ((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2)
    return (a.mean() - b.mean()) / np.sqrt(s2)


# ------------------------------------------------------------------ uma pessoa
def _pessoa(args):
    cache, pasta, alvo, B = args
    arq = f"{pasta}/s{alvo:02d}.npz"
    if os.path.exists(arq):
        return 0
    global _DADOS
    if "_DADOS" not in globals():
        v3 = comum.importar_v3(cache)
        _DADOS = v3, comum.carregar(cache, v3)
    v3, covs = _DADOS
    r = {}
    D = covs[OITO]
    y = {d: D[alvo][e][1] for d, e in ((1, "T"), (2, "E"))}

    # entre dias: previsões de cada tentativa do dia 2
    p1, p2 = f1.prever_pessoa(v3, D, alvo, 40), f2.prever_pessoa(v3, D, alvo, 40)
    entre = {"fixo": p1["fixo"], "cumulativo": p1["cumulativo"], **{m: p2[m] for m in LISTA_B}}
    entre["cumulativo_80"] = f1.prever_pessoa(v3, D, alvo, 80)["cumulativo"]
    p20 = f1.prever_pessoa(v3, covs[VINTE], alvo, 40)
    entre["cumulativo_20c"], entre["fixo_20c"] = p20["cumulativo"], p20["fixo"]
    for m, p in entre.items():
        r[f"entre_{m}"] = p == y[2]

    # dentro da sessão, 8 e 20 canais
    for cfg, suf in ((VINTE, "_20c"), (OITO, "")):
        F = Fontes(v3, covs[cfg], alvo)
        prep = {}
        for d, e in ((1, "T"), (2, "E")):
            C = covs[cfg][alvo][e][0]
            prep[d] = preparar_sessao(v3, C, 20, 2)
            pr, tf = dentro(v3, F, C, y[d], prep[d])
            r[f"propria_{d}{suf}"], r[f"transf_{d}{suf}"] = pr == y[d], tf == y[d]

    # indicadores da calibração (F ficou com 8 canais)
    CT = D[alvo]["T"][0]
    W, lda = v3.treinar(F.C, F.y)
    for n in (40, 100):
        r[f"sep{n}"] = separacao(lda.decision_function(v3.atributos(v3.alinhar(CT[:n], CT[:n].mean(0)), W)), y[1][:n])
    _, tf = dentro(v3, F, CT[:40], y[1][:40], preparar_sessao(v3, CT[:40], 8, 1))
    r["vc40"] = (tf == y[1][:40]).mean()

    # permutações: a do dia 2 vale para tudo o que usa rótulos do dia 2
    rng = np.random.default_rng([3, alvo])
    nomes = ["propria_1", "transf_1", "propria_2", "transf_2", "fixo"] + LISTA_A
    N = np.empty((B, len(nomes)))
    for b in range(B):
        lin = []
        for d, e in ((1, "T"), (2, "E")):
            yp = permutar_em_blocos(y[d], 20, rng)
            lin += [(p == yp).mean() for p in dentro(v3, F, D[alvo][e][0], yp, prep[d])]
        N[b] = lin + [(entre[m] == yp).mean() for m in ["fixo"] + LISTA_A]
    np.savez_compressed(arq + ".tmp.npz", nulas=N, nomes=nomes, **r)
    os.replace(arq + ".tmp.npz", arq)
    return 1


def rodar(cache, pasta, pessoas=54, B=1000, retomar=False):
    os.makedirs(pasta, exist_ok=retomar)
    t = time.time()
    with get_context("spawn").Pool(4) as pool:
        n = sum(pool.imap_unordered(_pessoa, [(cache, pasta, s, B) for s in range(1, pessoas + 1)]))
    print(f"{n} pessoas calculadas agora em {time.time() - t:.0f} s, {B} permutações")


# ------------------------------------------------------------------ perfis
def perfil(base_ok, pM, p1, p2, dias_antes=False):
    if base_ok:
        return PERFIS[0]
    regras = [(pM < 0.05, PERFIS[1]), (p1 < 0.05 and p2 < 0.05, PERFIS[2])]
    for vale, nome in (regras[::-1] if dias_antes else regras):
        if vale:
            return nome
    return PERFIS[3] if p1 >= 0.20 and p2 >= 0.20 else PERFIS[4]


def subtipo(p1, p2):
    if p1 < 0.05:
        return "sinal só no dia 1"
    return "sinal só no dia 2" if p2 < 0.05 else "limítrofe"


def contar(perfis):
    s = pd.Series(perfis).value_counts()
    return [int(s.get(p, 0)) for p in PERFIS]


def p_obs(nula, obs):
    return (1 + (nula >= obs - 1e-9).sum()) / (len(nula) + 1)


def p_nulo(nula):
    """p de cada permutação em relação ao conjunto delas."""
    o = np.sort(np.round(nula, 9))
    return (len(o) - np.searchsorted(o, np.round(nula, 9), side="left")) / len(o)


def beta_binomial(k, n=100):
    f = lambda q: -stats.betabinom.logpmf(k, n, *np.exp(q)).sum()
    a, b = np.exp(optimize.minimize(f, [2.0, 1.5], method="Nelder-Mead").x)
    return a, b


def boot(f, n, B=10000, seed=0):
    rng = np.random.default_rng(seed)
    v = np.array([f(rng.integers(n, size=n)) for _ in range(B)], float)
    return np.nanpercentile(v, [2.5, 97.5])


def auc(x, ruim):
    """Probabilidade de o indicador ser menor em quem fica em até 58%."""
    if ruim.all() or not ruim.any():
        return np.nan
    u = stats.rankdata(x)[~ruim].sum() - (~ruim).sum() * ((~ruim).sum() + 1) / 2
    return u / (ruim.sum() * (~ruim).sum())


def fora_da_pessoa(x, ruim):
    """Acusa 'até 58%' quando x < limiar; limiar escolhido nas outras pessoas."""
    prev = np.empty(len(x), bool)
    for i in range(len(x)):
        o = np.arange(len(x)) != i
        c = np.sort(np.unique(x[o]))
        lim = np.r_[c[0] - 1, (c[1:] + c[:-1]) / 2, c[-1] + 1]
        j = [((x[o] < L) & ruim[o]).sum() / ruim[o].sum() + ((x[o] >= L) & ~ruim[o]).sum() / (~ruim[o]).sum() for L in lim]
        prev[i] = x[i] < lim[int(np.argmax(np.round(j, 12)))]
    return prev


def wilson(k, n):
    ci = stats.binomtest(int(k), int(n)).proportion_ci(method="wilson")
    return f"{k}/{n} = {100 * k / n:.0f}% [{100 * ci.low:.0f}, {100 * ci.high:.0f}]"


def d_ic(a, b):
    c = comum.comparar(a, b)
    return f"{c['dif']:+.2f} [{c['ic_inf']:+.2f}, {c['ic_sup']:+.2f}] p {c['p_wilcoxon']:.4f} melhoram {c['melhoram']} pioram {c['pioram']}"


def relatar(pasta, saida, so_conferir=False):
    arqs = sorted(a for a in os.listdir(pasta) if a.startswith("s") and a.endswith(".npz") and "tmp" not in a)
    Z = [dict(np.load(f"{pasta}/{a}")) for a in arqs]
    suj = np.array([int(a[1:3]) for a in arqs])
    ac = lambda k: np.array([z[k].mean() for z in Z])
    # conferência com as fases anteriores
    ref = pd.concat([pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase{f}/por_pessoa.csv") for f in (1, 2)])
    dif = 0
    for k, m, c, n in [("fixo", "fixo", 8, 40), ("cumulativo", "cumulativo", 8, 40), ("cumulativo_80", "cumulativo", 8, 80),
                       ("cumulativo_20c", "cumulativo", 20, 40), ("fixo_20c", "fixo", 20, 40)] + [(m, m, 8, 40) for m in LISTA_B]:
        q = ref[(ref.metodo == m) & (ref.canais == c) & (ref.n_calib == n)].set_index("sujeito").acc
        assert len(q) == 54
        dif = max(dif, abs(q.loc[suj].values - ac(f"entre_{k}")).max())
    B = len(Z[0]["nulas"])
    out = [f"Fase 3 | {len(Z)} pessoas | {B} permutações | conferência com as Fases 1 e 2 (9 medidas): maior diferença {100 * dif:.6f} pontos"]
    print(out[0])
    assert dif < 1e-5, "bases não reproduzidas: parar"
    if so_conferir or len(Z) < 54:
        return
    os.makedirs(saida, exist_ok=True)
    nomes = [str(x) for x in Z[0]["nomes"]]
    N = np.stack([z["nulas"] for z in Z])                 # pessoa x permutação x medida
    ix = {n: i for i, n in enumerate(nomes)}
    out.append("Acerto médio sob permutação (%): " + ", ".join(f"{n} {100 * N[:, :, i].mean():.2f}" for n, i in ix.items()))

    # p por pessoa, observado e nulo
    def ps(cols, chaves):
        obs = np.max([ac(k) for k in chaves], 0)
        nul = N[:, :, [ix[c] for c in cols]].max(2)
        return np.array([p_obs(nul[i], obs[i]) for i in range(54)]), np.stack([p_nulo(nul[i]) for i in range(54)]), nul
    P, PN, crit = {}, {}, {}
    for d in (1, 2):
        for nome, cols in ((f"dia{d}", [f"propria_{d}", f"transf_{d}"]), (f"dia{d}_propria", [f"propria_{d}"]), (f"dia{d}_transf", [f"transf_{d}"])):
            P[nome], PN[nome], nul = ps(cols, cols)
            crit[nome] = nul
    for r, L in (("A", LISTA_A), ("B", LISTA_B)):
        P["M" + r], PN["M" + r], crit["M" + r] = ps(L, [f"entre_{m}" for m in L])
    base = {"A": ac("entre_fixo"), "B": ac("entre_cumulativo")}
    baseN = {"A": N[:, :, ix["fixo"]], "B": N[:, :, ix["cumulativo"]]}
    ok = {r: base[r] > 0.585 for r in "AB"}
    T = pd.DataFrame(dict(sujeito=suj, fixo=base["A"], cumulativo=base["B"], **{m: ac(f"entre_{m}") for m in LISTA_B},
                          cumulativo_20canais=ac("entre_cumulativo_20c"), propria_dia1=ac("propria_1"), transf_dia1=ac("transf_1"),
                          propria_dia2=ac("propria_2"), transf_dia2=ac("transf_2"),
                          propria_dia1_20canais=ac("propria_1_20c"), transf_dia1_20canais=ac("transf_1_20c"),
                          propria_dia2_20canais=ac("propria_2_20c"), transf_dia2_20canais=ac("transf_2_20c"),
                          p_dia1=P["dia1"], p_dia2=P["dia2"], p_metodos_A=P["MA"], p_metodos_B=P["MB"],
                          sep40=[float(z["sep40"]) for z in Z], vc40=[float(z["vc40"]) for z in Z], sep100=[float(z["sep100"]) for z in Z]))
    for r in "AB":
        T["perfil_" + r] = [perfil(ok[r][i], P["M" + r][i], P["dia1"][i], P["dia2"][i]) for i in range(54)]
        T["subtipo_" + r] = [subtipo(P["dia1"][i], P["dia2"][i]) if T["perfil_" + r][i] == "indefinido" else "" for i in range(54)]
    grupos = {"54": np.ones(54, bool), "A": ~ok["A"], "B": ~ok["B"]}

    out.append(f"\n1. ACERTO DENTRO DA SESSÃO (blocos), média % | grupos: 54, recorte A = {(~ok['A']).sum()}, recorte B = {(~ok['B']).sum()}")
    for k in ("propria_1", "transf_1", "propria_2", "transf_2", "propria_1_20c", "transf_1_20c", "propria_2_20c", "transf_2_20c"):
        a = ac(k)
        m, lo, hi = est.ic(a)
        out.append(f"  {k:<14} 54: {100 * m:.1f} [{100 * lo:.1f}, {100 * hi:.1f}] >=70: {(a >= .7 - 1e-9).sum()} <=58: {(a < .585).sum()} | "
                   + " | ".join(f"{g}: {100 * a[grupos[g]].mean():.1f}, >=59 em {(a[grupos[g]] > .585).sum()}" for g in "AB"))
    out.append("  pessoas com p < 0,05 / p >= 0,20 | " + " | ".join(
        f"{n}: 54 {(P[n] < .05).sum()}/{(P[n] >= .2).sum()}, A {(P[n][grupos['A']] < .05).sum()}/{(P[n][grupos['A']] >= .2).sum()}, "
        f"B {(P[n][grupos['B']] < .05).sum()}/{(P[n][grupos['B']] >= .2).sum()}" for n in ("dia1", "dia2", "dia1_propria", "dia2_propria", "dia1_transf", "dia2_transf")))
    crit5 = {d: np.array([min(x for x in np.arange(.5, .9, .01).round(2) if p_obs(crit[f"dia{d}"][i], x) < .05) for i in range(54)]) for d in (1, 2)}
    crit20 = {d: np.array([min(x for x in np.arange(.4, .9, .01).round(2) if p_obs(crit[f"dia{d}"][i], x) < .20) for i in range(54)]) for d in (1, 2)}
    out.append(f"  acerto mínimo para p < 0,05: mediana {100 * np.median(np.r_[crit5[1], crit5[2]]):.0f} (de {100 * min(crit5[1].min(), crit5[2].min()):.0f} a "
               f"{100 * max(crit5[1].max(), crit5[2].max()):.0f}); para p < 0,20: mediana {100 * np.median(np.r_[crit20[1], crit20[2]]):.0f}")
    k5, k20 = round(100 * np.median(np.r_[crit5[1], crit5[2]])), round(100 * np.median(np.r_[crit20[1], crit20[2]]))
    for q in (.60, .65, .70):
        s, m = stats.binom.sf(k5 - 1, 100, q), stats.binom.cdf(k20 - 1, 100, q)
        out.append(f"  se um método tem acerto verdadeiro {100 * q:.0f}% nos dois dias: detecta em um dia {100 * s:.0f}%, nos dois {100 * s * s:.0f}%; "
                   f"cai em 'sem sinal detectado' {100 * m * m:.0f}% (binomial, um método, dias independentes)")

    out.append("\n2. PERFIS")
    for r in "AB":
        g = ~ok[r]
        L = np.array(contar(T["perfil_" + r]))
        nul = np.stack([contar([perfil(baseN[r][i, b] > .585, PN["M" + r][i, b], PN["dia1"][i, b], PN["dia2"][i, b]) for i in range(54)]) for b in range(B)])
        prop = nul[:, 1:].sum(0) / nul[:, 1:].sum()
        out.append(f"  RECORTE {r} ({g.sum()} pessoas em até 58%)      observado | sob a nula: média das 54 [P2,5; P97,5] | esperado em {g.sum()} se nenhuma tivesse sinal")
        for j, nome in enumerate(PERFIS):
            q = np.percentile(nul[:, j], [2.5, 97.5])
            out.append(f"    {nome:<30} {L[j]:>3} | {nul[:, j].mean():5.1f} [{q[0]:.0f}, {q[1]:.0f}]" + (f" | {prop[j - 1] * g.sum():.1f}" if j else ""))
        out.append(f"    indefinido, subtipos: {T[g]['subtipo_' + r].replace('', np.nan).dropna().value_counts().to_dict()}")
        for nome in PERFIS[1:]:
            out.append(f"    {nome}: pessoas {T[(T['perfil_' + r] == nome)].sujeito.tolist()}")
        sens = {"entre dias antes": contar([perfil(ok[r][i], P["M" + r][i], P["dia1"][i], P["dia2"][i], True) for i in range(54)])}
        for m in ("propria", "transf"):
            sens["só " + m] = contar([perfil(ok[r][i], P["M" + r][i], P[f"dia1_{m}"][i], P[f"dia2_{m}"][i]) for i in range(54)])
        out.append("    sensibilidade (recuperada, entre dias, sem sinal, indefinido): " + "; ".join(f"{k} {v[1:]}" for k, v in sens.items()))
        cat = lambda p: np.where(p < .05, "<0,05", np.where(p < .2, "0,05-0,20", ">=0,20"))
        tab = pd.DataFrame(dict(M=np.where(P["M" + r] < .05, "<0,05", ">=0,05"), d1=cat(P["dia1"]), d2=cat(P["dia2"])))[g].value_counts().sort_index()
        out.append("    cruzamento p_M | p_dia1 | p_dia2: " + "; ".join(f"{' | '.join(k)}: {v}" for k, v in tab.items()))
    saiu = grupos["A"] & ok["B"]
    entrou = ok["A"] & grupos["B"]
    out.append(f"  das {grupos['A'].sum()} do A, {saiu.sum()} passam de 58% com cumulativo: {suj[saiu].tolist()}; continuam {suj[grupos['A'] & grupos['B']].tolist()}; "
               f"entram na faixa {suj[entrou].tolist()}")
    out.append(f"  nas {saiu.sum()} que saíram: fixo {100 * base['A'][saiu].mean():.1f} -> cumulativo {100 * base['B'][saiu].mean():.1f}; p_M(A) < 0,05 em {(P['MA'][saiu] < .05).sum()}")
    cumA = np.array([p_obs(N[i, :, ix["cumulativo"]], base["B"][i]) for i in range(54)])
    out.append(f"  recorte A, cumulativo sozinho com p < 0,05: {(cumA[grupos['A']] < .05).sum()} de {grupos['A'].sum()}: {suj[grupos['A'] & (cumA < .05)].tolist()}")

    out.append("\n3. RUÍDO")
    rng = np.random.default_rng(33)
    for r, b0, L in (("A", "fixo", LISTA_A), ("B", "cumulativo", LISTA_B), ("A, só cumulativo", "fixo", ["cumulativo"])):
        X = np.stack([[z[f"entre_{m}"] for m in [b0] + L] for z in Z]).astype(np.int8)     # pessoa x método x tentativa
        nulm = N[:, :, [ix[m] for m in L]].max(2)
        kc = np.array([min(x for x in np.arange(.5, .9, .01).round(2) if p_obs(nulm[i], x) < .05) for i in range(54)])
        obs_f, obs_r = X[:, 0].mean(1) < .585, X[:, 1:].mean(2).max(1) >= kc - 1e-9
        obs58 = X[:, 1:].mean(2).max(1) > .585
        res = []
        for _ in range(10000):
            Y = np.take_along_axis(X, rng.random(X.shape).argsort(1), 1).mean(2)
            f = Y[:, 0] < .585
            res.append((f.sum(), (f & (Y[:, 1:].max(1) >= kc - 1e-9)).sum(), (f & (Y[:, 1:].max(1) > .585)).sum()))
        res = np.array(res)
        q = np.percentile(res, [2.5, 97.5], axis=0)
        out.append(f"  {r}: em até 58% observado {obs_f.sum()}, esperado com habilidade igual {res[:, 0].mean():.1f} [{q[0, 0]:.0f}, {q[1, 0]:.0f}] | recuperadas (p<0,05) "
                   f"observado {(obs_f & obs_r).sum()}, esperado {res[:, 1].mean():.1f} [{q[0, 1]:.0f}, {q[1, 1]:.0f}] | algum método acima de 58%: observado {(obs_f & obs58).sum()}, "
                   f"esperado {res[:, 2].mean():.1f} [{q[0, 2]:.0f}, {q[1, 2]:.0f}]")
    for r in "AB":
        k = np.round(100 * base[r]).astype(int)
        a, b = beta_binomial(k)
        pr = np.array([stats.betabinom.sf(58, 100, a + x, b + 100 - x) for x in k])
        esp = (100 * (a + k) / (a + b + 100))[grupos[r]].mean()
        out.append(f"  regressão à média, recorte {r}: beta({a:.1f}, {b:.1f}); das {grupos[r].sum()}, {pr[grupos[r]].sum():.1f} passariam de 58% em um novo teste igual; média esperada {esp:.1f} (observada {k[grupos[r]].mean():.1f})")

    out.append("\n4. CUSTO DE MUDAR DE DIA (8 canais): transf dentro do dia 2 menos cumulativo com 80 tentativas do dia 1")
    for g, m in grupos.items():
        out.append(f"  {g:<3} (n={m.sum()}) {100 * ac('transf_2')[m].mean():.2f} x {100 * ac('entre_cumulativo_80')[m].mean():.2f}: {d_ic(ac('transf_2')[m], ac('entre_cumulativo_80')[m])}")

    out.append("\n5. 20 menos 8 canais")
    for k8, k20 in (("entre_cumulativo", "entre_cumulativo_20c"), ("propria_1", "propria_1_20c"), ("transf_1", "transf_1_20c"), ("propria_2", "propria_2_20c"), ("transf_2", "transf_2_20c")):
        for g, m in grupos.items():
            out.append(f"  {k8:<17} {g:<3} {100 * ac(k8)[m].mean():.1f} -> {100 * ac(k20)[m].mean():.1f}: {d_ic(ac(k20)[m], ac(k8)[m])}")
    for r, b0 in (("A", "fixo"), ("B", "cumulativo")):
        X8, X20 = [np.stack([z[f"entre_{k}"] for z in Z]).astype(float) for k in ("cumulativo", "cumulativo_20c")]
        S8, S20 = [np.stack([z[f"entre_{b0}{k}"] for z in Z]).astype(float) for k in ("", "_20c")]   # medida que faz a seleção
        res = []
        for _ in range(10000):
            t = rng.random(X8.shape) < .5
            a8, a20 = np.where(t, X20, X8), np.where(t, X8, X20)
            f = np.where(t, S20, S8).mean(1) < .585          # a mesma troca vale para a seleção
            res.append(((a20 - a8)[f].mean(), (a20[f].mean(1) > .585).sum(), f.sum()))
        res = np.array(res)
        q = np.percentile(res, [2.5, 97.5], axis=0)
        m = grupos[r]
        out.append(f"  recorte {r}: passam de 58% com 20 canais {(X20[m].mean(1) > .585).sum()} de {m.sum()}: {suj[m & (X20.mean(1) > .585)].tolist()} | sem diferença real: ganho esperado "
                   f"{100 * res[:, 0].mean():+.1f} [{100 * q[0, 0]:+.1f}, {100 * q[1, 0]:+.1f}], passariam {res[:, 1].mean():.1f} [{q[0, 1]:.0f}, {q[1, 1]:.0f}] de {res[:, 2].mean():.1f}")

    out.append("\n6. INDICADORES DA CALIBRAÇÃO x acerto no dia 2 (cumulativo, 8 canais)")
    alvo, ruim = base["B"], ~ok["B"]
    for k in ("sep40", "vc40", "sep100"):
        x = T[k].values
        rho, p = stats.spearmanr(x, alvo)
        lo, hi = boot(lambda i: stats.spearmanr(x[i], alvo[i]).statistic, 54)
        al, ah = boot(lambda i: auc(x[i], ruim[i]), 54)
        pr = fora_da_pessoa(x, ruim)
        out.append(f"  {k:<7} Spearman {rho:+.2f} [{lo:+.2f}, {hi:+.2f}] p {p:.4f} | AUC {auc(x, ruim):.2f} [{al:.2f}, {ah:.2f}] | limiar fora da pessoa: sensibilidade "
                   f"{wilson((pr & ruim).sum(), ruim.sum())}, especificidade {wilson((~pr & ~ruim).sum(), (~ruim).sum())}")

    out.append("\n7. PESO NA MÉDIA (8 canais, cumulativo, 40 tentativas)")
    for nome in PERFIS:
        m = (T.perfil_B == nome).values
        if m.any():
            out.append(f"  {nome:<30} n={m.sum():>2} cumulativo {100 * base['B'][m].mean():.1f} | transf dentro do dia 2 {100 * ac('transf_2')[m].mean():.1f}")
    T.round(4).to_csv(f"{saida}/por_pessoa.csv", index=False)
    print("\n".join(out[1:]))
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = dict((a[2:].split("=") + ["1"])[:2] for a in sys.argv[1:] if a.startswith("--"))
    if pos[0] == "rodar":
        rodar(pos[1], pos[2], int(opc.get("pessoas", 54)), int(opc.get("perm", 1000)), "retomar" in opc)
    else:
        relatar(*pos[1:3])
