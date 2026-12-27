"""
Fase 11: ler melhor o sinal dos pacientes. Protocolo: resultados/agente/fase11/protocolo.md.

    python experimentos/fase11_sinal.py escolher    <COVS> <SAIDA>      Parte 1, só nas bases já usadas
    python experimentos/fase11_sinal.py integridade <COVS> <SAIDA>      cópias e rótulos embaralhados nas bases novas
    python experimentos/fase11_sinal.py relatar     <COVS> <SAIDA>      pontuação, uma única vez
"""
import glob
import os
import re
import sys

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd
from scipy.linalg import eigh
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA

from fase6_neutro import auc, raiz_inv
from fase8_avc import cinquenta, contra, ic
from fase9_dias import _D, holm, paralelo
from fase11_dados import CANAIS, DOZE, ONZE

DESENV, NOVAS = ("liu", "rehand", "sexto"), ("hs", "mao")
SEM_ALVO = dict(liu=(23, 24), sexto=(2, 21, 22))         # gravações repetidas
SEM_FONTE = dict(liu=(24,), sexto=(2, 21, 22))
CONJUNTOS = {"7": CANAIS[:7], "11": ONZE, "12": DOZE, "16": CANAIS}
FAIXAS_DE = {"larga": [0], "larga+teta": [0, 1], "banco": [1, 2, 3, 4, 5, 6]}
PARTIDA = dict(canais="7", faixas="larga", classificador="csp", alinhamento="atualiza", corte="zero")
ALTERNATIVAS = dict(canais=["11 ou 12", "16"], faixas=["banco", "larga+teta"], classificador=["tangente"], alinhamento=["fixo", "tarefa"], corte=["recentrado"])
AQUECE, N_CALIB, PESO, N0, TREINO, GANHO, VIZINHOS = 20, 80, 16, 10, (0, 2), 0.5, 20


def carregar(covs, bases):
    """{base: {pessoa: {sessão: dados}}}; a sessão 0 é a calibração."""
    B = {}
    for b in bases:
        B[b] = {}
        for f in sorted(glob.glob(f"{covs}/{b}_s??.npz")):
            S = {}
            with np.load(f) as z:
                nomes = [str(c) for c in z["canais"]]
                for k in z.files:
                    if "/" in k:
                        ses, c = k.split("/")
                        S.setdefault(int(ses), {})[c] = z[k]
            for d in S.values():
                d["nomes"] = nomes
            B[b][int(re.search(r"_s(\d+)", f)[1])] = dict(sorted(S.items()))
    return B


# ------------------------------------------------------------------ alinhamento
def conter_media(X):
    """Média com teto de 3 vezes a mediana da potência."""
    t = np.trace(X, axis1=1, axis2=2)
    return (X * np.minimum(1, 3 * np.median(t) / np.where(t > 0, t, 1))[:, None, None]).mean(0)


def correr(X, antes, R0, escala=False):
    """R de cada exemplo: R0 com peso N0 e as matrizes X[:antes]. O teto usa a mediana até ali.
    escala=True: R0 entra com a potência média do dia até ali, e só traz a forma do dia da calibração (Emenda 2)."""
    t = np.trace(X, axis1=1, axis2=2)
    teto = 3 * np.array([np.median(t[:k + 1]) for k in range(len(t))])
    soma = np.concatenate([np.zeros((1, *R0.shape)), np.cumsum(X * np.minimum(1, teto / np.where(t > 0, t, 1))[:, None, None], 0)])
    antes = np.asarray(antes)
    k = np.where(antes > 0, np.trace(soma[antes], axis1=-2, axis2=-1) / np.maximum(antes, 1) / np.trace(R0), 1) if escala else np.ones(antes.shape)
    return (N0 * R0 * k[..., None, None] + soma[antes]) / (N0 + antes)[..., None, None]


