"""
Fase 4a: FBCSP a partir do sinal bruto. Protocolo: resultados/agente/fase4a/protocolo.md

    python experimentos/fase4a_fbcsp.py covariancias <BRUTO> <PASTA_COV>            (fora do repositório)
    python experimentos/fase4a_fbcsp.py controle <CACHE> <PASTA_COV> <SAIDA>        (só 8-30 Hz, antes das variantes)
    python experimentos/fase4a_fbcsp.py rodar <CACHE> <PASTA_COV> <PASTA_NOVA> [--pessoas=2] [--retomar]
    python experimentos/fase4a_fbcsp.py relatar <PASTA> <SAIDA>
"""
import glob
import json
import os
import sys
import time
from multiprocessing import get_context

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd
from pyriemann.estimation import Covariances
from scipy.linalg import eigh
from scipy.signal import butter, sosfiltfilt
from scipy.special import logsumexp

from fase1_realinhamento import CALIB, CFGS, alinhar_causal, fmt, referencias

FS, ANTES, DEPOIS = 250, 625, 1375                       # recorte de -2,5 a +5,5 s; janela de 0,5 a 2,5 s
JANELA = slice(ANTES + 125, ANTES + 625)
BANCO = [f"{a}-{a + 4}" for a in range(4, 40, 4)]
BANDAS = BANCO + ["8-30", "4-40"]
VARIANTES = ["base", "fbcsp", "fb_sem_selecao", "banda_larga", "fbcsp_nbpw"]
K_MIBIF, M_FB = 4, 2


# ------------------------------------------------------------------ do bruto às covariâncias
def recortar(x, t):
    return np.stack([x[:, i - ANTES:i + DEPOIS] for i in t]).astype(float)


def covariancias(ep, idx, banda):
    """Filtra cada recorte isoladamente (fase zero) e devolve a covariância OAS da janela."""
    sos = butter(4, [float(f) for f in banda.split("-")], "bandpass", fs=FS, output="sos")
    return Covariances(estimator="oas").fit_transform(sosfiltfilt(sos, ep[:, idx], axis=-1)[..., JANELA])


def indices(v3, canais):
    canais = list(canais)
    return {cfg: [canais.index(c) for c in nomes] for cfg, nomes in v3.CONFIGS.items()}


def _cov_sessao(args):
    bruto, pasta, s, k = args
    arq = f"{pasta}/s{s:02d}_{k}.npz"
    if not os.path.exists(arq):
        v3 = comum.importar_v3("sem_cache")
        z = np.load(f"{bruto}/sujeito_{s:02d}_s{k}.npz")
        ep, ix = recortar(z["x"], z["t"]), indices(v3, z["canais"])
        assert int(z["fs"]) == FS and np.diff(z["t"]).min() > ANTES + DEPOIS and ep.shape[1:] == (20, ANTES + DEPOIS)
        saida = {f"{v3.chave(cfg)}|{b}": covariancias(ep, i, b) for cfg, i in ix.items() for b in BANDAS}
        np.savez(arq + ".tmp.npz", y=z["y"], **saida)
        os.replace(arq + ".tmp.npz", arq)


def fazer_covariancias(bruto, pasta):
    os.makedirs(pasta, exist_ok=True)
    t = time.time()
    with get_context("spawn").Pool(4) as pool:
        list(pool.imap_unordered(_cov_sessao, [(bruto, pasta, s, k) for s in range(1, 55) for k in (1, 2)]))
    print(f"{len(glob.glob(pasta + '/s*.npz'))} sessões em {time.time() - t:.0f} s")


def carregar_bandas(v3, pasta, cfg, bandas=BANDAS):
    """{banda: {pessoa: {T|E: (C, y)}}}, no formato usado nas outras fases."""
    D = {b: {s: {} for s in range(1, 55)} for b in bandas}
    for s in range(1, 55):
        for k, e in ((1, "T"), (2, "E")):
            z = np.load(f"{pasta}/s{s:02d}_{k}.npz")
            for b in bandas:
                D[b][s][e] = z[f"{v3.chave(cfg)}|{b}"], z["y"]
    return D


