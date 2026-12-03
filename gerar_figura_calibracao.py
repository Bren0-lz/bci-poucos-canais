"""
Figura do resumo (fig_calibracao_revisada.pdf): acurácia média em teste por orçamento de calibração.

- Um painel por base (Lee2019, BCI IV 2a, BCI IV 2b), escalas verticais independentes.
- Cor = montagem; linha cheia = transferência; tracejada = só o usuário (intra).
- Barras nas curvas: IC95 intrassujeito com a correção de Morey (2008) — removem a diferença de
  nível entre sujeitos, que não importa para comparar orçamentos dentro da mesma condição.
- Ponto em zero tentativas (se existir <prefixo>_zero.csv): transferência pura, IC95 entre sujeitos
  (t de Student), porque não faz parte da mesma série de medidas repetidas.

Uso (na pasta que tem os CSVs, ou passando a pasta):
    python gerar_figura_calibracao.py                 # lê resultados/
    python gerar_figura_calibracao.py resultados fig_calibracao_revisada
Entradas: cron_<base>_trajetorias.csv (gerado por experimento_eamc_v3.py --ordem=cron)
          cron_<base>_zero.csv        (opcional; gerado por experimento_eamc_v3.py ... --zero)
Saídas:   <nome>.pdf e <nome>.png
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from scipy.stats import t as t_student

PASTA = sys.argv[1] if len(sys.argv) > 1 else "resultados"
SAIDA = sys.argv[2] if len(sys.argv) > 2 else "fig_calibracao_revisada"

BASES = [("lee", "Lee2019 (n = 54)"), ("2a", "BCI IV 2a (n = 9)"), ("2b", "BCI IV 2b (n = 9)")]
# 20 e 22 canais (montagens de referência) compartilham a cor, como diz a legenda do resumo
COR = {"20 canais": "#1f4e9c", "22 canais": "#1f4e9c", "8 canais": "#d9731a", "3 canais": "#2a9d55"}
ROTULO_COR = {"#1f4e9c": "20/22 canais", "#d9731a": "8 canais", "#2a9d55": "3 canais"}
ESTILO = {"transf": "-", "intra": "--"}
ORDEM_CFG = ["20 canais", "22 canais", "8 canais", "3 canais"]


def ic_morey(tab):
    """tab: sujeitos × orçamentos. Devolve média e meia-largura do IC95 intrassujeito (Cousineau-Morey)."""
    n_suj, j = tab.shape
    norm = tab.sub(tab.mean(axis=1), axis=0) + tab.values.mean()
    ep = norm.std(axis=0, ddof=1) / np.sqrt(n_suj) * np.sqrt(j / (j - 1))
    return tab.mean(axis=0), t_student.ppf(0.975, n_suj - 1) * ep


def ic_entre(v):
    v = np.asarray(v, float)
    return v.mean(), t_student.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))


def orcamentos(colunas):
    """Orçamentos plotados: múltiplos de 20 comuns a todos os sujeitos + a calibração completa."""
    cols = sorted(int(c) for c in colunas)
    sel = [c for c in cols if c % 20 == 0]
    if cols[-1] not in sel:
        if sel and cols[-1] - sel[-1] < 10:
            sel[-1] = cols[-1]                                # ex.: 2a termina em 144, não em 140
        else:
            sel.append(cols[-1])
    return sel


def painel(ax, base, titulo):
    traj = pd.read_csv(os.path.join(PASTA, f"cron_{base}_trajetorias.csv"))
    traj = traj[traj.cond.isin(ESTILO)]
    arq_zero = os.path.join(PASTA, f"cron_{base}_zero.csv")
    zero = pd.read_csv(arq_zero) if os.path.exists(arq_zero) else None
    cfgs = [c for c in ORDEM_CFG if c in traj.config.unique()]
    series = [(cfg, cond) for cfg in cfgs for cond in ESTILO]
    x_max = 0
    for k, (cfg, cond) in enumerate(series):
        desl = (k - (len(series) - 1) / 2) * 1.2              # deslocamento horizontal: barras não se sobrepõem
        s = traj[(traj.config == cfg) & (traj.cond == cond)]
        tab = s.groupby(["sujeito", "n"]).acc_E.mean().unstack("n").dropna(axis=1)   # só orçamentos comuns a todos
        tab = tab[orcamentos(tab.columns)]
        m, h = ic_morey(tab)
        x = tab.columns.values.astype(float)
        x_max = max(x_max, x[-1])
        if cond == "transf" and zero is not None and cfg in set(zero.config):
            mz, hz = ic_entre(zero[zero.config == cfg].acc_E)
            ax.errorbar(0 + desl, 100 * mz, yerr=100 * hz, fmt="o", ms=3.5, mfc="white", color=COR[cfg],
                        capsize=2, lw=0.9, zorder=3)
            ax.plot([0 + desl, x[0] + desl], [100 * mz, 100 * m.iloc[0]], ls=":", color=COR[cfg], lw=0.9)
        ax.errorbar(x + desl, 100 * m, yerr=100 * h, ls=ESTILO[cond], color=COR[cfg], lw=1.2,
                    marker="o" if cond == "transf" else "s", ms=2.8, elinewidth=0.7, capsize=1.5,
                    alpha=1 if cond == "transf" else 0.75)
    ax.axvline(40, color="0.6", lw=0.7, ls=(0, (1, 2)), zorder=0)
    ax.set_title(titulo, fontsize=9)
    ax.set_xlabel("Tentativas de calibração", fontsize=8.5)
    ax.set_xlim(-8, x_max + 8)
    ax.set_xticks(list(range(0, int(x_max) + 1, 20 if x_max <= 120 else 40)))
    ax.tick_params(labelsize=8)
    ax.grid(alpha=0.25, lw=0.5)


def main():
    plt.rcParams.update({"font.family": "serif", "pdf.fonttype": 42})
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.7))
    for ax, (base, titulo) in zip(axs, BASES):
        painel(ax, base, titulo)
    axs[0].set_ylabel("Acurácia em teste (%)", fontsize=8.5)
    alcas = [Line2D([], [], color=c, lw=1.6, label=r) for c, r in ROTULO_COR.items()]
    alcas += [Line2D([], [], color="0.3", ls="-", label="Transferência"),
              Line2D([], [], color="0.3", ls="--", label="Só o usuário (intra)"),
              Line2D([], [], color="0.3", marker="o", ls="", ms=4, label="Zero tentativas (transf.)")]
    fig.legend(handles=alcas, loc="lower center", ncol=6, fontsize=7.5, frameon=False,
               bbox_to_anchor=(0.5, -0.01), handlelength=2.2, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(f"{SAIDA}.pdf", bbox_inches="tight")
    fig.savefig(f"{SAIDA}.png", dpi=300, bbox_inches="tight")
    print(f"Pronto: {SAIDA}.pdf e {SAIDA}.png")


if __name__ == "__main__":
    main()
