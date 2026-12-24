"""Diagnóstico EXPLORATÓRIO, posterior ao resultado da Fase 8. Não muda nenhuma decisão.
Pergunta: a parte de trás da cabeça, em 4-8 Hz, também separa imaginar de repouso? O controle do T2 só a incluía em 8-30 Hz.

Uso: python experimentos/testes/diagnostico_fase8.py <SINAIS> <COVS>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase8_avc as a8
import fase8_dados as d8
import numpy as np
from comum import est

CASOS = dict(occip_teta=("v", range(6), 4, 8), occip_mu=("v", range(6), 8, 30), motor_teta=("x", range(7), 4, 8), motor_mu=("x", range(7), 8, 30))

if __name__ == "__main__":
    b, D = d8.BASES["marcha"], a8.abrir(sys.argv[2], "marcha")
    for s, d in D.items():
        z = np.load(f"{sys.argv[1]}/marcha_s{s:02d}.npz")
        for nome, (k, canais, lo, hi) in CASOS.items():
            C, G = [], []
            for i in range(int(z["n"])):
                f = d8.filtrar(np.nan_to_num(z[f"{k}{i}"])[list(canais)], lo, hi, b["fs"])
                C.append(np.stack([d8.covs(f, z[f"am{i}"] + round(t * b["fs"]), 2.0, b["fs"], b["pula"]) for t in d8.inicios(b)], 1))
                G.append(d8.covs(f, np.arange(0, f.shape[1] - 2 * b["fs"] + 1, 2 * b["fs"]), 2.0, b["fs"], b["pula"]))
            d["C_" + nome], d["G_" + nome] = np.concatenate(C), np.concatenate(G)
    T = {n: a8.rodar(D, "marcha", sinal=n) for n in CASOS}
    for n, t in T.items():
        print(f"{n:11s} acerto {a8.ic(t.acc)}; AUC {a8.ic(t.auc)}")
    for a, c in (("motor_mu", "occip_teta"), ("motor_teta", "occip_teta"), ("motor_mu", "occip_mu"), ("occip_teta", "occip_mu")):
        q = (T[a].acc - T[c].acc).round(9)
        print(f"{a} - {c}: {a8.ic(q)}; p {est.wil(q):.4g}")
    print("Spearman entre pessoas, motor_mu x occip_teta:", round(T["motor_mu"].acc.corr(T["occip_teta"].acc, method="spearman"), 2), "; motor_mu x motor_teta:", round(T["motor_mu"].acc.corr(T["motor_teta"].acc, method="spearman"), 2))
    print("acerto por início da janela (0, 1, 2, 3 s):", {n: [round(a8.rodar(D, "marcha", sinal=n, janelas=a8.POS([t])).acc.mean(), 1) for t in (0, 1, 2, 3)] for n in CASOS})
