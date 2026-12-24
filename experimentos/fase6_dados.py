"""
Fase 6, dados. Protocolo: resultados/agente/fase6/protocolo.md. Não treina nem mede desempenho. Precisa de mne (ambiente.txt).

    python experimentos/fase6_dados.py baixar   <METADADOS> <PASTA> 1        dia 1 de todos
    python experimentos/fase6_dados.py baixar   <METADADOS> <PASTA> 2-7      só depois do congelamento
    python experimentos/fase6_dados.py preparar <PASTA> <COVS> 1 | 2-7       filtro causal e covariâncias

<METADADOS>: clone só de metadados do NEMAR nm000237 (sem git-annex), commit 6d13c4e, versão 1.1.0.
Zhou2020: Zhou et al., Front. Hum. Neurosci., 2021, doi:10.3389/fnhum.2021.701091; NEMAR doi:10.82901/nemar.nm000237; CC-BY-4.0.
Tudo é gravado fora do repositório.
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

CANAIS = ["FC3", "FC4", "C3", "Cz", "C4", "CP3", "CPz", "CP4"]
OLHOS = ["hEOG", "vEOG"]
FS, JANELA, PASSO = 500, 1000, 125                       # 2 s e 0,25 s
CLASSES = {"left_hand": 0, "right_hand": 1, "rest": 2, "feet": 3}
INICIOS = np.r_[np.arange(-1000, 1501, PASSO), np.arange(2500, 3501, PASSO)]     # -2 a +3 s; +5 a +7 s (intervalo)
SINAIS = ["eeg", "sem_olhos", "teta", "olhos"]
N_CALIB, SEPARACAO, FIM_INTERVALO = 40, 3000, 4450       # 40 tentativas de mão; 6 s; próxima pista a pelo menos 8,9 s
URL, COMMIT = "https://nemar.s3.us-east-2.amazonaws.com/nm000237/objects/", "6d13c4e"


def dias(texto):
    a, _, b = texto.partition("-")
    return range(int(a), int(b or a) + 1)


def chave(arq):
    """Chave do git-annex: o ponteiro é um link simbólico ou um arquivo de texto."""
    if os.path.islink(arq):
        return os.path.basename(os.readlink(arq))
    with open(arq) as f:
        return os.path.basename(f.readline().strip())


def gravacoes(meta, s, dia):
    """Gravações do dia, na ordem numérica: [(caminho dos eventos, chave do arquivo)]."""
    fs = glob.glob(f"{meta}/sub-{s}/ses-{dia - 1}/eeg/*_events.tsv")
    fs.sort(key=lambda f: int(re.search(r"run-(\d+)_", f)[1]))
    return [(f, chave(f.replace("events.tsv", "eeg.bdf"))) for f in fs]


def ler_eventos(arq):
    with open(arq, encoding="utf-8-sig") as f:
        lin = list(csv.DictReader(f, delimiter="\t"))
    am, y = np.array([int(l["sample"]) for l in lin]), np.array([CLASSES[l["trial_type"]] for l in lin])
    assert (np.diff(am) > 0).all() and all(abs(float(l["onset"]) * FS - a) < 1 for l, a in zip(lin, am))
    return am, y


def _dia(args):
    meta, pasta, s, dia = args
    arq = f"{pasta}/s{s:02d}_d{dia}.npz"
    if os.path.exists(arq):
        return
    import mne
    t, xs, evs = time.time(), [], []
    for i, (ev, chave) in enumerate(gravacoes(meta, s, dia)):
        tamanho, sha = re.fullmatch(r"SHA256E-s(\d+)--([0-9a-f]{64})\.bdf", chave).groups()
        tmp = f"{pasta}/tmp_{s:02d}_{dia}_{i}.bdf"
        try:
            baixar_conferindo(URL + chave, tmp, int(tamanho), sha)
            raw = mne.io.read_raw_bdf(tmp, include=CANAIS + OLHOS, preload=True, verbose="ERROR")
            assert raw.info["sfreq"] == FS and set(raw.ch_names) == set(CANAIS + OLHOS), (s, dia, i, raw.ch_names)
            x = raw.get_data(picks=CANAIS + OLHOS) * 1e6
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        am, y = ler_eventos(ev)
        assert am[-1] < x.shape[1]
        xs.append(x.astype(np.float32))
        evs.append(np.c_[np.full(len(am), i), am, y])
    np.savez(arq + ".tmp.npz", eventos=np.concatenate(evs), n=len(xs), **{f"x{i}": x for i, x in enumerate(xs)})
    os.replace(arq + ".tmp.npz", arq)
    print(f"pessoa {s} dia {dia}: {len(xs)} gravações, {sum(map(len, evs))} tentativas, {time.time() - t:.0f} s", flush=True)


def baixar(meta, pasta, quais, processos=4):
    os.makedirs(pasta, exist_ok=True)
    tarefas = [(meta, pasta, s, d) for d in quais for s in range(1, 21) if gravacoes(meta, s, d)]
    with get_context("spawn").Pool(processos, maxtasksperchild=2) as p:
        for _ in p.imap_unordered(_dia, tarefas):
            pass
    print("prontos:", sum(os.path.exists(f"{pasta}/s{s:02d}_d{d}.npz") for _, _, s, d in tarefas), "de", len(tarefas))


# ------------------------------------------------------------------ sinal -> covariâncias
def filtrar(x, lo, hi):
    """Só de ida: a saída no instante t depende apenas de amostras até t."""
    sos = butter(4, (lo, hi), "bandpass", fs=FS, output="sos")
    x = np.asarray(x, float)
    return sosfilt(sos, x, axis=-1, zi=sosfilt_zi(sos)[:, None] * x[None, :, :1])[0]


def oas(w):
    """OAS (Chen et al., 2010) em lote: (n, canais, amostras) -> (n, canais, canais). Igual ao scikit-learn."""
    w = w - w.mean(-1, keepdims=True)
    n, p = w.shape[-1], w.shape[-2]
    S = w @ w.swapaxes(-1, -2) / n
    mu, a = np.trace(S, axis1=-2, axis2=-1) / p, (S ** 2).mean((-1, -2))
    den = (n + 1.0) * (a - mu ** 2 / p)
    k = np.minimum(1.0, np.divide(a + mu ** 2, den, out=np.ones_like(den), where=den > 0))[:, None, None]
    return (1 - k) * S + k * mu[:, None, None] * np.eye(p)


def janelas(x, ini):
    """Janelas de 2 s, uma amostra a cada duas."""
    return np.stack([x[:, i:i + JANELA:2] for i in ini])


def covs(x, ini):
    """Covariância de cada início; NaN quando a janela sai do registro."""
    ini = np.asarray(ini)
    C, ok = np.full((len(ini), len(x), len(x)), np.nan), (ini >= 0) & (ini + JANELA <= x.shape[1])
    for b in np.array_split(np.flatnonzero(ok), max(1, ok.sum() // 500)):
        if len(b):
            C[b] = oas(janelas(x, ini[b]))
    return C


def fim_calibracao(ev):
    """Índice da tentativa seguinte à 40ª de mão."""
    return np.flatnonzero(np.cumsum(ev[:, 2] < 2) == N_CALIB)[0] + 1


def validar(ev, xs):
    """(tentativa vale, intervalo seguinte vale)."""
    ok, livre = np.zeros(len(ev), bool), np.zeros(len(ev), bool)
    for j, (r, a, _) in enumerate(ev):
        n = xs[r].shape[1]
        antes = a - ev[j - 1, 1] if j and ev[j - 1, 0] == r else 10 ** 9
        depois = ev[j + 1, 1] - a if j + 1 < len(ev) and ev[j + 1, 0] == r else n - a
        w = xs[r][:len(CANAIS), max(a - 1000, 0):a + 2500]
        ok[j] = a >= 1000 and a + 2500 <= n and antes >= SEPARACAO and depois >= min(SEPARACAO, n - a) and np.isfinite(w).all() and (np.ptp(w, 1) > 0).all()
        livre[j] = ok[j] and depois >= FIM_INTERVALO and a + 4500 <= n
    return ok, livre


def montar(xs, sinal, coef=None):
    """Sinal filtrado de cada gravação."""
    e, o = slice(0, len(CANAIS)), slice(len(CANAIS), None)
    xs = [np.nan_to_num(x) for x in xs]
    if sinal == "olhos":
        return [np.concatenate([filtrar(x[o], 0.5, 8), filtrar(x[o], 8, 30)]) for x in xs]
    faixa = (4, 8) if sinal == "teta" else (8, 30)
    f = [filtrar(x[e], *faixa) for x in xs]
    if sinal == "sem_olhos":
        f = [a - coef @ filtrar(x[o], *faixa) for a, x in zip(f, xs)]
    return f


def coeficientes(xs, ev):
    """Regressão do EEG no EOG, 8-30 Hz, de -2 a +5 s em torno das pistas da calibração (Emenda 2)."""
    ev, X, Y = ev[:fim_calibracao(ev)], [], []
    for r in np.unique(ev[:, 0]):
        q = np.zeros(xs[r].shape[1], bool)
        for a in ev[ev[:, 0] == r, 1]:
            q[max(a - 1000, 0):a + 2500] = True
        x = np.nan_to_num(xs[r])
        X.append(filtrar(x[len(CANAIS):], 8, 30)[:, q])
        Y.append(filtrar(x[:len(CANAIS)], 8, 30)[:, q])
    X, Y = np.concatenate(X, 1), np.concatenate(Y, 1)
    return np.linalg.lstsq(X.T, Y.T, rcond=None)[0].T


def _preparar(args):
    pasta, saida, s, d = args
    arq = f"{saida}/s{s:02d}_d{d}.npz"
    if os.path.exists(arq):
        return
    z = np.load(f"{pasta}/s{s:02d}_d{d}.npz")
    ev, xs = z["eventos"], [z[f"x{i}"] for i in range(int(z["n"]))]
    if d == 1:
        coef = coeficientes(xs, ev)
    else:
        coef = np.load(f"{saida}/s{s:02d}_d1.npz")["coef"]
    ok, livre = validar(ev, xs)
    grade = [np.arange(0, x.shape[1] - JANELA + 1, JANELA) for x in xs]
    base = np.cumsum([0] + [len(g) for g in grade])
    r = dict(y=ev[:, 2], valida=ok, livre=livre, coef=coef, antes=base[ev[:, 0]] + ev[:, 1] // JANELA)   # janelas da grade já encerradas na pista
    for sinal in SINAIS:
        f = montar(xs, sinal, coef)
        r["C_" + sinal] = np.stack([covs(f[g], a + INICIOS) for g, a, _ in ev])
        r["G_" + sinal] = np.concatenate([covs(x, g) for x, g in zip(f, grade)])
    if d == 1:
        c = fim_calibracao(ev)
        r.update(calib=c, grade_calib=base[ev[c - 1, 0]] + (ev[c - 1, 1] + 2500) // JANELA)
    np.savez(arq + ".tmp.npz", **r)
    os.replace(arq + ".tmp.npz", arq)
    print(f"pessoa {s} dia {d}: {ok.sum()} de {len(ok)} válidas", flush=True)


def preparar(pasta, saida, quais, processos=4):
    os.makedirs(saida, exist_ok=True)
    tarefas = [(pasta, saida, s, d) for d in quais for s in range(1, 21) if os.path.exists(f"{pasta}/s{s:02d}_d{d}.npz")]
    with get_context("spawn").Pool(processos) as p:
        p.map(_preparar, tarefas, chunksize=1)


if __name__ == "__main__":
    if sys.argv[1] == "baixar":
        cabeca = os.popen(f"git -C '{sys.argv[2]}' rev-parse --short=7 HEAD").read().strip()
        assert cabeca == COMMIT, f"metadados no commit {cabeca}, esperado {COMMIT}"
        baixar(sys.argv[2], sys.argv[3], dias(sys.argv[4]))
    elif sys.argv[1] == "preparar":
        preparar(sys.argv[2], sys.argv[3], dias(sys.argv[4]))
