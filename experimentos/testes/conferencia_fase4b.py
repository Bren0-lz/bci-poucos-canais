"""Refaz as previsões da EEGNet do sinal bruto, uma tentativa por vez, a partir dos pesos salvos, sem importar o código da fase.
    python experimentos/testes/conferencia_fase4b.py <BRUTO> <PASTA_REDES>
Cobre zero tentativas e 40 tentativas sem ajuste, 54 pessoas x 3 sementes. Escrito depois dos resultados, só como auditoria."""
import sys

import numpy as np
import torch
import torch.nn.functional as F
from scipy.linalg import inv, sqrtm
from scipy.signal import butter, resample_poly, sosfiltfilt
from sklearn.covariance import oas

CAN = "FC3 FC4 C3 Cz C4 CP3 CPz CP4".split()
SOS = butter(4, [4, 40], "bandpass", fs=250, output="sos")
torch.set_num_threads(2)


def sessao(s, k):
    z = np.load(f"{sys.argv[1]}/sujeito_{s:02d}_s{k}.npz")
    x = z["x"][[list(z["canais"]).index(c) for c in CAN]].astype(float)
    X = np.stack([resample_poly(sosfiltfilt(SOS, x[:, t - 625:t + 1375]), 64, 125, axis=1)[:, 384:640] for t in z["t"]])
    return X, np.stack([oas(q.T)[0] for q in X]), z["y"]


def rede(w, x):
    """Passagem direta escrita à mão, com as estatísticas de batch norm guardadas no treino."""
    p = lambda i, n: w[f"corpo.{i}.{n}"]
    bn = lambda x, i: (x - p(i, "running_mean")[None, :, None, None]) / torch.sqrt(p(i, "running_var")[None, :, None, None] + 1e-3) * p(i, "weight")[None, :, None, None] + p(i, "bias")[None, :, None, None]
    x = bn(F.conv2d(F.pad(x[None, None], (15, 16)), p(0, "weight")), 1)
    x = F.avg_pool2d(F.elu(bn(F.conv2d(x, w["espacial.weight"], groups=8), 3)), (1, 4))
    x = F.conv2d(F.conv2d(F.pad(x, (7, 8)), p(7, "weight"), groups=16), p(8, "weight"))
    x = F.avg_pool2d(F.elu(bn(x, 9)), (1, 8)).flatten()
    return int((w["saida.weight"] @ x + w["saida.bias"]).argmax())


D = {(s, k): sessao(s, k) for s in range(1, 55) for k in (1, 2)}
dif, ac = 0, {"zero": np.zeros((54, 3)), "sem_ajuste": np.zeros((54, 3))}
for g in range(6):
    for sem in range(3):
        w, z = torch.load(f"{sys.argv[2]}/g{g}s{sem}.pt"), np.load(f"{sys.argv[2]}/g{g}s{sem}.npz")
        teste = [s for s in range(1, 55) if (s - 1) % 6 == g]
        assert not set(teste) & (set(z["treino"].tolist()) | set(z["val"].tolist()))
        Rf = np.mean([D[int(s), k][1].mean(0) for s in z["treino"] for k in (1, 2)], 0)
        for s in teste:
            X, C, y = D[s, 2]
            for nome, R0, n0 in (("zero", Rf, 10), ("sem_ajuste", D[s, 1][1][:40].mean(0), 40)):
                pr = []
                for t in range(100):
                    R = (n0 * R0 + C[:t + 1].sum(0)) / (n0 + t + 1)
                    pr.append(rede(w, torch.tensor(np.real(inv(sqrtm(R))) @ X[t], dtype=torch.float32)))
                dif += (np.array(pr) != z[f"{nome}_{s}"].argmax(1)).sum()
                ac[nome][s - 1, sem] = (np.array(pr) == y).mean()
print("previsões que diferem:", int(dif), "de", 54 * 3 * 2 * 100)
for k, a in ac.items():
    print(f"{k}: {100 * a.mean():.2f}% | por semente {np.round(100 * a.mean(0), 2).tolist()}")