# ------------------------------------------------------------------ atributos, seleção e NBPW
def filtros(C, y, m):
    S0, S1 = C[y == 0].mean(0), C[y == 1].mean(0)
    _, V = eigh(S0, S0 + S1)
    k = min(2 * m, len(S0) - len(S0) % 2) // 2
    return np.concatenate([V[:, :k], V[:, -k:]], axis=1)


def largura(x):
    return x.std(ddof=1) * (4 / (3 * len(x))) ** 0.2


def parzen_direto(x, q):
    h = largura(x)
    return np.exp(-0.5 * ((q[:, None] - x[None]) / h) ** 2).sum(1) / (len(x) * h * np.sqrt(2 * np.pi))


def parzen_grade(x, q, G=2048):
    """O mesmo que parzen_direto, em grade: distribuição linear das amostras e convolução com a gaussiana."""
    h = largura(x)
    lo, hi = min(x.min(), q.min()) - 5 * h, max(x.max(), q.max()) + 5 * h
    d = (hi - lo) / (G - 1)
    pos = (x - lo) / d
    i = np.floor(pos).astype(int)
    c = np.bincount(i, 1 - (pos - i), G) + np.bincount(i + 1, pos - i, G)
    u = np.arange(-(G - 1), G) * d / h
    dens = np.fft.irfft(np.fft.rfft(c, 4 * G) * np.fft.rfft(np.exp(-0.5 * u ** 2), 4 * G), 4 * G)[G - 1:2 * G - 1]
    return np.interp(q, lo + d * np.arange(G), np.maximum(dens, 0)) / (len(x) * h * np.sqrt(2 * np.pi))


def informacao(f, y, parzen=parzen_grade):
    """I(f; classe) = H(classe) - H(classe | f), em bits."""
    pc = np.array([(y == 0).mean(), (y == 1).mean()])
    p = np.stack([parzen(f[y == k], f) * pc[k] for k in (0, 1)])
    p /= p.sum(0) + 1e-300
    return -(pc * np.log2(pc)).sum() + np.where(p > 0, p * np.log2(p + 1e-300), 0).sum(0).mean()


