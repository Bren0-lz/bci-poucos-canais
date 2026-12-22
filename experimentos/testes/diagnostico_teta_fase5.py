"""
Diagnóstico pós-hoc da Fase 5: como é o sinal de 4-8 Hz que separa as classes? Não calcula acurácia de rede.
    python experimentos/testes/diagnostico_teta_fase5.py <DADOS_WBCIC> <DADOS_LEE_7>
Diferença (mão direita - esquerda) do sinal médio em 4-8 Hz, por canal: parte presa à pista (média das tentativas) e potência. Movimento
horizontal dos olhos daria polaridades opostas à esquerda e à direita, maiores na frente (FC) que atrás (CP). Não há canal de EOG aqui:
isto sugere, não prova.
"""
import glob
import os
import sys

import numpy as np
from scipy import stats
from scipy.signal import butter, hilbert, sosfiltfilt

C = ["FC3", "FC4", "C3", "Cz", "C4", "CP3", "CP4"]
SOS = butter(4, [4, 8], "bandpass", fs=250, output="sos")


def base(pasta, ini):
    """ini: instante, em s após a pista, da primeira amostra do recorte."""
    pes = {}
    for a in sorted(glob.glob(f"{pasta}/s??_d?.npz")):
        z = np.load(a)
        if str(z["invalida"]):
            continue
        x, y = sosfiltfilt(SOS, z["ep"][z["valida"]].astype(float), axis=-1), z["y"][z["valida"]]
        p = np.log((np.abs(hilbert(x, axis=-1)) ** 2)[..., 500:1000].mean(-1))
        pes.setdefault(os.path.basename(a)[:3], []).append((x[y == 1].mean(0) - x[y == 0].mean(0), p[y == 1].mean(0) - p[y == 0].mean(0)))
    E = np.stack([np.mean([q[0] for q in v], 0) for v in pes.values()])      # pessoa x canal x tempo
    P = np.stack([np.mean([q[1] for q in v], 0) for v in pes.values()])
    print(f"\n{len(E)} pessoas | diferença direita - esquerda em 4-8 Hz")
    print("  amplitude RMS da média do grupo (uV), janelas de 0,5 s após a pista:")
    print("    canal " + " ".join(f"{ini + k / 2:5.1f}" for k in range(12)))
    G = E.mean(0)
    for j, c in enumerate(C):
        print(f"    {c:<5} " + " ".join(f"{np.sqrt((G[j, 125 * k:125 * (k + 1)] ** 2).mean()):5.2f}" for k in range(12)))
    w = G[:, 500:1000]
    print("  correlação entre canais na janela usada: FC3 x FC4 %.2f, C3 x C4 %.2f, CP3 x CP4 %.2f" % tuple(np.corrcoef(w)[a, b] for a, b in ((0, 1), (2, 4), (5, 6))))
    # consistência entre pessoas: projeção de cada pessoa na média das outras
    r = [np.corrcoef(E[i, :, 500:1000].ravel(), (E.sum(0) - E[i])[:, 500:1000].ravel())[0, 1] for i in range(len(E))]
    print(f"  forma de onda parecida entre pessoas: correlação média de cada uma com as demais {np.mean(r):.2f}; positiva em {(np.array(r) > 0).sum()} de {len(r)}")
    t = stats.ttest_1samp(P, 0)
    print("  potência na janela, log(direita/esquerda): " + ", ".join(f"{c} {m:+.3f} (t {q:+.1f})" for c, m, q in zip(C, P.mean(0), t.statistic)))


print("DIAGNÓSTICO de 4-8 Hz, depois do resultado\n\nWBCIC-SHU (vídeo de 0 a 1,5 s; imagética de 1,5 a 5,5 s; janela de 2 a 4 s)", end="")
base(sys.argv[1], 0.0)
print("\nLee2019, 7 canais (imagética de 0 a 4 s; janela de 0,5 a 2,5 s)", end="")
base(sys.argv[2], -1.5)
