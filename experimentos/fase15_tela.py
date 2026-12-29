"""
Fase 15: o programa de cima/baixo lê a tarefa ou a posição do alvo? Protocolo: resultados/agente/fase15/protocolo.md.

    python experimentos/fase15_tela.py integridade <COVS> <SAIDA>
    python experimentos/fase15_tela.py relatar     <COVS> <SAIDA>       pontuação, uma única vez
"""
import os
import sys

from fase13_confirma import Modelo                       # antes do numpy: fixa 1 thread
from comum import est
import numpy as np
import pandas as pd

from fase6_neutro import auc
from fase8_avc import ic
from fase9_dias import _D, holm, paralelo
from fase15_dados import SESSOES, SINAIS, quartetos_completos

DIREITA, ESQUERDA, ALTO, BAIXO = 1, 2, 3, 4
MINIMO = 3                                              # tentativas de cada alvo para a sessão contar


def carregar(covs):
    B = {}
    for a in sorted(os.listdir(covs)):
        if a.endswith(".npz"):
            with np.load(f"{covs}/{a}") as z:
                B[int(a[1:3])] = {k: {c.split("/")[1]: z[c] for c in z.files if c.startswith(f"{k}/")} for k in SESSOES}
    return B


def notas(d, sinal, janela="tarefa", g=None):
    """Treina em todas as tentativas de cima/baixo da sessão, na janela da tarefa, e dá nota às de quatro alvos em `janela`."""
    ok, u, q = d[f"{sinal}_ok"], d["tarefa"] == 2, d["tarefa"] == 3
    treino = "longa" if janela == "longa" else "tarefa"
    C, y = d[f"{sinal}_{treino}"][u & ok][:, [0, 2]].astype(float), (d["alvo"][u & ok] == ALTO).astype(int)
    m = Modelo("csp", C.reshape(-1, 1, *C.shape[2:]), np.repeat(y if g is None else g.permutation(y), 2))
    n = np.full(len(ok), np.nan)
    n[q & ok] = m.nota(d[f"{sinal}_{janela}"][q & ok][:, :, None].astype(float)).mean(1)
    return n


def medir(n, d, so_primeira=True):
    """As AUCs e o índice de uma sessão. None se faltar tentativa de algum alvo."""
    v = np.isfinite(n) & (d["tarefa"] == 3) & (d["primeira"] if so_primeira else True)
    a = {t: n[v & (d["alvo"] == t)] for t in (1, 2, 3, 4)}
    if min(map(len, a.values())) < MINIMO:
        return None
    r = {f"imagina_{x}": 100 * (a[t] > 0).mean() for x, t in (("alto", ALTO), ("esquerda", ESQUERDA), ("direita", DIREITA), ("baixo", BAIXO))}
    lado = {"": np.concatenate([a[1], a[2]]), "_esq": a[2], "_dir": a[1]}
    r["alto_baixo"] = auc(a[ALTO], a[BAIXO])
    for x, l in lado.items():
        r[f"lados_baixo{x}"], r[f"alto_lados{x}"] = auc(l, a[BAIXO]), auc(a[ALTO], l)
        r[f"indice{x}"] = r[f"lados_baixo{x}"] - r[f"alto_lados{x}"]
    return r


def _avaliar(a):
    s, sinal, janela, so_primeira, sorteio = a
    r = []
    for k, d in _D["a"][0][s].items():
        if quartetos_completos(d) < 0.95:
            continue
        g = None if sorteio is None else np.random.default_rng([sorteio, s, k])
        m = medir(notas(d, sinal, janela, g), d, so_primeira)
        if m:
            r.append(dict(sujeito=s, sessao=k, sinal=sinal, **m))
    return r


def rodar(B, sinais=tuple(SINAIS), janela="tarefa", so_primeira=True, sorteio=None):
    """Média das sessões, por pessoa e sinal."""
    T = pd.DataFrame(sum(paralelo(_avaliar, [(s, x, janela, so_primeira, sorteio) for s in B for x in sinais], B), []))
    return T.groupby(["sinal", "sujeito"]).mean().drop(columns="sessao"), T


def testes(M):
    """[(nome, diferenças por pessoa)] de T1 e T2, e os p de Wilcoxon e de Holm."""
    a, b = M.loc["motor"].indice, M.loc["testa"].indice
    D = [("T1 índice de tarefa, motores", a), ("T2 índice dos motores - índice da testa", (a - b).dropna())]
    ps = [est.wil(d.round(9)) for _, d in D]
    return D, ps, holm(ps)


ic3 = lambda a: "{:.3f} [{:.3f}; {:.3f}]".format(*est.ic(np.asarray(a, float)))


