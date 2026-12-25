"""
Fase 9, dados: Liu2025, três avaliações das mesmas pessoas. Protocolo: resultados/agente/fase9/protocolo.md. Não treina nem mede desempenho.

    python experimentos/fase9_dados.py pre      <SINAIS_DA_FASE_8> <COVS>      primeira avaliação, já usada na Fase 8
    python experimentos/fase9_dados.py baixar   <CLONE_NM000270> <SINAIS>      depois do tratamento e acompanhamento
    python experimentos/fase9_dados.py preparar <SINAIS> <COVS>

Clone só de metadados do NEMAR, commit 51c6000. Tudo é gravado fora do repositório.
"""
import csv
import glob
import os
import re
import sys
from multiprocessing import get_context

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np

from fase5_dados import baixar_conferindo
from fase6_dados import chave
from fase8_dados import BASES, MOTOR, OCCIP, OLHOS, URL, covs, filtrar, inicios

B, FS, ESCALA = BASES["marcha"], 1000, 0.1                # escala em µV, do cabeçalho
SESSOES = ("post", "follow")


def ler_eventos(arq):
    """Início da tarefa: marca 3 (imaginar andar) ou 9 (repouso)."""
    with open(arq, encoding="utf-8-sig") as f:
        e = [(int(l["sample"]), int(l["value"])) for l in csv.DictReader(f, delimiter="\t")]
    e = [(a, int(v == 3)) for a, v in e if v in (3, 9)]
    return np.array([a for a, _ in e]), np.array([y for _, y in e])


def ler_original(arq, nomes):
    """BrainVision: float32, multiplexado, 64 canais -> (canais, amostras) em µV."""
    x = np.fromfile(arq, "<f4").reshape(-1, len(nomes)).T
    f = lambda q: (x[[nomes.index(c) for c in q]] * ESCALA).astype(np.float32)
    return f(MOTOR), f(OCCIP + OLHOS)


def _baixar(a):
    meta, evs, saida = a
    if os.path.exists(saida):
        return
    r = dict(n=len(evs))
    for i, ev in enumerate(evs):
        c = chave(ev.replace("events.tsv", "eeg.eeg"))
        tamanho, sha = re.fullmatch(r"SHA256E-s(\d+)--([0-9a-f]{64})\.eeg", c).groups()
        with open(ev.replace("events.tsv", "channels.tsv"), encoding="utf-8-sig") as f:
            nomes = [l["name"] for l in csv.DictReader(f, delimiter="\t")]
        tmp = f"{saida}.{i}.eeg"
        try:
            baixar_conferindo(URL.format(B["id"]) + c, tmp, int(tamanho), sha)
            r[f"x{i}"], r[f"v{i}"] = ler_original(tmp, nomes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        r[f"am{i}"], r[f"y{i}"] = ler_eventos(ev)
        assert r[f"am{i}"][-1] < r[f"x{i}"].shape[1]
    np.savez(saida + ".tmp.npz", **r)
    os.replace(saida + ".tmp.npz", saida)
    print(f"{os.path.basename(saida)}: {len(evs)} gravações", flush=True)


def baixar(meta, pasta, processos=4):
    assert os.popen(f"git -C '{meta}' rev-parse --short=7 HEAD").read().strip() == B["commit"]
    os.makedirs(pasta, exist_ok=True)
    T = []
    for ses in SESSOES:
        for s in range(1, 28):
            evs = sorted(glob.glob(f"{meta}/sourcedata/sub-{s:02d}/ses-{ses}/eeg/*_events.tsv"), key=lambda f: int(re.search(r"run-(\d+)_", f)[1]))
            if evs:
                T.append((meta, evs, f"{pasta}/{ses}_s{s:02d}.npz"))
    with get_context("spawn").Pool(processos, maxtasksperchild=3) as p:
        for _ in p.imap_unordered(_baixar, T):
            pass


def sinais(x, v):
    """motor: 7 canais; treze: motor + parte de trás, juntos; olhos: 2 derivações em 2 faixas; teta: motor em 4-8 Hz."""
    x, v = np.nan_to_num(x).astype(float), np.nan_to_num(v).astype(float)
    o = np.stack([v[6] - v[7], v[8] - v[9]])
    t = filtrar(np.concatenate([x, v[:6]]), 8, 30, FS)
    return dict(motor=t[:7], treze=t, olhos=np.concatenate([filtrar(o, 0.5, 8, FS), filtrar(o, 8, 30, FS)]), teta=filtrar(x, 4, 8, FS))


def _preparar(a):
    arq, saida = a
    if os.path.exists(saida):
        return
    z, P, base, n = np.load(arq), [], 0, 2 * FS
    for i in range(int(z["n"])):
        x, v, am, y = z[f"x{i}"], z[f"v{i}"], z[f"am{i}"], z[f"y{i}"]
        ok = np.zeros(len(am), bool)
        for j, m in enumerate(am):
            w = np.concatenate([x, v[:6]])[:, max(0, m - 4 * FS):m + 5 * FS]
            ok[j] = m + 5 * FS <= x.shape[1] and np.isfinite(w).all() and (np.ptp(w, 1) > 0).all()
        grade = np.arange(0, x.shape[1] - n + 1, n)
        p, g = dict(y=y, valida=ok, gravacao=np.full(len(y), i), antes=base + am // n), dict(gravacao_grade=np.full(len(grade), i))
        for s, f in sinais(x, v).items():
            p["C_" + s] = np.stack([covs(f, am + round(t * FS), 2.0, FS, B["pula"]) for t in inicios(B)], 1)
            g["G_" + s] = covs(f, grade, 2.0, FS, B["pula"])
        P.append((p, g))
        base += len(grade)
    r = {k: np.concatenate([q[j][k] for q in P]) for j in (0, 1) for k in P[0][j]}
    np.savez(saida + ".tmp.npz", **r)
    os.replace(saida + ".tmp.npz", saida)
    print(f"{os.path.basename(saida)}: {r['valida'].sum()} de {len(r['y'])} válidas", flush=True)


def preparar(pasta, saida, pre=False, processos=4):
    os.makedirs(saida, exist_ok=True)
    T = [(f, f"{saida}/{os.path.basename(f).replace('marcha', 'pre')}") for f in sorted(glob.glob(f"{pasta}/{'marcha' if pre else '[pf]*'}_s??.npz"))]
    with get_context("spawn").Pool(processos) as p:
        p.map(_preparar, T, chunksize=1)


if __name__ == "__main__":
    dict(pre=lambda a, b: preparar(a, b, True), baixar=baixar, preparar=preparar)[sys.argv[1]](*sys.argv[2:4])
