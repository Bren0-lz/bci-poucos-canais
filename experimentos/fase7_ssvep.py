"""
Fase 7: controle por SSVEP que saiba ficar parado. Protocolo: resultados/agente/fase7/protocolo.md.

    python experimentos/fase7_ssvep.py parada  <NOTAS> <SAIDA>       regra de parada, só com o dia 1 do Lee2019
    python experimentos/fase7_ssvep.py relatar <NOTAS> <SAIDA>       dia 2 do Lee2019 e Kalunga2016, pontuado uma única vez

<NOTAS> vem de fase7_dados.py preparar. Limiar, média e desvio de cada pessoa vêm só das outras pessoas.
"""
import os
import sys

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

SEGUIDAS, PAUSA, BLOCOS = 5, 8, 4
TETO, META = 0.5, 1.0                                   # falsos/min: alvo da calibração (com margem) e limite avaliado
DUR_T, DUR_I = 2.0, 3.5                                  # segundos de decisão por tentativa e por intervalo
GRADE, GRADE_P = np.round(np.arange(0, 10.001, 0.05), 2), np.round(np.arange(0, 1.001, 0.01), 2)
N, PESSOAS_LEE, PESSOAS_KAL = 4, range(1, 55), range(1, 13)   # luzes no Lee2019


# ------------------------------------------------------------------ regra de ação
def comandos(escolha, forca, limiar, seguidas=SEGUIDAS):
    """escolha: luz (-1 = nenhuma) e forca, (trecho, decisão). Devolve (quantos, decisão do primeiro ou -1, luz do primeiro ou -1)."""
    n, K = escolha.shape
    quantos, primeiro, qual = np.zeros(n, int), np.full(n, -1), np.full(n, -1)
    conta, anterior, livre = np.zeros(n, int), np.full(n, -1), np.zeros(n, int)
    for k in range(K):
        passa = (escolha[:, k] >= 0) & (forca[:, k] > limiar) & (k >= livre)
        conta = np.where(passa, np.where(escolha[:, k] == anterior, conta + 1, 1), 0)
        anterior = np.where(passa, escolha[:, k], -1)
        age = conta >= seguidas
        novo = age & (quantos == 0)
        primeiro[novo], qual[novo] = k, escolha[novo, k]
        quantos += age
        livre[age], conta[age], anterior[age] = k + PAUSA, 0, -1
    return quantos, primeiro, qual


def decidir(z, comando, variante):
    """Notas (trecho, decisão, luz) -> (escolha, força). comando: máscara das luzes que comandam."""
    so = np.where(comando, z, -np.inf)
    esc = so.argmax(-1)
    if variante == "concorre":
        o = np.sort(z, -1)
        esc, forca = z.argmax(-1), o[..., -1] - o[..., -2]
        return np.where(comando[esc], esc, -1), forca
    return esc, so.max(-1)                               # direto, limiar_confirma e treinada


def pico(escolha, forca):
    """Força do melhor trecho de 5 decisões seguidas na mesma luz: há comando se, e só se, ela passa do limiar.
    Vale porque, com 9 ou 15 decisões, a pausa só deixa caber um comando confirmado por trecho."""
    n, K = escolha.shape
    r = np.full(n, -np.inf)
    for k in range(K - SEGUIDAS + 1):
        e, f = escolha[:, k:k + SEGUIDAS], forca[:, k:k + SEGUIDAS].min(1)
        r = np.maximum(r, np.where((e == e[:, :1]).all(1) & (e[:, 0] >= 0), f, -np.inf))
    return r


# ------------------------------------------------------------------ notas
def abrir(notas, nome, montagem):
    z = np.load(f"{notas}/{nome}.npz")
    d = dict(y=z["y"], v=z["valida"], g=z["gravacao"], T=np.arctanh(z["T_" + montagem]))
    if "I_" + montagem in z:
        d.update(I=np.arctanh(z["I_" + montagem]), livre=z["livre"] & z["valida"])
    return d


def valido(d):
    return d["v"].mean() >= 0.8


def repouso(d):
    """Correlações em repouso, uma linha por janela: intervalos no Lee2019, repousos no Kalunga2016."""
    x = d["I"][d["livre"]] if "I" in d else d["T"][d["v"] & (d["y"] == -1)]
    return x.reshape(-1, x.shape[-1])


