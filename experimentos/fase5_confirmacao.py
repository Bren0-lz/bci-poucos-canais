"""
Fase 5: confirmação. Protocolo: resultados/agente/fase5/protocolo.md. Precisa de torch (ambiente_torch.txt).

    python experimentos/fase5_confirmacao.py sinais  <PASTA_DADOS> <PASTA_SINAIS>
    python experimentos/fase5_confirmacao.py bases   <PASTA_SINAIS> <PASTA_PREV>
    python experimentos/fase5_confirmacao.py treinar <PASTA_SINAIS> <PASTA_PREV>
    python experimentos/fase5_confirmacao.py pontuar <PASTA_SINAIS> <PASTA_PREV> <SAIDA> --principal=eegnet|cumulativo [--ordem=<CSV>]
<PASTA_DADOS> vem de fase5_dados.py. Serve para o Lee2019 (2 dias) e a WBCIC-SHU (3 dias): calibra no dia 1 e testa nos outros; o teste
principal é o último dia. Só `pontuar` calcula acurácia, e recusa rodar se faltar qualquer previsão. Todas as etapas retomam.
"""
import glob
import os
import re
import sys
import time
from multiprocessing import get_context

import comum                                             # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd
import torch
from pyriemann.estimation import Covariances
from scipy import stats
from scipy.signal import butter, resample_poly, sosfiltfilt

import fase4b_eegnet as fb
from fase1_realinhamento import alinhar_causal, fmt, referencias

N_CAL, MIN_CLASSE = 40, 5
SEMENTES, GRUPOS, N_VAL = fb.SEMENTES, fb.GRUPOS, fb.N_VAL


# ------------------------------------------------------------------ sinais
def filtrar(ep, banda):
    return sosfiltfilt(butter(4, banda, "bandpass", fs=250, output="sos"), ep, axis=-1)


def preparar(ep, margem):
    """Recortes a 250 Hz -> (X da rede: 4-40 Hz, 128 Hz, janela; C da rede; C da base: 8-30 Hz, 250 Hz, janela)."""
    oas = Covariances(estimator="oas")
    m = margem * 64 // 125
    assert m * 125 == margem * 64
    f = filtrar(ep, [4, 40])
    X = resample_poly(f, 64, 125, axis=-1)[..., m:m + 256]
    return X, oas.fit_transform(X), oas.fit_transform(filtrar(ep, [8, 30])[..., margem:margem + 500]), f[..., margem:margem + 500].std(-1)


def fazer_sinais(dados, pasta):
    os.makedirs(pasta, exist_ok=True)
    ruidosas, ilegiveis = 0, []
    for a in sorted(glob.glob(f"{dados}/s??_d?.npz")):
        z = np.load(a)
        if str(z["invalida"]):
            print(f"{os.path.basename(a)[:-4]}: sessão inválida ({z['invalida']})")
            if str(z["invalida"]).startswith("ilegível"):
                ilegiveis.append(os.path.basename(a)[:-4])
            continue
        v = z["valida"]
        X, C, Cb, dp = preparar(z["ep"][v].astype(float), int(z["margem"]))
        assert np.isfinite(C).all() and np.isfinite(Cb).all()
        ruidosas += bool((np.median(dp, 0) > 100).any())
        if (~v).any():
            print(f"{os.path.basename(a)[:-4]}: {(~v).sum()} tentativas inválidas de {len(v)}")
        np.savez(f"{pasta}/{os.path.basename(a)}", X=X, C=C, Cb=Cb, y=z["y"][v])
    print(len(glob.glob(f"{pasta}/s*.npz")), "sessões válidas |", ruidosas, "com canal acima de 100 uV (mediana das tentativas, 4-40 Hz)")
    if ilegiveis:
        sys.exit(f"sessões ilegíveis {ilegiveis}: parar antes de `bases` e avisar")


def carregar(pasta):
    """{pessoa: {dia: dict(X, C, Cb, y)}}"""
    D = {}
    for a in sorted(glob.glob(f"{pasta}/s??_d?.npz")):
        s, d = map(int, re.match(r"s(\d+)_d(\d+)", os.path.basename(a)).groups())
        z = np.load(a)
        D.setdefault(s, {})[d] = {k: z[k] for k in ("X", "C", "Cb", "y")}
    return D


def calibra(D, s):
    """A pessoa tem dia 1 válido, com 40 tentativas e ao menos 5 de cada classe entre elas?"""
    return 1 in D[s] and len(D[s][1]["y"]) >= N_CAL and bool(np.bincount(D[s][1]["y"][:N_CAL], minlength=2).min() >= MIN_CLASSE)


def sessoes(D, pessoas):
    return [D[s][d] for s in pessoas for d in sorted(D[s])]


