"""
Fase 14, dados: Stieger2021, sessões 3, 5 e 6, todas as tentativas de cima (duas mãos) x baixo (repouso). Protocolo: resultados/agente/fase14/protocolo.md.

    python experimentos/fase14_dados.py baixar <LISTA_FIGSHARE_13123148.json> <COVS> [<PROCESSOS>]

O EEG bruto é apagado depois de lido; nada vai para o repositório. Não treina nem mede desempenho.
"""
import json
import os
import sys
import time
from multiprocessing import get_context

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy.io import loadmat

from fase10_dados import baixar_md5
from fase8_dados import covs, filtrar
from fase13_dados import SETE, TESTA, TRAS

SESSOES, FS, ALVO, BLOCO = (3, 5, 6), 1000, 2000, 75
INICIOS, ANTES, GRADE = ALVO + np.array([500, 750, 1000]), ALVO - np.array([1500, 1250, 1000]), np.arange(4) * 1000


def ler(arq):
    """[(sinal (62, até 5000 amostras: de 2 s antes a 3 s depois do alvo), classe)], todas as tentativas; canais; data."""
    b = loadmat(arq, squeeze_me=True, struct_as_record=False, variable_names=["BCI"], verify_compressed_data_integrity=False)["BCI"]
    assert int(b.SRATE) == FS
    T = []
    for x, t, tempo in zip(b.data, b.TrialData, b.time):
        if int(t.tasknumber) == 2:
            assert int(t.targetnumber) in (3, 4) and tempo[ALVO] == 0 and x.shape[1] >= 4000
            T.append((np.asarray(x[:, :5000], np.float32), int(t.targetnumber == 3)))
    return T, [str(c).strip().upper() for c in b.chaninfo.label], str(getattr(b.metadata, "date", ""))


def preparar(T, nomes):
    """Covariâncias por tentativa. Cada tentativa é filtrada à parte; o que passa de 2 s depois do alvo só entra em C_longa."""
    i = lambda q: [nomes.index(c.upper()) for c in q]
    r = {k: [] for k in ("C", "G", "C_longa", "C_antes", "C_testa", "C_tras", "bom", "amostra")}
    for x, _ in T:
        m = filtrar(x[i(SETE)], 8, 30, FS)
        r["C"].append(covs(m, INICIOS, 1.0, FS, 4))
        r["G"].append(covs(m, GRADE, 1.0, FS, 4))
        r["C_longa"].append(covs(m, INICIOS, 2.0, FS, 4))
        r["C_antes"].append(covs(m, ANTES, 1.0, FS, 4))
        r["C_testa"].append(covs(filtrar(x[i(TESTA)], 0.5, 8, FS), INICIOS, 1.0, FS, 4))
        r["C_tras"].append(covs(filtrar(x[i(TRAS)], 8, 30, FS), INICIOS, 1.0, FS, 4))
        r["bom"].append(np.isfinite(x[i(SETE), :4000]).all(1) & (np.ptp(x[i(SETE), :4000], 1) > 0))
        r["amostra"].append(m[:, ALVO:ALVO + 2000:8])
    y, n = np.array([y for _, y in T]), len(T)
    r = {k: np.stack(v).astype(bool if k == "bom" else np.float32) for k, v in r.items()}
    r["amostra"] = np.concatenate(list(r["amostra"][:20]), 1)
    r["C"], r["G"] = r["C"][:, None], r["G"].reshape(-1, 1, len(SETE), len(SETE))
    lugar = np.arange(n) % BLOCO
    return {**r, "y": y, "tentativa": np.arange(n), "gravacao": np.arange(n) // 25, "antes": 4 * np.arange(n) + 2, "primeira": lugar % 2 == 0}


def pares_completos(d):
    """Proporção de pares com as duas classes, por blocos de 75."""
    y = d["y"][:len(d["y"]) // BLOCO * BLOCO].reshape(-1, BLOCO)
    return float(np.mean(y[:, :BLOCO - 1:2] != y[:, 1:BLOCO - 1:2])) if len(y) else 0.0


def _pessoa(a):
    s, arqs, saida = a
    dest = f"{saida}/stieger_s{s:02d}.npz"
    if os.path.exists(dest):
        return
    r, datas, t0 = {}, [], time.time()
    for k, x in enumerate(arqs):
        tmp = f"{saida}/{x['name']}"
        try:
            for espera in (0, 60, 180, 420, 900):        # o Figshare limita os pedidos por minuto
                time.sleep(espera)
                try:
                    baixar_md5(f"https://ndownloader.figshare.com/files/{x['id']}", tmp, x["size"], x["computed_md5"] or x["supplied_md5"], tentativas=1)
                    break
                except RuntimeError:
                    if espera == 900:
                        raise
            T, nomes, data = ler(tmp)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        r.update({f"{k}/{c}": v for c, v in preparar(T, nomes).items()})
        datas.append(data)
        del T
    np.savez(dest + ".tmp.npz", canais=np.array(SETE), datas=np.array(datas), **r)
    os.replace(dest + ".tmp.npz", dest)
    print(f"pessoa {s}: tentativas {[len(r[f'{k}/y']) for k in range(3)]}, {time.time() - t0:.0f} s", flush=True)


def baixar(lista, saida, processos=2):
    os.makedirs(saida, exist_ok=True)
    with open(lista) as f:
        A = {x["name"]: x for x in json.load(f)}
    with get_context("spawn").Pool(int(processos), maxtasksperchild=1) as p:
        for _ in p.imap_unordered(_pessoa, [(s, [A[f"S{s}_Session_{k}.mat"] for k in SESSOES], saida) for s in range(1, 63)]):
            pass


if __name__ == "__main__":
    dict(baixar=baixar)[sys.argv[1]](*sys.argv[2:])