def norma(outros):
    x = np.concatenate([repouso(d) for d in outros])
    return x.mean(0), x.std(0, ddof=1)


def padronizar(d, nm):
    r = dict(d)
    for k in ("T", "I"):
        if k in d:
            r[k] = (d[k] - nm[0]) / nm[1]
    return r


def papeis(d):
    """[(luz neutra ou None, máscara dos comandos)]"""
    if "I" not in d:
        return [(None, np.ones(3, bool))]
    return [(k, np.arange(N) != k) for k in range(N)]


def sem_intencao(d, neutra):
    """Tentativas em que não se deve agir: olhando a luz neutra (Lee2019) ou o ponto fixo (Kalunga2016)."""
    return d["v"] & (d["y"] == (-1 if neutra is None else neutra))


# ------------------------------------------------------------------ limiar, só com as outras pessoas
def curvas(d, variante, grade):
    """Falsos/min para cada limiar, média dos papéis: (em A ou C, em B ou None)."""
    a, b = [], []
    for neutra, com in papeis(d):
        p = pico(*decidir(d["T"][sem_intencao(d, neutra)], com, variante))
        a.append(60 / DUR_T * (p[:, None] > grade).mean(0))
        if "I" in d:
            p = pico(*decidir(d["I"][d["livre"]], com, variante))
            b.append(60 / DUR_I * (p[:, None] > grade).mean(0))
    return np.mean(a, 0), np.mean(b, 0) if b else None


def escolher_limiar(outros, variante, grade):
    """Menor limiar em que a média das outras pessoas fica em até TETO falsos/min em todas as situações."""
    c = [curvas(d, variante, grade) for d in outros]
    ok = np.mean([x[0] for x in c], 0) <= TETO + 1e-9
    if c[0][1] is not None:
        ok &= np.mean([x[1] for x in c], 0) <= TETO + 1e-9
    return grade[np.flatnonzero(ok)[0]] if ok.any() else np.inf


# ------------------------------------------------------------------ variante treinada na pessoa
def _exemplos(d, linhas):
    """Janelas a cada 1 s (tentativas) e nas pontas e no meio (intervalos); classe 4 = nada."""
    t, i = linhas & d["v"], linhas & d["livre"]
    X = np.concatenate([d["T"][t][:, [0, 4, 8]].reshape(-1, N), d["I"][i][:, [0, 7, 14]].reshape(-1, N)])
    return X, np.concatenate([np.repeat(d["y"][t], 3), np.full(3 * i.sum(), N)])


def treinar(d, linhas):
    return LogisticRegression(class_weight="balanced", max_iter=1000).fit(*_exemplos(d, linhas))


def probabilidades(m, d):
    r = dict(d)
    for k in ("T", "I"):
        x = np.nan_to_num(d[k])
        r[k] = m.predict_proba(x.reshape(-1, N))[:, :N].reshape(x.shape)
    return r


def validacao(d):
    """Probabilidades do dia 1 com 4 blocos cronológicos, cada um previsto pelos outros três."""
    b = np.arange(len(d["y"])) * BLOCOS // len(d["y"])
    r = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in d.items()}
    for q in range(BLOCOS):
        p = probabilidades(treinar(d, b != q), d)
        for k in ("T", "I"):
            r[k][b == q] = p[k][b == q]
    return r


# ------------------------------------------------------------------ medidas de uma pessoa
def medir(d, variante, limiar):
    """Uma linha por papel. `d` já em notas ou probabilidades."""
    L, seg = [], 1 if variante == "direto" else SEGUIDAS
    lim = -np.inf if variante == "direto" else limiar
    for neutra, com in papeis(d):
        q, k, l = comandos(*decidir(d["T"], com, variante), lim, seg)
        a, c = sem_intencao(d, neutra), d["v"] & (d["y"] >= 0)
        if neutra is not None:
            c &= d["y"] != neutra
        ok = c & (l == d["y"])
        r = dict(neutra=neutra, n_sem=a.sum(), falsos=q[a].sum(), falsos_min=60 * q[a].sum() / DUR_T / a.sum(), n_com=c.sum(),
                 corretos=100 * ok.sum() / c.sum(), trocados=100 * (c & (l >= 0) & ~ok).sum() / c.sum(), perdidos=100 * (c & (l < 0)).sum() / c.sum(),
                 tempo=np.median(k[ok]) * 0.25 if ok.any() else np.nan, agiu=(q[a | c] > 0).mean())
        if "I" in d:
            q = comandos(*decidir(d["I"][d["livre"]], com, variante), lim, seg)[0]
            r.update(falsos_int=60 * q.sum() / DUR_I / len(q))
        L.append(r)
    return pd.DataFrame(L)