class Dia:
    """Uma sessão vista por uma configuração: covariâncias (exemplo, faixa, janela, canais, canais)."""

    def __init__(self, d, canais, faixas, primeiros=None):
        i = [d["nomes"].index(c) for c in canais]
        self.C = d["C"][:, faixas][..., i, :][..., i].astype(float)
        self.G = d["G"][:, faixas][..., i, :][..., i].astype(float)
        self.ok, self.y, self.antes, self.tentativa = d["bom"][:, i].all(1) & np.isfinite(self.C).all((1, 2, 3, 4)), d["y"], d["antes"], d["tentativa"]
        if primeiros:                                    # como se a calibração tivesse parado ali
            q = np.flatnonzero(self.ok)[:primeiros]
            self.G = self.G[:self.antes[q[-1]] + 3]
            self.C, self.y, self.antes, self.tentativa, self.ok = self.C[q], self.y[q], self.antes[q], self.tentativa[q], self.ok[q]

    def base(self, alin):
        X = self.C[self.ok][:, :, 0] if alin == "tarefa" else self.G
        return np.stack([conter_media(X[:, b]) for b in range(X.shape[1])])

    def referencias(self, alin, R0, escala=False):
        if alin == "fixo":
            return np.broadcast_to(R0, (len(self.y), *R0.shape))
        if alin == "tarefa":                             # só trechos de exemplos já encerrados
            X, antes = self.C[self.ok][:, :, 0], np.concatenate([[0], np.cumsum(self.ok)[:-1]])
        else:
            X, antes = self.G, self.antes
        return np.stack([correr(X[:, b], antes, R0[b], escala) for b in range(len(R0))], 1)

    def alinhado(self, R, janelas):
        """(exemplo, faixa, janela, canais, canais) no espaço comum; R por exemplo ou único."""
        X = self.C[:, :, janelas]
        if R.ndim == 3:
            A = np.stack([raiz_inv(r) for r in R])[None, :, None]
        else:
            A = np.stack([[raiz_inv(r) for r in q] for q in R])[:, :, None]
        return A @ np.nan_to_num(X) @ A


# ------------------------------------------------------------------ classificadores
class Modelo:
    def __init__(self, tipo, X, y):
        """X: (amostra, faixa, canais, canais), alinhadas."""
        self.tipo, n = tipo, X.shape[-1]
        if tipo == "csp":
            k = (6 if X.shape[1] <= 2 else 4) // 2
            self.W = []
            for b in range(X.shape[1]):
                a, c = X[y == 0, b].mean(0), X[y == 1, b].mean(0)
                V = eigh(a, a + c)[1]
                self.W.append(np.concatenate([V[:, :k], V[:, -k:]], 1))
        else:
            self.tri = np.triu_indices(n)
            self.escala = np.where(self.tri[0] == self.tri[1], 1, np.sqrt(2))
        self.lda = LDA(solver="lsqr", shrinkage="auto", priors=[0.5, 0.5]).fit(self.atributos(X), y)

    def atributos(self, X):
        if self.tipo == "csp":
            return np.concatenate([np.log(np.einsum("ij,...ik,kj->...j", W, X[..., b, :, :], W)) for b, W in enumerate(self.W)], -1)
        w, V = np.linalg.eigh(X)
        L = (V * np.log(np.maximum(w, 1e-12))[..., None, :]) @ np.swapaxes(V, -1, -2)
        r = L[..., self.tri[0], self.tri[1]] * self.escala
        return r.reshape(*r.shape[:-2], -1)

    def nota(self, X):
        return self.atributos(X) @ self.lda.coef_[0] + self.lda.intercept_[0]


def empilhar(A, y, ok):
    """(exemplo, faixa, janela, c, c) -> (amostra, faixa, c, c)"""
    A = np.moveaxis(A[ok], 2, 1)
    return A.reshape(-1, *A.shape[2:]), np.repeat(y[ok], A.shape[1])


def bons(S, canais):
    """Canais sem defeito em nenhuma sessão da pessoa: ao menos 80% dos exemplos sem canal parado."""
    return [c for c in canais if all(d["bom"][:, d["nomes"].index(c)].mean() >= 0.8 for d in S.values())]


def recentrar(n, ok):
    """Nota menos a média das notas dos VIZINHOS exemplos válidos anteriores do mesmo dia. Sem rótulos; supõe repouso e imaginação em partes iguais."""
    v, r = np.flatnonzero(ok), n.astype(float).copy()
    for i in range(len(n)):
        a = v[:np.searchsorted(v, i)][-VIZINHOS:]
        if len(a):
            r[i] = n[i] - n[a].mean()
    return r


