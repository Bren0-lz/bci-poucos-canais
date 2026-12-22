"""
Fase 1: realinhamento causal no dia 2. Protocolo: resultados/agente/fase1/protocolo.md

    python experimentos/fase1_realinhamento.py rodar  <CACHE> <PASTA_NOVA> [--pessoas=2] [--retomar]
    python experimentos/fase1_realinhamento.py relatar <CACHE> <PASTA> <SAIDA>

rodar   grava, por montagem e pessoa, acerto (0/1) de cada tentativa do dia 2 em cada variante.
relatar confere as bases com a Fase 0 (para se não coincidirem), faz a estatística e grava as tabelas.
"""
import glob
import os
import sys
import time
from multiprocessing import get_context

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd

CFGS = ["20 canais", "8 canais", "3 canais"]
CALIB = [0, 20, 40, 80]
COM_CALIB = ["fixo", "cumulativo", "cumulativo_n10", "ewma64", "riemann", "teto"]
SEM_CALIB = ["zero_fixo", "zero_cumulativo", "zero_teto"]
NAO_CAUSAIS = {"teto", "zero_teto"}
BASE = {**{v: "fixo" for v in COM_CALIB}, **{v: "zero_fixo" for v in SEM_CALIB}}


def _pot(S, p):
    w, V = np.linalg.eigh(S)
    return (V * w ** p) @ V.T


def geodesica(A, B, a):
    """Ponto a fração a do caminho Riemanniano de A até B."""
    r, ri = _pot(A, 0.5), _pot(A, -0.5)
    return r @ _pot(ri @ B @ ri, a) @ r


def referencias(CE, R0, n0=None, memoria=None, riemann=False):
    """R_t de cada tentativa do dia 2: R0, o passado e a tentativa atual, sem rótulos."""
    R, saida = R0.copy(), np.empty_like(CE)
    for t, C in enumerate(CE):
        a = 1.0 / (n0 + t + 1) if memoria is None else 1.0 - np.exp(-1.0 / memoria)
        R = geodesica(R, C, a) if riemann else (1 - a) * R + a * C
        saida[t] = R
    return saida


def alinhar_causal(v3, CE, Rs):
    return np.stack([v3.alinhar(C[None], R)[0] for C, R in zip(CE, Rs)])


def alinhar_dia2(v3, CE, R0, zero):
    """Dia 2 alinhado por cada variante. Não recebe rótulos."""
    caus = lambda **k: alinhar_causal(v3, CE, referencias(CE, R0, **k))
    fixo, teto = v3.alinhar(CE, R0), v3.alinhar(CE, CE.mean(0))
    if zero:
        return dict(zero_fixo=fixo, zero_cumulativo=caus(n0=10.0), zero_teto=teto)
    return dict(fixo=fixo, cumulativo=caus(n0=40.0), cumulativo_n10=caus(n0=10.0), ewma64=caus(memoria=64.0),
                riemann=caus(n0=40.0, riemann=True), teto=teto)