def ideal(d, variante, grade):
    """NÃO utilizável: menor limiar com até 1 falso/min no próprio teste -> corretos."""
    a, b = curvas(d, variante, grade)
    ok = (a <= META + 1e-9) & (True if b is None else b <= META + 1e-9)
    return medir(d, variante, grade[np.flatnonzero(ok)[0]]).corretos.mean() if ok.any() else 0.0


def quatro_luzes(d):
    """Acerto entre as luzes pela maior nota média das 9 decisões."""
    t = d["v"] & (d["y"] >= 0)
    return 100 * (d["T"][t].mean(1).argmax(-1) == d["y"][t]).mean()


# ------------------------------------------------------------------ experimento
def base_lee(notas, montagem, teste):
    """{pessoa: (calibração, dia de teste em notas, dia 1 em notas)}. teste = 1 (regra de parada) ou 2."""
    D1 = {s: abrir(notas, f"lee_s{s:02d}_d1", montagem) for s in PESSOAS_LEE}
    D1 = {s: d for s, d in D1.items() if valido(d)}
    r = {}
    for s in D1:
        nm = norma([D1[o] for o in D1 if o != s])
        Z = {o: padronizar(D1[o], nm) for o in D1}
        T = Z[s] if teste == 1 else padronizar(abrir(notas, f"lee_s{s:02d}_d2", montagem), nm)
        if valido(T):
            r[s] = dict(outros=[Z[o] for o in Z if o != s], dia1=Z[s], teste=T)
    return r


def rodar_lee(notas, montagem, variantes, teste):
    B, L = base_lee(notas, montagem, teste), []
    cv = {s: validacao(b["dia1"]) for s, b in B.items()} if "treinada" in variantes else {}
    for s, b in B.items():
        extra = dict(luzes4=quatro_luzes(b["teste"]))
        for v in variantes:
            if v == "treinada":
                lim = escolher_limiar([cv[o] for o in cv if o != s], v, GRADE_P)
                T = cv[s] if teste == 1 else probabilidades(treinar(b["dia1"], np.ones(len(b["dia1"]["y"]), bool)), b["teste"])
            else:
                lim, T = np.nan if v == "direto" else escolher_limiar(b["outros"], v, GRADE), b["teste"]
            m = medir(T, v, lim).assign(sujeito=s, variante=v, limiar=lim, **extra)
            m["ideal"] = np.nan if v == "direto" else ideal(T, v, GRADE_P if v == "treinada" else GRADE)
            L.append(m)
            if v == "concorre":                          # híbrido: só uma luz comanda (as outras são neutras)
                h = []
                for f in range(N):
                    com, t = np.arange(N) == f, T["v"]
                    q = comandos(*decidir(T["T"], com, v), lim)[0]
                    h.append((100 * (q[t & (T["y"] == f)] > 0).mean(), 60 * q[t & (T["y"] != f)].mean() / DUR_T))
                L[-1] = m.assign(liga=np.mean([x[0] for x in h]), liga_falsos=np.mean([x[1] for x in h]))
    return pd.concat(L).assign(base="lee", montagem=montagem)


def rodar_kalunga(notas, montagem, variantes):
    D = {s: abrir(notas, f"kal_s{s:02d}", montagem) for s in PESSOAS_KAL}
    D, L = {s: d for s, d in D.items() if valido(d)}, []
    for s in D:
        nm = norma([D[o] for o in D if o != s])
        Z = {o: padronizar(D[o], nm) for o in D}
        for v in variantes:
            lim = np.nan if v == "direto" else escolher_limiar([Z[o] for o in Z if o != s], v, GRADE)
            m = medir(Z[s], v, lim).assign(sujeito=s, variante=v, limiar=lim, luzes4=quatro_luzes(Z[s]))
            m["ideal"] = np.nan if v == "direto" else ideal(Z[s], v, GRADE)
            for nome, bloco in (("em_bloco", True), ("misturado", False)):
                g = [k for k in np.unique(Z[s]["g"]) if (Z[s]["y"][Z[s]["g"] == k][:8] == -1).all() == bloco]
                q = np.isin(Z[s]["g"], g) & sem_intencao(Z[s], None)
                m["falsos_" + nome] = 60 * comandos(*decidir(Z[s]["T"][q], np.ones(3, bool), v), -np.inf if v == "direto" else lim,
                                                    1 if v == "direto" else SEGUIDAS)[0].mean() / DUR_T if q.any() else np.nan
            L.append(m)
    return pd.concat(L).assign(base="kalunga", montagem=montagem)


