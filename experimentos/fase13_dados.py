"""
Fase 13, dados: Stieger2021, tarefa cima (duas mãos) x baixo (repouso). Protocolo: resultados/agente/fase13/protocolo.md. Não treina nem mede desempenho.

    python experimentos/fase13_dados.py baixar <LISTA_FIGSHARE_13123148.json> <COVS> [<PROCESSOS>]

A lista vem de https://api.figshare.com/v2/articles/13123148/files?page_size=1000. O EEG bruto é apagado depois de lido; nada vai para o repositório.
"""
import json
import os
import re
import sys
import time
from multiprocessing import get_context

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy.io import loadmat

import fase11_dados as d11
from fase10_dados import baixar_md5
from fase8_dados import covs, filtrar

SETE = d11.CANAIS[:7]
TESTA, TRAS = ["Fp1", "Fpz", "Fp2", "AF3", "AF4", "F7", "F8"], ["O1", "Oz", "O2", "PO3", "POz", "PO4"]
SESSOES, FS, ALVO, MINIMO = (2, 4, 7), 1000, 2000, 5500   # alvo no índice 2000; o cursor precisa durar até o índice 5500 (3,5 s depois do alvo)
JANELAS = np.array([1000, 1250, 1500])


def ler(arq):
    """[(sinal (62, amostras), classe)] das tentativas de cima/baixo com cursor por ao menos 1,5 s, em ordem; nomes dos canais; quantas saíram; data."""
    b = loadmat(arq, squeeze_me=True, struct_as_record=False, variable_names=["BCI"], verify_compressed_data_integrity=False)["BCI"]
    assert int(b.SRATE) == FS
    nomes, T, fora = [str(c).strip().upper() for c in b.chaninfo.label], [], 0
    for x, t, tempo in zip(b.data, b.TrialData, b.time):
        if int(t.tasknumber) != 2:
            continue
        assert int(t.targetnumber) in (3, 4) and tempo[ALVO] == 0
        if not np.isfinite(t.resultind) or t.resultind < MINIMO:
            fora += 1
            continue
        T.append((np.asarray(x, np.float32)[:, :int(t.resultind)], int(t.targetnumber == 3)))
    return T, nomes, fora, str(getattr(b.metadata, "date", ""))


def preparar(T, nomes):
    """Covariâncias no formato da Fase 11 e as dos controles: testa, parte de trás e antes do alvo."""
    i = lambda q: [nomes.index(c.upper()) for c in q]
    faixas, d11.FAIXAS = d11.FAIXAS, [(8, 30)]
    try:
        r = d11.montar([(x[i(SETE)], [(ALVO + JANELAS[0], ALVO, y, k)]) for k, (x, y) in enumerate(T)], FS, SETE, pula=4)
    finally:
        d11.FAIXAS = faixas
    ex = {"C_testa": [], "C_tras": [], "C_antes": []}
    for x, _ in T:
        ini = ALVO + JANELAS
        ex["C_testa"].append(covs(filtrar(x[i(TESTA)], 0.5, 8, FS), ini, 2.0, FS, 4))
        ex["C_tras"].append(covs(filtrar(x[i(TRAS)], 8, 30, FS), ini, 2.0, FS, 4))
        ex["C_antes"].append(covs(filtrar(x[i(SETE)], 8, 30, FS), [0], 2.0, FS, 4))
    return {**r, **{k: np.stack(v).astype(np.float32) for k, v in ex.items()}}


def _pessoa(a):
    s, arqs, saida = a
    dest = f"{saida}/stieger_s{s:02d}.npz"
    if os.path.exists(dest):
        return
    S, datas, t0 = {}, [], time.time()
    for k, x in enumerate(arqs):
        tmp = f"{saida}/{x['name']}"
        try:
            baixar_md5(f"https://ndownloader.figshare.com/files/{x['id']}", tmp, x["size"], x["computed_md5"])
            T, nomes, fora, data = ler(tmp)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        S[k] = {**preparar(T, nomes), "fora": np.array(fora)}
        datas.append(data)
        del T
    r = {f"{s_}/{c}": v for s_, d in S.items() for c, v in d.items()}
    np.savez(dest + ".tmp.npz", canais=np.array(SETE), datas=np.array(datas), **r)
    os.replace(dest + ".tmp.npz", dest)
    print(f"pessoa {s}: exemplos {[len(d['y']) for d in S.values()]}, curtas fora {[int(d['fora']) for d in S.values()]}, {time.time() - t0:.0f} s", flush=True)


def baixar(lista, saida, processos=2):
    os.makedirs(saida, exist_ok=True)
    with open(lista) as f:
        A = {x["name"]: x for x in json.load(f)}
    T = [(s, [A[f"S{s}_Session_{k}.mat"] for k in SESSOES], saida) for s in range(1, 63)]
    with get_context("spawn").Pool(int(processos), maxtasksperchild=1) as p:
        for _ in p.imap_unordered(_pessoa, T):
            pass


if __name__ == "__main__":
    dict(baixar=baixar)[sys.argv[1]](*sys.argv[2:])
