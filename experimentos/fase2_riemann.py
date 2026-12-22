"""
Fase 2: classificadores Riemannianos. Protocolo: resultados/agente/fase2/protocolo.md

    python experimentos/fase2_riemann.py rodar  <CACHE> <PASTA_NOVA> [--pessoas=2] [--retomar]
    python experimentos/fase2_riemann.py relatar <CACHE> <PASTA> <SAIDA>
"""
import glob
import hashlib
import os
import sys
import time
import warnings
from multiprocessing import get_context

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd
from pyriemann.geometry import mean as _mean
from pyriemann.geometry.tangentspace import tangent_space
from pyriemann.optimization.grassmann import _get_rotation_manifold
from sklearn.linear_model import LogisticRegression

from fase1_realinhamento import CALIB, CFGS, alinhar_causal, fmt, geodesica, referencias

VARIANTES = ["csp_lda", "ts_lr", "mdm", "rpa_ts_lr", "rpa_sem_rot", "rpa_teto"]
NAO_CAUSAIS = {"rpa_teto"}
MAX_ITER = 1000


# ------------------------------------------------------------------ geometria
def pot(C, p):
    """Potência de matrizes simétricas positivas; p escalar ou um expoente por matriz."""
    w, V = np.linalg.eigh(C)
    return (V * (w ** np.asarray(p)[..., None])[..., None, :]) @ np.swapaxes(V, -1, -2)


_MEDIAS = {}


def mean_riemann(C):
    """mean_riemann do pyRiemann, com memória por conteúdo: as mesmas matrizes voltam em várias etapas."""
    chave = C.shape, hashlib.blake2b(np.ascontiguousarray(C).tobytes(), digest_size=16).digest()
    if chave not in _MEDIAS:
        _MEDIAS[chave] = _mean.mean_riemann(C)
    return _MEDIAS[chave].copy()


def centrar(C, M):
    A = pot(M, -0.5)
    return A @ C @ A


def dist2(C, M):
    """Quadrado da distância Riemanniana de cada C a M."""
    return (np.log(np.linalg.eigvalsh(centrar(C, M))) ** 2).sum(-1)


# ------------------------------------------------------------------ dados
_MEMO = {}


def _sessao(v3, C):
    """Uma sessão-fonte nas duas formas de alinhar. Depende só da própria sessão, daí o memo por matriz de entrada."""
    if id(C) not in _MEMO:
        M = mean_riemann(C)
        d = dist2(C, M).mean()
        _MEMO[id(C)] = C, v3.alinhar(C, C.mean(0)), pot(centrar(C, M), 1 / np.sqrt(d)), d   # guarda C: o id não é reutilizado
    return _MEMO[id(C)][1:]


def separar(D, alvo, n, misturar=lambda y: y):
    """Tudo o que o treino pode ver: sessões das outras pessoas e as n primeiras tentativas do dia 1 do alvo."""
    outros = [s for s in sorted(D) if s != alvo]
    fontes = [(D[s][e][0], misturar(D[s][e][1])) for s in outros for e in "TE"]
    CT, yT = D[alvo]["T"]
    return fontes, CT[:n], misturar(yT)[:n]


# ------------------------------------------------------------------ classificadores
def treinar_ts_lr(C, y, info):
    ref = mean_riemann(C)
    lr = LogisticRegression(C=1.0, solver="lbfgs", tol=1e-4, max_iter=MAX_ITER).fit(tangent_space(C, ref), y)
    info.append(int(lr.n_iter_[0]))
    return lambda X: lr.predict(tangent_space(X, ref))


def treinar_mdm(C, y):
    M = [mean_riemann(C[y == k]) for k in (0, 1)]
    return lambda X: (dist2(X, M[1]) < dist2(X, M[0])).astype(int)


# ------------------------------------------------------------------ RPA
def rpa_causal(CE, M, d, n0):
    """Centro e escala de cada tentativa do dia 2: M0 e d0, o passado e a tentativa atual, sem rótulos."""
    saida = np.empty_like(CE)
    for t, C in enumerate(CE):
        a = 1.0 / (n0 + t + 1)
        M = geodesica(M, C, a)
        d = (1 - a) * d + a * dist2(C, M)
        saida[t] = pot(centrar(C, M), 1 / np.sqrt(d))
    return saida


def rotacao(Ccal, ycal, Cs, ys):
    """U ortogonal que leva as médias de classe da calibração às das fontes. Só rótulos do dia 1 do alvo e das fontes."""
    medias = lambda C, y: np.stack([mean_riemann(C[y == k]) for k in (0, 1)])
    U = _get_rotation_manifold(medias(Ccal, ycal), medias(Cs, ys), metric="euclid")
    # o otimizador parte de np.linalg.eig, que nesta versão do numpy devolve tipo complexo mesmo para matriz simétrica
    assert abs(np.imag(U)).max() < 1e-10 and abs(np.real(U) @ np.real(U).T - np.eye(len(U))).max() < 1e-10
    return np.real(U)


