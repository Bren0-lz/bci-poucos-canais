"""
Fase 0: reproduz a linha de base do Lee2019 e o ponto de zero tentativas.
Protocolo: resultados/agente/fase0/protocolo.md

    python experimentos/fase0_linha_de_base.py rodar  <CACHE> <PASTA_NOVA> [--pessoas=2] [--retomar]
    python experimentos/fase0_linha_de_base.py relatar <CACHE> <PASTA> <SAIDA>

rodar   usa rodar() original, um processo por montagem; exige pasta inexistente, salvo com --retomar,
        para nunca ler progresso antigo como se fosse resultado novo.
relatar compara com resultados/cron_lee_*.csv e grava por_pessoa.csv, trajetorias.csv e numeros.txt.
"""
import glob
import os
import sys
import time
from multiprocessing import get_context

import numpy as np
import pandas as pd

import comum
from comum import est

CFGS = ["20 canais", "8 canais", "3 canais"]
ORC = [20, 40, 80, "completa"]


class Interrompido(Exception):
    pass


def _montagem(args):
    cfg, cache, pasta, max_pessoas = args
    v3 = comum.importar_v3(cache)
    covs = comum.carregar(cache, v3)
    v3.CONFIGS = {cfg: v3.CONFIGS[cfg]}                  # só esta montagem neste processo; o cálculo é o original
    original, chamadas = v3.trajetoria, [0]

    def contada(*a):
        if max_pessoas and chamadas[0] >= max_pessoas * len(v3.CONDICOES):
            raise Interrompido
        chamadas[0] += 1
        return original(*a)

    v3.trajetoria = contada
    t = time.time()
    try:
        v3.rodar(covs, pasta_progresso=pasta)
    except Interrompido:
        pass
    return cfg, chamadas[0] // len(v3.CONDICOES), time.time() - t


def rodar(cache, pasta, max_pessoas=0, retomar=False):
    os.makedirs(pasta, exist_ok=retomar)
    with get_context("spawn").Pool(3) as pool:
        for cfg, n, s in pool.imap_unordered(_montagem, [(c, cache, pasta, max_pessoas) for c in CFGS]):
            print(f"{cfg}: {n} pessoas calculadas agora em {s:.0f} s", flush=True)


def tabela_orcamentos(traj):
    partes = [est.acc_no_orcamento(traj, n).assign(orcamento=str(n)) for n in ORC[:-1]]
    partes.append(est.acc_completa(traj).to_frame().assign(n=100, orcamento="completa"))
    return pd.concat(partes).reset_index()


