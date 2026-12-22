"""
Auditoria da Fase 5, exigida pelo guia porque o ganho passou de 8 pontos. Escrita DEPOIS do resultado: é diagnóstico, não muda o
resultado nem vira hipótese. Não altera nenhum arquivo congelado.
    python experimentos/testes/auditoria_fase5.py <PASTA_DE_TRABALHO>
"""
import glob
import hashlib
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comum  # noqa: E402
import fase4b_eegnet as fb  # noqa: E402
import fase5_confirmacao as fc  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from scipy.linalg import eigh, inv, sqrtm  # noqa: E402
from scipy.signal import butter, resample_poly, sosfiltfilt  # noqa: E402
from sklearn.covariance import oas  # noqa: E402
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA  # noqa: E402

W = sys.argv[1]
CEN = [(n, d) for n in (40, 0) for d in (3, 2)]


def res(a):
    r = comum.descrever(np.asarray(a, float))
    return f"{r['media']:.2f} [{r['ic_inf']:.2f}, {r['ic_sup']:.2f}]"


def crus(s, d):
    z = np.load(f"{W}/dados/s{s:02d}_d{d}.npz")
    return z["ep"][z["valida"]].astype(float), z["y"][z["valida"]], str(z["invalida"])


def repetidos():
    """Alguma gravação ou tentativa aparece duas vezes, na mesma pessoa ou em pessoas diferentes?"""
    h, n, desc = {}, 0, []
    for a in sorted(glob.glob(f"{W}/dados/s??_d?.npz")):
        z = np.load(a)
        ep = z["ep"]
        desc.append(np.log(ep[:, :, 500:1000].var(-1) + 1e-9))
        for q in ep:
            for c in q[:2]:
                h.setdefault(hashlib.md5(c.tobytes()).hexdigest(), set()).add(a)
            n += 1
    print(f"tentativas: {n}; recortes idênticos em sessões diferentes: {sum(len(v) > 1 for v in h.values())}")
    # quase cópias: correlação do perfil de log-variância, tentativa a tentativa, entre todas as sessões de 200 tentativas
    P = np.stack([(q - q.mean(0)).ravel() / np.linalg.norm(q - q.mean(0)) for q in desc if len(q) == 200])
    c = np.abs(P @ P.T - np.eye(len(P)))
    print(f"maior correlação entre os perfis de variância de duas sessões diferentes: {c.max():.2f}")


def independente(g):
    """Refaz rede (0 e 40 sem ajuste não; 0 tentativas) e CSP+LDA (0 e 40) dos recortes, com código próprio, uma tentativa por vez."""
    torch.set_num_threads(1)
    S = {}
    f = lambda ep, b: sosfiltfilt(butter(4, b, "bandpass", fs=250, output="sos"), ep, axis=-1)
    for s in range(1, 52):
        for d in (1, 2, 3):
            ep, y, inval = crus(s, d)
            if inval:
                continue
            X = resample_poly(f(ep, [4, 40]), 64, 125, axis=-1)[..., 256:512]
            S[s, d] = X, np.stack([oas(q.T)[0] for q in X]), np.stack([oas(q.T)[0] for q in f(ep, [8, 30])[..., 500:1000]]), y
    br = lambda R: np.real(inv(sqrtm(R)))
    alvos = [s for s in range(1, 52) if (s - 1) % 6 == g]
    dif = dict(rede=0, base=0)
    tot = dict(rede=0, base=0)
    Al = {}
    for k, v in S.items():
        A = br(v[2].mean(0))
        Al[k] = A @ v[2] @ A
    for s in alvos:
        P = np.load(f"{W}/prev/base_s{s:02d}.npz")
        ks = [k for k in S if k[0] != s]
        C, y = np.concatenate([Al[k] for k in ks]), np.concatenate([S[k][3] for k in ks])
        for n in (0, 40):
            if n and (s, 1) not in S:
                continue
            if n:
                Cc, yc = S[s, 1][2][:40], S[s, 1][3][:40]
                R0, n0 = Cc.mean(0), 40
                A, rep = br(R0), round(len(y) / 50 / 40)
                Ct, yt = np.concatenate([C] + [A @ Cc @ A] * rep), np.concatenate([y] + [yc] * rep)
            else:
                Ct, yt, R0, n0 = C, y, np.concatenate([S[k][2] for k in ks]).mean(0), 10
            a, b = Ct[yt == 0].mean(0), Ct[yt == 1].mean(0)
            V = eigh(a, a + b)[1][:, [0, 1, 2, 4, 5, 6]]
            at = lambda C: (lambda v: np.log(v / v.sum(1, keepdims=True)))(np.einsum("ik,nij,jk->nk", V, C, V, optimize=True))
            m = LDA(solver="lsqr", shrinkage="auto").fit(at(Ct), yt)
            for d in (2, 3):
                if (s, d) in S:
                    E = S[s, d][2]
                    Q = np.stack([(lambda A: A @ E[t] @ A)(br((n0 * R0 + E[:t + 1].sum(0)) / (n0 + t + 1))) for t in range(len(E))])
                    dif["base"] += int((m.predict(at(Q)) != P[f"base_{n}_{d}"]).sum())
                    tot["base"] += len(E)
    for sem in range(3):
        z = np.load(f"{W}/prev/rede_g{g}s{sem}.npz")
        assert not set(alvos) & set(z["treino"].tolist() + z["val"].tolist()) and sorted(alvos) == sorted(z["teste"].tolist())
        r = fb.EEGNet(7)
        r.load_state_dict(torch.load(f"{W}/prev/rede_g{g}s{sem}.pt"))
        r.eval()
        R0 = np.concatenate([S[int(s), d][1] for s in z["treino"] for d in (1, 2, 3) if (int(s), d) in S]).mean(0)
        for s in alvos:
            for d in (2, 3):
                if (s, d) in S:
                    X, C = S[s, d][:2]
                    with torch.no_grad():
                        p = [int(r(fb.ten(br((10 * R0 + C[:t + 1].sum(0)) / (11 + t)) @ X[t])[None]).argmax()) for t in range(len(X))]
                    dif["rede"] += int((np.array(p) != z[f"n_{s}_0_{d}"].argmax(1)).sum())
                    tot["rede"] += len(X)
    return dif, tot


