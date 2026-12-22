"""
Diagnóstico pós-hoc da Fase 4b: de que faixa a EEGNet tira o acerto? Ideia e primeira versão: agente coordenador.
    python experimentos/testes/diagnostico_banda_fase4b.py <BRUTO> <PASTA_REDES>
As 18 redes salvas NÃO são retreinadas. Só o sinal de TESTE é limitado a uma sub-banda; o alinhamento usa R da faixa inteira
(4-40 Hz). Zero tentativas, 54 pessoas, 3 sementes. Escrito depois dos resultados: não é evidência confirmatória, e uma rede
treinada em 4-40 Hz pode falhar numa faixa isolada mesmo que ela tenha informação.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402,F401
import fase4b_eegnet as fb  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from fase1_realinhamento import referencias  # noqa: E402
from fase4a_fbcsp import recortar  # noqa: E402
from scipy.signal import butter, resample_poly, sosfiltfilt  # noqa: E402

BANDAS = [(4, 40), (8, 30), (8, 13), (13, 30), (4, 8), (30, 40)]


def filtrar(ep, b):
    x = sosfiltfilt(butter(4, b, "bandpass", fs=250, output="sos"), ep, axis=-1)
    return resample_poly(x, 64, 125, axis=-1)[..., 384:640]


if __name__ == "__main__":
    bruto, pasta = sys.argv[1:3]
    torch.set_num_threads(4)
    X, C, y = {}, {}, {}
    for s in range(1, 55):
        for k in (1, 2):
            z = np.load(f"{bruto}/sujeito_{s:02d}_s{k}.npz")
            canais = list(z["canais"])
            ep = recortar(z["x"], z["t"])[:, [canais.index(c) for c in fb.OITO]]
            C[s, k] = fb.preparar_sinal(ep)[1]
            if k == 2:
                y[s], X[s] = z["y"], {b: filtrar(ep, b) for b in BANDAS}
    acc = {b: np.zeros((54, 3)) for b in BANDAS}
    for g in range(6):
        for m in fb.SEMENTES:
            z = np.load(f"{pasta}/g{g}s{m}.npz")
            rede = fb.EEGNet()
            rede.load_state_dict(torch.load(f"{pasta}/g{g}s{m}.pt"))
            R0 = np.concatenate([C[int(s), k] for s in z["treino"] for k in (1, 2)]).mean(0)
            for s in map(int, z["alvos"]):
                R = referencias(C[s, 2], R0, n0=10.0)
                for b in BANDAS:
                    acc[b][s - 1, m] = (fb.notas(rede, fb.brancos(X[s][b], R)).argmax(1) == y[s]).mean()
    print("EEGNet da Fase 4b, zero tentativas, sinal de teste limitado à faixa (diagnóstico depois dos resultados)")
    for b, a in acc.items():
        r = comum.descrever(a.mean(1))
        print(f"  {b[0]}-{b[1]} Hz: {r['media']:.2f}% [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}]")
