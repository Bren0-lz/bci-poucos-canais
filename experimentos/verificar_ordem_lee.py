"""
Confere o cache do Lee2019 contra o sinal bruto: a ordem das tentativas é a de gravação? Quanto duram 40 tentativas?
    python experimentos/verificar_ordem_lee.py <CACHE> <BRUTO>
<BRUTO> vem de baixar_lee_bruto.py. Casa cada tentativa pelo padrão de log-variância (8-30 Hz) nos 20 canais.
"""
import sys
from multiprocessing import Pool

import numpy as np
from scipy.signal import butter, sosfiltfilt

SOS = butter(4, [8, 30], "bandpass", fs=250, output="sos")


def conferir(args):
    s, k = args
    r = np.load(f"{sys.argv[2]}/sujeito_{s:02d}_s{k}.npz")
    c, ses = np.load(f"{sys.argv[1]}/sujeito_{s:02d}.npz"), "TE"[k - 1]
    x = sosfiltfilt(SOS, r["x"].astype(float), axis=1)
    p = np.stack([np.log(x[:, t + 125:t + 625].var(1)) for t in r["t"]])          # 0,5 a 2,5 s após a pista
    q = np.log(np.einsum("nii->ni", c[f"C_{ses}_20_canais"]))
    p, q = p - p.mean(0), q - q.mean(0)
    corr = (p / np.linalg.norm(p, axis=1)[:, None]) @ (q / np.linalg.norm(q, axis=1)[:, None]).T
    seg = r["t_orig"] / 1000
    return ((r["y"] == c[f"y_{ses}"]).all(), (corr.argmax(1) == np.arange(100)).mean(), k,
            (seg[39] - seg[0] + 7) / 60, np.median(np.diff(seg)))                  # 3 s de cruz + 4 s de imagética


if __name__ == "__main__":
    with Pool(2) as pool:
        r = np.array(pool.map(conferir, [(s, k) for s in range(1, 55) for k in (1, 2)]), float)
    print(f"sessões: {len(r)} | rótulos idênticos: {int(r[:, 0].sum())} | sessões com as 100 tentativas na mesma posição: "
          f"{int((r[:, 1] == 1).sum())}")
    d1 = r[r[:, 2] == 1]
    print(f"dia 1: intervalo mediano entre pistas {np.median(d1[:, 4]):.2f} s | 40 tentativas: mediana "
          f"{np.median(d1[:, 3]):.2f} min ({d1[:, 3].min():.2f} a {d1[:, 3].max():.2f})")