# ------------------------------------------------------------------ CSP + LDA
def prever_base(v3, D, alvo, misturar=lambda y: y):
    """{metodo_n_dia: previsões}. Fontes: todas as outras pessoas, todos os dias."""
    outros = [s for s in sorted(D) if s != alvo]
    S = sessoes(D, outros)
    Cs = np.concatenate([v3.alinhar(q["Cb"], q["Cb"].mean(0)) for q in S])
    ys = np.concatenate([misturar(q["y"]) for q in S])
    modelos = {0: (v3.treinar(Cs, ys), np.concatenate([q["Cb"] for q in S]).mean(0), 10.0)}
    if calibra(D, alvo):
        Cc, yc = D[alvo][1]["Cb"][:N_CAL], misturar(D[alvo][1]["y"])[:N_CAL]
        R0 = Cc.mean(0)
        modelos[N_CAL] = v3.treinar(*v3.conjunto_treino("transf", (Cs, ys, len(ys) // len(outros)), v3.alinhar(Cc, R0), yc)), R0, 40.0
    P = {}
    for d in sorted(set(D[alvo]) - {1}):
        C = D[alvo][d]["Cb"]
        for n, (m, R0, n0) in modelos.items():           # em cada dia, R recomeça de R0
            P[f"fixo_{n}_{d}"] = v3.prever(m, v3.alinhar(C, R0))
            P[f"base_{n}_{d}"] = v3.prever(m, alinhar_causal(v3, C, referencias(C, R0, n0=n0)))
    return P


def _base(args):
    sinais, pasta, alvos = args
    v3, D = comum.importar_v3("sem_cache"), carregar(sinais)
    for s in alvos:
        arq = f"{pasta}/base_s{s:02d}.npz"
        if not os.path.exists(arq):
            np.savez(arq + ".tmp.npz", **prever_base(v3, D, s))
            os.replace(arq + ".tmp.npz", arq)


def bases(sinais, pasta):
    os.makedirs(pasta, exist_ok=True)
    pessoas = sorted(carregar(sinais))
    with get_context("spawn").Pool(2) as pool:
        pool.map(_base, [(sinais, pasta, pessoas[i::2]) for i in range(2)])
    print(len(glob.glob(f"{pasta}/base_s??.npz")), "pessoas com previsões da base")


# ------------------------------------------------------------------ EEGNet
def divisao(pessoas, grupo, semente):
    """(teste, treino, validação). No Lee2019 completo, é a mesma divisão da Fase 4b."""
    teste = [s for s in pessoas if (s - 1) % GRUPOS == grupo]
    fontes = np.array([s for s in pessoas if s not in teste])
    val = sorted(np.random.default_rng([40, grupo, semente]).permutation(fontes)[:N_VAL].tolist())
    return teste, [int(s) for s in fontes if s not in val], val


def fontes_alinhadas(D, pessoas, misturar=lambda y: y):
    S = sessoes(D, pessoas)
    return np.concatenate([fb.brancos(q["X"], q["C"].mean(0)) for q in S]).astype(np.float32), np.concatenate([misturar(q["y"]) for q in S])


def referencia_fontes(D, pessoas):
    return np.concatenate([q["C"] for q in sessoes(D, pessoas)]).mean(0)


def escolher_epocas(rede, D, val, semente, misturar=lambda y: y):
    """Cada pessoa de validação simula o alvo: ajusta no dia 1 e é avaliada nos outros dias."""
    usar = [s for s in val if calibra(D, s) and set(D[s]) - {1}]
    assert usar
    soma = dict.fromkeys(fb.GRADE_AJUSTE, 0.0)
    for s in usar:
        q = D[s][1]
        Xc, yc, R0 = fb.calibracao((q["X"], q["C"], misturar(q["y"])), N_CAL)
        dias = [(fb.alinhar_dia2(D[s][d]["X"], D[s][d]["C"], R0, 40.0), misturar(D[s][d]["y"])) for d in sorted(set(D[s]) - {1})]

        def observar(r, ep):
            soma[ep] += np.mean([fb.perda(fb.notas(r, X), y) for X, y in dias]) / len(usar)
        fb.ajustar(rede, Xc, yc, max(fb.GRADE_AJUSTE), 1000 * semente + s, observar)
    return min(fb.GRADE_AJUSTE, key=lambda e: (soma[e], e)), soma


def prever_rede(rede, cal, dias, R_fontes, epocas, semente):
    """{n_dia: notas}. `dias` = {dia: (X, C)}, SEM rótulos; `cal` = (X, C, y) do dia 1 ou None; só usa as 40 primeiras."""
    P, nova = {}, None
    if cal is not None:
        Xc, yc, R0 = fb.calibracao(cal, N_CAL)
        nova = fb.ajustar(rede, Xc, yc, epocas, semente)
    for d, (X, C) in dias.items():                       # em cada dia, R recomeça de R0
        P[f"0_{d}"] = fb.notas(rede, fb.alinhar_dia2(X, C, R_fontes, 10.0))
        if nova is not None:
            P[f"{N_CAL}_{d}"] = fb.notas(nova, fb.alinhar_dia2(X, C, R0, 40.0))
    return P


def entrada_alvo(D, s):
    cal = tuple(D[s][1][k] for k in "XCy") if calibra(D, s) else None
    return cal, {d: (D[s][d]["X"], D[s][d]["C"]) for d in sorted(set(D[s]) - {1})}


def _rede(args):
    sinais, pasta, g, sem, epocas = args
    arq = f"{pasta}/rede_g{g}s{sem}"
    if os.path.exists(arq + ".npz"):
        return
    torch.set_num_threads(2)
    D = carregar(sinais)
    teste, treino, val = divisao(sorted(D), g, sem)
    t0 = time.time()
    rede, melhor, hist = fb.treinar_rede(*fontes_alinhadas(D, treino), *fontes_alinhadas(D, val), 100 * g + sem, epocas)
    t1 = time.time()
    n_aj, perdas = escolher_epocas(rede, D, val, sem)
    R, P = referencia_fontes(D, treino), {}
    for s in teste:
        for k, z in prever_rede(rede, *entrada_alvo(D, s), R, n_aj, 1000 * sem + s).items():
            P[f"n_{s}_{k}"] = z
    torch.save(rede.state_dict(), arq + ".pt")
    np.savez(arq + ".tmp.npz", teste=teste, treino=treino, val=val, melhor=melhor, hist=hist, epocas_ajuste=n_aj,
             perdas_ajuste=[perdas[e] for e in fb.GRADE_AJUSTE], seg_treino=t1 - t0, **P)
    os.replace(arq + ".tmp.npz", arq + ".npz")
    print(f"grupo {g} semente {sem}: {len(hist)} épocas (melhor {melhor}, perda de validação {min(hist):.3f}), ajuste de {n_aj} épocas, {t1 - t0:.0f} s", flush=True)


def treinar(sinais, pasta, epocas=fb.EPOCAS):
    os.makedirs(pasta, exist_ok=True)
    with get_context("spawn").Pool(2, maxtasksperchild=1) as pool:
        list(pool.imap_unordered(_rede, [(sinais, pasta, g, s, epocas) for s in SEMENTES for g in range(GRUPOS)]))
    print(len(glob.glob(f"{pasta}/rede_g?s?.npz")), "redes prontas")


# ------------------------------------------------------------------ pontuação, de uma vez
def acuracias(sinais, pasta):
    """Tabela metodo, n_calib, dia, semente, sujeito, acc. Exige todas as previsões."""
    D = carregar(sinais)
    pessoas = sorted(D)
    B = {s: dict(np.load(f"{pasta}/base_s{s:02d}.npz")) for s in pessoas}
    Z = {(g, m): dict(np.load(f"{pasta}/rede_g{g}s{m}.npz")) for g in range(GRUPOS) for m in SEMENTES}
    for (g, m), z in Z.items():
        te, tr, va = divisao(pessoas, g, m)
        assert z["teste"].tolist() == te and z["treino"].tolist() == tr and z["val"].tolist() == va
    prob = lambda z: (lambda e: e[:, 1] / e.sum(1))(np.exp(z.astype(float) - z.max(1, keepdims=True)))
    lin = []
    for s in pessoas:
        for d in sorted(set(D[s]) - {1}):
            y = D[s][d]["y"]
            for n in (0, N_CAL) if calibra(D, s) else (0,):
                pr = {("fixo", 0): B[s][f"fixo_{n}_{d}"], ("base", 0): B[s][f"base_{n}_{d}"]}
                ps = [prob(Z[(s - 1) % GRUPOS, m][f"n_{s}_{n}_{d}"]) for m in SEMENTES]
                pr.update({("eegnet", m): p > .5 for m, p in zip(SEMENTES, ps)})
                pr["eegnet_ens", -1] = np.mean(ps, 0) > .5
                for (met, m), p in pr.items():
                    assert len(p) == len(y)
                    lin.append(dict(metodo=met, n_calib=n, dia=d, semente=m, sujeito=s, n_teste=len(y), acc=(p == y).mean()))
    return pd.DataFrame(lin)


def menor_ganho(dp, n, poder=.8):
    return (stats.t.ppf(.975, n - 1) + stats.t.ppf(poder, n - 1)) * dp / np.sqrt(n)


def pontuar(sinais, pasta, saida, principal, ordem=None):
    assert not os.path.exists(f"{saida}/numeros.txt"), "já pontuado: o teste roda uma única vez"
    T = acuracias(sinais, pasta)
    os.makedirs(saida, exist_ok=True)
    A = T.groupby(["metodo", "n_calib", "dia", "sujeito"]).acc.mean()
    ult, dias = int(T.dia.max()), sorted(map(int, T.dia.unique()), reverse=True)

    def par(a, b, n, d):
        x, y = A.loc[(a, n, d)].align(A.loc[(b, n, d)], join="inner")
        return x.sort_index(), y.sort_index()

    def linha(a):
        r = comum.descrever(a)
        return f"{r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}] med {r['mediana']:.1f} >=70 {r['chegam_70']:>2} <=58 {r['ate_58']:>2}"

    a, b = ("eegnet", "base") if principal == "eegnet" else ("base", "fixo")
    x, y = par(a, b, N_CAL, ult)
    c = comum.comparar(x, y)
    nomes = {"base": "base (CSP+LDA cumulativo)", "fixo": "fixo (CSP+LDA)", "eegnet": "eegnet", "eegnet_ens": "eegnet_ens"}
    out = [f"{T.sujeito.nunique()} pessoas | dias de teste {dias} | 7 canais",
           f"pessoas fora do teste principal (sessão ausente ou inválida): {sorted(set(T.sujeito) - set(x.index)) or 'nenhuma'}",
           f"\n1. TESTE PRINCIPAL: {nomes[a]} x {nomes[b]}, {N_CAL} tentativas do dia 1, dia {ult}, {len(x)} pessoas", f"  {a:<10} {linha(x)}", f"  {b:<10} {linha(y)}",
           f"  diferença {fmt(c)}  TOST±5 {c['p_tost5']:.2g} TOST±2 {c['p_tost2']:.3g}",
           f"  critério (diferença > 0 e p < 0,05): {'SIM' if c['dif'] > 0 and c['p_wilcoxon'] < .05 else 'NÃO'}",
           f"  menor ganho detectável com 80% de poder e este desvio ({c['dp']:.2f}): {menor_ganho(c['dp'], len(x)):.2f} pontos com {len(x)} pessoas; {menor_ganho(c['dp'], 51):.2f} com 51",
           "\n2. DESCRITIVO (IC95 e p sem correção; não confirma nada)"]
    if ordem:                                            # Emenda 1: dia = ordem de acq_time
        o = pd.read_csv(ordem).pivot(index="sujeito", columns="dia", values="ses")
        igual = o.index[(o[1] == 0) & (o[2] == 1) & (o[3] == 2)]
        m = pd.read_csv(ordem).pivot(index="sujeito", columns="dia", values="dias_desde_a_primeira")
        out.append(f"  dia 2 = SESSÃO DO MEIO; no mesmo dia da calibração em {m.index[m[2] == 0].tolist()}")
        for nome, g in (("numeração igual à data", x.index.isin(igual)), ("numeração diferente da data", ~x.index.isin(igual))):
            k, lo, hi = est.ic((x - y)[g])
            out.append(f"  diferença principal, {nome}: {100 * k:+.2f} [{100 * lo:+.2f}, {100 * hi:+.2f}], {g.sum()} pessoas")
    for n in (N_CAL, 0):
        for d in dias:
            for m in ("fixo", "base", "eegnet", "eegnet_ens"):
                out.append(f"  calib {n:>2} dia {d} {m:<10} {linha(A.loc[(m, n, d)])}")
            for p, q in (("eegnet", "base"), ("base", "fixo"), ("eegnet_ens", "base")):
                out.append(f"  calib {n:>2} dia {d} {p} - {q}: {fmt(comum.comparar(*par(p, q, n, d)))}")
    for m in SEMENTES:
        q = T[(T.metodo == "eegnet") & (T.semente == m) & (T.n_calib == N_CAL) & (T.dia == ult)].set_index("sujeito").acc.sort_index()
        out.append(f"  semente {m}, calib {N_CAL}, dia {ult}: {100 * q.mean():.2f} | contra a base {fmt(comum.comparar(q, A.loc[('base', N_CAL, ult)].sort_index()))}")
    T.assign(acc=T.acc.round(6)).to_csv(f"{saida}/por_pessoa.csv", index=False)
    print("\n".join(out))
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    if pos[0] == "pontuar":
        assert opc["principal"] in ("eegnet", "cumulativo")
        pontuar(*pos[1:4], opc["principal"], opc.get("ordem"))
    else:
        {"sinais": fazer_sinais, "bases": bases, "treinar": treinar}[pos[0]](*pos[1:3])
