"""
Fase 8: o método em pacientes depois do AVC. Protocolo: resultados/agente/fase8/protocolo.md.

    python experimentos/fase8_avc.py integridade <SINAIS> <COVS> <SAIDA>            cópias, janela antes da pista, rótulos embaralhados
    python experimentos/fase8_avc.py relatar     <COVS> <DADOS_LEE_7> <SAIDA>       pontuação, uma única vez

As funções que decidem não recebem os rótulos do teste.
"""
import glob
import os
import re
import sys
from multiprocessing import get_context

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd

from fase6_dados import oas
from fase6_neutro import Decodificador, alinhar, auc, conter, referencia_dia1, referencias
from fase8_dados import BASES, CENTRAIS, MOTOR, PASSOS, filtrar

COPIAS_CONHECIDAS = {"mao": (5, 15, 49), "marcha": (24,)}      # Emenda 2
ANTES, POS = [0], lambda ts: [1 + int(round(t / 0.25)) for t in ts]                   # índices das janelas guardadas
TREINO = dict(marcha=POS((1, 2, 3)), mao=POS((1, 2)), hefmi=POS((1, 2, 3)))
DECISAO = dict(marcha=POS(np.arange(1, 3.01, 0.25)), mao=POS(np.arange(1, 2.01, 0.25)), hefmi=POS(np.arange(1, 3.01, 0.25)))


def abrir(covs, nome, fora=None):
    """{pessoa: dados}, sem as cópias conhecidas nem quem passa de 20% de tentativas inválidas."""
    r = {}
    for f in sorted(glob.glob(f"{covs}/{nome}_s??.npz")):
        s = int(re.search(r"_s(\d+)\.npz", f)[1])
        with np.load(f) as z:
            d = {k: z[k] for k in z.files}
        if s not in (COPIAS_CONHECIDAS.get(nome, ()) if fora is None else fora) and d["valida"].mean() >= 0.8:
            r[s] = d
    return r


# ------------------------------------------------------------------ uma pessoa
def unitaria(G):
    """Cada janela dividida pela própria potência (Emenda 1)."""
    t = np.trace(G, axis1=1, axis2=2)
    return G[t > 0] / t[t > 0][:, None, None]


def como_fonte(d, sinal, treino, relativa, y=None, zero=False):
    """(C, y) da pessoa inteira, alinhada pela própria média."""
    R = unitaria(d["G_" + sinal]).mean(0) if zero else referencia_dia1(d["G_" + sinal])[0]
    y, C = d["y"] if y is None else y, d["C_" + sinal][:, treino]
    v = d["valida"] & np.isfinite(C).all((1, 2, 3))
    return alinhar(C[v], R).reshape(-1, *C.shape[2:]), np.repeat(y[v], len(treino)), R


def ajustar(fontes, relativa, alvo=None):
    C, y = np.concatenate([f[0] for f in fontes]), np.concatenate([f[1] for f in fontes])
    if alvo is not None:
        rep = max(1, round(len(y) / len(fontes) / len(alvo[1])))
        C, y = np.concatenate([C, np.repeat(alvo[0], rep, 0)]), np.concatenate([y, np.repeat(alvo[1], rep)])
    return Decodificador(C, y, relativa)


