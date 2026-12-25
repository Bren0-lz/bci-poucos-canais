"""Diagnóstico EXPLORATÓRIO, posterior ao resultado da Fase 10. Não muda nenhuma decisão.
1. Com treino na própria sessão, uma gravação de fora por vez, há sinal? 2. Atualizar x fixar o alinhamento, por base. 3. Nenhuma calibração x 160 exemplos. 4. O controle do tempo explica o acerto de cada pessoa?

Uso: python experimentos/testes/diagnostico_fase10.py <COVS>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase10_curva as a
import numpy as np
import pandas as pd


def mesma_sessao(k):
    b, s = k
    r = []
    for ses, d in a._D["a"][0][b][s].items():
        N, gs = np.full((len(d["y"]), 3), np.nan), np.unique(d["gravacao"])
        if ses == 0 or len(gs) < 3:
            continue
        for g in gs:
            c, t, q = d["gravacao"] != g, d["gravacao"] == g, d["gravacao_grade"] == g
            R0 = a.referencia_dia1(d["G_motor"][~q])[0]
            m = a.treinar([], [a.exemplos(d["C_motor"][c], d["y"][c], d["valida"][c], R0, 0, a.JAN_TREINO)], None)
            N[t] = m.nota(a.alinhar(d["C_motor"][t], a.referencias(d["G_motor"][q], d["antes"][t] - np.flatnonzero(q)[0], R0), 0))
        r.append(a.pontuar(N, d["y"], d["valida"])["acc"])
    return dict(base=b, sujeito=s, acc=np.mean(r))


if __name__ == "__main__":
    B = {b: {s: d for s, d in a.abrir_nova(sys.argv[1], b).items() if (b, s) not in a.CONHECIDAS} for b in ("rehand", "sexto")}
    M = pd.DataFrame(a.paralelo(mesma_sessao, [(b, s) for b in B for s in B[b]], B)).set_index(["base", "sujeito"]).acc
    A = a.medias(a.rodar_nova(B, [(0, 1, False), (0, 1, True), (80, None, False), (80, None, True), (160, 16, False)]))
    f = lambda d: f"{a.ic(d)}; p {a.contra(d, d * 0)[1]:.3g}"
    for b in B:
        print(b)
        print("  treino e teste na mesma sessão:", a.ic(M[b]), "; pessoas com 60% ou mais:", int((M[b] >= 60).sum()), "de", len(M[b]))
        print("  sem nenhuma calibração:", a.ic(A[0, "1", False][b]), "; pessoas com 60% ou mais:", int((A[0, "1", False][b] >= 60).sum()))
        print("  160 exemplos (peso 16) - nenhum:", f((A[160, "16", False] - A[0, "1", False])[b]))
        print("  atualizado - fixo, 80 exemplos próprios:", f((A[80, "None", False] - A[80, "None", True])[b]))
        print("  atualizado - fixo, nenhuma calibração:", f((A[0, "1", False] - A[0, "1", True])[b]))
    C = {"sexto": {s: d for s, d in a.abrir_nova(sys.argv[1], "sexto", "tempo").items() if ("sexto", s) not in a.CONHECIDAS}}
    t = a.medias(a.rodar_nova(C, [(0, 1, False)]))[0, "1", False]
    print("sexto, controle do tempo sem calibração (começo x fim do repouso):", f(t - 50 + 0), "somado a 50")
    print("  Spearman entre pessoas, controle do tempo x acerto:", round(t["sexto"].corr(A[0, "1", False]["sexto"], method="spearman"), 2))