def integridade(covs):
    B = carregar(covs)
    r = ["Só controles. Nenhum resultado principal foi calculado aqui.", ""]
    q = {(s, k): quartetos_completos(d) for s, S in B.items() for k, d in S.items()}
    r.append(f"{len(B)} pessoas; tentativas por sessão {sorted({(int((d['tarefa'] == 2).sum()), int((d['tarefa'] == 3).sum())) for S in B.values() for d in S.values()})}")
    r.append(f"quartetos completos: média {100 * np.mean(list(q.values())):.1f}%; sessões fora: {[c for c, v in q.items() if v < 0.95] or 'nenhuma'}")
    r.append("tentativas com eletrodo parado: " + "; ".join(f"{x} {sum(int((~d[f'{x}_ok']).sum()) for S in B.values() for d in S.values())}" for x in SINAIS))
    n = [((d["alvo"][d["primeira"] & (d["tarefa"] == 3)])) for S in B.values() for d in S.values()]
    c = np.bincount(np.concatenate(n), minlength=5)[1:]
    r.append(f"primeira do quarteto: {c.sum()} tentativas; direita, esquerda, alto, baixo {(100 * c / c.sum()).round(1).tolist()}%")
    D, ps, h = testes(rodar(B, ("motor", "testa"), "antes")[0])
    for (nome, d), p, x in zip(D, ps, h):
        r.append(f"antes do alvo, {nome}: {len(d)} pessoas, {ic3(d)}, p {p:.3f}, Holm {x:.3f}")
    m = np.mean([rodar(B, ("motor", "testa"), sorteio=k)[0].groupby("sinal").indice.mean() for k in range(1, 6)], 0)
    r.append(f"rótulos de treino embaralhados, 5 sorteios, índice: motores {m[0]:.3f}, testa {m[1]:.3f}")
    para = min(h) < 0.05 or np.abs(m).max() > 0.03
    r.append(f"\nintegridade: {'PARA' if para else 'SEGUE'}")
    return "\n".join(r) + "\n", para


def relatorio(covs):
    B = carregar(covs)
    M, T = rodar(B)
    D, ps, h = testes(M)
    r = [f"TESTES PRINCIPAIS, {len(D[0][1])} pessoas, sessões {', '.join(map(str, SESSOES))}, primeira de cada quarteto (Holm, m = 2)"]
    for (nome, d), p, x in zip(D, ps, h):
        r.append(f"  {nome}: {ic3(d)}; dp {d.std():.3f}; positivo em {(d > 0).sum()}, negativo em {(d < 0).sum()}; p {p:.4g}, Holm {x:.4g}")
    c = M.loc["motor"].alto_baixo
    r.append(f"  condição, alto x baixo nos motores: {ic3(c)} -> {'há sinal' if c.mean() >= 0.55 else 'NÃO HÁ SINAL SUFICIENTE para responder'}")
    pos = [d.mean() > 0 and x < 0.05 for (_, d), x in zip(D, h)]
    t1 = D[0][1].mean()
    leitura = ("SEM SINAL PARA RESPONDER" if c.mean() < 0.55 else "MAIS A TAREFA QUE A POSIÇÃO VERTICAL" if all(pos) else "INCONCLUSIVO: só T1 positivo" if pos[0]
               else "OS LADOS PARECEM DESCANSO" if t1 < 0 and h[0] < 0.05 else "INCONCLUSIVO: T1 sem significância")
    r += [f"  leitura fixada no protocolo: {leitura}", "", "SECUNDÁRIOS (descritivos, sem correção)"]
    nomes = {"motor": "motores", "testa": "testa, 0,5-8 Hz", "tras": "parte de trás"}

    def bloco(M):
        return [f"    {nomes[s]:16s} alto x baixo {ic3(q.alto_baixo)}; lados x baixo {ic3(q.lados_baixo)}; alto x lados {ic3(q.alto_lados)}; índice {ic3(q.indice)}, p {est.wil(q.indice.round(9)):.3g}"
                for s, q in ((s, M.loc[s]) for s in SINAIS)]

    r += ["  AUCs, primeira de cada quarteto:", *bloco(M)]
    r.append("  índice por lado: " + "; ".join(f"{nomes[s]}, esquerda {ic3(M.loc[s].indice_esq)}, direita {ic3(M.loc[s].indice_dir)}" for s in SINAIS))
    r.append("  classificadas como 'imaginando', %:")
    r += [f"    {nomes[s]:16s} " + "; ".join(f"{x} {ic(M.loc[s][f'imagina_{x}'])}" for x in ("alto", "esquerda", "direita", "baixo")) for s in SINAIS]
    r += ["  todas as tentativas:", *bloco(rodar(B, so_primeira=False)[0]), "  janelas de 2 s, com cursor:", *bloco(rodar(B, janela="longa")[0])]
    return "\n".join(r) + "\n", M


if __name__ == "__main__":
    covs, saida = sys.argv[2:4]
    if sys.argv[1] == "integridade":
        texto, para = integridade(covs)
        with open(f"{saida}/integridade.txt", "w", encoding="utf-8") as f:
            f.write(texto)
        print(texto)
        sys.exit(int(para))
    assert sys.argv[1] == "relatar" and not os.path.exists(f"{saida}/numeros.txt"), "já pontuado: a rodada é única"
    with open(f"{saida}/integridade.txt", encoding="utf-8") as f:
        assert "integridade: SEGUE" in f.read()
    texto, M = relatorio(covs)
    with open(f"{saida}/numeros.txt", "w", encoding="utf-8") as f:
        f.write(texto)
    M.round(5).reset_index().to_csv(f"{saida}/por_pessoa.csv", index=False)
    print(texto)
