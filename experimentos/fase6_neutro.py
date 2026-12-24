"""
Fase 6: ficar parado em repouso. Protocolo: resultados/agente/fase6/protocolo.md.

    python experimentos/fase6_neutro.py parada  <COVS> <SAIDA>           regra de parada, só com o dia 1
    python experimentos/fase6_neutro.py rodar   <COVS> <PASTA_NOVA>      decisões nos dias 2 a 7
    python experimentos/fase6_neutro.py relatar <PASTA> <SAIDA>          pontuação, uma única vez

<COVS> vem de fase6_dados.py preparar. As funções que decidem não recebem rótulos do teste.
"""
import os
import pickle
import sys
from multiprocessing import get_context

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd
from scipy.linalg import eigh
from scipy.stats import mannwhitneyu
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA

from fase6_dados import INICIOS, SINAIS

PESSOAS, DIAS = range(1, 21), range(2, 8)
PASSO_S, PAUSA, SEGUIDAS, BLOCOS, ALVO = 0.25, 8, 5, 4, 0.60
VARIANTES = ["direto", "limiar", "limiar_confirma", "repouso_confirma"]
idx = lambda a, b: np.flatnonzero((INICIOS >= a * 500) & (INICIOS <= b * 500))
CONDICOES = dict(                                        # sinal, janelas de treino (s), janelas de decisão, duração em s
    principal=("eeg", (1, 2, 3), idx(1, 3), 2.0),
    atraso=("eeg", (2, 3), idx(2, 3), 1.0),
    sem_olhos=("sem_olhos", (1, 2, 3), idx(1, 3), 2.0),
    teta=("teta", (1, 2, 3), idx(1, 3), 2.0),
    so_olhos=("olhos", (1, 2, 3), idx(1, 3), 2.0))
INTERVALO, MAPA = idx(5, 7), idx(-2, 3)


# ------------------------------------------------------------------ alinhamento e classificadores
def raiz_inv(R):
    w, V = np.linalg.eigh(R)
    return (V / np.sqrt(w)) @ V.T


def conter(G, teto):
    """Janelas da grade com potência acima do teto são reduzidas a ele."""
    t = np.trace(G, axis1=1, axis2=2)
    return G * np.minimum(1, np.divide(teto, t, out=np.ones_like(t), where=t > 0))[:, None, None]


def referencia_dia1(G):
    """(R0, n0, teto) de um trecho do dia 1."""
    t = np.trace(G, axis1=1, axis2=2)
    teto = 3 * np.median(t[t > 0])
    G = conter(G[t > 0], teto)
    return G.mean(0), len(G), teto


def referencias(G, antes, R0, n0, teto):
    """R de cada tentativa: R0 e as janelas da grade já encerradas quando a pista aparece."""
    util = np.trace(G, axis1=1, axis2=2) > 0
    soma = np.concatenate([np.zeros((1, *R0.shape)), np.cumsum(conter(G, teto) * util[:, None, None], 0)])
    n = np.concatenate([[0], np.cumsum(util)])
    return (n0 * R0 + soma[antes]) / (n0 + n[antes])[:, None, None]


def alinhar(C, R):
    """C: (tentativa, janela, canais, canais); R: uma matriz ou uma por tentativa."""
    A = raiz_inv(R) if R.ndim == 2 else np.stack([raiz_inv(r) for r in R])[:, None]
    return A @ C @ A


class Decodificador:
    """CSP + LDA. relativa=True divide a potência de cada filtro pela soma, como na linha de base."""

    def __init__(self, C, y, relativa):
        S0, S1 = C[y == 0].mean(0), C[y == 1].mean(0)
        V = eigh(S0, S0 + S1)[1]
        k = min(6, len(V) - len(V) % 2) // 2
        self.W, self.relativa = np.concatenate([V[:, :k], V[:, -k:]], 1), relativa
        self.lda = LDA(solver="lsqr", shrinkage="auto", priors=[0.5, 0.5]).fit(self.atributos(C), y)

    def atributos(self, C):
        v = np.einsum("ij,...ik,kj->...j", self.W, C, self.W)
        return np.log(v / v.sum(-1, keepdims=True) if self.relativa else v)

    def nota(self, C):
        """Logito da classe 1; NaN onde a janela não existe."""
        f = self.atributos(np.nan_to_num(C) + np.isnan(C) * np.eye(C.shape[-1]))
        r = f @ self.lda.coef_[0] + self.lda.intercept_[0]
        return np.where(np.isnan(C[..., 0, 0]), np.nan, r)