def notas(d, fontes, nome, sinal="motor", treino=None, janelas=None, fixo=False, y=None):
    """Nota de cada tentativa e janela. mao: sem calibração; as outras: calibra na primeira gravação. Só usa rótulos da calibração.
    Devolve (notas (tentativa, janela), máscara das tentativas de teste)."""
    treino, relativa, zero = TREINO[nome] if treino is None else treino, nome != "marcha", nome == "mao"
    janelas = DECISAO[nome] if janelas is None else janelas
    C, G, y = d["C_" + sinal], d["G_" + sinal], d["y"] if y is None else y
    if zero:
        teste, R0 = np.ones(len(y), bool), np.mean([f[2] for f in fontes], 0)
        m = ajustar(fontes, relativa)
        t = np.trace(G, axis1=1, axis2=2)
        U = np.where(t[:, None, None] > 0, G / np.where(t > 0, t, 1)[:, None, None], 0)
        R = R0 if fixo else referencias(U, d["antes"], R0, 10, np.inf)
    else:
        teste = d["gravacao"] > 0
        R0, n0, teto = referencia_dia1(G[d["gravacao_grade"] == 0])
        c = ~teste & d["valida"] & np.isfinite(C[:, treino]).all((1, 2, 3))
        X = alinhar(C[c][:, treino], R0)
        m = ajustar(fontes, relativa, (X.reshape(-1, *X.shape[2:]), np.repeat(y[c], len(treino))))
        if fixo:
            R = R0
        else:                                            # a grade da calibração já está em R0
            k = (d["gravacao_grade"] == 0).sum()
            R = referencias(G[k:], np.maximum(d["antes"] - k, 0), R0, n0, teto)
    return m.nota(alinhar(C[:, janelas], R)), teste & d["valida"]


def _rodar(a):
    D, s, nome, k = a
    k = dict(k)
    mist, extra, so_extra = k.pop("misturar", None), k.pop("extra", None), k.pop("so_extra", False)
    g = None if mist is None else np.random.default_rng([mist, s])
    emb = (lambda d: d["y"]) if g is None else (lambda d: g.permutation(d["y"]))
    sinal, treino = k.get("sinal", "motor"), k.get("treino") or TREINO[nome]
    F = [] if so_extra else [como_fonte(D[o], sinal, treino, nome != "marcha", emb(D[o]), nome == "mao") for o in D if o != s]
    F += extra or []
    n, v = notas(D[s], F, nome, y=None if g is None else emb(D[s]), **k)
    v &= np.isfinite(n).all(1)
    y, m = D[s]["y"][v], n[v].mean(1)
    return dict(sujeito=s, n=int(v.sum()), acertos=int(((m > 0) == y).sum()), acc=100 * ((m > 0) == y).mean(), auc=auc(m[y == 1], m[y == 0]))


_D = {}


def _inicia(D):
    _D["D"] = D


def _tarefa(a):
    return _rodar((_D["D"], *a))


def rodar(D, nome, **k):
    with get_context("fork").Pool(4, _inicia, (D,)) as p:
        return pd.DataFrame(p.map(_tarefa, [(s, nome, k) for s in D], chunksize=1)).set_index("sujeito")


# ------------------------------------------------------------------ integridade
def copias(sinais, nome, corte=0.9):
    """Correlação mediana entre canais, em 8-30 Hz (Emenda 2), de 0 a 4 s das 20 primeiras tentativas, para cada par de gravações."""
    b, N, X = BASES[nome], [], []
    for f in sorted(glob.glob(f"{sinais}/{nome}_s??.npz")):
        z = np.load(f)
        for i in range(int(z["n"])):
            f_ = filtrar(np.nan_to_num(z[f"x{i}"]), 8, 30, b["fs"])
            w = np.concatenate([f_[:, m:m + 4 * b["fs"]:b["pula"]] for m in z[f"am{i}"][:20]], 1)
            n = np.linalg.norm(w, axis=1, keepdims=True)
            N.append((int(re.search(r"_s(\d+)\.npz", f)[1]), i))
            X.append((w / np.where(n > 0, n, 1)).astype(np.float32))
    t = min(x.shape[1] for x in X)
    X = np.stack([x[:, :t] for x in X])
    c = np.median(np.einsum("acn,bcn->abc", X, X, optimize=True), -1)
    pares = [(N[a], N[q], round(float(c[a, q]), 4)) for a in range(len(N)) for q in range(a + 1, len(N)) if c[a, q] > corte]
    fora = c[np.triu_indices(len(N), 1)]
    return pares, float(np.sort(fora[fora <= corte])[-1])


