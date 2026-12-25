"""
Fase 9: o método em outro dia, com pacientes. Protocolo: resultados/agente/fase9/protocolo.md.

    python experimentos/fase9_dias.py ajustar     <COVS> <SAIDA>             peso da própria pessoa, só com a primeira avaliação (já usada)
    python experimentos/fase9_dias.py integridade <SINAIS_FASE_8> <SINAIS> <COVS> <SAIDA>    cópias, janela antes da pista, rótulos embaralhados
    python experimentos/fase9_dias.py relatar     <COVS> <SAIDA>             pontuação, uma única vez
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

from fase6_neutro import Decodificador, auc, conter, raiz_inv, referencia_dia1
from fase8_avc import ANTES, POS, cinquenta, contra, descrever, ic, minimo_acaso
from fase8_dados import filtrar

TREINO, DECISAO, N0 = POS((1, 2, 3)), POS(np.arange(1, 3.01, 0.25)), 10
FORA_FONTE, SEM_DONO = (24,), (23, 24)                   # mesma gravação na primeira avaliação; não se sabe de quem é
PESOS = [1, 2, 4, 8, 16, 32, None]                             # peso da própria pessoa, em pessoas-fonte; None = só a própria pessoa
SINAL = dict(motor=("motor", 0), tras=("treze", 1), motor_sem_tras=("treze", 2), tras_sem_motor=("treze", 3), treze=("treze", 0), olhos=("olhos", 0), teta=("teta", 0))


def abrir(covs, ses):
    r = {}
    for f in sorted(glob.glob(f"{covs}/{ses}_s??.npz")):
        with np.load(f) as z:
            d = {k: z[k] for k in z.files}
        if d["valida"].mean() >= 0.8 and d["gravacao"].max() > 0:       # Emenda 1: com uma só gravação, não há tentativa de teste
            r[int(re.search(r"_s(\d+)\.npz", f)[1])] = d
    return r


# ------------------------------------------------------------------ alinhamento, com ou sem retirar uma região da outra
def matriz(R, modo):
    """Leva os canais ao espaço alinhado. modo 0: todos; 1: só a parte de trás; 2: motor sem o que a parte de trás explica; 3: o inverso."""
    n = len(R)
    if modo == 0:
        P = np.eye(n)
    elif modo == 1:
        P = np.eye(n)[7:]
    else:
        a, b = (slice(0, 7), slice(7, n)) if modo == 2 else (slice(7, n), slice(0, 7))
        P = np.eye(n)[a]
        P[:, b] = -R[a, b] @ np.linalg.inv(R[b, b])
    return raiz_inv(P @ R @ P.T) @ P


def alinhar(C, R, modo):
    """C: (tentativa, janela, canais, canais); R: uma matriz ou uma por tentativa."""
    if R.ndim == 2:
        A = matriz(R, modo)
        return A @ C @ A.T
    A = np.stack([matriz(r, modo) for r in R])[:, None]
    return A @ C @ np.swapaxes(A, -1, -2)


def referencias(G, antes, R0, n0=N0):
    """R de cada tentativa: R0 com peso n0 e as janelas já encerradas. O teto de potência usa só a mediana das janelas até ali."""
    t = np.trace(G, axis1=1, axis2=2)
    teto = 3 * np.array([np.median(t[:k + 1]) for k in range(len(t))])
    g = G * np.minimum(1, teto / np.where(t > 0, t, 1))[:, None, None]
    soma = np.concatenate([np.zeros((1, *R0.shape)), np.cumsum(g, 0)])
    return (n0 * R0 + soma[antes]) / (n0 + np.asarray(antes))[..., None, None]


# ------------------------------------------------------------------ treino e notas
def exemplos(C, y, v, R, modo, treino):
    X = C[:, treino]
    v = v & np.isfinite(X).all((1, 2, 3))
    A = alinhar(X[v], R if R.ndim == 2 else R[v], modo)
    return A.reshape(-1, *A.shape[2:]), np.repeat(y[v], len(treino))


def fonte(d, sinal, treino=TREINO, y=None):
    s, modo = SINAL[sinal]
    return exemplos(d["C_" + s], d["y"] if y is None else y, d["valida"], referencia_dia1(d["G_" + s])[0], modo, treino)


def treinar(fontes, partes, peso):
    """partes: exemplos da própria pessoa, um bloco por dia. Todos juntos valem `peso` pessoas; dias com pesos iguais."""
    n = np.mean([len(f[1]) for f in fontes]) if fontes and peso else None
    k = 4                                                # multiplica tudo por 4, para os pesos fracionários virarem repetições inteiras
    T = [(f, k) for f in fontes] if peso else []
    for p in partes:
        T.append((p, max(1, round(k * peso * n / len(partes) / len(p[1]))) if peso else max(1, round(k * max(len(q[1]) for q in partes) / len(p[1])))))
    return Decodificador(np.concatenate([np.repeat(p[0], r, 0) for p, r in T]), np.concatenate([np.repeat(p[1], r) for p, r in T]), False)


def pontuar(n, y, v):
    v = v & np.isfinite(n).all(1)
    m, y = n[v].mean(1), y[v]
    return dict(n=int(v.sum()), acertos=int(((m > 0) == y).sum()), acc=100 * ((m > 0) == y).mean(), auc=auc(m[y == 1], m[y == 0]))


def outro_dia(pre, d, fontes, sinal, opcao, peso, treino=TREINO, janelas=DECISAO, y_pre=None, y_novo=None):
    """Notas (tentativa, janela) no dia novo e máscara das tentativas de teste (da segunda gravação em diante).
    opcao: 'nada' usa o alinhamento da primeira avaliação; 'atualiza' só o atualiza; 'recalibra' também treina com a primeira gravação do dia novo;
    'so_hoje' treina só com ela."""
    s, modo = SINAL[sinal]
    y_pre, y_novo = pre["y"] if y_pre is None else y_pre, d["y"] if y_novo is None else y_novo
    R0 = referencia_dia1(pre["G_" + s])[0]
    partes = [exemplos(pre["C_" + s], y_pre, pre["valida"], R0, modo, treino)]
    C, G, teste = d["C_" + s], d["G_" + s], d["gravacao"] > 0
    if opcao in ("recalibra", "so_hoje"):                             # só a primeira gravação; referência no fim dela
        c = np.flatnonzero(~teste)
        R1 = referencias(G, (d["gravacao_grade"] == 0).sum(), R0)
        partes = partes[:opcao == "recalibra"] + [exemplos(C[c], y_novo[c], d["valida"][c], R1, modo, treino)]
    m = treinar(fontes, partes, peso)
    R = R0 if opcao == "nada" else referencias(G, d["antes"], R0)
    return m.nota(alinhar(C[:, janelas], R, modo)), teste & d["valida"]


# ------------------------------------------------------------------ execução em paralelo
_D = {}


def _inicia(*a):
    _D["a"] = a


def paralelo(f, tarefas, *dados):
    with get_context("fork").Pool(4, _inicia, dados) as p:
        return p.map(f, tarefas, chunksize=1)


def _ajuste(s):
    """Primeira avaliação, uma gravação de fora por vez: treina nas outras, com o peso de cada opção."""
    P, r = _D["a"][0], []
    d = P[s]
    for sinal in ("motor", "tras", "motor_sem_tras", "tras_sem_motor"):
        q, modo = SINAL[sinal]
        F = [fonte(P[o], sinal) for o in P if o != s]
        N = {p: np.full((len(d["y"]), len(DECISAO)), np.nan) for p in PESOS}
        for g in np.unique(d["gravacao"]):
            c, t, k = d["gravacao"] != g, d["gravacao"] == g, d["gravacao_grade"] == g
            R0 = referencia_dia1(d["G_" + q][~k])[0]
            e = exemplos(d["C_" + q][c], d["y"][c], d["valida"][c], R0, modo, TREINO)
            R = referencias(d["G_" + q][k], d["antes"][t] - np.flatnonzero(k)[0], R0)
            X = alinhar(d["C_" + q][t][:, DECISAO], R, modo)
            for p in PESOS:
                N[p][t] = treinar(F, [e], p).nota(X)
        r += [dict(sujeito=s, sinal=sinal, peso=str(p), **pontuar(N[p], d["y"], d["valida"])) for p in PESOS]
    return r


def ajustar(covs):
    P = {s: d for s, d in abrir(covs, "pre").items() if s not in FORA_FONTE}
    T = pd.DataFrame(sum(paralelo(_ajuste, list(P), P), []))
    r = [f"Primeira avaliação, já usada na Fase 8. {len(P)} pessoas, uma gravação de fora por vez. Peso em pessoas-fonte; None = só dados da própria pessoa."]
    M = T.pivot_table(index="sinal", columns="peso", values="acc", sort=False)
    r.append(M.round(2).to_string())
    A = {(a, b): T[(T.sinal == a) & (T.peso == b)].set_index("sujeito").acc for a in M.index for b in M.columns}
    m = {p: A["motor", str(p)].mean() for p in PESOS}
    melhor = max(PESOS, key=lambda p: (round(m[p], 6), -PESOS.index(p)))
    r.append(f"\npeso escolhido, maior média no sinal motor: {melhor}")
    for p in PESOS[1:]:
        d, pv = contra(A["motor", str(p)], A["motor", "1"])
        r.append(f"  peso {p} - peso 1: {ic(d)}; p {pv:.3f}")
    for a, b in (("motor", "tras"), ("motor_sem_tras", "tras_sem_motor")):
        d, pv = contra(A[a, str(melhor)], A[b, str(melhor)])
        r.append(f"  {a} - {b}, peso {melhor}: {ic(d)}; dp {d.std():.1f}; p {pv:.3f}")
    return "\n".join(r) + "\n"


def _dia(a):
    s, ses, k = a
    D, k = _D["a"][0], dict(k)
    sorteio = k.pop("misturar", None)
    g = None if sorteio is None else np.random.default_rng([sorteio, s, ses == "post"])
    emb = lambda y: y if g is None else g.permutation(y)
    P, d, peso, treino = D["pre"], D[ses][s], k.pop("peso", None), k.get("treino", TREINO)
    F = [fonte(P[o], k["sinal"], treino, emb(P[o]["y"])) for o in P if o not in (s, *FORA_FONTE)] if peso else []
    n, v = outro_dia(P[s], d, F, k.pop("sinal"), k.pop("opcao", "atualiza"), peso, y_pre=emb(P[s]["y"]), y_novo=emb(d["y"]), **k)
    return dict(sujeito=s, avaliacao=ses, **pontuar(n, d["y"], v))


def rodar(D, pessoas, sinal="motor", **k):
    """Uma linha por pessoa e avaliação."""
    return pd.DataFrame(paralelo(_dia, [(s, ses, dict(k, sinal=sinal)) for ses in ("post", "follow") for s in pessoas if s in D[ses]], D))


def por_pessoa(T):
    g = T.groupby("sujeito")
    return pd.DataFrame(dict(n=g.n.sum(), acertos=g.acertos.sum(), acc=g.acc.mean(), auc=g.auc.mean()))


def carregar(covs, fora=()):
    D = {ses: abrir(covs, ses) for ses in ("pre", "post", "follow")}
    return D, [s for s in D["pre"] if (s in D["post"] or s in D["follow"]) and s not in (*SEM_DONO, *fora)]


# ------------------------------------------------------------------ integridade
def copias(pastas, corte=0.9):
    """pastas: {avaliação: padrão dos arquivos}. Correlação mediana entre canais, 8-30 Hz, de 0 a 4 s das 10 primeiras tentativas."""
    N, X = [], []
    for ses, padrao in pastas.items():
        for f in sorted(glob.glob(padrao)):
            z = np.load(f)
            for i in range(int(z["n"])):
                q = filtrar(np.nan_to_num(z[f"x{i}"]), 8, 30, 1000)
                w = np.concatenate([q[:, m:m + 4000:4] for m in z[f"am{i}"][:10]], 1)
                N.append((ses, int(re.search(r"_s(\d+)\.npz", f)[1]), i))
                X.append((w / np.linalg.norm(w, axis=1, keepdims=True)).astype(np.float32))
    X = np.stack(X)
    c = np.median(np.stack([X[:, k] @ X[:, k].T for k in range(X.shape[1])]), 0)
    i, j = np.triu_indices(len(N), 1)
    return [(N[a], N[b], round(float(c[a, b]), 4)) for a, b in zip(i, j) if c[a, b] > corte], float(c[i, j][c[i, j] <= corte].max())


def integridade(pastas, covs):
    r, pares, m = ["Só controles. Nenhum acerto principal foi calculado aqui.", ""], *copias(pastas)
    r.append(f"cópias, pares acima de 0,9: {pares or 'nenhum'}; maior correlação entre os demais {m:.3f}")
    fora = sorted({q[1] for a, b, _ in pares for q in (a, b)} - set(SEM_DONO))
    D, S = carregar(covs, fora)
    r.append(f"pessoas fora por cópia, além de 23 e 24: {fora or 'nenhuma'}; pessoas nos testes: {len(S)}")
    for ses in ("post", "follow"):
        r.append(f"{ses}: {len(D[ses])} pessoas; tentativas válidas {sum(d['valida'].sum() for d in D[ses].values())} de {sum(len(d['y']) for d in D[ses].values())}")
    a = por_pessoa(rodar(D, S, treino=ANTES, janelas=ANTES)).acc
    p = cinquenta(a)
    r.append(f"antes da pista: {ic(a)}, p {p:.3f}")
    a = [por_pessoa(rodar(D, S, misturar=k, opcao="recalibra")).acc.mean() for k in range(1, 6)]
    r.append(f"rótulos embaralhados no treino, 5 sorteios: {np.mean(a):.2f} (de {min(a):.2f} a {max(a):.2f})")
    para = len(fora) > 2 or p < 0.05
    r.append(f"\nintegridade: {'PARA' if para else 'SEGUE'}")
    return "\n".join(r) + "\n", para, fora


# ------------------------------------------------------------------ pontuação
def holm(ps):
    o, r, ant = np.argsort(ps), np.zeros(len(ps)), 0
    for i, j in enumerate(o):
        ant = r[j] = max(ant, min(1, ps[j] * (len(ps) - i)))
    return r


def _mesmo_dia(a):
    s, ses = a
    d = _D["a"][0][ses][s]
    N = np.full((len(d["y"]), len(DECISAO)), np.nan)
    for g in np.unique(d["gravacao"]):
        c, t, k = d["gravacao"] != g, d["gravacao"] == g, d["gravacao_grade"] == g
        R0 = referencia_dia1(d["G_motor"][~k])[0]
        m = treinar([], [exemplos(d["C_motor"][c], d["y"][c], d["valida"][c], R0, 0, TREINO)], None)
        N[t] = m.nota(alinhar(d["C_motor"][t][:, DECISAO], referencias(d["G_motor"][k], d["antes"][t] - np.flatnonzero(k)[0], R0), 0))
    return dict(sujeito=s, avaliacao=ses, **pontuar(N, d["y"], d["valida"]))


def relatorio(covs, fora=()):
    D, S = carregar(covs, fora)
    X = dict(atualiza=dict(), peso_1=dict(peso=1), recalibra=dict(opcao="recalibra"), motor_sem_tras=dict(sinal="motor_sem_tras"), tras_sem_motor=dict(sinal="tras_sem_motor"),
             nada=dict(opcao="nada"), so_hoje=dict(opcao="so_hoje"), tras=dict(sinal="tras"), treze=dict(sinal="treze"), olhos=dict(sinal="olhos"), teta=dict(sinal="teta"))
    T = {n: rodar(D, S, **k) for n, k in X.items()}
    T["mesmo_dia"] = pd.DataFrame(paralelo(_mesmo_dia, [(s, ses) for ses in ("post", "follow") for s in S if s in D[ses]], D))
    P = {n: por_pessoa(t) for n, t in T.items()}
    testes = [("T1 outro dia, sem recalibrar, contra 50%", "atualiza", None), ("T2 só a própria pessoa - peso 1", "atualiza", "peso_1"),
              ("T3 recalibrar com 20 - não recalibrar", "recalibra", "atualiza"), ("T4 motora sem trás - trás sem motora", "motor_sem_tras", "tras_sem_motor")]
    dif = lambda Q, a, b: Q[a].acc - (50 if b is None else Q[b].acc)
    ps = [est.wil(dif(P, a, b).round(9)) for _, a, b in testes]
    r = [f"TESTES PRINCIPAIS, {len(S)} pessoas, média das duas avaliações novas (Holm, m = 4)"]
    for (nome, a, b), p, h in zip(testes, ps, holm(ps)):
        d = dif(P, a, b)
        r.append(f"  {nome}: {P[a].acc.mean():.2f}{'' if b is None else f' x {P[b].acc.mean():.2f}'}; diferença {ic(d)}; dp {d.std():.1f}; melhor em {(d > 0).sum()}, pior em {(d < 0).sum()}; "
                 f"p {p:.4g}, Holm {h:.4g} -> {'PASSA' if d.mean() > 0 and h < 0.05 else 'não passa'}")
    r += ["", "SECUNDÁRIOS (descritivos, sem correção)", "  acerto; AUC; pessoas acima do acaso"]
    for n in P:
        r.append(f"    {n}: {descrever(P[n], minimo_acaso)}")
    d, p = contra(P["atualiza"].acc, P["nada"].acc)
    r.append(f"  atualiza - nada: {ic(d)}; p {p:.3f}")
    for a, b in (("mesmo_dia", "atualiza"), ("mesmo_dia", "recalibra"), ("recalibra", "so_hoje"), ("atualiza", "tras"), ("treze", "atualiza")):
        d, p = contra(P[a].acc, P[b].acc)
        r.append(f"  {a} - {b}: {ic(d)}; p {p:.3f}" + ("  (mesmo_dia pontua também a primeira gravação)" if a == "mesmo_dia" else ""))
    for ses in ("post", "follow"):
        Q = {n: t[t.avaliacao == ses].set_index("sujeito") for n, t in T.items()}
        r.append(f"  avaliação {ses}, {len(Q['atualiza'])} pessoas")
        for nome, a, b in testes:
            d = dif(Q, a, b)
            r.append(f"    {nome}: {Q[a].acc.mean():.2f}; {ic(d)}; p {est.wil(d.round(9)):.3f}")
    r.append("  acerto por início da janela, em s, sem recalibrar: " + "; ".join(f"{t:g}: {por_pessoa(rodar(D, S, janelas=POS([t]))).acc.mean():.1f}" for t in (0, 0.5, 1, 1.5, 2, 2.5, 3)))
    return "\n".join(r) + "\n", pd.concat([t.assign(variante=n) for n, t in T.items()])


if __name__ == "__main__":
    saida = sys.argv[-1]
    if sys.argv[1] == "ajustar":
        texto = ajustar(sys.argv[2])
        with open(f"{saida}/ajuste.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
    elif sys.argv[1] == "integridade":
        s8, s9, covs = sys.argv[2:5]
        texto, para, fora = integridade(dict(pre=f"{s8}/marcha_s??.npz", post=f"{s9}/post_s??.npz", follow=f"{s9}/follow_s??.npz"), covs)
        with open(f"{saida}/integridade.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
        sys.exit(int(para))
    elif sys.argv[1] == "relatar":
        assert not os.path.exists(f"{saida}/numeros.txt"), "já pontuado: a rodada é única"
        with open(f"{saida}/integridade.txt", encoding="utf-8") as f:
            q = f.read()
        assert "integridade: SEGUE" in q
        fora = re.search(r"além de 23 e 24: (.*?);", q)[1]
        texto, T = relatorio(sys.argv[2], [int(s) for s in re.findall(r"\d+", fora)])
        with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        T.round(4).to_csv(f"{saida}/por_pessoa.csv", index=False)
        print(texto)
