"""
Lee2019 bruto -> sinal contínuo reduzido, para a Fase 4. Não calcula acurácia.

    python experimentos/baixar_lee_bruto.py <SAIDA> [--processos=3] [--pessoas=1,2]

Por pessoa e sessão: baixa o .mat (cerca de 0,6 GB), guarda a fase de treino (offline) nos 20 canais motores a 250 Hz,
com o instante e a classe de cada pista, e apaga o .mat. Retomável: o que já existe em <SAIDA> é pulado.
Arquivo: sujeito_XX_sY.npz com x (canais, amostras; uV, float32, média removida), t (amostra da pista a 250 Hz),
t_orig (amostra a 1000 Hz), y (1 = mão direita), canais, fs. Sessão 1 = dia 1; sessão 2 = dia 2.
"""
import os
import sys
import time
import urllib.request
from multiprocessing import Pool

import numpy as np
from scipy.io import loadmat
from scipy.signal import resample_poly

URL = ("https://s3.ap-northeast-1.wasabisys.com/gigadb-datasets/live/pub/10.5524/100001_101000/100542/"
       "session{1}/s{0}/sess{1:02d}_subj{0:02d}_EEG_MI.mat")
CANAIS = ["FC5", "FC3", "FC1", "FC2", "FC4", "FC6", "C5", "C3", "C1", "Cz", "C2", "C4", "C6",
          "CP5", "CP3", "CP1", "CPz", "CP2", "CP4", "CP6"]


def baixar(url, arq):
    for tentativa in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as r, open(arq, "wb") as f:
                total = int(r.headers["Content-Length"])
                while bloco := r.read(1 << 22):
                    f.write(bloco)
            if os.path.getsize(arq) == total:
                return
        except OSError as erro:
            print(f"{os.path.basename(arq)}: {erro!r}", flush=True)
        time.sleep(2 ** (tentativa + 1))
    raise RuntimeError(f"falhou: {url}")


def sessao(args):
    s, ses, saida = args
    arq = f"{saida}/sujeito_{s:02d}_s{ses}.npz"
    if os.path.exists(arq):
        return
    t0, mat = time.time(), f"{saida}/tmp_{s:02d}_{ses}.mat"
    try:
        baixar(URL.format(s, ses), mat)
        t1 = time.time()
        d = loadmat(mat, variable_names=["EEG_MI_train"])["EEG_MI_train"][0, 0]
    finally:
        if os.path.exists(mat):
            os.remove(mat)
    assert d["fs"].item() == 1000
    mapa = {int(v.item()): c.item() for v, c in d["class"]}
    nomes = [np.squeeze(c).item() for c in np.ravel(d["chan"])]
    x = d["x"][:, [nomes.index(c) for c in CANAIS]].T.astype(float)
    t = d["t"].squeeze().astype(int)
    y = np.array([{"left": 0, "right": 1}[mapa[int(v)].lower()] for v in d["y_dec"].squeeze()])
    assert len(t) == len(y) == 100 and y.sum() == 50 and (np.diff(t) > 0).all()        # pistas em ordem cronológica
    x = resample_poly(x - x.mean(1, keepdims=True), 1, 4, axis=1).astype(np.float32)   # FIR de fase zero
    np.savez(arq + ".tmp.npz", x=x, t=np.round(t / 4).astype(int), t_orig=t, y=y, canais=CANAIS, fs=250)
    os.replace(arq + ".tmp.npz", arq)
    print(f"pessoa {s} sessão {ses}: {t1 - t0:.0f} s baixando, {time.time() - t1:.0f} s lendo", flush=True)


if __name__ == "__main__":
    opc = dict(a[2:].split("=", 1) for a in sys.argv[2:])
    pessoas = [int(p) for p in opc["pessoas"].split(",")] if "pessoas" in opc else range(1, 55)
    os.makedirs(sys.argv[1], exist_ok=True)
    with Pool(int(opc.get("processos", 3)), maxtasksperchild=1) as p:
        for _ in p.imap_unordered(sessao, [(s, k, sys.argv[1]) for s in pessoas for k in (1, 2)]):
            pass
    print("fim", len([a for a in os.listdir(sys.argv[1]) if a.endswith(".npz")]), "arquivos")
