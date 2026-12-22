"""
Fase 5, dados. Protocolo: resultados/agente/fase5/protocolo.md. Não calcula acurácia. Precisa de mne (ambiente.txt).

    python experimentos/fase5_dados.py lee    <BRUTO_LEE> <PASTA>                    Lee2019, 7 canais
    python experimentos/fase5_dados.py baixar <METADADOS> <PASTA> [--processos=2]    WBCIC-SHU: baixa, confere, extrai e apaga

<METADADOS>: clone só de metadados do NEMAR nm000348 (git clone sem git-annex), commit d1543c7, versão 1.0.6.
WBCIC-SHU: Yang et al., Scientific Data, 2025, doi:10.1038/s41597-025-04826-y; NEMAR doi:10.82901/nemar.nm000348; CC-BY-4.0.
Saída, fora do repositório: sXX_dD.npz com ep (tentativa, canal, 1500 amostras a 250 Hz; uV), y (1 = mão direita), valida e
invalida (motivo, vazio se a sessão vale). O recorte vai de 2 s antes a 2 s depois da janela de 2 s.
"""
import csv
import glob
import hashlib
import os
import re
import sys
import time
import urllib.request
from multiprocessing import get_context

import numpy as np
from scipy.signal import resample_poly

CANAIS = ["FC3", "FC4", "C3", "Cz", "C4", "CP3", "CP4"]
FS, JANELA, MARGEM = 250, 500, 500                       # amostras a 250 Hz
URL = "https://nemar.s3.us-east-2.amazonaws.com/nm000348/objects/"
COMMIT = "d1543c7"
MAX_INVALIDAS = 0.20


