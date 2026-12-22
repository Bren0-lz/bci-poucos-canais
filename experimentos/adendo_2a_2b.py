"""
Adendo às Fases 1 e 2: direção do efeito na 2a e na 2b (9 pessoas cada, sem teste de significância).
Protocolo: resultados/agente/fase1/adendo_2a_2b_protocolo.md

    MNE_DATA=<PASTA_MNE> python experimentos/adendo_2a_2b.py 2a|2b <SAIDA>       (um processo por base)
"""
import sys

import comum                                             # antes do numpy: fixa 1 thread
import numpy as np
import pandas as pd

import fase1_realinhamento as f1
import fase2_riemann as f2

BASES_F1 = f1.BASE


def importar(base):
    antigo, sys.argv = sys.argv, ["x", base, "--ordem=cron"]
    try:
        import experimento_eamc_v3 as v3
    finally:
        sys.argv = antigo
    assert (v3.DATASET, v3.ORDEM, v3.PREFIXO) == (base, "cron", f"cron_{base}")
    return v3


def main(base, saida):
    v3 = importar(base)
    covs = v3.preparar(*v3.carregar())
    pub = pd.read_csv(f"{comum.RAIZ}/resultados/cron_{base}_compacto.csv", dtype={"orcamento": str})
    pub = pub[pub.cond == "transf"]
    maior = n = 0
    for r in pub.itertuples():                           # condição para prosseguir
        D = covs[r.config]
        k = len(D[r.sujeito]["T"][1]) if r.orcamento == "completa" else int(r.n)
        p = f1.prever_pessoa(v3, D, r.sujeito, k)["fixo"]
        maior = max(maior, abs((p == D[r.sujeito]["E"][1]).mean() - r.acc_E))
        n += 1
    out = [f"BASE {base} | `fixo` x cron_{base}_compacto.csv: {n} valores, maior diferença {100 * maior:.6f} pontos"]
    print(out[0], flush=True)
    assert n == len(covs) * 9 * 4 and maior <= 1e-9, "a base publicada não foi reproduzida: parar"

    linhas = []
    for cfg, D in covs.items():
        for s in sorted(D):
            yE = D[s]["E"][1]
            for k in (0, 40):
                for fase, f in (("fase1", f1), ("fase2", f2)):
                    for v, p in f.prever_pessoa(v3, D, s, k).items():
                        linhas.append(dict(base=base, fase=fase, config=cfg, n_calib=k, metodo=v, sujeito=s,
                                           causal=int(v not in f.NAO_CAUSAIS), n_teste=len(yE), acc=(p == yE).mean()))
    t = pd.DataFrame(linhas)
    for (fase, cfg, k), g in t.groupby(["fase", "config", "n_calib"], sort=False):
        w = g.pivot(index="sujeito", columns="metodo", values="acc")
        for v in g.metodo.unique():
            ref = "csp_lda" if fase == "fase2" else BASES_F1[v]
            txt = f"  {fase} {cfg:<9} calib {k:>2} {v:<16} {100 * w[v].mean():.2f}"
            if v != ref:
                d = 100 * np.round(w[v] - w[ref], 9)
                txt += (f" | dif {d.mean():+.2f} (de {d.min():+.1f} a {d.max():+.1f}) melhoram {(d > 0).sum()} "
                        f"pioram {(d < 0).sum()} iguais {(d == 0).sum()}" + ("" if g[g.metodo == v].causal.all() else "  NÃO CAUSAL"))
            out.append(txt)
    print("\n".join(out[1:]))
    t.assign(acc=t.acc.round(6)).to_csv(f"{saida}/adendo_{base}_por_pessoa.csv", index=False)
    with open(f"{saida}/adendo_{base}_numeros.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
