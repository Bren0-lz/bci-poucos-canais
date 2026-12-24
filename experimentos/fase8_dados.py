"""
Fase 8, dados de pacientes depois do AVC. Protocolo: resultados/agente/fase8/protocolo.md. Não treina nem mede desempenho.

    python experimentos/fase8_dados.py baixar   <PASTA_COM_OS_CLONES> <SINAIS> marcha|mao|hefmi
    python experimentos/fase8_dados.py preparar <SINAIS> <COVS> marcha|mao|hefmi

Clones só de metadados do NEMAR: nm000270, nm000158 e nm000347. Precisa de mne (ambiente.txt). Tudo é gravado fora do repositório.
"""
import csv
import glob
import os
import re
import sys
import time
from multiprocessing import get_context

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi

from fase5_dados import baixar_conferindo
from fase6_dados import chave, oas

URL = "https://nemar.s3.us-east-2.amazonaws.com/{}/objects/"
MOTOR = ["FC3", "FC4", "C3", "Cz", "C4", "CP3", "CP4"]
OCCIP, OLHOS = ["O1", "Oz", "O2", "PO3", "POz", "PO4"], ["HEOR", "HEOL", "VEOU", "VEOL"]
CENTRAIS = [p + s for p, ss in (("F", "z123456"), ("FC", "z123456"), ("C", "z123456"), ("CP", "123456"), ("P", "z3456"), ("PO", "z3456")) for s in ss]
BASES = dict(                                            # tarefa: duração em s; antes: início da janela anterior à pista
    marcha=dict(id="nm000270", commit="51c6000", fs=1000, pula=4, classes={"rest": 0, "gait_imagery": 1}, motor=MOTOR, tarefa=5.0, antes=-3.25, valida=(-4.0, 5.0)),
    mao=dict(id="nm000158", commit="23e80bd", fs=500, pula=2, classes={"left_hand": 0, "right_hand": 1}, motor=MOTOR, tarefa=4.0, antes=-4.25, valida=(0.0, 4.0)),
    hefmi=dict(id="nm000347", commit="902dc7f", fs=256, pula=1, classes={"left_hand": 0, "right_hand": 1}, motor=["FC5", "FC6", "C3", "Cz", "C4", "CP5", "CP6"],
               tarefa=10.0, antes=-4.25, valida=(-4.0, 10.0)))
PASSOS = np.arange(0, 3.01, 0.25)                        # inícios de janela depois do começo da tarefa


def inicios(b):
    """Início das janelas, em s. A primeira é a anterior à pista."""
    return np.r_[b["antes"], PASSOS]


def ler_eventos(arq, b):
    with open(arq, encoding="utf-8-sig") as f:
        lin = list(csv.DictReader(f, delimiter="\t"))
    am, y = np.array([int(l["sample"]) for l in lin]), np.array([b["classes"][l["trial_type"]] for l in lin])
    assert (np.diff(am) > 0).all() and all(abs(float(l["onset"]) * b["fs"] - a) < 1.5 for l, a in zip(lin, am))
    return am, y


def gravacoes(meta, b):
    """{pessoa: [eventos.tsv em ordem]}"""
    r = {}
    for f in glob.glob(f"{meta}/{b['id']}/sub-*/ses-*/eeg/*_events.tsv"):
        s, ses, run = re.search(r"sub-(\d+)_ses-(\w+?)_.*run-(\d+)_", os.path.basename(f)).groups()
        r.setdefault(int(s), []).append(((ses, int(run)), f))
    return {s: [f for _, f in sorted(v)] for s, v in sorted(r.items())}


def filtrar(x, lo, hi, fs):
    """Só de ida: a saída no instante t depende apenas de amostras até t."""
    sos = butter(4, (lo, hi), "bandpass", fs=fs, output="sos")
    x = np.asarray(x, float)
    return sosfilt(sos, x, axis=-1, zi=sosfilt_zi(sos)[:, None] * x[None, :, :1])[0]


