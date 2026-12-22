"""
Fase 4b: EEGNet com alinhamento euclidiano causal. Protocolo: resultados/agente/fase4b/protocolo.md
Precisa de torch (versões em resultados/agente/ambiente_torch.txt).

    python experimentos/fase4b_eegnet.py sinais  <BRUTO> <PASTA_SINAIS>
    python experimentos/fase4b_eegnet.py treinar <CACHE> <PASTA_SINAIS> <PASTA_COV> <PASTA_NOVA> [--epocas=200] [--redes=0-0,0-1] [--alvos=1,2] [--retomar]
    python experimentos/fase4b_eegnet.py custo   <PASTA_SINAIS> <PASTA> <SAIDA>
    python experimentos/fase4b_eegnet.py relatar <PASTA> <SAIDA>
<PASTA_COV> vem de fase4a_fbcsp.py. Pesos e sinais ficam fora do repositório. Uma rede = grupo de teste x semente.
"""
import glob
import os
import sys
import time
from multiprocessing import get_context

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd
import torch
from pyriemann.estimation import Covariances
from scipy.signal import butter, resample_poly, sosfiltfilt
from torch import nn

import fase4a_fbcsp as f4
from fase1_realinhamento import fmt, referencias

OITO = ["FC3", "FC4", "C3", "Cz", "C4", "CP3", "CPz", "CP4"]
SEMENTES, GRUPOS, N_VAL = (0, 1, 2), 6, 5
EPOCAS, PACIENCIA, LOTE, TAXA = 200, 30, 64, 1e-3
GRADE_AJUSTE, LOTE_AJUSTE, TAXA_AJUSTE = (0, 5, 10, 20, 40), 8, 1e-4
VARIANTES = ["base", "eegnet", "eegnet_sem_ajuste", "eegnet_ens", "base_40"]
torch.use_deterministic_algorithms(True)


# ------------------------------------------------------------------ sinal e alinhamento
def preparar_sinal(ep):
    """Recortes (tentativa, 8 canais, 2000 amostras a 250 Hz) -> janela de 4-40 Hz a 128 Hz e covariância OAS de cada tentativa."""
    x = sosfiltfilt(butter(4, [4, 40], "bandpass", fs=250, output="sos"), ep, axis=-1)
    x = resample_poly(x, 64, 125, axis=-1)[..., 384:640]                              # 0,5 a 2,5 s após a pista
    return x, Covariances(estimator="oas").fit_transform(x)


def fazer_sinais(bruto, pasta):
    os.makedirs(pasta, exist_ok=True)
    for s in range(1, 55):
        for k, e in ((1, "T"), (2, "E")):
            z = np.load(f"{bruto}/sujeito_{s:02d}_s{k}.npz")
            canais = list(z["canais"])
            X, C = preparar_sinal(f4.recortar(z["x"], z["t"])[:, [canais.index(c) for c in OITO]])
            np.savez(f"{pasta}/s{s:02d}{e}.npz", X=X, C=C, y=z["y"])
    print(len(glob.glob(f"{pasta}/*.npz")), "sessões")


def carregar_sinais(pasta):
    return {s: {e: tuple(np.load(f"{pasta}/s{s:02d}{e}.npz")[k] for k in "XCy") for e in "TE"} for s in range(1, 55)}


def brancos(X, R):
    """R^(-1/2) X, com uma R para todas as tentativas ou uma por tentativa."""
    w, V = np.linalg.eigh(R)
    return (V * w[..., None, :] ** -0.5) @ np.swapaxes(V, -1, -2) @ X


def alinhar_dia2(X, C, R0, n0):
    return brancos(X, referencias(C, R0, n0=n0))


def divisao(grupo, semente):
    """(teste, treino, validação). A pessoa s está no grupo (s - 1) mod 6."""
    teste = [s for s in range(1, 55) if (s - 1) % GRUPOS == grupo]
    fontes = np.array([s for s in range(1, 55) if s not in teste])
    val = sorted(np.random.default_rng([40, grupo, semente]).permutation(fontes)[:N_VAL].tolist())
    return teste, [int(s) for s in fontes if s not in val], val