def exemplos(A, y, treino):
    """Janelas de treino empilhadas -> ((C, lado), (C, mão))."""
    X = A[:, np.concatenate([idx(t, t) for t in treino])]
    m = y < 3
    f = lambda q, r: (X[q].reshape(-1, *X.shape[2:]), np.repeat(r[q], X.shape[1]))
    return f(y < 2, y), f(m, (y < 2).astype(int))


def treinar(fontes, alvo):
    """fontes: lista de exemplos(), uma por pessoa; alvo: exemplos() da calibração. Devolve (lado, mão)."""
    r = []
    for k, relativa in ((0, True), (1, False)):
        Cs, ys = np.concatenate([f[k][0] for f in fontes]), np.concatenate([f[k][1] for f in fontes])
        C, y = alvo[k]
        rep = max(1, round(len(ys) / len(fontes) / len(y)))
        r.append(Decodificador(np.concatenate([Cs, np.repeat(C, rep, 0)]), np.concatenate([ys, np.repeat(y, rep)]), relativa))
    return r


# ------------------------------------------------------------------ regra de ação
def comandos(lado, mao, variante, limiar):
    """lado, mao: logitos (tentativa, decisão). Devolve (quantos, decisão do primeiro ou -1, lado do primeiro ou -1)."""
    n, K = lado.shape
    d = (lado > 0).astype(int)
    p = 1 / (1 + np.exp(-np.abs(lado))) if variante != "repouso_confirma" else 1 / (1 + np.exp(-mao))
    passa = np.ones((n, K), bool) if variante == "direto" else p > limiar
    seguidas = SEGUIDAS if variante.endswith("confirma") else 1
    quantos, primeiro, qual = np.zeros(n, int), np.full(n, -1), np.full(n, -1)
    conta, anterior, livre = np.zeros(n, int), np.full(n, -1), np.zeros(n, int)
    for k in range(K):
        conta = np.where(passa[:, k], np.where(d[:, k] == anterior, conta + 1, 1), 0)
        anterior = np.where(passa[:, k], d[:, k], -1)
        conta[k < livre] = 0                             # durante a pausa nada se acumula
        age = conta >= seguidas
        novo = age & (quantos == 0)
        primeiro[novo], qual[novo] = k, d[novo, k]
        quantos += age
        livre[age] = k + PAUSA
        conta[age] = 0
    return quantos, primeiro, qual


def grade_limiares(variante):
    return np.round(np.arange(0 if variante == "repouso_confirma" else 50, 100) / 100, 2)


def escolher_limiar(lado, mao, y, variante):
    """Maior limiar com ao menos 60% dos comandos corretos; se nenhum chegar, o que acerta mais. Só tentativas de mão da calibração."""
    g = grade_limiares(variante)
    c = np.array([(comandos(lado, mao, variante, t)[2] == y).mean() for t in g])
    ok = np.flatnonzero(c >= ALVO - 1e-9)
    j = ok[-1] if len(ok) else np.flatnonzero(c == c.max())[-1]
    return g[j], c[j]


# ------------------------------------------------------------------ uma pessoa
def abrir(covs, s, d):
    z = np.load(f"{covs}/s{s:02d}_d{d}.npz")
    return {k: z[k] for k in z.files}


def dia1_valido(covs, s):
    D = abrir(covs, s, 1)
    return dia_valido(D)


def fontes_de(covs, s):
    return [f for f in PESSOAS if f != s and dia1_valido(covs, f)]


def exemplos_fonte(covs, s, cond, misturar=None):
    sinal, treino = CONDICOES[cond][:2]
    D = abrir(covs, s, 1)
    v, y = D["valida"], D["y"] if misturar is None else misturar(D["y"])
    return exemplos(alinhar(D["C_" + sinal][v], referencia_dia1(D["G_" + sinal])[0]), y[v], treino)