def mibif(X, y, por_banda, k=K_MIBIF, parzen=parzen_grade):
    """k atributos de maior informação mútua e o par de cada um no CSP da mesma banda."""
    mi = np.array([informacao(X[:, j], y, parzen) for j in range(X.shape[1])])
    melhores = np.argsort(-mi, kind="stable")[:k]
    pares = [(j // por_banda) * por_banda + por_banda - 1 - j % por_banda for j in melhores]
    return np.array(sorted({*melhores.tolist(), *map(int, pares)}))


def nbpw(X, y, Q):
    lp = []
    for k in (0, 1):
        A = X[y == k]
        l = np.log((y == k).mean())
        for j in range(X.shape[1]):
            h = largura(A[:, j])
            l = l + logsumexp(-0.5 * ((Q[:, j, None] - A[None, :, j]) / h) ** 2, axis=1) - np.log(len(A) * h)
        lp.append(l)
    return (lp[1] > lp[0]).astype(int)


# ------------------------------------------------------------------ pipeline de uma pessoa
_MEMO = {}


def _alinhada(v3, C):
    if id(C) not in _MEMO:
        _MEMO[id(C)] = C, v3.alinhar(C, C.mean(0))
    return _MEMO[id(C)][1]


def prever_pessoa(v3, B, alvo, n, misturar=None, variantes=VARIANTES, dia2_inteiro=False, info=None):
    """{variante: previsões no dia 2}. B vem de carregar_bandas(). `misturar` (rótulos embaralhados) e `dia2_inteiro`
    (alinhamento NÃO causal, controle positivo) só servem aos testes."""
    D0 = next(iter(B.values()))
    outros = [s for s in sorted(D0) if s != alvo]
    mist = misturar or (lambda y: y)
    ys = np.concatenate([mist(D0[s][e][1]) for s in outros for e in "TE"])
    yn = mist(D0[alvo]["T"][1])[:n]

    def dados(b):
        D = B[b]
        Cs = np.concatenate([_alinhada(v3, D[s][e][0]) for s in outros for e in "TE"])
        CE, Cn = D[alvo]["E"][0], D[alvo]["T"][0][:n]
        R0 = Cn.mean(0) if n else np.concatenate([D[s][e][0] for s in outros for e in "TE"]).mean(0)
        dia2 = v3.alinhar(CE, CE.mean(0)) if dia2_inteiro else alinhar_causal(v3, CE, referencias(CE, R0, n0=40.0 if n else 10.0))
        treino = v3.conjunto_treino("transf", (Cs, ys, 200), v3.alinhar(Cn, R0), yn) if n else (Cs, ys)
        return treino, dia2

    P = {}
    for var, b in (("base", "8-30"), ("banda_larga", "4-40")):
        if var in variantes:
            treino, dia2 = dados(b)
            P[var] = v3.prever(v3.treinar(*treino), dia2)
    if {"fbcsp", "fb_sem_selecao", "fbcsp_nbpw"} & set(variantes):
        X, Q = [], []
        for b in BANCO:
            (C, y), dia2 = dados(b)
            W = filtros(C, y, M_FB)
            X.append(v3.atributos(C, W))
            Q.append(v3.atributos(dia2, W))
        por = X[0].shape[1]
        X, Q = np.concatenate(X, 1), np.concatenate(Q, 1)
        sel = mibif(X, y, por)
        lda = lambda j: v3.LDA(solver="lsqr", shrinkage="auto").fit(X[:, j], y).predict(Q[:, j])
        P["fbcsp"], P["fb_sem_selecao"] = lda(sel), lda(np.arange(X.shape[1]))
        P["fbcsp_nbpw"] = nbpw(X[:, sel], y, Q[:, sel])
        if info is not None:
            info.append(sorted({BANCO[j // por] for j in sel}, key=BANCO.index))
    return {v: P[v] for v in variantes}


# ------------------------------------------------------------------ controle, execução e relatório
def controle(cache, pasta, saida):
    v3 = comum.importar_v3(cache)
    covs = comum.carregar(cache, v3)
    os.makedirs(saida, exist_ok=True)
    out, passa = ["CONTROLE DO PIPELINE: 8-30 Hz refeito do bruto x cache"], True
    for cfg in CFGS:
        B = carregar_bandas(v3, pasta, cfg, ["8-30"])
        D, C0 = B["8-30"], covs[cfg]
        assert all(np.array_equal(D[s][e][1], C0[s][e][1]) for s in D for e in "TE")
        err = np.concatenate([np.linalg.norm(D[s][e][0] - C0[s][e][0], axis=(1, 2)) / np.linalg.norm(C0[s][e][0], axis=(1, 2)) for s in D for e in "TE"])
        ok = np.median(err) <= .02 and np.percentile(err, 99) <= .10
        passa &= ok or cfg == "3 canais"                  # o protocolo fixou a tolerância para 8 e 20 canais
        out.append(f"  {cfg:<9} erro relativo: mediana {100 * np.median(err):.3f}%, p99 {100 * np.percentile(err, 99):.3f}%, máximo {100 * err.max():.2f}%")
        f1 = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase1/por_pessoa.csv")
        for n, m in ((40, "cumulativo"), (0, "zero_cumulativo")):
            ref = f1[(f1.metodo == m) & (f1.canais == int(cfg.split()[0])) & (f1.n_calib == n)].sort_values("sujeito").acc.values
            a = np.array([(prever_pessoa(v3, B, s, n, variantes=["base"])["base"] == D[s]["E"][1]).mean() for s in range(1, 55)])
            d = np.round(a - ref, 9)
            out.append(f"    calib {n:>2}: bruto {100 * a.mean():.2f} x cache {100 * ref.mean():.2f} | diferem {(d != 0).sum()} pessoas, maior diferença {100 * abs(d).max():.0f} pontos")
            if cfg == "8 canais" and n == 40:
                passa &= abs(a.mean() - .6831) <= .005
    out.append("  RESULTADO: " + ("PASSA" if passa else "NÃO PASSA"))
    print("\n".join(out))
    with open(f"{saida}/controle.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def _pessoas(args):
    cache, cov, pasta, cfg, alvos = args
    v3 = comum.importar_v3(cache)
    B = carregar_bandas(v3, cov, cfg)
    for alvo in alvos:
        arq = f"{pasta}/{v3.chave(cfg)}_s{alvo:02d}.csv"
        if os.path.exists(arq):
            continue
        yE, linhas, sel = B["8-30"][alvo]["E"][1], [], {}
        for n in CALIB:
            info = []
            for v, p in prever_pessoa(v3, B, alvo, n, info=info).items():
                linhas.append(pd.DataFrame(dict(config=cfg, sujeito=alvo, n_calib=n, variante=v, tentativa=np.arange(1, 101), acerto=(p == yE).astype(int))))
            sel[n] = info[0]
        with open(arq[:-4] + ".json", "w") as f:
            json.dump(sel, f)
        pd.concat(linhas).to_csv(arq + ".tmp", index=False)
        os.replace(arq + ".tmp", arq)


def rodar(cache, cov, pasta, pessoas=54, retomar=False):
    os.makedirs(pasta, exist_ok=retomar)
    t = time.time()
    tarefas = [(cache, cov, pasta, c, list(range(1, pessoas + 1))[i::4]) for c in ("8 canais", "3 canais", "20 canais") for i in range(4)]
    with get_context("spawn").Pool(4, maxtasksperchild=1) as pool:
        list(pool.imap_unordered(_pessoas, tarefas, chunksize=1))
    print(f"{len(glob.glob(pasta + '/*.csv'))} combinações pessoa x montagem em {time.time() - t:.0f} s")


def relatar(pasta, saida):
    tent = pd.concat([pd.read_csv(a) for a in sorted(glob.glob(f"{pasta}/*.csv"))], ignore_index=True)
    acc = tent.groupby(["config", "n_calib", "variante", "sujeito"]).acerto.agg(["mean", "size"]).reset_index().rename(columns={"mean": "acc"})
    assert (acc["size"] == 100).all() and len(acc) == 3 * 4 * 5 * 54
    os.makedirs(saida, exist_ok=True)
    A = acc.pivot(index=["config", "n_calib", "sujeito"], columns="variante", values="acc")
    col = lambda cfg, k, v: A.loc[(cfg, k), v]

    def linha(a):
        r = comum.descrever(a)
        return f"{r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}] med {r['mediana']:.1f} >=70 {r['chegam_70']:>2} <=58 {r['ate_58']:>2}"

    out = ["Fase 4a | 54 pessoas", "\n1. FAMÍLIA DE HOLM (8 canais, m = 2): fbcsp x base refeita do bruto"]
    cs = [comum.comparar(col("8 canais", k, "fbcsp"), col("8 canais", k, "base")) for k in (40, 0)]
    for h, k, c, p in zip(("H5", "H6"), (40, 0), cs, est.holm([c["p_wilcoxon"] for c in cs])):
        out.append(f"  {h} calib {k:>2} base  {linha(col('8 canais', k, 'base'))}\n              fbcsp {linha(col('8 canais', k, 'fbcsp'))}\n"
                   f"     {fmt(c)}  p_Holm {p:.4f}  TOST±5 {c['p_tost5']:.2g} TOST±2 {c['p_tost2']:.3g}  -> {comum.rotulo(c, p)}")
    f1 = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase1/por_pessoa.csv")
    for k, m in ((40, "cumulativo"), (0, "zero_cumulativo")):
        ref = f1[(f1.metodo == m) & (f1.canais == 8) & (f1.n_calib == k)].sort_values("sujeito").acc.values
        out.append(f"  contra a base do cache, calib {k:>2} ({100 * ref.mean():.2f}): {fmt(comum.comparar(col('8 canais', k, 'fbcsp'), ref))}")
    out.append("\n2. PARES PARA INTERPRETAR, 8 canais (exploratório)")
    for k in (40, 0):
        for a, b in (("fb_sem_selecao", "base"), ("banda_larga", "base"), ("fbcsp", "fb_sem_selecao"), ("fb_sem_selecao", "banda_larga"), ("fbcsp_nbpw", "fbcsp")):
            out.append(f"  calib {k:>2} {a:<14} - {b:<14} {fmt(comum.comparar(col('8 canais', k, a), col('8 canais', k, b)))}")
    out.append("\n3. TUDO, contra a base (exploratório fora da família, p sem correção)")
    maior = -np.inf
    for cfg in CFGS:
        for k in CALIB:
            for v in VARIANTES:
                txt = f"  {cfg:<9} calib {k:>2} {v:<14} {linha(col(cfg, k, v))}"
                if v != "base":
                    c = comum.comparar(col(cfg, k, v), col(cfg, k, "base"))
                    maior = max(maior, c["dif"])
                    txt += "  | " + fmt(c)
                out.append(txt)
    out.append(f"  maior ganho médio em qualquer célula: {maior:+.2f} pontos (acima de 8 exige auditoria)")

    out.append("\n4. GRAVAÇÕES EM ATÉ 58% (8 canais, 40 tentativas; descritivo)")
    t40 = tent[(tent.config == "8 canais") & (tent.n_calib == 40)].sort_values(["sujeito", "tentativa"])
    X = np.stack([t40[t40.variante == v].acerto.values.reshape(54, 100) for v in ("base", "fbcsp")])
    f3 = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase3/por_pessoa.csv").sort_values("sujeito")
    a, b = X.mean(2)
    q15 = (f3.cumulativo < .585).values
    out.append(f"  das {q15.sum()} da Fase 3: base refeita passa de 58% em {(a[q15] > .585).sum()}, fbcsp em {(b[q15] > .585).sum()}: {(np.flatnonzero(q15 & (b > .585)) + 1).tolist()}")
    ruim = a < .585
    out.append(f"  em até 58%: base refeita {ruim.sum()}, fbcsp {(b < .585).sum()} | saem com fbcsp {(ruim & (b > .585)).sum()}: {(np.flatnonzero(ruim & (b > .585)) + 1).tolist()} | "
               f"entram {(~ruim & (b < .585)).sum()}: {(np.flatnonzero(~ruim & (b < .585)) + 1).tolist()}")
    rng, res = np.random.default_rng(4), []
    for _ in range(10000):
        t = rng.random(X.shape[1:]) < .5
        a2, b2 = np.where(t, X[1], X[0]).mean(1), np.where(t, X[0], X[1]).mean(1)
        res.append(((a2 < .585).sum(), ((a2 < .585) & (b2 > .585)).sum()))
    q = np.percentile(res, [2.5, 97.5], axis=0)
    out.append(f"  só por ruído (habilidade igual): em até 58% {np.mean(res, 0)[0]:.1f} [{q[0, 0]:.0f}, {q[1, 0]:.0f}], saem {np.mean(res, 0)[1]:.1f} [{q[0, 1]:.0f}, {q[1, 1]:.0f}]")

    out.append("\n5. BANDAS SELECIONADAS pelo MIBIF, % das 54 pessoas-alvo (as fontes são quase as mesmas entre pessoas)")
    for cfg in CFGS:
        for k in (0, 40):
            js = [json.load(open(j))[str(k)] for j in sorted(glob.glob(f"{pasta}/{cfg.replace(' ', '_')}_s*.json"))]
            out.append(f"  {cfg:<9} calib {k:>2}: " + ", ".join(f"{b} Hz {100 * np.mean([b in x for x in js]):.0f}" for b in BANCO))
    acc.assign(metodo=acc.variante, canais=acc.config.str.split().str[0].astype(int), semente=0, acc=acc.acc.round(6))[
        ["metodo", "canais", "n_calib", "semente", "sujeito", "acc"]].sort_values(["canais", "n_calib", "metodo", "sujeito"], ascending=[False, True, True, True]).to_csv(
        f"{saida}/por_pessoa.csv", index=False)
    print("\n".join(out))
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = dict((a[2:].split("=") + ["1"])[:2] for a in sys.argv[1:] if a.startswith("--"))
    if pos[0] == "rodar":
        rodar(*pos[1:4], int(opc.get("pessoas", 54)), "retomar" in opc)
    else:
        {"covariancias": fazer_covariancias, "controle": controle, "relatar": relatar}[pos[0]](*pos[1:])