# ------------------------------------------------------------------ pipeline de uma pessoa
def prever_pessoa(v3, D, alvo, n, misturar=lambda y: y, info=None):
    """{variante: previsões no dia 2}, a partir das covariâncias. `misturar` só serve ao teste do acaso."""
    info = [] if info is None else info
    fontes, Cn, yn = separar(D, alvo, n, misturar)
    CE = D[alvo]["E"][0]
    ses = [_sessao(v3, C) for C, _ in fontes]
    ys = np.concatenate([y for _, y in fontes])
    n0 = 40.0 if n else 10.0
    juntar = lambda Cs, Ccal: v3.conjunto_treino("transf", (Cs, ys, 2 * len(ys) // len(fontes)), Ccal, yn) if n else (Cs, ys)
    P = {}

    # mesmo alinhamento (cumulativo) para os três classificadores
    Cs = np.concatenate([s[0] for s in ses])
    R0 = Cn.mean(0) if n else np.concatenate([C for C, _ in fontes]).mean(0)
    treino = juntar(Cs, v3.alinhar(Cn, R0) if n else None)
    dia2 = alinhar_causal(v3, CE, referencias(CE, R0, n0=n0))
    P["csp_lda"] = v3.prever(v3.treinar(*treino), dia2)
    P["ts_lr"] = treinar_ts_lr(*treino, info)(dia2)
    P["mdm"] = treinar_mdm(*treino)(dia2)

    # RPA
    Cs = np.concatenate([s[1] for s in ses])
    if n:
        M0 = mean_riemann(Cn)
        d0 = dist2(Cn, M0).mean()
        Ccal = pot(centrar(Cn, M0), 1 / np.sqrt(d0))
        U = rotacao(Ccal, yn, Cs, ys)
    else:
        M0, d0 = mean_riemann(np.concatenate([C for C, _ in fontes])), np.mean([s[2] for s in ses])
        Ccal, U = None, np.eye(CE.shape[1])
    caus = rpa_causal(CE, M0, d0, n0)
    Mt = mean_riemann(CE)
    teto = pot(centrar(CE, Mt), 1 / np.sqrt(dist2(CE, Mt).mean()))
    sem_rot = treinar_ts_lr(*juntar(Cs, Ccal), info)
    P["rpa_sem_rot"] = sem_rot(caus)
    com_rot = sem_rot
    if n:
        com_rot = treinar_ts_lr(*juntar(Cs, U @ Ccal @ U.T), info)
        P["rpa_ts_lr"] = com_rot(U @ caus @ U.T)
    P["rpa_teto"] = com_rot(U @ teto @ U.T)
    return P


# ------------------------------------------------------------------ execução
def _pessoa(args):
    cache, pasta, cfg, alvo = args
    arq = f"{pasta}/{cfg.replace(' ', '_')}_s{alvo:02d}.csv"
    if os.path.exists(arq):
        return 0, 0, 0, 0
    global _DADOS
    if "_DADOS" not in globals():
        v3 = comum.importar_v3(cache)
        _DADOS = v3, comum.carregar(cache, v3)
    v3, covs = _DADOS
    yE = covs[cfg][alvo]["E"][1]
    linhas, info = [], []
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        for n in CALIB:
            for var, p in prever_pessoa(v3, covs[cfg], alvo, n, info=info).items():
                linhas.append(pd.DataFrame(dict(config=cfg, sujeito=alvo, n_calib=n, variante=var,
                                                tentativa=np.arange(1, 101), acerto=(p == yE).astype(int))))
    pd.concat(linhas).to_csv(arq + ".tmp", index=False)
    os.replace(arq + ".tmp", arq)
    textos = [str(a.message) for a in avisos]             # a rotação avisa com ponto final; a média Riemanniana, sem
    rot = textos.count("Convergence not reached.")
    return 1, max(info), rot, len(textos) - rot


def rodar(cache, pasta, pessoas=54, retomar=False):
    os.makedirs(pasta, exist_ok=retomar)
    t = time.time()
    tarefas = [(cache, pasta, c, s) for c in reversed(CFGS) for s in range(1, pessoas + 1)]
    with get_context("spawn").Pool(4) as pool:
        r = np.array(list(pool.imap_unordered(_pessoa, tarefas, chunksize=2)))
    print(f"{r[:, 0].sum()} de {len(tarefas)} combinações pessoa x montagem calculadas agora em {time.time() - t:.0f} s | "
          f"máximo de iterações da regressão: {r[:, 1].max()} (limite {MAX_ITER}) | "
          f"rotações que pararam no limite de iterações: {r[:, 2].sum()} de {2 * 3 * r[:, 0].sum()} | outros avisos: {r[:, 3].sum()}")


def relatar(cache, pasta, saida):
    tent = pd.concat([pd.read_csv(a) for a in sorted(glob.glob(f"{pasta}/*.csv"))], ignore_index=True)
    acc = tent.groupby(["config", "n_calib", "variante", "sujeito"]).acerto.agg(["mean", "size"]).reset_index()
    acc = acc.rename(columns={"mean": "acc"})
    assert (acc["size"] == 100).all()
    acc["canais"] = acc.config.str.split().str[0].astype(int)
    f1 = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase1/por_pessoa.csv")
    f1 = f1[f1.metodo.eq("cumulativo") | f1.metodo.eq("zero_cumulativo")]
    a = acc[acc.variante == "csp_lda"]
    j = a.merge(f1, on=["canais", "n_calib", "sujeito"], suffixes=("", "_f1"), validate="one_to_one")
    assert len(j) == len(a)
    dif = (j.acc - j.acc_f1).abs()
    out = [f"Fase 2 | {acc.sujeito.nunique()} pessoas",
           f"Conferência de csp_lda com a Fase 1: {len(j)} valores | maior diferença {100 * dif.max():.6f} pontos | "
           f"pessoas que diferem {j[dif > 1e-9].sujeito.nunique()}"]
    print("\n".join(out))
    assert (dif <= 1e-9).all(), "a base não reproduz a Fase 1: parar"
    if acc.sujeito.nunique() < 54:
        return                                            # piloto: não mostra acurácia dos métodos novos
    os.makedirs(saida, exist_ok=True)
    A = acc.pivot(index=["config", "n_calib", "sujeito"], columns="variante", values="acc")
    col = lambda cfg, k, v: A.loc[(cfg, k), v]
    par = lambda cfg, k, a, b: comum.comparar(col(cfg, k, a), col(cfg, k, b))

    def linha(cfg, k, v):
        r = comum.descrever(col(cfg, k, v))
        return (f"{v:<12} {r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}] med {r['mediana']:.1f} "
                f">=70 {r['chegam_70']:>2} <=58 {r['ate_58']:>2}")

    out.append("\n1. FAMÍLIA DE HOLM (8 canais, 40 tentativas, m = 3), contra csp_lda\n     " + linha("8 canais", 40, "csp_lda"))
    fam = [("H3", "ts_lr"), ("S1", "mdm"), ("S2", "rpa_ts_lr")]
    cs = [par("8 canais", 40, v, "csp_lda") for _, v in fam]
    for (h, v), c, p in zip(fam, cs, est.holm([c["p_wilcoxon"] for c in cs])):
        out.append(f"  {h} {linha('8 canais', 40, v)}\n     {fmt(c)}  p_Holm {p:.4f}  TOST±5 {c['p_tost5']:.2g} "
                   f"TOST±2 {c['p_tost2']:.3g}  -> {comum.rotulo(c, p)}")
    out.append("\n2. PARES DE ATRIBUIÇÃO, 8 canais, 40 tentativas (exploratório)")
    for x, y in [("rpa_ts_lr", "ts_lr"), ("rpa_ts_lr", "rpa_sem_rot"), ("rpa_sem_rot", "ts_lr"), ("rpa_teto", "rpa_ts_lr")]:
        out.append(f"  {x:<12} - {y:<12} {fmt(par('8 canais', 40, x, y))}")
    out.append("\n3. TUDO, contra csp_lda (exploratório fora da família, p sem correção; rpa_teto = NÃO CAUSAL)")
    maior = -np.inf
    for cfg in CFGS:
        for k in CALIB:
            for v in VARIANTES:
                if A.loc[(cfg, k), v].isna().all():
                    continue                              # rpa_ts_lr não existe com zero tentativas
                txt = f"  {cfg:<9} calib {k:>2} {linha(cfg, k, v)}"
                if v != "csp_lda":
                    c = par(cfg, k, v, "csp_lda")
                    maior = max(maior, c["dif"])
                    txt += "  | " + fmt(c)
                out.append(txt)
    out.append(f"  maior ganho médio em qualquer célula: {maior:+.2f} pontos (acima de 8 exige auditoria)")
    acc.assign(metodo=acc.variante, semente=0, acc=acc.acc.round(6), causal=(~acc.variante.isin(NAO_CAUSAIS)).astype(int))[
        ["metodo", "causal", "canais", "n_calib", "semente", "sujeito", "acc"]].sort_values(
        ["canais", "n_calib", "metodo", "sujeito"], ascending=[False, True, True, True]).to_csv(f"{saida}/por_pessoa.csv", index=False)
    print("\n".join(out[2:]))
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = [a for a in sys.argv[1:] if a.startswith("--")]
    if pos[0] == "rodar":
        n = next((int(a.split("=")[1]) for a in opc if a.startswith("--pessoas=")), 54)
        rodar(pos[1], pos[2], n, "--retomar" in opc)
    else:
        relatar(*pos[1:4])