def ic(a):
    a = np.asarray(a, float)
    return "{:.2f} [{:.2f}; {:.2f}]".format(*est.ic(a)) if len(a) > 1 else f"{a.mean():.2f}"


def resumo(P, titulo):
    r = ["", titulo]
    for v, g in P.groupby(level=0, sort=False):
        linha = f"  {v:16s} falsos/min {'A' if 'falsos_int' in g and g.falsos_int.notna().all() else 'C'} {ic(g.falsos_min)}"
        if "falsos_int" in g and g.falsos_int.notna().all():
            linha += f"; B {ic(g.falsos_int)}"
        r.append(linha + f"; corretos {ic(g.corretos)}; trocados {ic(g.trocados)}; perdidos {g.perdidos.mean():.1f}")
    return r


def principal(L, K):
    """Teste único e critérios. L, K: médias por pessoa, índice (variante, sujeito)."""
    a, b = L.loc["concorre"], L.loc["limiar_confirma"]
    d = (a.corretos - b.corretos).round(9)
    p = est.wil(d)
    k = K.loc["concorre"]
    c1 = bool(d.mean() > 0 and p < 0.05)
    c2 = [bool(x.mean() <= 1) for x in (a.falsos_min, a.falsos_int, k.falsos_min)]
    c3 = [bool(a.corretos.mean() >= 80), bool(a.trocados.mean() <= 5)]
    f = (a.falsos_min - b.falsos_min).round(9)
    return [f"pessoas: Lee2019 {len(a)}, Kalunga2016 {len(k)}", "", "TESTE PRINCIPAL, comandos corretos: concorre - limiar_confirma (Lee2019, dia 2)",
            f"  {ic(a.corretos)} x {ic(b.corretos)}; diferença {ic(d)}; Wilcoxon p {p:.4g}; melhoram {(d > 0).sum()}, pioram {(d < 0).sum()}, iguais {(d == 0).sum()}",
            f"  1. mais corretos com p < 0,05: {c1}",
            f"  2. até 1 falso/min: A {ic(a.falsos_min)} -> {c2[0]}; B {ic(a.falsos_int)} -> {c2[1]}; C {ic(k.falsos_min)} -> {c2[2]}",
            f"  3. ao menos 80% corretos: {ic(a.corretos)} -> {c3[0]}; até 5% trocados: {ic(a.trocados)} -> {c3[1]}",
            f"  SUCESSO (os três): {c1 and all(c2) and all(c3)}",
            f"  falsos em A, concorre - limiar_confirma (teste da proposta, secundário): {ic(f)}; p {est.wil(f):.4g}",
            f"  pessoas que cumprem sozinhas os limites no Lee2019: {((a.falsos_min <= 1) & (a.falsos_int <= 1) & (a.corretos >= 80) & (a.trocados <= 5)).sum()} de {len(a)}"], (c1, c2, c3)


media = lambda T: T.groupby(["variante", "sujeito"], sort=False).mean(numeric_only=True).drop(columns="neutra", errors="ignore")