# ------------------------------------------------------------------ rede
class EEGNet(nn.Module):
    """EEGNet-8,2 (Lawhern et al., 2018), implementação própria. Entrada: (lote, 8, 256)."""

    def __init__(self, canais=8, amostras=256, F1=8, D=2, F2=16, nucleo=32, p=0.25):
        super().__init__()
        bn = lambda n: nn.BatchNorm2d(n, eps=1e-3, momentum=0.01)
        self.espacial = nn.Conv2d(F1, F1 * D, (canais, 1), groups=F1, bias=False)
        self.corpo = nn.Sequential(
            nn.Conv2d(1, F1, (1, nucleo), padding="same", bias=False), bn(F1),
            self.espacial, bn(F1 * D), nn.ELU(), nn.AvgPool2d((1, 4)), nn.Dropout(p),
            nn.Conv2d(F1 * D, F1 * D, (1, 16), padding="same", groups=F1 * D, bias=False), nn.Conv2d(F1 * D, F2, 1, bias=False),
            bn(F2), nn.ELU(), nn.AvgPool2d((1, 8)), nn.Dropout(p), nn.Flatten())
        self.saida = nn.Linear(F2 * (amostras // 32), 2)
        for m in self.modules():
            if isinstance(m, (nn.Conv2d, nn.Linear)):
                nn.init.xavier_uniform_(m.weight)
        nn.init.zeros_(self.saida.bias)

    def forward(self, x):
        return self.saida(self.corpo(x[:, None]))

    @torch.no_grad()
    def limitar(self):
        for w, lim, dims in ((self.espacial.weight, 1.0, (1, 2, 3)), (self.saida.weight, 0.25, (1,))):
            w.mul_((lim / w.square().sum(dims, keepdim=True).sqrt().clamp_min(1e-12)).clamp_max(1.0))


ten = lambda X: torch.from_numpy(np.asarray(X, dtype=np.float32))
rot = lambda y: torch.from_numpy(np.asarray(y, dtype=np.int64))


def notas(rede, X):
    rede.eval()                                          # batch norm com estatísticas do treino, sem dropout
    with torch.no_grad():
        return rede(ten(X)).numpy()


def perda(z, y):
    return float(nn.functional.cross_entropy(torch.from_numpy(z), rot(y)))


def passo(rede, opt, X, y, ordem, lote):
    for i in ordem.split(lote):
        opt.zero_grad()
        nn.functional.cross_entropy(rede(X[i]), y[i]).backward()
        opt.step()
        rede.limitar()


def treinar_rede(X, y, Xv, yv, semente, epocas=EPOCAS, paciencia=PACIENCIA):
    torch.manual_seed(semente)
    rede = EEGNet(X.shape[1])
    opt = torch.optim.Adam(rede.parameters(), lr=TAXA)
    X, y, melhor, hist = ten(X), rot(y), (np.inf, None, 0), []
    for ep in range(1, epocas + 1):
        rede.train()
        passo(rede, opt, X, y, torch.randperm(len(y)), LOTE)
        hist.append(perda(notas(rede, Xv), yv))
        if hist[-1] < melhor[0]:
            melhor = hist[-1], {k: v.clone() for k, v in rede.state_dict().items()}, ep
        if ep - melhor[2] >= paciencia:
            break
    rede.load_state_dict(melhor[1])
    return rede, melhor[2], hist


def ajustar(rede, X, y, epocas, semente, observar=None):
    """Cópia da rede ajustada na calibração. observar(rede, época) é chamado nas épocas da grade (só validação)."""
    nova = EEGNet(X.shape[1])
    nova.load_state_dict(rede.state_dict())
    torch.manual_seed(semente)
    opt, X, y = torch.optim.Adam(nova.parameters(), lr=TAXA_AJUSTE), ten(X), rot(y)
    for ep in range(epocas + 1):
        if observar and ep in GRADE_AJUSTE:
            observar(nova, ep)
        if ep == epocas:
            return nova
        nova.train()
        for m in nova.modules():
            if isinstance(m, nn.BatchNorm2d):
                m.eval()                                 # estatísticas congeladas
        passo(nova, opt, X, y, torch.randperm(len(y)), LOTE_AJUSTE)


# ------------------------------------------------------------------ do conjunto de pessoas às previsões
def fontes_alinhadas(D, pessoas, misturar=lambda y: y):
    X = np.concatenate([brancos(D[s][e][0], D[s][e][1].mean(0)) for s in pessoas for e in "TE"])
    return X, np.concatenate([misturar(D[s][e][2]) for s in pessoas for e in "TE"])


def referencia_fontes(D, pessoas):
    return np.concatenate([D[s][e][1] for s in pessoas for e in "TE"]).mean(0)


def calibracao(T, n=40):
    X, C, y = T
    R0 = C[:n].mean(0)
    return brancos(X[:n], R0), y[:n], R0


def escolher_epocas(rede, D, val, semente, misturar=lambda y: y):
    soma = dict.fromkeys(GRADE_AJUSTE, 0.0)
    for s in val:
        T = D[s]["T"][:2] + (misturar(D[s]["T"][2]),)
        Xc, yc, R0 = calibracao(T)
        X2, y2 = alinhar_dia2(*D[s]["E"][:2], R0, 40.0), misturar(D[s]["E"][2])

        def observar(r, ep):
            soma[ep] += perda(notas(r, X2), y2) / len(val)
        ajustar(rede, Xc, yc, max(GRADE_AJUSTE), 1000 * semente + s, observar)
    return min(GRADE_AJUSTE, key=lambda e: (soma[e], e)), soma


def prever_alvo(rede, T, X2, C2, R_fontes, epocas, semente):
    """Notas no dia 2. Recebe o dia 2 SEM rótulos e, do dia 1, só usa as 40 primeiras tentativas."""
    Xc, yc, R0 = calibracao(T)
    X40 = alinhar_dia2(X2, C2, R0, 40.0)
    return dict(zero=notas(rede, alinhar_dia2(X2, C2, R_fontes, 10.0)), sem_ajuste=notas(rede, X40),
                ajuste=notas(ajustar(rede, Xc, yc, epocas, semente), X40))


def _rede(args):
    cache, sinais, cov, pasta, g, sem, epocas, so_alvos = args
    arq = f"{pasta}/g{g}s{sem}"
    if os.path.exists(arq + ".npz"):
        return
    torch.set_num_threads(2)
    D = carregar_sinais(sinais)
    teste, treino, val = divisao(g, sem)
    t0 = time.time()
    rede, melhor, hist = treinar_rede(*fontes_alinhadas(D, treino), *fontes_alinhadas(D, val), 100 * g + sem, epocas)
    t1 = time.time()
    n_aj, perdas = escolher_epocas(rede, D, val, sem)
    t2, R, r = time.time(), referencia_fontes(D, treino), {}
    alvos = [s for s in teste if not so_alvos or s in so_alvos]
    for s in alvos:
        for k, z in prever_alvo(rede, D[s]["T"], *D[s]["E"][:2], R, n_aj, 1000 * sem + s).items():
            r[f"{k}_{s}"] = z
    t3 = time.time()
    v3 = comum.importar_v3(cache)                        # base_40: CSP+LDA com as mesmas 40 pessoas
    B = f4.carregar_bandas(v3, cov, "8 canais", ["8-30"])["8-30"]
    for s in alvos:
        for n in (0, 40):
            r[f"base40_{n}_{s}"] = f4.prever_pessoa(v3, {"8-30": {p: B[p] for p in treino + [s]}}, s, n, variantes=["base"])["base"]
    torch.save(rede.state_dict(), arq + ".pt")
    np.savez(arq + ".tmp.npz", treino=treino, val=val, alvos=alvos, melhor=melhor, hist=hist, epocas_ajuste=n_aj, perdas_ajuste=[perdas[e] for e in GRADE_AJUSTE],
             seg_treino=t1 - t0, seg_escolha=t2 - t1, seg_alvos=t3 - t2, **{f"y_{s}": D[s]["E"][2] for s in alvos}, **r)
    os.replace(arq + ".tmp.npz", arq + ".npz")
    print(f"grupo {g} semente {sem}: {len(hist)} épocas (melhor {melhor}), ajuste de {n_aj} épocas, {t1 - t0:.0f} s", flush=True)


def treinar(cache, sinais, cov, pasta, epocas=EPOCAS, redes=None, alvos=None, retomar=False):
    os.makedirs(pasta, exist_ok=retomar)
    redes = redes or [(g, s) for s in SEMENTES for g in range(GRUPOS)]
    with get_context("spawn").Pool(2, maxtasksperchild=1) as pool:
        list(pool.imap_unordered(_rede, [(cache, sinais, cov, pasta, g, s, epocas, alvos) for g, s in redes]))
    print(len(glob.glob(f"{pasta}/g*.npz")), "redes prontas")


# ------------------------------------------------------------------ custo e relatório
def custo(sinais, pasta, saida):
    torch.set_num_threads(1)
    D, z = carregar_sinais(sinais), np.load(f"{pasta}/g0s0.npz")
    rede = EEGNet()
    rede.load_state_dict(torch.load(f"{pasta}/g0s0.pt"))
    rede.eval()
    X, C, _ = D[1]["E"]
    R, tr, ta = C[:40].mean(0), [], []
    for rep in range(10):
        for t in range(100):
            a = time.perf_counter()
            R = (1 - 1 / 41) * R + C[t] / 41
            x = ten(brancos(X[t], R))[None]
            b = time.perf_counter()
            with torch.no_grad():
                rede(x).argmax()
            tr.append(time.perf_counter() - b)
            ta.append(b - a)
    W, coef = np.random.default_rng(0).normal(size=(8, 6)), np.ones(6)
    tb = []
    for rep in range(10):
        for t in range(100):
            a = time.perf_counter()
            w, V = np.linalg.eigh(R)
            A = (V * w ** -0.5) @ V.T @ W
            v = np.einsum("ij,ik,kj->j", A, C[t], A)
            float(np.log(v / v.sum()) @ coef) > 0
            tb.append(time.perf_counter() - a)
    Z = [np.load(a) for a in sorted(glob.glob(f"{pasta}/g*.npz"))]
    m = lambda k: [float(q[k]) for q in Z]
    out = ["CUSTO em CPU",
           f"  parâmetros treináveis da EEGNet: {sum(p.numel() for p in rede.parameters())}",
           "  parâmetros usados na previsão por CSP+LDA com 8 canais: 48 (filtros) + 7 (LDA) = 55, mais a matriz de alinhamento 8 x 8 nos dois métodos",
           f"  treino por rede (2 linhas de execução, 2 redes ao mesmo tempo): mediana {np.median(m('seg_treino')) / 60:.1f} min, de {min(m('seg_treino')) / 60:.1f} a {max(m('seg_treino')) / 60:.1f}; total {sum(m('seg_treino')) / 3600:.1f} h",
           f"  épocas até a melhor: mediana {np.median(m('melhor')):.0f}, de {min(m('melhor')):.0f} a {max(m('melhor')):.0f}",
           f"  ajuste e previsão por pessoa-alvo: {np.mean(m('seg_alvos')) / 9:.1f} s em média",
           f"  por tentativa, 1 linha de execução, mediana: alinhamento {1e3 * np.median(ta):.2f} ms, rede {1e3 * np.median(tr):.2f} ms; CSP+LDA com alinhamento {1e3 * np.median(tb):.2f} ms",
           "  medido nesta máquina; não inclui filtragem, reamostragem nem covariância, e não prevê o tempo em um dispositivo barato"]
    print("\n".join(out))
    with open(f"{saida}/custo.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def relatar(pasta, saida):
    Z = {(g, s): dict(np.load(f"{pasta}/g{g}s{s}.npz")) for g in range(GRUPOS) for s in SEMENTES}
    for (g, s), z in Z.items():
        teste, treino, val = divisao(g, s)
        assert z["alvos"].tolist() == teste and z["treino"].tolist() == treino and z["val"].tolist() == val
    os.makedirs(saida, exist_ok=True)
    prob = lambda z: np.exp(z[:, 1]) / np.exp(z).sum(1)
    lin = []
    for alvo in range(1, 55):
        g = (alvo - 1) % GRUPOS
        y = Z[g, 0][f"y_{alvo}"]
        for n, k in ((0, "zero"), (40, "ajuste"), (40, "sem_ajuste")):
            ps = [prob(Z[g, s][f"{k}_{alvo}"].astype(float)) for s in SEMENTES]
            nome = "eegnet_sem_ajuste" if k == "sem_ajuste" else "eegnet"
            lin += [dict(metodo=nome, n_calib=n, semente=s, sujeito=alvo, acc=((p > .5) == y).mean()) for s, p in zip(SEMENTES, ps)]
            if nome == "eegnet":
                lin.append(dict(metodo="eegnet_ens", n_calib=n, semente=-1, sujeito=alvo, acc=((np.mean(ps, 0) > .5) == y).mean()))
        for n in (0, 40):
            lin += [dict(metodo="base_40", n_calib=n, semente=s, sujeito=alvo, acc=(Z[g, s][f"base40_{n}_{alvo}"] == y).mean()) for s in SEMENTES]
    b = pd.read_csv(f"{comum.RAIZ}/resultados/agente/fase4a/por_pessoa.csv")
    b = b[(b.metodo == "base") & (b.canais == 8) & b.n_calib.isin([0, 40])][["metodo", "n_calib", "semente", "sujeito", "acc"]]
    T = pd.concat([b, pd.DataFrame(lin)], ignore_index=True)
    A = T.groupby(["n_calib", "metodo", "sujeito"]).acc.mean()
    col = lambda n, v: A.loc[(n, v)].sort_index()

    def linha(a):
        r = comum.descrever(a)
        return f"{r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}] med {r['mediana']:.1f} >=70 {r['chegam_70']:>2} <=58 {r['ate_58']:>2}"

    out = [f"Fase 4b | {A.loc[(40, 'eegnet')].size} pessoas | 8 canais | 18 redes | métrica por pessoa: média de 3 sementes",
           "\n1. FAMÍLIA DE HOLM (m = 2): eegnet (40 fontes) x base (53 fontes)"]
    cs = [comum.comparar(col(n, "eegnet"), col(n, "base")) for n in (40, 0)]
    for h, n, c, p in zip(("H4", "H7"), (40, 0), cs, est.holm([c["p_wilcoxon"] for c in cs])):
        out.append(f"  {h} calib {n:>2} base   {linha(col(n, 'base'))}\n              eegnet {linha(col(n, 'eegnet'))}\n     {fmt(c)}  p_Holm {p:.4f}  "
                   f"TOST±5 {c['p_tost5']:.2g} TOST±2 {c['p_tost2']:.3g}  -> {comum.rotulo(c, p)}")
    out.append("\n2. TODAS AS VARIANTES e pares (exploratório, p sem correção)")
    for n in (40, 0):
        for v in VARIANTES:
            if (n, v) in {(i, j) for i, j, _ in A.index}:
                out.append(f"  calib {n:>2} {v:<18} {linha(col(n, v))}" + ("" if v == "base" else "  | " + fmt(comum.comparar(col(n, v), col(n, "base")))))
        for a, c in [("eegnet", "base_40"), ("eegnet_ens", "base_40"), ("eegnet_ens", "eegnet")] + ([("eegnet", "eegnet_sem_ajuste")] if n else []):
            out.append(f"  calib {n:>2} {a} - {c}: {fmt(comum.comparar(col(n, a), col(n, c)))}")
    out.append("\n3. CADA SEMENTE, contra a base (exploratório)")
    for n in (40, 0):
        for v in ("eegnet", "base_40") + (("eegnet_sem_ajuste",) if n else ()):
            for s in SEMENTES:
                a = T[(T.metodo == v) & (T.n_calib == n) & (T.semente == s)].set_index("sujeito").acc.sort_index()
                out.append(f"  calib {n:>2} {v:<18} semente {s}: {100 * a.mean():.2f} | {fmt(comum.comparar(a, col(n, 'base')))}")
        w = T[(T.metodo == "eegnet") & (T.n_calib == n)].pivot(index="sujeito", columns="semente", values="acc")
        out.append(f"  calib {n:>2} eegnet: desvio-padrão entre sementes, por pessoa, em média {100 * w.std(axis=1).mean():.2f} pontos")
    out.append("\n4. EM ATÉ 58% com 40 tentativas (descritivo)")
    a, e = [col(40, v) <= .58 + 1e-9 for v in ("base", "eegnet")]      # a média de sementes pode não ser inteira
    out.append(f"  base {a.sum()}, eegnet {e.sum()} | saem {a.index[a & ~e].tolist()} | entram {a.index[~a & e].tolist()}")
    out.append("\n5. REDES: épocas (melhor/total) e épocas de ajuste escolhidas na validação")
    for (g, s), z in Z.items():
        out.append(f"  grupo {g} semente {s}: {int(z['melhor'])}/{len(z['hist'])}, perda de validação {z['hist'].min():.3f}, ajuste {int(z['epocas_ajuste'])} | "
                   + "perda por épocas de ajuste " + " ".join(f"{p:.3f}" for p in z["perdas_ajuste"]))
    T.assign(canais=8, acc=T.acc.round(6))[["metodo", "canais", "n_calib", "semente", "sujeito", "acc"]].sort_values(["n_calib", "metodo", "semente", "sujeito"]).to_csv(
        f"{saida}/por_pessoa.csv", index=False)
    print("\n".join(out))
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = dict((a[2:].split("=") + ["1"])[:2] for a in sys.argv[1:] if a.startswith("--"))
    if pos[0] == "treinar":
        redes = [tuple(map(int, r.split("-"))) for r in opc["redes"].split(",")] if "redes" in opc else None
        treinar(*pos[1:5], int(opc.get("epocas", EPOCAS)), redes, [int(a) for a in opc["alvos"].split(",")] if "alvos" in opc else None, "retomar" in opc)
    else:
        {"sinais": fazer_sinais, "custo": custo, "relatar": relatar}[pos[0]](*pos[1:])