def relatar(cache, pasta, saida):
    os.makedirs(saida, exist_ok=True)
    arqs = sorted(glob.glob(f"{pasta}/*.csv"))
    traj = pd.concat([pd.read_csv(a) for a in arqs], ignore_index=True)
    n_pes = traj.groupby("config").sujeito.nunique()
    print(n_pes.to_dict())
    out = [f"Fase 0 | {len(arqs)} arquivos de progresso | pessoas por montagem: {n_pes.to_dict()}"]
    chave = ["config", "cond", "sujeito", "orcamento"]

    # 2. pessoa a pessoa
    novo = tabela_orcamentos(traj)
    pub = pd.read_csv(f"{comum.RAIZ}/resultados/cron_lee_compacto.csv", dtype={"orcamento": str})
    pub = pub[pub.cond.isin(["intra", "transf"])]
    j = novo.merge(pub, on=chave, how="left" if n_pes.max() < 54 else "outer",
                   suffixes=("", "_pub"), validate="one_to_one", indicator=True)
    assert (j._merge == "both").all()
    j["dif"] = (j.acc_E - j.acc_E_pub).abs()
    out.append(f"\n1-2. Comparação com cron_lee_compacto.csv: {len(j)} valores | maior diferença absoluta "
               f"{100 * j.dif.max():.6f} pontos | valores que diferem: {(j.dif > 1e-9).sum()} | "
               f"pessoas que diferem em algum valor: {j[j.dif > 1e-9].sujeito.nunique()}")
    out.append("  montagem   cond   orçamento  média nova  publicada  maior dif  pessoas que diferem")
    for cfg in CFGS:
        for cond in ["intra", "transf"]:
            for o in map(str, ORC):
                g = j[(j.config == cfg) & (j.cond == cond) & (j.orcamento == o)]
                out.append(f"  {cfg:<10} {cond:<6} {o:<9}  {100 * g.acc_E.mean():9.3f}  {100 * g.acc_E_pub.mean():9.3f}"
                           f"  {100 * g.dif.max():9.4f}  {(g.dif > 1e-9).sum():>3}/{len(g)}")

    tp = pd.read_csv(f"{comum.RAIZ}/resultados/cron_lee_trajetorias.csv")
    tp = tp[tp.cond.isin(["intra", "transf"]) & tp.sujeito.isin(traj.sujeito.unique())]
    ch = ["config", "cond", "sujeito", "perm", "n"]
    t2 = traj.merge(tp, on=ch, how="outer", suffixes=("", "_pub"), validate="one_to_one", indicator=True)
    assert (t2._merge == "both").all()
    for c in ["acc_E", "cv", "preq"]:
        assert (t2[c].isna() == t2[c + "_pub"].isna()).all()
        d = (t2[c] - t2[c + "_pub"]).abs()
        out.append(f"  trajetória inteira, {c}: {len(d)} linhas | maior diferença {100 * d.max():.6f} pontos | "
                   f"linhas que diferem {(d > 1e-9).sum()} | pessoas {t2[d > 1e-9].sujeito.nunique()}")
    if n_pes.min() < 54:
        print("\n".join(out)); return                     # piloto: só checa, não grava resultado

    # 3. zero tentativas
    v3 = comum.importar_v3(cache)
    zero = pd.DataFrame(comum.rodar_zero(v3, comum.carregar(cache, v3))).assign(orcamento="0")
    tudo = pd.concat([novo, zero], ignore_index=True)
    out.append("\n3. Acurácia no dia 2 (%), 54 pessoas\n  montagem   cond   tentativas  média [IC95]          mediana  >=70%  <=58%")
    for cfg in CFGS:
        for cond in ["intra", "transf"]:
            for o in ["0"] + list(map(str, ORC)):
                a = tudo[(tudo.config == cfg) & (tudo.cond == cond) & (tudo.orcamento == o)].acc_E
                if len(a):
                    r = comum.descrever(a)
                    out.append(f"  {cfg:<10} {cond:<6} {o:<10}  {r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}]"
                               f"  {r['mediana']:7.1f}  {r['chegam_70']:5d}  {r['ate_58']:5d}")

    # 4. calibrar 40 x zero
    out.append("\n4. transf 40 menos zero (pontos)")
    p = tudo[tudo.cond == "transf"].pivot(index=["config", "sujeito"], columns="orcamento", values="acc_E")
    for cfg in ["8 canais", "20 canais", "3 canais"]:
        c = comum.comparar(p.loc[cfg]["40"], p.loc[cfg]["0"])
        princ = cfg == "8 canais"
        ph = est.holm([c["p_wilcoxon"]])[0]
        out.append(f"  {cfg:<10} {c['dif']:+.2f} [{c['ic_inf']:+.2f}, {c['ic_sup']:+.2f}] dp {c['dp']:.2f} | "
                   f"p {c['p_wilcoxon']:.4f}" + (f" p_Holm(m=1) {ph:.4f}" if princ else "")
                   + f" | melhoram {c['melhoram']} pioram {c['pioram']} iguais {c['iguais']} | "
                   f"TOST±5 {c['p_tost5']:.2g} TOST±2 {c['p_tost2']:.3f} | "
                   + (comum.rotulo(c, ph) if princ else "exploratória"))
    m40 = 100 * p.loc["8 canais"]["40"].mean()
    out.append(f"\nREGRA DA FASE: 8 canais, transf, 40 tentativas = {m40:.3f}% (alvo 65,9 ± 0,5): "
               + ("PASSA" if abs(m40 - 65.9) <= 0.5 else "NÃO PASSA"))

    pp = tudo.assign(metodo=tudo.cond + "_EA_CSP_LDA", canais=tudo.config.str.split().str[0].astype(int), semente=0,
                     n_calib=tudo.n.astype(int), acc=tudo.acc_E.round(6))
    pp.loc[pp.cond == "intra", "metodo"] = "intra_CSP_LDA"
    pp[["metodo", "canais", "n_calib", "semente", "sujeito", "acc"]].sort_values(
        ["canais", "metodo", "n_calib", "sujeito"], ascending=[False, True, True, True]).to_csv(
        f"{saida}/por_pessoa.csv", index=False)
    traj.to_csv(f"{saida}/trajetorias.csv", index=False)
    texto = "\n".join(out)
    print(texto)
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write(texto + "\n")


if __name__ == "__main__":
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = [a for a in sys.argv[1:] if a.startswith("--")]
    if pos[0] == "rodar":
        n = next((int(a.split("=")[1]) for a in opc if a.startswith("--pessoas=")), 0)
        rodar(pos[1], pos[2], n, "--retomar" in opc)
    else:
        relatar(*pos[1:4])