def cinquenta(a):
    d = (np.asarray(a, float) - 50).round(9)
    return est.wil(d)


ic = lambda a: "{:.2f} [{:.2f}; {:.2f}]".format(*est.ic(np.asarray(a, float)))


def integridade(sinais, covs):
    r, para = ["Só controles. Nenhum acerto principal foi calculado aqui.", ""], False
    for nome in BASES:
        p, m = copias(sinais, nome)
        r.append(f"cópias, {nome}: pares acima de 0,9 = {p or 'nenhum'}; maior correlação entre os demais {m:.3f}")
        novos = {max(a[0], b[0]) for a, b, _ in p if a[0] != b[0]} - set(COPIAS_CONHECIDAS.get(nome, ()))
        if novos or any(a[0] == b[0] for a, b, _ in p):
            r.append(f"  ATENÇÃO: cópias além das conhecidas, pessoas {sorted(novos)}")
            para = True
    for nome in BASES:
        D = abrir(covs, nome)
        r.append(f"{nome}: {len(D)} pessoas; tentativas válidas {sum(d['valida'].sum() for d in D.values())} de {sum(len(d['y']) for d in D.values())}")
    D = abrir(covs, "marcha")
    a = rodar(D, "marcha", treino=ANTES, janelas=ANTES).acc
    p = cinquenta(a)
    r.append(f"marcha, janela antes da pista: {ic(a)}, p {p:.3f}")
    para |= p < 0.05
    for nome in ("marcha", "mao"):
        D = abrir(covs, nome)
        a = [rodar(D, nome, misturar=k).acc.mean() for k in range(1, 6)]
        r.append(f"{nome}, rótulos embaralhados no treino, 5 sorteios: {np.mean(a):.2f} (de {min(a):.2f} a {max(a):.2f})")
    r.append(f"\nintegridade: {'PARA' if para else 'SEGUE'}")
    return "\n".join(r) + "\n", para


# ------------------------------------------------------------------ fontes saudáveis e auditoria
def fontes_lee(pasta):
    """Lee2019 com os mesmos 7 canais: recortes de 6 s a 250 Hz, com a janela de 0,5 a 2,5 s no meio."""
    r = []
    for f in sorted(glob.glob(f"{pasta}/s??_d?.npz")):
        z = np.load(f)
        if str(z["invalida"]):
            continue
        v = z["valida"]
        zero = int(z["margem"]) - 125
        x = np.stack([filtrar(e, 8, 30, 250) for e in z["ep"][v]])
        C = np.stack([oas(x[:, :, zero + 250 * t:zero + 250 * t + 500]) for t in (1, 2)], 1)
        R = unitaria(C[:, 0]).mean(0)
        r.append((alinhar(C, R).reshape(-1, *C.shape[2:]), np.repeat(z["y"][v], 2), R))
    return r


def _auditoria(a):
    d, s = a
    r, v = [], d["valida"] & np.isfinite(d["metades"]).all((1, 2, 3))
    C0, y, g = d["metades"][v], d["y"][v], d["gravacao"][v]
    n = len(y)
    grupos = lambda q, k: np.arange(q) % k
    for canais, idx in (("7", [CENTRAIS.index(c) for c in MOTOR]), ("37", list(range(len(CENTRAIS))))):
        X, Y, T, G = C0[:, :, idx][..., idx].reshape(2 * n, len(idx), len(idx)), np.repeat(y, 2), np.repeat(np.arange(n), 2), np.repeat(g, 2)

        def acerto(parte, quais):
            ok = []
            for q in quais:
                t = parte == q
                ok.append((Decodificador(X[~t], Y[~t], False).nota(X[t]) > 0) == Y[t])
            return 100 * np.concatenate(ok).mean()
        A, B = [], []
        for k in range(10):
            rng = np.random.default_rng([s, k])
            A.append(acerto(rng.permutation(grupos(2 * n, 10)), range(10)))
            B.append(acerto(rng.permutation(grupos(n, 10))[T], range(10)))
        ult = 3                                          # treino nas gravações 1 a 3, teste na 4
        usa = G <= ult
        m = Decodificador(X[usa & (G < ult)], Y[usa & (G < ult)], False)
        r.append(dict(sujeito=s, canais=canais, a=np.mean(A), b=np.mean(B), c=acerto(G, np.unique(G)), d=100 * ((m.nota(X[G == ult]) > 0) == Y[G == ult]).mean()))
    return r