def prever_pessoa(v3, D, alvo, n, misturar=lambda y: y):
    """Pipeline inteiro de uma pessoa, a partir das covariâncias: {variante: previsões no dia 2}.
    Um só modelo por n; entre variantes muda apenas a matriz do dia 2. `misturar` só serve ao teste do acaso."""
    outros = [s for s in sorted(D) if s != alvo]
    Cs = np.concatenate([v3.alinhar(D[s][e][0], D[s][e][0].mean(0)) for s in outros for e in "TE"])
    ys = np.concatenate([misturar(D[s][e][1]) for s in outros for e in "TE"])
    CE = D[alvo]["E"][0]
    if n == 0:
        R0 = np.concatenate([D[s][e][0] for s in outros for e in "TE"]).mean(0)
        modelo = v3.treinar(Cs, ys)
    else:
        CT, yT = D[alvo]["T"][0][:n], misturar(D[alvo]["T"][1])[:n]
        R0 = CT.mean(0)
        modelo = v3.treinar(*v3.conjunto_treino("transf", (Cs, ys, len(ys) // len(outros)), v3.alinhar(CT, R0), yT))
    return {var: v3.prever(modelo, C) for var, C in alinhar_dia2(v3, CE, R0, n == 0).items()}


def _pessoa(args):
    cache, pasta, cfg, alvo = args
    arq = f"{pasta}/{cfg.replace(' ', '_')}_s{alvo:02d}.csv"
    if os.path.exists(arq):
        return 0
    global _DADOS
    if "_DADOS" not in globals():
        v3 = comum.importar_v3(cache)
        _DADOS = v3, comum.carregar(cache, v3)
    v3, covs = _DADOS
    yE = covs[cfg][alvo]["E"][1]
    linhas = [pd.DataFrame(dict(config=cfg, sujeito=alvo, n_calib=n, variante=var, tentativa=np.arange(1, 101),
                                acerto=(p == yE).astype(int)))
              for n in CALIB for var, p in prever_pessoa(v3, covs[cfg], alvo, n).items()]
    pd.concat(linhas).to_csv(arq + ".tmp", index=False)
    os.replace(arq + ".tmp", arq)
    return 1


def rodar(cache, pasta, pessoas=54, retomar=False):
    os.makedirs(pasta, exist_ok=retomar)                  # nunca lê progresso antigo sem pedido explícito
    t = time.time()
    tarefas = [(cache, pasta, c, s) for c in CFGS for s in range(1, pessoas + 1)]
    with get_context("spawn").Pool(4) as pool:
        feitas = sum(pool.imap_unordered(_pessoa, tarefas))
    print(f"{feitas} de {len(tarefas)} combinações pessoa x montagem calculadas agora em {time.time() - t:.0f} s")


def conferir_fase0(acc):
    f0 = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase0/por_pessoa.csv")
    f0 = f0[(f0.metodo == "transf_EA_CSP_LDA") & f0.n_calib.isin(CALIB)]
    a = acc[acc.variante.isin(["fixo", "zero_fixo"])].assign(canais=lambda d: d.config.str.split().str[0].astype(int))
    j = a.merge(f0, on=["canais", "n_calib", "sujeito"], suffixes=("", "_f0"), validate="one_to_one")
    assert len(j) == len(a)
    d = (j.acc - j.acc_f0).abs()
    return len(j), 100 * d.max(), j[d > 1e-9].sujeito.nunique()


def maior_bloco(y):
    cortes = np.flatnonzero(np.diff(y)) + 1
    return int(np.diff(np.r_[0, cortes, len(y)]).max())


def fmt(c):
    return (f"{c['dif']:+6.2f} [{c['ic_inf']:+.2f}, {c['ic_sup']:+.2f}] dp {c['dp']:5.2f}  p {c['p_wilcoxon']:.4f}  "
            f"melhoram {c['melhoram']:>2} pioram {c['pioram']:>2} iguais {c['iguais']:>2}")


def relatar(cache, pasta, saida):
    tent = pd.concat([pd.read_csv(a) for a in sorted(glob.glob(f"{pasta}/*.csv"))], ignore_index=True)
    ch = ["config", "n_calib", "variante", "sujeito"]
    acc = tent.groupby(ch).acerto.agg(["mean", "size"]).reset_index().rename(columns={"mean": "acc"})
    assert (acc["size"] == 100).all()
    n, dmax, difs = conferir_fase0(acc)
    out = [f"Fase 1 | {acc.sujeito.nunique()} pessoas",
           f"Conferência com a Fase 0 (fixo e zero_fixo): {n} valores | maior diferença {dmax:.6f} pontos | pessoas que diferem {difs}"]
    print("\n".join(out))
    assert difs == 0, "as bases não reproduzem a Fase 0: parar"
    if acc.sujeito.nunique() < 54:
        return                                            # piloto: não mostra nem grava acurácia dos métodos novos
    os.makedirs(saida, exist_ok=True)
    A = acc.pivot(index=["config", "n_calib", "sujeito"], columns="variante", values="acc")
    col = lambda cfg, k, v: A.loc[(cfg, k), v]

    c1 = comum.comparar(col("8 canais", 40, "cumulativo"), col("8 canais", 40, "fixo"))
    c2 = comum.comparar(col("8 canais", 0, "zero_cumulativo"), col("8 canais", 0, "zero_fixo"))
    ph = est.holm([c1["p_wilcoxon"], c2["p_wilcoxon"]])
    out.append("\n1. PRINCIPAIS (8 canais, Holm m = 2)")
    for nome, k, a, b, c, p in [("H1", 40, "cumulativo", "fixo", c1, ph[0]), ("H2", 0, "zero_cumulativo", "zero_fixo", c2, ph[1])]:
        for v in (a, b):
            r = comum.descrever(col("8 canais", k, v))
            out.append(f"  {nome} {v:<16} {r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}] mediana {r['mediana']:.1f} "
                       f">=70%: {r['chegam_70']} <=58%: {r['ate_58']}")
        out.append(f"  {nome} diferença {fmt(c)}  p_Holm {p:.4f}  TOST±5 {c['p_tost5']:.2g} TOST±2 {c['p_tost2']:.3g}  -> "
                   f"{comum.rotulo(c, p)}")

    tt = comum.comparar(col("8 canais", 40, "teto"), col("8 canais", 40, "fixo"))
    if c1["dif"] > 0 and ph[0] < 0.05:
        leitura = "1: cumulativo ganha"
    elif tt["ic_inf"] > 0 and tt["p_wilcoxon"] < 0.05:
        leitura = "2: só o teto ganha"
    elif tt["ic_sup"] < 2:
        leitura = "3: nem o teto ganha"
    else:
        leitura = "4: indefinida"
    out.append(f"  teto - fixo (não causal) {fmt(tt)}\n  LEITURA {leitura}")

    out.append("\n2. TODAS AS VARIANTES x a respectiva base (exploratório, p sem correção; teto = NÃO CAUSAL)")
    maior = 0
    for cfg in CFGS:
        for k in CALIB:
            for v in (SEM_CALIB if k == 0 else COM_CALIB):
                r = comum.descrever(col(cfg, k, v))
                txt = f"  {cfg:<9} calib {k:>2} {v:<16} {r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}] med {r['mediana']:.1f} >=70 {r['chegam_70']:>2} <=58 {r['ate_58']:>2}"
                if v != BASE[v]:
                    c = comum.comparar(col(cfg, k, v), col(cfg, k, BASE[v]))
                    maior = max(maior, c["dif"])
                    txt += "  | " + fmt(c)
                out.append(txt)
    out.append(f"  maior ganho médio em qualquer célula: {maior:+.2f} pontos (acima de 8 exige auditoria)")

    tent["quarto"] = (tent.tentativa - 1) // 25 + 1
    Q = tent.groupby(ch + ["quarto"]).acerto.mean().reset_index()
    P = Q.pivot(index=["config", "n_calib", "sujeito"], columns=["variante", "quarto"], values="acerto")
    out.append("\n3. QUARTOS DO DIA 2, 8 canais (exploratório): acurácia por quarto; diferença para a base; tendência = 4º - 1º")
    for k, vs in [(40, COM_CALIB), (0, SEM_CALIB)]:
        for v in vs:
            q = P.loc[("8 canais", k)]
            txt = f"  calib {k:>2} {v:<16} " + " ".join(f"{100 * q[(v, i)].mean():5.1f}" for i in range(1, 5))
            if v != BASE[v]:
                d = pd.concat([q[(v, i)] - q[(BASE[v], i)] for i in range(1, 5)], axis=1)
                txt += " | dif " + " ".join("{:+.1f} [{:+.1f}, {:+.1f}]".format(*(100 * x for x in est.ic(d.iloc[:, i])))
                                            for i in range(4))
                txt += " | tendência " + fmt(comum.comparar(d.iloc[:, 3], d.iloc[:, 0]))
            out.append(txt)

    v3 = comum.importar_v3(cache)
    D = comum.carregar(cache, v3)["8 canais"]
    b = pd.Series({s: maior_bloco(D[s]["E"][1]) for s in sorted(D)}, name="maior_bloco")
    out.append(f"\n4. MAIOR BLOCO da mesma classe no dia 2 (só descrição): mediana {b.median():.0f}, de {b.min()} a {b.max()} tentativas; "
               f"distribuição {b.value_counts().sort_index().to_dict()}")

    pp = acc.assign(metodo=acc.variante, canais=acc.config.str.split().str[0].astype(int), semente=0, acc=acc.acc.round(6),
                    causal=(~acc.variante.isin(NAO_CAUSAIS)).astype(int))
    pp[["metodo", "causal", "canais", "n_calib", "semente", "sujeito", "acc"]].sort_values(
        ["canais", "n_calib", "metodo", "sujeito"], ascending=[False, True, True, True]).to_csv(f"{saida}/por_pessoa.csv", index=False)
    Q.assign(acerto=Q.acerto.round(6)).to_csv(f"{saida}/por_quarto.csv", index=False)
    b.rename_axis("sujeito").to_csv(f"{saida}/maior_bloco.csv")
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