def covs(x, ini, dur, fs, pula):
    """Covariância de cada janela; NaN quando ela sai do registro."""
    n, ini = round(dur * fs), np.asarray(ini)
    C, ok = np.full((len(ini), len(x), len(x)), np.nan), (ini >= 0) & (ini + n <= x.shape[1])
    for q in np.array_split(np.flatnonzero(ok), max(1, ok.sum() // 400)):
        if len(q):
            C[q] = oas(np.stack([x[:, i:i + n:pula] for i in ini[q]]))
    return C


def _baixar(a):
    b, evs, saida = a
    if os.path.exists(saida):
        return
    import mne
    t, r = time.time(), dict(n=len(evs))
    for i, ev in enumerate(evs):
        c = chave(ev.replace("events.tsv", "eeg.bdf"))
        tamanho, sha = re.fullmatch(r"SHA256E-s(\d+)--([0-9a-f]{64})\.bdf", c).groups()
        tmp = f"{saida}.{i}.bdf"
        try:
            baixar_conferindo(URL.format(b["id"]) + c, tmp, int(tamanho), sha)
            raw = mne.io.read_raw_bdf(tmp, preload=True, verbose="ERROR")
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        assert raw.info["sfreq"] == b["fs"], raw.info["sfreq"]
        am, y = ler_eventos(ev, b)
        assert am[-1] < raw.n_times
        r.update({f"x{i}": (raw.get_data(picks=b["motor"]) * 1e6).astype(np.float32), f"am{i}": am, f"y{i}": y})
        if b is BASES["marcha"] or b["id"] == "nm000270":
            r[f"v{i}"] = (raw.get_data(picks=OCCIP + OLHOS) * 1e6).astype(np.float32)
            f = filtrar(raw.get_data(picks=CENTRAIS) * 1e6, 8, 30, b["fs"])          # auditoria: duas metades de 2,5 s
            r[f"m{i}"] = np.stack([covs(f, am + round(k * b["fs"]), 2.5, b["fs"], b["pula"]) for k in (0, 2.5)], 1)
    np.savez(saida + ".tmp.npz", **r)
    os.replace(saida + ".tmp.npz", saida)
    print(f"{os.path.basename(saida)}: {len(evs)} gravação(ões), {time.time() - t:.0f} s", flush=True)


def baixar(meta, pasta, nome, processos=4):
    b = BASES[nome]
    c = os.popen(f"git -C '{meta}/{b['id']}' rev-parse --short=7 HEAD").read().strip()
    assert c == b["commit"], f"metadados no commit {c}, esperado {b['commit']}"
    os.makedirs(pasta, exist_ok=True)
    with get_context("spawn").Pool(processos, maxtasksperchild=3) as p:
        for _ in p.imap_unordered(_baixar, [(b, v, f"{pasta}/{nome}_s{s:02d}.npz") for s, v in gravacoes(meta, b).items()]):
            pass


def sinais(z, i, b):
    """{nome: sinal filtrado da gravação i}"""
    x, fs = np.nan_to_num(z[f"x{i}"]).astype(float), b["fs"]
    r = dict(motor=filtrar(x, 8, 30, fs))
    if f"v{i}" in z:
        v = np.nan_to_num(z[f"v{i}"]).astype(float)
        olho = np.stack([v[6] - v[7], v[8] - v[9]])
        r["visual"] = np.concatenate([filtrar(v[:6], 8, 30, fs), filtrar(olho, 0.5, 8, fs), filtrar(olho, 8, 30, fs)])
        r["teta"] = filtrar(x, 4, 8, fs)
    return r


def _preparar(a):
    arq, saida, nome = a
    if os.path.exists(saida):
        return
    z, b, P, base = np.load(arq), BASES[nome], [], 0
    fs, n = b["fs"], 2 * b["fs"]
    for i in range(int(z["n"])):
        x, am, y = z[f"x{i}"], z[f"am{i}"], z[f"y{i}"]
        grade = np.arange(0, x.shape[1] - n + 1, n)
        ok = np.zeros(len(am), bool)
        for j, m in enumerate(am):
            w = x[:, max(0, m + round(b["valida"][0] * fs)):m + round(b["valida"][1] * fs)]
            ok[j] = m + round(b["valida"][1] * fs) <= x.shape[1] and np.isfinite(w).all() and (np.ptp(w, 1) > 0).all()
        p = dict(y=y, valida=ok, gravacao=np.full(len(y), i), antes=base + am // n)       # janelas da grade já encerradas no início da tarefa
        g = dict(gravacao_grade=np.full(len(grade), i))
        for s, f in sinais(z, i, b).items():
            C = np.stack([covs(f, am + round(t * fs), 2.0, fs, b["pula"]) for t in inicios(b)], 1)
            p["C_" + s], g["G_" + s] = C, covs(f, grade, 2.0, fs, b["pula"])
        if f"m{i}" in z:
            p["metades"] = z[f"m{i}"]
        P.append((p, g))
        base += len(grade)
    r = {k: np.concatenate([q[j][k] for q in P]) for j in (0, 1) for k in P[0][j]}
    np.savez(saida + ".tmp.npz", **r)
    os.replace(saida + ".tmp.npz", saida)
    print(f"{os.path.basename(saida)}: {r['valida'].sum()} de {len(r['y'])} válidas", flush=True)


def preparar(sinais_, saida, nome, processos=4):
    os.makedirs(saida, exist_ok=True)
    with get_context("spawn").Pool(processos) as p:
        p.map(_preparar, [(f, f"{saida}/{os.path.basename(f)}", nome) for f in sorted(glob.glob(f"{sinais_}/{nome}_s??.npz"))], chunksize=1)


if __name__ == "__main__":
    dict(baixar=baixar, preparar=preparar)[sys.argv[1]](*sys.argv[2:5])