def pessoa(a):
    """Acerto por sessão de uma pessoa, com uma configuração."""
    base, s, cfg, n_calib, sorteio = a
    B, nome = _D["a"][0][base], cfg["canais"]
    canais = CONJUNTOS[nome] if nome != "11 ou 12" else (ONZE if base == "hs" else DOZE)
    canais, faixas, alin = bons(B[s], [c for c in canais if c in B[s][0]["nomes"]]), FAIXAS_DE[cfg["faixas"]], cfg["alinhamento"]
    g = None if sorteio is None else np.random.default_rng([sorteio, s, len(base)])
    emb = lambda y: y if g is None else g.permutation(y)
    X, Y, R = [], [], []
    for o in B:
        if o != s and o not in SEM_FONTE.get(base, ()) and set(bons({0: B[o][0]}, canais)) == set(canais):
            f = Dia(B[o][0], canais, faixas)
            R.append(f.base(alin))
            x, y = empilhar(f.alinhado(R[-1], list(TREINO)), emb(f.y), f.ok)
            X.append(x)
            Y.append(y)
    if n_calib:
        c = Dia(B[s][0], canais, faixas, n_calib)
        R0 = c.base(alin)
        x, y = empilhar(c.alinhado(R0, list(TREINO)), emb(c.y), c.ok)
        k = max(1, round(PESO * np.mean([len(q) for q in Y]) / len(y)))
        X.append(np.repeat(x, k, 0))
        Y.append(np.repeat(y, k))
    else:
        R0 = np.mean(R, 0)
    m, r = Modelo(cfg["classificador"], np.concatenate(X), np.concatenate(Y)), []
    for ses, d in B[s].items():
        d = Dia(d, canais, faixas) if ses else None
        if d is None:
            continue
        v = d.ok & (d.tentativa >= AQUECE)
        if not v.any() or len(np.unique(d.y[v])) < 2:
            continue
        n = m.nota(np.moveaxis(d.alinhado(d.referencias(alin, R0, cfg.get("escala", False)), [0, 1, 2]), 2, 1)).mean(1)
        n, y = (recentrar(n, d.ok) if cfg["corte"] == "recentrado" else n)[v], d.y[v]
        r.append(dict(base=base, sujeito=s, sessao=ses, n=len(y), acertos=int(((n > 0) == y).sum()), acc=100 * ((n > 0) == y).mean(), auc=auc(n[y == 1], n[y == 0])))
    return r


def rodar(B, cfg, n_calib=N_CALIB, sorteio=None):
    T = [(b, s, cfg, n_calib, sorteio) for b in B for s in B[b] if s not in SEM_ALVO.get(b, ())]
    return pd.DataFrame(sum(paralelo(pessoa, T, B), []))


medias = lambda T: T.groupby(["base", "sujeito"]).acc.mean()


# ------------------------------------------------------------------ Parte 1
def escolher(covs, avisar=print):
    B, feito, r = carregar(covs, DESENV), {}, []

    def medida(cfg):
        k = tuple(cfg.values())
        if k not in feito:
            P = [medias(rodar(B, {**cfg, "canais": c})) for c in (("11", "12") if cfg["canais"] == "11 ou 12" else (cfg["canais"],))]
            feito[k] = sum(P) / len(P)
            avisar(f"  {cfg}: " + "; ".join(f"{b} {feito[k][b].mean():.1f}" for b in DESENV) + f" | medida {feito[k].groupby('base').mean().mean():.2f}")
        return feito[k].groupby("base").mean().mean()

    atual, m = dict(PARTIDA), medida(PARTIDA)
    r.append(f"Bases de desenvolvimento: " + ", ".join(f"{b} {feito[tuple(PARTIDA.values())][b].size}" for b in DESENV) + " pessoas.")
    passo = 0
    while True:
        passo += 1
        op = [{**atual, f: v} for f in ALTERNATIVAS for v in [PARTIDA[f], *ALTERNATIVAS[f]] if v != atual[f] and v != "16"]
        r.append(f"\nPasso {passo}. Atual: {atual}, medida {m:.2f}")
        L = []
        for c in op:
            q, a = medida(c), next(f"{f} = {c[f]}" for f in c if c[f] != atual[f])
            d = feito[tuple(c.values())] - feito[tuple(atual.values())]
            L.append((q, c))
            r.append(f"  {a}: {q:.2f} ({q - m:+.2f}); " + "; ".join(f"{b} {ic(d[b])}" for b in DESENV))
        q, c = max(L, key=lambda t: t[0])
        if q - m < GANHO:
            break
        atual, m = c, q
    r.append(f"\nESCOLHIDO: {atual}, medida {m:.2f}; ponto de partida {medida(PARTIDA):.2f}")
    r.append(f"Só para referência, 16 canais: partida {medida({**PARTIDA, 'canais': '16'}):.2f}; escolhido {medida({**atual, 'canais': '16'}):.2f}")
    return "\n".join(r) + "\n", atual