def gravar(arq, ep, y, valida, invalida=""):
    if not invalida and np.mean(~valida) > MAX_INVALIDAS:
        invalida = f"{(~valida).sum()} de {len(valida)} tentativas inválidas"
    np.savez(arq + ".tmp.npz", ep=ep.astype(np.float32), y=y, valida=valida, invalida=invalida, margem=(ep.shape[-1] - JANELA) // 2)
    os.replace(arq + ".tmp.npz", arq)


def recortar(x, inicios, n):
    """Recortes de n amostras; tira a primeira amostra de cada um (o passa-banda já ignora o nível, isto só preserva precisão)."""
    ep = np.stack([x[:, i:i + n] for i in inicios])
    return ep - ep[..., :1]


def lee(bruto, pasta, canais=CANAIS, margem=MARGEM):
    os.makedirs(pasta, exist_ok=True)
    for s in range(1, 55):
        for d in (1, 2):
            z = np.load(f"{bruto}/sujeito_{s:02d}_s{d}.npz")
            nomes = list(z["canais"])
            ep = recortar(z["x"][[nomes.index(c) for c in canais]].astype(float), z["t"] + 125 - margem, JANELA + 2 * margem)   # 0,5 a 2,5 s
            gravar(f"{pasta}/s{s:02d}_d{d}.npz", ep, z["y"], np.isfinite(ep).all((1, 2)) & (np.ptp(ep, axis=2) > 0).all(1))
    print(len(glob.glob(f"{pasta}/s??_d?.npz")), "sessões")


# ------------------------------------------------------------------ WBCIC-SHU
def ler_eventos(arq):
    with open(arq, encoding="utf-8-sig") as f:
        lin = list(csv.DictReader(f, delimiter="\t"))
    am = np.array([int(l["sample"]) for l in lin])
    y = np.array([{"left_hand": 0, "right_hand": 1}[l["trial_type"]] for l in lin])
    assert len(am) and np.diff(am).min() > 6050          # recortes de 6 s sem sobreposição (nos metadados, mínimo de 7,994 s)
    return am, y


def extrair(bdf, am, y):
    """(ep, y, valida, motivo). Pista na amostra `am` a 1000 Hz; janela de 2,0 a 4,0 s; recorte de 0 a 6 s: só a própria tentativa."""
    vazio = np.zeros((0, len(CANAIS), JANELA + 2 * MARGEM)), y[:0], np.zeros(0, bool)
    import mne
    try:
        raw = mne.io.read_raw_bdf(bdf, include=CANAIS, preload=True, verbose="ERROR")
    except Exception as erro:                            # SHA-256 já conferido: o arquivo oficial é ilegível
        return *vazio, f"ilegível: {type(erro).__name__}"
    faltam = [c for c in CANAIS if c not in raw.ch_names]
    if faltam:
        return *vazio, f"sem os canais {faltam}"
    if raw.info["sfreq"] != 1000:
        return *vazio, f"taxa de {raw.info['sfreq']} Hz"
    if raw.n_times < am[-1] + 6000:
        return *vazio, "registro mais curto que o último evento"
    x = raw.get_data(picks=CANAIS) * 1e6
    bruto = np.stack([x[:, i:i + 6000] for i in am])
    valida = np.isfinite(bruto).all((1, 2)) & (np.ptp(bruto, axis=2) > 0).all(1)
    x = resample_poly(np.nan_to_num(x - x[:, :1]), 1, 4, axis=1)                       # FIR de fase zero, alcance de 0,04 s
    return recortar(x, np.round(am / 4).astype(int), JANELA + 2 * MARGEM), y, valida, ""


def baixar_conferindo(url, arq, tamanho, sha, tentativas=5, espera=2):
    for k in range(tentativas):
        try:
            h, n = hashlib.sha256(), 0
            with urllib.request.urlopen(url, timeout=60) as r, open(arq, "wb") as f:
                while bloco := r.read(1 << 22):
                    f.write(bloco)
                    h.update(bloco)
                    n += len(bloco)
            if n == tamanho and h.hexdigest() == sha:
                return
            print(f"{os.path.basename(arq)}: tamanho ou SHA-256 não confere", flush=True)
        except OSError as erro:
            print(f"{os.path.basename(arq)}: {erro!r}", flush=True)
        time.sleep(espera ** (k + 1))
    raise RuntimeError(f"não baixou íntegro em {tentativas} tentativas: {os.path.basename(url)}")


def _sessao(args):
    meta, pasta, s, ses, url, espera = args
    arq = f"{pasta}/s{s:02d}_d{ses + 1}.npz"
    if os.path.exists(arq):
        return
    d = f"{meta}/sub-{s}/ses-{ses}/eeg/sub-{s}_ses-{ses}_task-imagery_run-0_"
    chave = os.path.basename(os.readlink(d + "eeg.bdf"))
    tamanho, sha = re.fullmatch(r"SHA256E-s(\d+)--([0-9a-f]{64})\.bdf", chave).groups()
    tmp = f"{pasta}/tmp_{s:02d}_{ses + 1}.bdf"
    t = time.time()
    try:
        baixar_conferindo(url + chave, tmp, int(tamanho), sha, espera=espera)
        r = extrair(tmp, *ler_eventos(d + "events.tsv"))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    gravar(arq, *r)
    print(f"pessoa {s} dia {ses + 1}: {len(r[1])} tentativas, {(~r[2]).sum()} inválidas {r[3]} — {time.time() - t:.0f} s", flush=True)


def baixar(meta, pasta, processos=2, url=URL, pessoas=range(1, 52), espera=2):
    os.makedirs(pasta, exist_ok=True)
    tarefas = [(meta, pasta, s, ses, url, espera) for s in pessoas for ses in range(3)]
    with get_context("spawn").Pool(processos, maxtasksperchild=4) as pool:
        for _ in pool.imap_unordered(_sessao, tarefas):  # um erro aqui interrompe tudo; o que já foi extraído fica
            pass
    print(len(glob.glob(f"{pasta}/s??_d?.npz")), "sessões prontas de", len(tarefas))


if __name__ == "__main__":
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    if pos[0] == "lee":
        lee(*pos[1:3])
    elif pos[0] == "baixar":
        cabeca = os.popen(f"git -C '{pos[1]}' rev-parse --short=7 HEAD").read().strip()
        assert cabeca == COMMIT, f"metadados no commit {cabeca}, esperado {COMMIT}"
        baixar(pos[1], pos[2], int(opc.get("processos", 2)))
