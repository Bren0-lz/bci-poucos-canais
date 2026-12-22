"""Peças compartilhadas pelas fases: carga do experimento original e do cache, e estatística por pessoa."""
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")                       # antes do numpy: o paralelismo é por processo

import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import analise_estatistica as est  # noqa: E402

CHAVES_CACHE = {f"C_{s}_{c}_canais" for s in "TE" for c in (20, 8, 3)} | {"y_T", "y_E"}


def importar_v3(cache):
    """experimento_eamc_v3 lê sys.argv ao ser importado; o padrão dele é ordem aleatória."""
    antigo, sys.argv = sys.argv, ["x", "lee", cache, "--ordem=cron"]
    try:
        import experimento_eamc_v3 as v3
    finally:
        sys.argv = antigo
    assert (v3.DATASET, v3.ORDEM, v3.LEE_CACHE, v3.N_PERM) == ("lee", "cron", cache, 1)
    return v3


def carregar(cache, v3):
    arqs = sorted(f for f in os.listdir(cache) if f.startswith("sujeito_") and f.endswith(".npz"))
    assert arqs == [f"sujeito_{s:02d}.npz" for s in range(1, 55)], f"cache incompleto: {len(arqs)} arquivos"
    for a in arqs:
        assert CHAVES_CACHE <= set(np.load(os.path.join(cache, a)).files), a
    covs = v3.carregar_cache(cache)
    for D in covs.values():
        for ses in (x for d in D.values() for x in d.values()):
            assert len(ses[0]) == len(ses[1]) == 100 and ses[1].sum() == 50 and np.isfinite(ses[0]).all()
    return covs


def rodar_zero(v3, covs):
    """Copiada do commit cf3f092 deste repositório (experimento_eamc_v3.py), sem mudar o cálculo.
    Zero tentativas do usuário novo: treino e referência de alinhamento só com os demais sujeitos."""
    linhas = []
    for cfg in covs:
        D = covs[cfg]
        sujeitos = sorted(D)
        alinhadas = {s: {ses: v3.alinhar(D[s][ses][0], D[s][ses][0].mean(0)) for ses in "TE"} for s in sujeitos}
        for alvo in sujeitos:
            fontes = [s for s in sujeitos if s != alvo]
            Cs = np.concatenate([alinhadas[s][ses] for s in fontes for ses in "TE"])
            ys = np.concatenate([D[s][ses][1] for s in fontes for ses in "TE"])
            R = np.concatenate([D[s][ses][0] for s in fontes for ses in "TE"]).mean(0)
            CE, yE = D[alvo]["E"]
            acc = (v3.prever(v3.treinar(Cs, ys), v3.alinhar(CE, R)) == yE).mean()
            linhas.append(dict(config=cfg, sujeito=alvo, cond="transf", n=0, acc_E=acc))
    return linhas


def descrever(a):
    """Acurácias por pessoa (fração) -> resumo em %."""
    a = np.asarray(a, float)
    m, lo, hi = est.ic(a)
    return dict(n=len(a), media=100 * m, ic_inf=100 * lo, ic_sup=100 * hi, mediana=100 * np.median(a),
                chegam_70=int((a >= 0.70 - 1e-9).sum()), ate_58=int((a <= 0.58 + 1e-9).sum()))


def comparar(a, b):
    """Diferença pareada a - b por pessoa. Acurácias são múltiplos de 0,01: arredonda para os empates serem exatos."""
    d = np.round(np.asarray(a, float) - np.asarray(b, float), 9)
    m, lo, hi = est.ic(d)
    return dict(dif=100 * m, ic_inf=100 * lo, ic_sup=100 * hi, dp=100 * d.std(ddof=1), p_wilcoxon=est.wil(d),
                melhoram=int((d > 0).sum()), pioram=int((d < 0).sum()), iguais=int((d == 0).sum()),
                p_tost5=est.tost(d, 0.05), p_tost2=est.tost(d, 0.02))


def rotulo(c, p_holm):
    """Seção 4.4 do guia. Precedência quando dois critérios valem: a ordem abaixo."""
    if c["dif"] > 0 and p_holm < 0.05:
        return "candidato" if c["dif"] >= 2 else "ganho pequeno"
    if c["ic_sup"] < 0:
        return "prejudica"
    return "sem ganho relevante" if c["ic_sup"] < 2 else "inconclusivo"