# ------------------------------------------------------------------ Parte 2
ESCOLHIDO = dict(canais="11 ou 12", faixas="larga+teta", classificador="csp", alinhamento="tarefa", corte="zero")


def so_lado(B):
    """HS-Stroke, mão esquerda x direita: só os exemplos de imaginação, com o lado como classe."""
    R = {}
    for s, S in B["hs"].items():
        R[s] = {}
        for ses, d in S.items():
            i = d["y"] == 1
            R[s][ses] = {**d, "C": d["C"][i], "y": d["lado"][i], "bom": d["bom"][i], "tentativa": d["tentativa"][i], "antes": d["antes"][i]}
    return {"hs": R}


def copias(B, corte=0.9):
    r, fora = [], set()
    for b in B:
        N = [(s, ses) for s in B[b] for ses in B[b][s]]
        t = min(B[b][s][ses]["amostra"].shape[1] for s, ses in N)
        X = np.stack([B[b][s][ses]["amostra"][:, :t] for s, ses in N])
        X = X / np.maximum(np.linalg.norm(X, axis=2, keepdims=True), 1e-9)
        c = np.median(np.stack([X[:, k] @ X[:, k].T for k in range(X.shape[1])]), 0)
        i, j = np.triu_indices(len(N), 1)
        p = [(N[x], N[y], round(float(c[x, y]), 4)) for x, y in zip(i, j) if c[x, y] > corte]
        fora |= {(b, q[0]) for x, y, _ in p for q in (x, y)}
        r.append(f"{b}: {len(N)} sessões, {t} amostras comparadas; pares acima de 0,9: {p or 'nenhum'}; maior correlação entre os demais {c[i, j][c[i, j] <= corte].max():.3f}")
    return r, sorted(fora)


def abrir_novas(covs, fora=()):
    B = carregar(covs, NOVAS)
    return {b: {s: S for s, S in B[b].items() if (b, s) not in fora} for b in B}


def integridade(covs):
    B = abrir_novas(covs)
    r = ["Só controles. Nenhum acerto principal foi calculado aqui.", ""]
    L, fora = copias(B)
    r += L + [f"pessoas fora por cópia: {fora or 'nenhuma'}"]
    for b in B:
        r.append(f"{b}: {len(B[b])} pessoas; sessões {sum(len(S) for S in B[b].values())}; exemplos com os 7 canais bons {sum(d['bom'][:, :7].all(1).sum() for S in B[b].values() for d in S.values())} de "
                 f"{sum(len(d['y']) for S in B[b].values() for d in S.values())}")
        for s, S in B[b].items():
            if set(bons(S, B[b][s][0]["nomes"])) != set(S[0]["nomes"]):
                r.append(f"  {b} {s}: canais ruins {sorted(set(S[0]['nomes']) - set(bons(S, S[0]['nomes'])))}")
    B = {b: {s: S for s, S in B[b].items() if (b, s) not in fora} for b in B}
    a = [medias(rodar(B, ESCOLHIDO, sorteio=k)).mean() for k in range(1, 6)]
    r.append(f"rótulos embaralhados no treino, 5 sorteios: {np.mean(a):.2f} (de {min(a):.2f} a {max(a):.2f})")
    para = len(fora) > 3 or abs(np.mean(a) - 50) > 3
    r.append(f"\nintegridade: {'PARA' if para else 'SEGUE'}")
    return "\n".join(r) + "\n", para