def calibrar(D, fontes, cond, misturar=None):
    """Modelo final, referência e limiares de uma pessoa: só dia 1 das fontes e trecho de calibração do alvo."""
    sinal, treino, dec, _ = CONDICOES[cond]
    c, y = int(D["calib"]), D["y"] if misturar is None else misturar(D["y"])
    v = np.flatnonzero(D["valida"][:c])
    R0, n0, teto = referencia_dia1(D["G_" + sinal][:int(D["grade_calib"])])
    A, y = alinhar(D["C_" + sinal][v], R0), y[v]
    ordem_mao = np.cumsum(D["y"][:c] < 2)[v] - (D["y"][:c] < 2)[v]                      # tentativas de mão anteriores
    bloco = np.minimum(ordem_mao * BLOCOS // 40, BLOCOS - 1)
    lado, mao = np.full((2, len(v), len(dec)), np.nan)
    for b in range(BLOCOS):
        t = bloco == b
        if t.any():
            m = treinar(fontes, exemplos(A[~t], y[~t], treino))
            lado[t], mao[t] = m[0].nota(A[t][:, dec]), m[1].nota(A[t][:, dec])
    q = y < 2
    lim = {var: (np.nan, np.nan) if var == "direto" else escolher_limiar(lado[q], mao[q], y[q], var) for var in VARIANTES}
    return dict(modelos=treinar(fontes, exemplos(A, y, treino)), R0=R0, n0=n0, teto=teto, limiares=lim)


def notas(D, cal, cond, fixo=False):
    """Logitos de lado e de mão em todas as janelas do dia. Não usa D['y']."""
    sinal = CONDICOES[cond][0]
    R = cal["R0"] if fixo else referencias(D["G_" + sinal], D["antes"], cal["R0"], cal["n0"], cal["teto"])
    A = alinhar(D["C_" + sinal], R)
    return cal["modelos"][0].nota(A), cal["modelos"][1].nota(A)


def _pessoa(args):
    covs, pasta, s = args
    arq = f"{pasta}/s{s:02d}.pkl"
    if os.path.exists(arq):
        return
    r, D1 = dict(calibracao={}, dias={}), abrir(covs, s, 1)
    if not dia1_valido(covs, s):
        with open(arq, "wb") as f:
            pickle.dump(r, f)
        print("pessoa", s, "fora: dia 1 inválido", flush=True)
        return
    cals = {c: calibrar(D1, [exemplos_fonte(covs, f, c) for f in fontes_de(covs, s)], c) for c in CONDICOES}
    r["calibracao"] = {c: dict(limiares=k["limiares"], n0=k["n0"]) for c, k in cals.items()}
    for d in DIAS:
        if not os.path.exists(f"{covs}/s{s:02d}_d{d}.npz"):
            continue
        D = abrir(covs, s, d)
        u = dict(valida=D["valida"], livre=D["livre"], notas={}, comandos={})
        for c in CONDICOES:
            L = u["notas"][c] = notas(D, cals[c], c)
            for var in VARIANTES:
                t = cals[c]["limiares"][var][0]
                u["comandos"][c, var] = comandos(*(x[:, CONDICOES[c][2]] for x in L), var, t)
                if c == "principal":
                    u["comandos"]["intervalo", var] = comandos(*(np.nan_to_num(x[:, INTERVALO], nan=-99) for x in L), var, t)
        u["notas"]["fixo"] = notas(D, cals["principal"], "principal", fixo=True)
        u["y"] = D["y"]                                  # só para pontuar
        r["dias"][d] = u
    with open(arq + ".tmp", "wb") as f:
        pickle.dump(r, f)
    os.replace(arq + ".tmp", arq)
    print("pessoa", s, "pronta", flush=True)


def rodar(covs, pasta, processos=4):
    os.makedirs(pasta, exist_ok=False)
    with get_context("spawn").Pool(processos) as p:
        p.map(_pessoa, [(covs, pasta, s) for s in PESSOAS], chunksize=1)


# ------------------------------------------------------------------ regra de parada
def auc(a, b):
    """Probabilidade de a > b."""
    return mannwhitneyu(a, b).statistic / len(a) / len(b)


def _parada(args):
    covs, s, misturar = args
    f = None if misturar is None else np.random.default_rng([misturar, s]).permutation
    D, r = abrir(covs, s, 1), dict(sujeito=s)
    resto = np.arange(len(D["y"])) >= int(D["calib"])
    q = resto & D["valida"]
    y = D["y"][q]
    for c in ("principal", "so_olhos"):
        L, M = notas(D, calibrar(D, [exemplos_fonte(covs, k, c, f) for k in fontes_de(covs, s)], c, f), c)
        dec = CONDICOES[c][2]
        n, l = M[q][:, dec].mean(1), L[q][:, dec].mean(1)
        r[c + "_auc"], r[c + "_p"] = auc(n[y < 2], n[y == 2]), mannwhitneyu(n[y < 2], n[y == 2], alternative="greater").pvalue
        r[c + "_lado"] = ((l > 0) == y)[y < 2].mean()
    r.update(repousos=(y == 2).sum(), maos=(y < 2).sum())
    return r


def parada(covs, misturar=None):
    with get_context("spawn").Pool(4) as p:
        T = pd.DataFrame(p.map(_parada, [(covs, s, misturar) for s in PESSOAS], chunksize=1))
    n = int((T.principal_p < 0.05).sum())
    T.attrs["segue"] = n > 10 and T.principal_auc.mean() > T.so_olhos_auc.mean()
    T.attrs["texto"] = (f"repouso x mão acima do acaso em {n} de 20 pessoas (precisa de 11); AUC média: EEG {T.principal_auc.mean():.3f}, "
                        f"olhos {T.so_olhos_auc.mean():.3f}; esquerda x direita: EEG {100 * T.principal_lado.mean():.1f}%, olhos {100 * T.so_olhos_lado.mean():.1f}%")
    return T


# ------------------------------------------------------------------ pontuação
def medir(quantos, primeiro, qual, y, vale, duracao, t0):
    rep, mao = vale & (y == 2), vale & (y < 2)
    c = mao & (qual == y)
    return dict(repousos=rep.sum(), falsos=quantos[rep].sum(), falsos_min=60 * quantos[rep].sum() / duracao / rep.sum(), maos=mao.sum(),
                corretos=100 * c.sum() / mao.sum(), trocados=100 * (mao & (qual >= 0) & (qual != y)).sum() / mao.sum(),
                perdidos=100 * (mao & (qual < 0)).sum() / mao.sum(), tempo=np.median(t0 + PASSO_S * primeiro[c]) if c.any() else np.nan)


def dia_valido(u):
    return u["valida"].mean() >= 0.8 and (u["valida"] & (u["y"] == 2)).sum() >= 20


def pontuar(res):
    """{pessoa: resultado de _pessoa} -> uma linha por pessoa, dia, condição e variante."""
    L = []
    for s, r in res.items():
        for d, u in r["dias"].items():
            if not dia_valido(u):
                continue
            y, v = u["y"], u["valida"]
            for (c, var), (q, k, l) in u["comandos"].items():
                if c == "intervalo":
                    f = u["livre"]                       # depois de qualquer tarefa; só há comandos falsos
                    m = dict(repousos=f.sum(), falsos=q[f].sum(), falsos_min=60 * q[f].sum() / 2.0 / f.sum())
                else:
                    m = medir(q, k, l, y, v, CONDICOES[c][3], (INICIOS[CONDICOES[c][2][0]] + 1000) / 500)
                L.append(dict(sujeito=s, dia=d, condicao=c, variante=var, **m))
            q, _, l = u["comandos"]["principal", "repouso_confirma"]      # acaso: mesmo número de comandos, tentativas sorteadas
            m = v & (y < 3)
            taxa, dir_ = q[m].sum() / m.sum(), (l[m] == 1).sum() / max(1, (l[m] >= 0).sum())
            y2 = y[v & (y < 2)]
            certo = taxa * ((y2 == 1).mean() * dir_ + (y2 == 0).mean() * (1 - dir_))
            L.append(dict(sujeito=s, dia=d, condicao="principal", variante="acaso", repousos=(v & (y == 2)).sum(), falsos=taxa * (v & (y == 2)).sum(),
                          falsos_min=30 * taxa, maos=len(y2), corretos=100 * certo, trocados=100 * (taxa - certo), perdidos=100 * (1 - taxa)))
    return pd.DataFrame(L)


def por_pessoa(T):
    """Média simples dos dias válidos; só pessoas com ao menos 4."""
    n = T[(T.condicao == "principal") & (T.variante == "direto")].groupby("sujeito").dia.nunique()
    P = T[T.sujeito.isin(n[n >= 4].index)].groupby(["condicao", "variante", "sujeito"])
    return P.mean(numeric_only=True).drop(columns="dia"), n


def desempenho(res, nome, janelas):
    """AUC de repouso x mão e acerto do lado, por pessoa e dia, com a média dos logitos nas janelas dadas."""
    L = []
    for s, r in res.items():
        for d, u in r["dias"].items():
            if dia_valido(u):
                v, y = u["valida"], u["y"]
                l, m = (x[:, janelas].mean(1) for x in u["notas"][nome])
                L.append(dict(sujeito=s, dia=d, auc=auc(m[v & (y < 2)], m[v & (y == 2)]), lado=((l > 0) == y)[v & (y < 2)].mean()))
    return pd.DataFrame(L)


def limiar_ideal(res, var):
    """NÃO utilizável: escolhe o limiar olhando o teste. Falsos/min no maior limiar com 50% de corretos na média dos dias."""
    r = {}
    for s, x in res.items():
        us = [u for u in x["dias"].values() if dia_valido(u)]
        for t in grade_limiares(var)[::-1]:
            M = [medir(*comandos(*(n[:, CONDICOES["principal"][2]] for n in u["notas"]["principal"]), var, t), u["y"], u["valida"], 2.0, 3.0) for u in us]
            if np.mean([m["corretos"] for m in M]) >= 50 - 1e-9:
                r[s] = np.mean([m["falsos_min"] for m in M])
                break
        else:
            r[s] = np.nan
    return pd.Series(r)


ic = lambda a: "{:.2f} [{:.2f}; {:.2f}]".format(*est.ic(np.asarray(a, float)))


def relatorio(res):
    T = pontuar(res)
    P, n = por_pessoa(T)
    linhas = [f"pessoas no teste principal: {(n >= 4).sum()}; dias válidos por pessoa: {n.to_dict()}"]
    a, b = (P.loc["principal", v] for v in ("repouso_confirma", "limiar_confirma"))
    d = (a.falsos_min - b.falsos_min).round(9)
    p = est.wil(d)
    crit = dict(a=bool(d.mean() < 0 and p < 0.05), b=bool(a.falsos_min.mean() <= 1), c=bool(a.corretos.mean() >= 50))
    linhas += ["", "TESTE PRINCIPAL, falsos/min: repouso_confirma - limiar_confirma",
               f"  {ic(a.falsos_min)} x {ic(b.falsos_min)}; diferença {ic(d)}; Wilcoxon p {p:.4g}; menos falsos em {(d < 0).sum()}, mais em {(d > 0).sum()}, iguais {(d == 0).sum()}",
               f"  corretos: {ic(a.corretos)} x {ic(b.corretos)}; diferença {ic(a.corretos - b.corretos)}",
               f"  (a) reduz com p < 0,05: {crit['a']}; (b) até 1 falso/min: {crit['b']}; (c) ao menos 50% corretos: {crit['c']}",
               f"  SUCESSO (os três): {all(crit.values())}",
               f"  pessoas com até 1 falso/min e ao menos 50% corretos: {((a.falsos_min <= 1) & (a.corretos >= 50)).sum()}"]
    linhas += ["", "TODAS AS VARIANTES (média das pessoas [IC95])"]
    for (c, v), g in P.groupby(level=[0, 1], sort=False):
        linhas.append(f"  {c:10s} {v:17s} falsos/min {ic(g.falsos_min)}" + ("" if c == "intervalo" else
                      f"; corretos {ic(g.corretos)}; trocados {g.trocados.mean():.1f}; perdidos {g.perdidos.mean():.1f}; tempo {g.tempo.mean():.2f} s"))
    linhas += ["", "POR DIA, principal"]
    for v in ("limiar_confirma", "repouso_confirma"):
        g = T[(T.condicao == "principal") & (T.variante == v)].groupby("dia")[["falsos_min", "corretos"]].mean().round(2)
        linhas.append(f"  {v}: " + "; ".join(f"dia {k}: {x.falsos_min} falsos/min, {x.corretos}%" for k, x in g.iterrows()))
    linhas += ["", "AUC repouso x mão e acerto esquerda x direita (média das pessoas [IC95])"]
    for nome in ["principal", "fixo", "atraso", "sem_olhos", "teta", "so_olhos"]:
        g = desempenho(res, nome, CONDICOES.get(nome, CONDICOES["principal"])[2])
        m, dd = g.groupby("sujeito")[["auc", "lado"]].mean(), g.groupby("dia")[["auc", "lado"]].mean().round(3)
        linhas.append(f"  {nome:10s} AUC {ic(m.auc)}; lado {ic(100 * m.lado)}; AUC por dia {dd.auc.to_dict()}; lado por dia {dd.lado.to_dict()}")
        if nome == "principal":
            ref = m
        elif nome == "fixo":
            linhas.append(f"  atualizada - fixa: AUC {ic(ref.auc - m.auc)}; lado {ic(100 * (ref.lado - m.lado))}")
    linhas += ["", "AUC repouso x mão / acerto do lado conforme o início da janela (s após a pista; -2 = antes da pista)"]
    linhas += ["  " + "; ".join("{:+.2f}: {:.3f}/{:.1f}%".format(INICIOS[j] / 500, *(lambda g: (g.auc.mean(), 100 * g.lado.mean()))(
               desempenho(res, "principal", [j]).groupby("sujeito")[["auc", "lado"]].mean())) for j in MAPA)]
    linhas += ["", "LIMIAR IDEAL, NÃO UTILIZÁVEL (escolhido no teste): falsos/min com 50% de corretos"]
    for v in ("limiar_confirma", "repouso_confirma"):
        t = limiar_ideal(res, v)
        linhas.append(f"  {v}: {t.notna().sum()} de {len(t)} pessoas chegam a 50%; nelas, média {t.mean():.2f}, mediana {t.median():.2f}, mínimo {t.min():.2f}")
    linhas += ["", "LIMIARES do dia 1 (limiar; corretos na validação do dia 1)"]
    for v in VARIANTES[1:]:
        q = np.array([r["calibracao"]["principal"]["limiares"][v] for r in res.values() if r["calibracao"]])
        linhas.append(f"  {v}: mediana {np.median(q[:, 0]):.2f} (de {q[:, 0].min():.2f} a {q[:, 0].max():.2f}); {(q[:, 1] >= ALVO - 1e-9).sum()} de {len(q)} chegam a 60%; média {100 * q[:, 1].mean():.1f}%")
    return "\n".join(linhas) + "\n", T, crit


def relatar(pasta, saida):
    assert not os.path.exists(f"{saida}/numeros.txt"), "já pontuado: a rodada é única"
    res = {}
    for s in PESSOAS:
        with open(f"{pasta}/s{s:02d}.pkl", "rb") as f:       # arquivo criado por este script
            res[s] = pickle.load(f)
    texto, T, _ = relatorio(res)
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write(texto)
    T.round(4).to_csv(f"{saida}/por_pessoa.csv", index=False)
    print(texto)


if __name__ == "__main__":
    if sys.argv[1] == "parada":
        T = parada(sys.argv[2])
        txt = f"{T.attrs['texto']}\nregra de parada: {'SEGUE para os dias 2 a 7' if T.attrs['segue'] else 'PARA'}\n"
        T.round(4).to_csv(f"{sys.argv[3]}/parada_por_pessoa.csv", index=False)
        with open(f"{sys.argv[3]}/parada.txt", "w", encoding="utf-8") as f:
            f.write(txt)
        print(txt)
    elif sys.argv[1] == "rodar":
        rodar(*sys.argv[2:4])
    else:
        relatar(*sys.argv[2:4])