# ------------------------------------------------------------------ pontuação
def contra(a, b):
    d = (a - b).round(9)
    return d, est.wil(d)


def descrever(T, minimo):
    """minimo(n): acertos para superar o acaso."""
    return f"{ic(T.acc)}; AUC {ic(T.auc)}; mediana {T.acc.median():.1f}; acima do acaso {sum(a >= minimo(n) for a, n in zip(T.acertos, T.n))} de {len(T)}"


def minimo_acaso(n):
    from scipy.stats import binom
    return next(k for k in range(n + 1) if binom.sf(k - 1, n, 0.5) < 0.05)


def relatorio(covs, lee):
    M, H = abrir(covs, "marcha"), abrir(covs, "mao")
    L, guarda = [], lambda T, base, var: L.append(T.reset_index().assign(base=base, variante=var)) or T
    m = guarda(rodar(M, "marcha"), "marcha", "motor")
    v = guarda(rodar(M, "marcha", sinal="visual"), "marcha", "visual")
    h = guarda(rodar(H, "mao"), "mao", "motor")
    d2, p2 = contra(m.acc, v.acc)
    ps = [cinquenta(m.acc), p2, cinquenta(h.acc)]
    o, pa, ant = np.argsort(ps), np.zeros(3), 0
    for i, j in enumerate(o):
        ant = pa[j] = max(ant, min(1, ps[j] * (3 - i)))
    ok = [m.acc.mean() > 50 and pa[0] < 0.05, d2.mean() > 0 and pa[1] < 0.05, h.acc.mean() > 50 and pa[2] < 0.05]
    r = ["TESTES PRINCIPAIS (Holm, m = 3)",
         f"  T1 marcha, imaginar x repouso, {len(m)} pacientes: {descrever(m, minimo_acaso)}; p {ps[0]:.4g}, Holm {pa[0]:.4g} -> {'PASSA' if ok[0] else 'não passa'}",
         f"  T2 canais motores - visuais e olhos: {m.acc.mean():.2f} x {v.acc.mean():.2f}; diferença {ic(d2)}; p {ps[1]:.4g}, Holm {pa[1]:.4g}; melhor em {(d2 > 0).sum()}, pior em {(d2 < 0).sum()} -> {'PASSA' if ok[1] else 'não passa'}",
         f"     visuais e olhos contra 50%: {descrever(v, minimo_acaso)}; p {cinquenta(v.acc):.4g} (descritivo)",
         f"  T3 mão, esquerda x direita, sem calibrar, {len(h)} pacientes: {descrever(h, minimo_acaso)}; p {ps[2]:.4g}, Holm {pa[2]:.4g} -> {'PASSA' if ok[2] else 'não passa'}",
         "", "SECUNDÁRIOS (descritivos, sem correção)"]
    for nome, D, T in (("marcha", M, m), ("mao", H, h)):
        f = guarda(rodar(D, nome, fixo=True), nome, "fixo")
        d, p = contra(T.acc, f.acc)
        r.append(f"  {nome}, alinhamento atualizado - fixo: {T.acc.mean():.2f} x {f.acc.mean():.2f}; {ic(d)}; p {p:.3f}")
    r.append(f"  marcha, só 4-8 Hz: {descrever(guarda(rodar(M, 'marcha', sinal='teta'), 'marcha', 'teta'), minimo_acaso)}")
    S, P = abrir(covs, "hefmi"), {}
    for g, D in (("saudáveis", {s: d for s, d in S.items() if s <= 17}), ("pacientes", {s: d for s, d in S.items() if s > 17 and d["gravacao"].max() > 0})):
        P[g] = D
        r.append(f"  HEFMI-ICH, {g}: {descrever(guarda(rodar(D, 'hefmi'), 'hefmi', g), minimo_acaso)}")
    r += ["", "  conforme o início da janela, em s (modelo principal; 'antes' = treino e teste antes da pista):"]
    for rot, D, nome in (("marcha", M, "marcha"), ("mão", H, "mao"), ("HEFMI saudáveis", P["saudáveis"], "hefmi"), ("HEFMI pacientes", P["pacientes"], "hefmi")):
        q = [t for t in (0, 0.5, 1, 1.5, 2, 2.5, 3) if t <= BASES[nome]["tarefa"] - 2]
        a = guarda(rodar(D, nome, treino=ANTES, janelas=ANTES), nome, f"antes {rot}")
        r.append(f"    {rot}: antes {ic(a.acc)} (p {cinquenta(a.acc):.3f}); " + "; ".join(f"{t:g}: {rodar(D, nome, janelas=POS([t])).acc.mean():.1f}" for t in q))
    E = fontes_lee(lee)
    r += ["", "  mão, outras fontes de treino:"]
    for rot, k in (("só saudáveis do Lee2019", dict(extra=E, so_extra=True)), ("pacientes e saudáveis", dict(extra=E))):
        T = guarda(rodar(H, "mao", **k), "mao", rot)
        d, p = contra(T.acc, h.acc)
        r.append(f"    {rot}: {ic(T.acc)}; menos só pacientes {ic(d)}; p {p:.3f}")
    T = guarda(rodar(abrir(covs, "mao", ()), "mao"), "mao", "com possíveis cópias")
    r.append(f"    com as três possíveis cópias incluídas ({len(T)}): {ic(T.acc)}; as 6 pessoas envolvidas, com cópias {T.acc[[4, 5, 11, 15, 47, 49]].mean():.1f}; 4, 11 e 47 sem cópias {h.acc[[4, 11, 47]].mean():.1f}")
    with get_context("fork").Pool(4) as p:
        A = pd.DataFrame(sum(p.map(_auditoria, [(d, s) for s, d in M.items()], chunksize=1), []))
    r += ["", "AUDITORIA DA AVALIAÇÃO, marcha, só dados da própria pessoa, metades de 2,5 s",
          "  a: metades sorteadas; b: metades da mesma tentativa juntas; c: uma gravação de fora; d: treino nas 1 a 3, teste na 4"]
    for c, g in A.groupby("canais", sort=False):
        r.append(f"  {c} canais: a {ic(g.a)}; b {ic(g.b)}; c {ic(g.c)}; d {ic(g.d)}")
        r.append(f"    a - b {ic(g.a - g.b)}, p {contra(g.a, g.b)[1]:.4g}; a - c {ic(g.a - g.c)}, p {contra(g.a, g.c)[1]:.4g}; a - d {ic(g.a - g.d)}, p {contra(g.a, g.d)[1]:.4g}")
    return "\n".join(r) + "\n", pd.concat(L), A


if __name__ == "__main__":
    if sys.argv[1] == "integridade":
        texto, para = integridade(*sys.argv[2:4])
        with open(f"{sys.argv[4]}/integridade.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
        sys.exit(int(para))
    saida = sys.argv[4]
    assert not os.path.exists(f"{saida}/numeros.txt"), "já pontuado: a rodada é única"
    texto, T, A = relatorio(*sys.argv[2:4])
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write(texto)
    T.round(4).to_csv(f"{saida}/por_pessoa.csv", index=False)
    A.round(4).to_csv(f"{saida}/auditoria_por_pessoa.csv", index=False)
    print(texto)