def relatorio(covs, fora=()):
    from fase8_avc import minimo_acaso
    B, T = abrir_novas(covs, fora), {}
    X = {"partida": PARTIDA, "escolhido": ESCOLHIDO}
    for f in ("canais", "faixas", "alinhamento"):
        X[f"partida + {f}"] = {**PARTIDA, f: ESCOLHIDO[f]}
        X[f"escolhido - {f}"] = {**ESCOLHIDO, f: PARTIDA[f]}
    X["escolhido + recentrado"] = {**ESCOLHIDO, "corte": "recentrado"}
    X["partida + escala do dia"], X["escolhido + escala do dia"] = {**PARTIDA, "escala": True}, {**ESCOLHIDO, "escala": True}      # Emenda 2
    for n, c in X.items():
        T[n] = rodar(B, c)
    T["escolhido, sem calibração"] = rodar(B, ESCOLHIDO, 0)
    T["partida, sem calibração"] = rodar(B, PARTIDA, 0)
    M = {n: medias(t) for n, t in T.items()}
    d, p = contra(M["escolhido"], M["partida"])
    r = [f"TESTE PRINCIPAL, {len(d)} pessoas (" + ", ".join(f"{b} {d[b].size}" for b in B) + ")",
         f"  escolhido - ponto de partida: {M['escolhido'].mean():.2f} x {M['partida'].mean():.2f}; diferença {ic(d)}; dp {d.std():.1f}; melhor em {(d > 0).sum()}, pior em {(d < 0).sum()}; "
         f"p {p:.4g} -> {'PASSA' if d.mean() > 0 and p < 0.05 else 'não passa'}"]
    for b in B:
        r.append(f"      {b}: {M['escolhido'][b].mean():.2f} x {M['partida'][b].mean():.2f}; {ic(d[b])}; p {contra(M['escolhido'][b], M['partida'][b])[1]:.3g}")
    r += ["", "SECUNDÁRIOS (descritivos, sem correção)", "  acerto; AUC; pessoas acima do acaso (contas na soma das sessões)"]
    for n, t in T.items():
        g = t.groupby(["base", "sujeito"])[["n", "acertos"]].sum()
        r.append(f"    {n}: {ic(M[n])}; AUC {t.groupby(['base', 'sujeito']).auc.mean().mean():.3f}; {sum(a >= minimo_acaso(int(k)) for k, a in zip(g.n, g.acertos))} de {len(g)}; " + "; ".join(f"{b} {M[n][b].mean():.1f}" for b in B))
    for x, y in [("partida + " + f, "partida") for f in ("canais", "faixas", "alinhamento")] + [("escolhido", "escolhido - " + f) for f in ("canais", "faixas", "alinhamento")] + [
            ("escolhido + recentrado", "escolhido"), ("partida + escala do dia", "partida"), ("escolhido + escala do dia", "escolhido"), ("escolhido + escala do dia", "partida + escala do dia"), ("escolhido", "escolhido, sem calibração"), ("escolhido, sem calibração", "partida, sem calibração")]:
        q, v = contra(M[x], M[y])
        r.append(f"  [{x}] - [{y}]: {ic(q)}; p {v:.3g}; " + "; ".join(f"{b} {ic(q[b])}" for b in B))
    L = so_lado(B)
    for n in ("partida", "escolhido"):
        m = medias(rodar(L, X[n]))
        r.append(f"  HS-Stroke, mão esquerda x direita, {n}: {ic(m)}; contra 50%: p {cinquenta(m):.3g}")
    return "\n".join(r) + "\n", pd.concat([t.assign(variante=n) for n, t in T.items()])


if __name__ == "__main__":
    saida = sys.argv[3]
    if sys.argv[1] == "escolher":
        texto, _ = escolher(sys.argv[2], lambda t: print(t, flush=True))
        with open(f"{saida}/escolha.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
    elif sys.argv[1] == "integridade":
        texto, para = integridade(sys.argv[2])
        with open(f"{saida}/integridade.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
        sys.exit(int(para))
    elif sys.argv[1] == "relatar":
        assert not os.path.exists(f"{saida}/numeros.txt"), "já pontuado: a rodada é única"
        with open(f"{saida}/integridade.txt", encoding="utf-8") as f:
            q = f.read()
        assert "integridade: SEGUE" in q
        fora = [(b, int(s)) for b, s in re.findall(r"\('(\w+)', (\d+)\)", re.search(r"pessoas fora por cópia: (.*)", q)[1])]
        texto, T = relatorio(sys.argv[2], fora)
        with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        T.groupby(["variante", "base", "sujeito"]).agg(sessoes=("sessao", "size"), n=("n", "sum"), acertos=("acertos", "sum"), acc=("acc", "mean"), auc=("auc", "mean")).round(4).reset_index().to_csv(
            f"{saida}/por_pessoa.csv", index=False)
        print(texto)
