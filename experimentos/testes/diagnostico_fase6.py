"""Diagnóstico EXPLORATÓRIO, posterior ao resultado da Fase 6; não muda a decisão nem os números. Não é utilizável: escolhe o limiar no teste.
Pergunta: com até 1 falso por minuto, quantos comandos corretos restariam? Uso: python diagnostico_fase6.py <DECISOES>"""
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase6_neutro as n
import numpy as np
import pandas as pd

res = {s: pickle.load(open(f"{sys.argv[1]}/s{s:02d}.pkl", "rb")) for s in n.PESSOAS}
P, _ = n.por_pessoa(n.pontuar(res))
T = P.loc["principal", "repouso_confirma"][["falsos_min", "corretos", "trocados"]].join(
    n.desempenho(res, "principal", n.CONDICOES["principal"][2]).groupby("sujeito")[["auc", "lado"]].mean())
for var in ("limiar_confirma", "repouso_confirma"):
    for teto in (1, 5):
        r = {}
        for s, x in res.items():
            for t in np.r_[n.grade_limiares(var), 1.0]:              # do menor para o maior: o primeiro que respeita o teto
                M = [n.medir(*n.comandos(*(k[:, n.CONDICOES["principal"][2]] for k in u["notas"]["principal"]), var, t), u["y"], u["valida"], 2.0, 3.0)
                     for u in x["dias"].values() if n.dia_valido(u)]
                if np.mean([m["falsos_min"] for m in M]) <= teto:
                    r[s] = np.mean([m["corretos"] for m in M]), np.mean([m["trocados"] for m in M])
                    break
        c = np.array([r[s] for s in res])
        T[f"{var[:3]}_ate{teto}"] = c[:, 0]
        print(f"{var}, limiar ideal para até {teto} falso(s)/min: corretos {n.ic(c[:, 0])}%, trocados {c[:, 1].mean():.1f}%; mediana de corretos {np.median(c[:, 0]):.1f}%; melhor pessoa {c[:, 0].max():.1f}%")
print("\npor pessoa, repouso_confirma (média dos dias de teste)\n" + T.round(3).to_string())
print("\nSpearman entre AUC e acerto do lado:", round(T.auc.corr(T.lado, method="spearman"), 2))