def acaso(g):
    """Rótulos embaralhados em treino, validação e calibração, nesta base: 1 semente, 5 épocas."""
    torch.set_num_threads(2)
    v3, D = comum.importar_v3("sem_cache"), fc.carregar(f"{W}/sinais")
    te, tr, va = fc.divisao(sorted(D), g, 0)
    m = np.random.default_rng([8, g]).permutation
    rede, _, _ = fb.treinar_rede(*fc.fontes_alinhadas(D, tr, m), *fc.fontes_alinhadas(D, va, m), g, 5)
    R, r = fc.referencia_fontes(D, tr), []
    for s in te:
        cal, dias = fc.entrada_alvo(D, s)
        cal = None if cal is None else (*cal[:2], m(cal[2]))
        P = {f"eegnet_{k}": z.argmax(1) for k, z in fc.prever_rede(rede, cal, dias, R, 10, s).items()}
        P.update({k: p for k, p in fc.prever_base(v3, D, s, m).items() if k[0] == "b"})
        r.append({k: (p == D[s][int(k[-1])]["y"]).mean() for k, p in P.items()})
    return r


def bandas(g):
    """Redes salvas, sem retreino, 0 tentativas: só o sinal de teste é limitado à faixa; R da faixa inteira (como na Fase 4b)."""
    torch.set_num_threads(1)
    D, B, r = fc.carregar(f"{W}/sinais"), [(4, 40), (8, 30), (8, 13), (13, 30), (4, 8), (30, 40)], []
    for s in [s for s in sorted(D) if (s - 1) % 6 == g and 3 in D[s]]:
        ep, y, _ = crus(s, 3)
        X = {b: resample_poly(sosfiltfilt(butter(4, b, "bandpass", fs=250, output="sos"), ep, axis=-1), 64, 125, axis=-1)[..., 256:512] for b in B}
        lin = {b: [] for b in B}
        for sem in range(3):
            z = np.load(f"{W}/prev/rede_g{g}s{sem}.npz")
            rede = fb.EEGNet(7)
            rede.load_state_dict(torch.load(f"{W}/prev/rede_g{g}s{sem}.pt"))
            Rs = fc.referencias(D[s][3]["C"], fc.referencia_fontes(D, z["treino"].tolist()), n0=10.0)
            for b in B:
                lin[b].append((fb.notas(rede, fb.brancos(X[b], Rs)).argmax(1) == y).mean())
        r.append({f"{b[0]}-{b[1]} Hz": np.mean(v) for b, v in lin.items()})
    return r


def dentro(s):
    """CSP+LDA só da própria pessoa, dentro do dia 3: 5 blocos contíguos, 2 vizinhas fora (como na Fase 3)."""
    v3, D = comum.importar_v3("sem_cache"), fc.carregar(f"{W}/sinais")
    from fase3_perfis import blocos
    r = {}
    if 3 in D[s]:
        ep, y, _ = crus(s, 3)
        for b in ((8, 30), (4, 40)):
            f = sosfiltfilt(butter(4, b, "bandpass", fs=250, output="sos"), ep, axis=-1)[..., 500:1000]
            C = np.stack([oas(q.T)[0] for q in f])
            p = np.empty(len(y), int)
            for tr, te in blocos(len(y), len(y) // 5, 2):
                p[te] = v3.prever(v3.treinar(C[tr], y[tr]), C[te])
            r[f"CSP+LDA próprio, {b[0]}-{b[1]} Hz"] = (p == y).mean()
    return r


if __name__ == "__main__":
    print("AUDITORIA DA FASE 5, depois do resultado (diagnóstico)\n\n1. Gravações repetidas")
    repetidos()
    with get_context("spawn").Pool(4) as p2, get_context("spawn").Pool(2) as p:
        print("\n2. Previsões refeitas por código independente, uma tentativa por vez", flush=True)
        r = p2.map(independente, range(6), chunksize=1)
        for k in ("base", "rede"):
            print(f"  {k}: {sum(d[k] for d, _ in r)} de {sum(t[k] for _, t in r)} previsões diferem", flush=True)
        for nome, pool, f, arg in (("3. Rótulos embaralhados nesta base (1 semente, 5 épocas)", p, acaso, range(6)), ("4. EEGNet, 0 tentativas, dia 3, sinal de teste limitado à faixa", p2, bandas, range(6)),
                                   ("5. Dentro do dia 3, só com dados da própria pessoa (treino com cerca de 156 tentativas)", p2, dentro, None)):
            r = pool.map(f, arg or range(1, 52), chunksize=1)
            t = pd.DataFrame(r if arg is None else sum(r, [])).dropna(how="all")
            print(f"\n{nome}")
            for k in t:
                print(f"  {k}: {res(t[k].dropna())}, {t[k].notna().sum()} pessoas", flush=True)