def relatorio(notas):
    vs = ["direto", "limiar_confirma", "concorre", "treinada"]
    T = [rodar_lee(notas, "seis", vs, 2), rodar_lee(notas, "tres", ["concorre"], 2), rodar_lee(notas, "testa", ["concorre"], 2),
         rodar_kalunga(notas, "seis", vs[:3]), rodar_kalunga(notas, "tres", ["concorre"])]
    L, L3, Lt, K, K3 = map(media, T)
    r, crit = principal(L, K)
    r += resumo(L, "LEE2019, dia 2, 6 canais (média das pessoas [IC95])")
    p = L.loc["concorre"].agiu.mean()
    r += [f"  acaso            falsos/min A {30 * p:.2f}; corretos {100 * p / 3:.1f}; trocados {200 * p / 3:.1f}"]
    r += resumo(L3, "LEE2019, 3 canais") + resumo(Lt, "LEE2019, so_testa (Fp1 e Fp2)")
    r += resumo(K, "KALUNGA2016, 6 canais; C = olhar parado com as luzes piscando") + resumo(K3, "KALUNGA2016, 3 canais")
    k = K.loc["concorre"]
    r += [f"  concorre, repousos em bloco: {ic(k.falsos_em_bloco.dropna())} ({k.falsos_em_bloco.notna().sum()} pessoas); misturados: {ic(k.falsos_misturado.dropna())} ({k.falsos_misturado.notna().sum()} pessoas)",
          f"  falsos no total em C: {int(k.falsos.sum())} em {k.n_sem.sum() * 2 / 60:.1f} min"]
    r += ["", "POR LUZ NEUTRA, concorre, 6 canais"]
    for n, g in T[0][T[0].variante == "concorre"].groupby("neutra"):
        r.append(f"  {[5.45, 6.67, 8.57, 12.0][int(n)]} Hz: falsos/min A {g.falsos_min.mean():.2f}; B {g.falsos_int.mean():.2f}; corretos {g.corretos.mean():.1f}")
    c = L.loc["concorre"]
    r += ["", f"TEMPO: comando correto sai {2 + c.tempo.mean():.2f} s após a luz acender (Lee2019, concorre)",
          f"ENTRE AS 4 LUZES, sabendo que a pessoa olha para uma: 6 canais {ic(c.luzes4)}; 3 canais {ic(L3.loc['concorre'].luzes4)}; testa {ic(Lt.loc['concorre'].luzes4)}; Kalunga2016, 3 luzes {ic(k.luzes4)}",
          f"  pessoas abaixo de 70%, 6 canais: {(c.luzes4 < 70).sum()} de {len(c)}"]
    f1 = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase1/por_pessoa.csv")
    m = f1[(f1.metodo == "cumulativo") & (f1.canais == 8) & (f1.n_calib == 40)].set_index("sujeito").acc * 100
    m = m.reindex(c.index)
    r += [f"IMAGÉTICA nas mesmas pessoas (2 lados, 40 tentativas, Fase 1): {ic(m)}",
          f"HÍBRIDO: uma luz liga em {ic(c.liga)}% com {ic(c.liga_falsos)} falsos/min em A; corretos com a imagética {ic(c.liga * m / 100)}",
          "", "LIMIAR IDEAL, NÃO UTILIZÁVEL (escolhido no teste): corretos com até 1 falso/min na própria pessoa"]
    for nome, P in (("Lee2019", L), ("Kalunga2016", K)):
        r += [f"  {nome} {v:16s} {ic(g.ideal)}" for v, g in P.groupby(level=0, sort=False) if v != "direto"]
    r += ["", "LIMIARES: " + "; ".join(f"{n} {v} {g.limiar.min():.2f} a {g.limiar.max():.2f}" for n, P in (("Lee2019", L), ("Kalunga2016", K)) for v, g in P.groupby(level=0, sort=False) if v != "direto")]
    return "\n".join(r) + "\n", pd.concat(T), crit


def parada(notas):
    T = rodar_lee(notas, "seis", ["limiar_confirma", "concorre", "treinada"], 1)
    P = media(T)
    c = P.loc["concorre"]
    segue = c.luzes4.mean() >= 70 and c.corretos.mean() >= 50
    r = [f"DIA 1 do Lee2019, {len(c)} pessoas. 4 luzes: {ic(c.luzes4)}% (mínimo 70); concorre, comandos corretos: {ic(c.corretos)}% (mínimo 50)",
         f"regra de parada: {'SEGUE' if segue else 'PARA'}"] + resumo(P, "limiar das outras pessoas")
    return "\n".join(r) + "\n", T


if __name__ == "__main__":
    nome = "parada" if sys.argv[1] == "parada" else "numeros"
    assert not os.path.exists(f"{sys.argv[3]}/{nome}.txt"), "já pontuado: a rodada é única"
    texto, T = parada(sys.argv[2]) if nome == "parada" else relatorio(sys.argv[2])[:2]
    with open(f"{sys.argv[3]}/{nome}.txt", "w", encoding="utf-8") as f:
        f.write(texto)
    T.round(4).to_csv(f"{sys.argv[3]}/{'parada_por_pessoa' if nome == 'parada' else 'por_pessoa'}.csv", index=False)
    print(texto)
