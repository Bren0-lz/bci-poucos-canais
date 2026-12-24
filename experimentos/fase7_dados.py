"""
Fase 7, dados. Protocolo: resultados/agente/fase7/protocolo.md. Não mede desempenho. Precisa de mne (ambiente.txt).

    python experimentos/fase7_dados.py lee      <METADADOS_nm000273> <SINAIS> 1|2         dia 2 só depois do congelamento
    python experimentos/fase7_dados.py kalunga  <METADADOS_nm000123> <SINAIS> 1|1-12      idem, exceto a pessoa 1 (só leitura)
    python experimentos/fase7_dados.py preparar <SINAIS> <NOTAS> lee1|lee2|kalunga        correlações por janela e luz

Metadados: clones sem git-annex, commits fd9760e e aad54c3. Lee et al., GigaScience, 2019, doi:10.1093/gigascience/giz002;
Kalunga et al., Neurocomputing, 2016, doi:10.1016/j.neucom.2016.01.007; CC-BY-4.0. Tudo é gravado fora do repositório.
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
from fase6_dados import chave, dias

URL = "https://nemar.s3.us-east-2.amazonaws.com/{}/objects/"
CANAIS = ["O1", "Oz", "O2", "PO3", "POz", "PO4", "Fp1", "Fp2"]
MONTAGENS = dict(seis=[0, 1, 2, 3, 4, 5], tres=[0, 1, 2], testa=[6, 7])
LEE = dict(id="nm000273", commit="fd9760e", fs=1000, pula=4, luzes=[5.45, 6.67, 8.57, 12.0],
           tentativa=np.arange(9) * 0.25, intervalo=4.5 + np.arange(15) * 0.25)       # início das janelas, em s após a marca
KAL = dict(id="nm000123", commit="aad54c3", fs=256, pula=1, luzes=[13.0, 17.0, 21.0], tentativa=2 + np.arange(9) * 0.25, intervalo=None)


def eventos(arq, base):
    """(amostra, luz); luz = -1 no repouso."""
    nomes = {str(f): i for i, f in enumerate(base["luzes"])} | {f"{f:g}": i for i, f in enumerate(base["luzes"])} | {"rest": -1}
    with open(arq, encoding="utf-8-sig") as f:
        lin = list(csv.DictReader(f, delimiter="\t"))
    am, y = np.array([int(l["sample"]) for l in lin]), np.array([nomes[l["trial_type"]] for l in lin])
    assert (np.diff(am) > 0).all() and all(abs(float(l["onset"]) * base["fs"] - a) < 1.5 for l, a in zip(lin, am))
    return am, y


def _baixar(args):
    evs, saida, base = args
    if os.path.exists(saida):
        return
    import mne
    t, r = time.time(), dict(n=len(evs))
    for i, ev in enumerate(evs):
        bruto = glob.glob(ev.replace("events.tsv", "eeg.*").replace("eeg.*", "eeg.[es][de][ft]"))[0]
        c = chave(bruto)
        tamanho, sha, ext = re.fullmatch(r"SHA256E-s(\d+)--([0-9a-f]{64})(\.\w+)", c).groups()
        tmp = f"{saida}.{i}{ext}"
        try:
            baixar_conferindo(URL.format(base["id"]) + c, tmp, int(tamanho), sha)
            if ext == ".edf":
                raw = mne.io.read_raw_edf(tmp, include=CANAIS, preload=True, verbose="ERROR")
            else:
                raw = mne.io.read_raw_eeglab(tmp, preload=True, verbose="ERROR")
            usar = [c for c in CANAIS if c in raw.ch_names]
            assert raw.info["sfreq"] == base["fs"] and usar == CANAIS[:8 if base is LEE or base["id"] == LEE["id"] else 6], (ev, raw.ch_names)
            x = raw.get_data(picks=usar) * 1e6
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        am, y = eventos(ev, base)
        assert am[-1] < x.shape[1]
        r.update({f"x{i}": x.astype(np.float32), f"am{i}": am, f"y{i}": y})
    np.savez(saida + ".tmp.npz", **r)
    os.replace(saida + ".tmp.npz", saida)
    print(f"{os.path.basename(saida)}: {len(evs)} gravação(ões), {time.time() - t:.0f} s", flush=True)


def conferir_commit(meta, base):
    c = os.popen(f"git -C '{meta}' rev-parse --short=7 HEAD").read().strip()
    assert c == base["commit"], f"metadados no commit {c}, esperado {base['commit']}"


def baixar(meta, pasta, base, quais, processos=4):
    os.makedirs(pasta, exist_ok=True)
    conferir_commit(meta, base)
    if base is LEE:
        tarefas = [(glob.glob(f"{meta}/sub-{s}/ses-{d - 1}/eeg/*_events.tsv"), f"{pasta}/lee_s{s:02d}_d{d}.npz", base) for d in quais for s in range(1, 55)]
        assert all(len(t[0]) == 1 for t in tarefas)
    else:
        tarefas = [(sorted(glob.glob(f"{meta}/sub-{s}/ses-0/eeg/*_events.tsv")), f"{pasta}/kal_s{s:02d}.npz", base) for s in quais]
    with get_context("spawn").Pool(processos, maxtasksperchild=2) as p:
        for _ in p.imap_unordered(_baixar, tarefas):
            pass


# ------------------------------------------------------------------ sinal -> correlações
def filtrar(x, fs):
    """3 a 45 Hz, só de ida: a saída no instante t depende apenas de amostras até t."""
    sos = butter(4, (3, 45), "bandpass", fs=fs, output="sos")
    x = np.asarray(x, float)
    return sosfilt(sos, x, axis=-1, zi=sosfilt_zi(sos)[:, None] * x[None, :, :1])[0]


def referencia(f, fs, n):
    """Base ortonormal de seno e cosseno de f e 2f, sem a média."""
    t = np.arange(n) / fs
    Y = np.stack([g(2 * np.pi * h * f * t) for h in (1, 2) for g in (np.sin, np.cos)])
    return np.linalg.qr((Y - Y.mean(1, keepdims=True)).T)[0]


def cca(W, luzes, fs):
    """Maior correlação canônica de cada janela com cada luz. W: (janelas, canais, amostras) -> (janelas, luzes)."""
    W = W - W.mean(-1, keepdims=True)
    Q = np.linalg.qr(W.swapaxes(-1, -2))[0]
    return np.stack([np.linalg.svd(Q.swapaxes(-1, -2) @ referencia(f, fs, W.shape[-1]), compute_uv=False)[:, 0] for f in luzes], 1).clip(0, 1 - 1e-9)


def correlacoes(x, am, inicios, base, canais):
    """(tentativa, janela, luz); NaN quando a janela sai do registro. x: sinal filtrado na taxa original."""
    n, k = 2 * base["fs"], base["pula"]
    ini = am[:, None] + np.round(np.asarray(inicios) * base["fs"]).astype(int)
    r = np.full((*ini.shape, len(base["luzes"])), np.nan)
    ok = (ini >= 0) & (ini + n <= x.shape[1])
    r[ok] = cca(np.stack([x[canais, i:i + n:k] for i in ini[ok]]), base["luzes"], base["fs"] / k)
    return r


def _preparar(args):
    arq, saida, base = args
    if os.path.exists(saida):
        return
    z, r = np.load(arq), {}
    partes = []
    for i in range(int(z["n"])):
        x, am, y = z[f"x{i}"], z[f"am{i}"], z[f"y{i}"]
        a, b = (0, 4) if base["intervalo"] is not None else (2, 6)
        val = np.zeros(len(am), bool)
        for j, m in enumerate(am):
            w = x[:6, m + a * base["fs"]:m + b * base["fs"]]
            val[j] = w.shape[1] == (b - a) * base["fs"] and np.isfinite(w).all() and (np.ptp(w, 1) > 0).all()
        f = filtrar(np.nan_to_num(x), base["fs"])
        p = dict(y=y, valida=val, gravacao=np.full(len(y), i))
        prox = np.r_[am[1:], x.shape[1]] - am
        for nome, canais in MONTAGENS.items():
            if max(canais) >= len(x):
                continue
            p["T_" + nome] = correlacoes(f, am, base["tentativa"], base, canais)
            if base["intervalo"] is not None:
                p["I_" + nome] = correlacoes(f, am, base["intervalo"], base, canais)
        if base["intervalo"] is not None:
            p["livre"] = (prox >= 10 * base["fs"]) & np.isfinite(p["I_seis"]).all((1, 2))
        partes.append(p)
    r = {k: np.concatenate([p[k] for p in partes]) for k in partes[0]}
    np.savez(saida + ".tmp.npz", **r)
    os.replace(saida + ".tmp.npz", saida)
    print(f"{os.path.basename(saida)}: {r['valida'].sum()} de {len(r['y'])} válidas", flush=True)


def preparar(sinais, notas, quais, processos=4):
    os.makedirs(notas, exist_ok=True)
    padrao, base = dict(lee1=("lee_s??_d1.npz", LEE), lee2=("lee_s??_d2.npz", LEE), kalunga=("kal_s??.npz", KAL))[quais]
    tarefas = [(f, f"{notas}/{os.path.basename(f)}", base) for f in sorted(glob.glob(f"{sinais}/{padrao}"))]
    with get_context("spawn").Pool(processos) as p:
        p.map(_preparar, tarefas, chunksize=1)


if __name__ == "__main__":
    if sys.argv[1] == "preparar":
        preparar(*sys.argv[2:5])
    else:
        baixar(sys.argv[2], sys.argv[3], dict(lee=LEE, kalunga=KAL)[sys.argv[1]], dias(sys.argv[4]))
