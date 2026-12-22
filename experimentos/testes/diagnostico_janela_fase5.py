"""
Diagnóstico pós-hoc da Fase 5: o acerto depende do trecho logo depois da pista?
    python experimentos/testes/diagnostico_janela_fase5.py <DADOS> <PASTA_PREV>
Redes salvas, SEM retreino, 0 tentativas, último dia. Janela original e janela 1 s mais tarde (ainda na imagética), com R refeita na mesma
janela; CSP+LDA retreinado em cada janela. Deslocar a janela sem retreinar também tira a rede do seu treino: serve de comparação o Lee2019.
"""
import sys
from multiprocessing import get_context

import numpy as np

import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402
import fase4b_eegnet as fb  # noqa: E402
import fase5_confirmacao as fc  # noqa: E402
import torch  # noqa: E402


def carregar(desl):
    """desl em s. preparar() tira a janela a partir de `margem`; aqui o recorte é aparado para mover a janela."""
    import glob
    import re
    D = {}
    for a in sorted(glob.glob(f"{sys.argv[1]}/s??_d?.npz")):
        z = np.load(a)
        if str(z["invalida"]):
            continue
        s, d = map(int, re.match(r"s(\d+)_d(\d+)", os.path.basename(a)).groups())
        k = int(desl * 250)
        f = lambda b: fc.filtrar(z["ep"][z["valida"]].astype(float), b)
        X = fc.resample_poly(f([4, 40]), 64, 125, axis=-1)[..., 256 + k * 64 // 125:512 + k * 64 // 125]
        o = fc.Covariances(estimator="oas")
        D.setdefault(s, {})[d] = dict(X=X, C=o.fit_transform(X), Cb=o.fit_transform(f([8, 30])[..., 500 + k:1000 + k]), y=z["y"][z["valida"]])
    return D


def um(desl):
    torch.set_num_threads(2)
    v3, D = comum.importar_v3("sem_cache"), carregar(desl)
    ult = max(max(v) for v in D.values())
    rede, base = {}, {}
    for g in range(6):
        for m in range(3):
            z = np.load(f"{sys.argv[2]}/rede_g{g}s{m}.npz")
            r = fb.EEGNet(7)
            r.load_state_dict(torch.load(f"{sys.argv[2]}/rede_g{g}s{m}.pt"))
            R = fc.referencia_fontes(D, z["treino"].tolist())
            for s in z["teste"].tolist():
                if ult in D[s]:
                    q = D[s][ult]
                    rede.setdefault(s, []).append((fb.notas(r, fb.alinhar_dia2(q["X"], q["C"], R, 10.0)).argmax(1) == q["y"]).mean())
    for s in rede:
        base[s] = (fc.prever_base(v3, D, s)[f"base_0_{ult}"] == D[s][ult]["y"]).mean()
    return desl, [np.mean(rede[s]) for s in sorted(rede)], [base[s] for s in sorted(base)]


if __name__ == "__main__":
    with get_context("spawn").Pool(2) as p:
        for desl, a, b in p.imap(um, [0.0, 1.0]):
            a, b = [comum.descrever(x) for x in (a, b)]
            print(f"  janela {'original' if desl == 0 else f'{desl:.0f} s mais tarde'}: " + "; ".join(
                f"{n} {r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}]" for n, r in (("eegnet", a), ("base", b))), flush=True)
