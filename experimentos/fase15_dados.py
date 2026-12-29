"""
Fase 15, dados: Stieger2021, sessões 2, 4 e 7, tarefas de cima/baixo e de quatro alvos. Protocolo: resultados/agente/fase15/protocolo.md.

    python experimentos/fase15_dados.py baixar <LISTA_FIGSHARE_13123148.json> <COVS> [<PROCESSOS>]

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
from fase14_dados import ALVO, ANTES, BLOCO, FS, INICIOS

SESSOES = (2, 4, 7)
SINAIS = {"motor": (SETE, 8, 30), "testa": (TESTA, 0.5, 8), "tras": (TRAS, 8, 30)}
JANELAS = {"tarefa": (INICIOS, 1.0), "antes": (ANTES, 1.0), "longa": (INICIOS, 2.0)}


def ler(arq):
    """[(sinal (62, até 5000 amostras: de 2 s antes a 3 s depois do alvo), tarefa 2 ou 3, alvo 1 direita, 2 esquerda, 3 alto, 4 baixo)]; canais."""
    b = loadmat(arq, squeeze_me=True, struct_as_record=False, variable_names=["BCI"], verify_compressed_data_integrity=False)["BCI"]
    assert int(b.SRATE) == FS
    T = []
    for x, t, tempo in zip(b.data, b.TrialData, b.time):
        if int(t.tasknumber) in (2, 3):
            assert tempo[ALVO] == 0 and x.shape[1] >= 4000 and int(t.targetnumber) in ((3, 4) if int(t.tasknumber) == 2 else (1, 2, 3, 4))
            T.append((np.asarray(x[:, :5000], np.float32), int(t.tasknumber), int(t.targetnumber)))
    return T, [str(c).strip().upper() for c in b.chaninfo.label]


def preparar(T, nomes):
    """Covariâncias por tentativa, cada uma filtrada à parte."""
    r = {"tarefa": np.array([t for _, t, _ in T]), "alvo": np.array([a for *_, a in T])}
    for s, (canais, lo, hi) in SINAIS.items():
        i = [nomes.index(c.upper()) for c in canais]
        q = {j: [] for j in JANELAS}
        for x, *_ in T:
            f = filtrar(x[i], lo, hi, FS)
            for j, (ini, dur) in JANELAS.items():
                q[j].append(covs(f, ini, dur, FS, 4))
        r.update({f"{s}_{j}": np.array(v, np.float32) for j, v in q.items()})
        r[f"{s}_ok"] = np.array([np.isfinite(x[i, :4000]).all() and (np.ptp(x[i, :4000], 1) > 0).all() for x, *_ in T])
    lugar = np.zeros(len(T), int)
    for t in (2, 3):
        lugar[r["tarefa"] == t] = np.arange((r["tarefa"] == t).sum()) % BLOCO
    return {**r, "primeira": lugar % 4 == 0}


def quartetos_completos(d):
    a = d["alvo"][d["tarefa"] == 3]
    a = a[:len(a) // BLOCO * BLOCO].reshape(-1, BLOCO)[:, :BLOCO // 4 * 4].reshape(-1, 4)
    return float((np.sort(a, 1) == [1, 2, 3, 4]).all(1).mean()) if len(a) else 0.0


def _pessoa(a):
    s, arqs, saida = a
    dest = f"{saida}/s{s:02d}.npz"
    if os.path.exists(dest):
        return
    r, t0 = {}, time.time()
    for k, x in zip(SESSOES, arqs):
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
            T, nomes = ler(tmp)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        r.update({f"{k}/{c}": v for c, v in preparar(T, nomes).items()})
        del T
    np.savez(dest + ".tmp.npz", **r)
    os.replace(dest + ".tmp.npz", dest)
    print(f"pessoa {s}: tentativas {[len(r[f'{k}/alvo']) for k in SESSOES]}, {time.time() - t0:.0f} s", flush=True)


def baixar(lista, saida, processos=2):
    os.makedirs(saida, exist_ok=True)
    with open(lista) as f:
        A = {x["name"]: x for x in json.load(f)}
    with get_context("spawn").Pool(int(processos), maxtasksperchild=1) as p:
        for _ in p.imap_unordered(_pessoa, [(s, [A[f"S{s}_Session_{k}.mat"] for k in SESSOES], saida) for s in range(1, 63)]):
            pass


if __name__ == "__main__":
    dict(baixar=baixar)[sys.argv[1]](*sys.argv[2:])
