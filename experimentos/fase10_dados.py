"""
Fase 10, dados: duas bases de pacientes nunca usadas no projeto. Protocolo: resultados/agente/fase10/protocolo.md. Não treina nem mede desempenho.

    python experimentos/fase10_dados.py rehand <LISTA_FIGSHARE_32319159.json> <COVS>
    python experimentos/fase10_dados.py sexto  <LISTA_FIGSHARE_30509165.json> <PARTICIPANTES.tsv> <COVS>

As listas vêm de https://api.figshare.com/v2/articles/<ID>/files?page_size=1000. O EEG bruto é apagado depois de lido; nada vai para o repositório.
"""
import csv
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from multiprocessing import get_context

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy.io import loadmat

from fase8_dados import MOTOR, covs, filtrar

ORDEM_REHAND = ["F3", "FC3", "C5", "C3", "C1", "CP3", "P3", "FCz", "Cz", "F4", "FC4", "C6", "C4", "C2", "CP4", "P4"]
ESPELHO = [1, 0, 4, 3, 2, 6, 5]                          # troca esquerda e direita: a mão afetada fica sempre à direita
JANELAS = np.array([0, 0.25, 0.5])                       # inícios, em s, a partir da referência de cada período
# referência do repouso, a partir do início da tentativa; da imaginação, a partir do início dela
REF = dict(rehand=(0.5, 1.0), sexto=(3.0, 1.0))


def baixar_md5(url, arq, tamanho, md5, tentativas=4):
    for k in range(tentativas):
        try:
            h, n = hashlib.md5(), 0
            with urllib.request.urlopen(url, timeout=120) as r, open(arq, "wb") as f:
                while b := r.read(1 << 22):
                    f.write(b)
                    h.update(b)
                    n += len(b)
            if n == tamanho and h.hexdigest() == md5:
                return
            print(f"{os.path.basename(arq)}: tamanho ou MD5 não confere", flush=True)
        except OSError as e:
            print(f"{os.path.basename(arq)}: {e!r}", flush=True)
        time.sleep(3 ** (k + 1))
    raise RuntimeError(f"não baixou íntegro: {os.path.basename(arq)}")


def montar(grav, fs, base, espelhar):
    """grav: [(sinal dos 7 canais, inícios das tentativas, inícios da imaginação, robô ou None)], uma por gravação, em ordem.
    Cada tentativa vira dois exemplos seguidos: repouso (0) e imaginação (1)."""
    n, P, soma = 2 * fs, [], 0
    for i, (x, t0, tm, robo) in enumerate(grav):
        x = np.asarray(x, float)[ESPELHO] if espelhar else np.asarray(x, float)
        f = filtrar(np.nan_to_num(x), 8, 30, fs)
        ref = np.stack([t0 + round(REF[base][0] * fs), tm + round(REF[base][1] * fs)], 1).ravel()
        ini = ref[:, None] + np.round(JANELAS * fs).astype(int)
        ok = np.zeros(len(ref), bool)
        for j, r in enumerate(ref):
            w = x[:, max(0, r - n):r + n + fs // 2]
            ok[j] = r + n + fs // 2 <= x.shape[1] and np.isfinite(w).all() and (np.ptp(w, 1) > 0).all()
        grade = np.arange(0, x.shape[1] - n + 1, n)
        p = dict(y=np.tile([0, 1], len(t0)), valida=ok, gravacao=np.full(len(ref), i), antes=soma + np.stack([t0, tm], 1).ravel() // n,
                 C_motor=np.stack([covs(f, ini[:, k], 2.0, fs, 1) for k in range(len(JANELAS))], 1),
                 robo=np.repeat(np.full((len(t0), 2), np.nan) if robo is None else robo, 2, 0))
        if base == "sexto":                              # controle do tempo: começo x fim do repouso
            ini = np.stack([t0 + round(0.5 * fs), t0 + round(4.5 * fs)], 1).ravel()[:, None] + np.round(JANELAS * fs).astype(int)
            p["C_tempo"] = np.stack([covs(f, ini[:, k], 2.0, fs, 1) for k in range(len(JANELAS))], 1)
        amostra = np.concatenate([f[:, m:m + 4 * fs] for m in tm[:10]], 1)[:, ::2].astype(np.float32)
        P.append((p, dict(G_motor=covs(f, grade, 2.0, fs, 1), gravacao_grade=np.full(len(grade), i)), amostra))
        soma += len(grade)
    r = {k: np.concatenate([q[j][k] for q in P]) for j in (0, 1) for k in P[0][j]}
    t = min(q[2].shape[1] for q in P)
    return {**r, "amostra": np.stack([q[2][:, :t] for q in P]), "fs": fs}


# ------------------------------------------------------------------ ReHand-BCI
def ler_csv(texto):
    """bytes do CSV -> (7 canais, início das tentativas, início da imaginação, robô (tentativa, 2): saída aos 5 e aos 6 s, mão)"""
    lin = [l for l in texto.replace(b'"', b"").replace(b"\r", b"").split(b"\n") if l.strip()]            # linhas só de vírgulas contam
    assert len(lin) in (18, 19), len(lin)
    rot = [q.strip() for q in lin[0].split(b",")]
    n = max(i for i, q in enumerate(rot) if q) + 1
    eeg = lin[-16:]
    x = np.stack([np.array([v if v.strip() else b"nan" for v in eeg[ORDEM_REHAND.index(c)].split(b",")[:n]], float) for c in MOTOR])
    t0, tm, mao, ant = {}, {}, set(), None
    for i in range(n):
        if rot[i] != ant:
            ant = rot[i]
            if q := re.fullmatch(rb"T(\d+)_(Rs|MI|Rl|Rn)_?([LR]?)", ant):
                (t0 if q[2] == b"Rs" else tm if q[2] == b"MI" else {}).setdefault(int(q[1]), i)
                mao.add(q[3].decode())
    ks = [k for k in sorted(t0) if k in tm]
    t0, tm = np.array([t0[k] for k in ks]), np.array([tm[k] for k in ks])
    robo = None
    if len(lin) == 19:
        s = lin[2].split(b",")
        v = lambda i: next((float(q) for q in s[max(0, i - 3):i + 4] if q.strip()), np.nan)
        robo = np.array([[v(m + 256), v(m + 512)] for m in tm])
    return x, t0, tm, robo, "".join(mao - {""})


def _rehand(a):
    pessoa, fid, tamanho, md5, saida = a
    s = int(pessoa[1:])
    if os.path.exists(f"{saida}/rehand_s{s:02d}.npz"):
        return
    tmp = f"{saida}/{pessoa}.zip"
    try:
        baixar_md5(f"https://ndownloader.figshare.com/files/{fid}", tmp, tamanho, md5)
        z, S = zipfile.ZipFile(tmp), {}
        for nome in z.namelist():
            if q := re.search(r"_S(\d+)_R(\d+)\.csv$", nome):
                S.setdefault(int(q[1]), {})[int(q[2])] = nome
        r, notas = {}, []
        for ses in sorted(S):
            g = [ler_csv(z.read(S[ses][k])) for k in sorted(S[ses])]
            mao = {q[4] for q in g}
            assert mao in ({"L"}, {"R"}), (pessoa, ses, mao)
            for q in g:
                d = (q[2] - q[1]) / 256
                if not np.allclose(d, 4, atol=0.05):
                    notas.append(f"S{ses}: repouso de {d.min():.2f} a {d.max():.2f} s")
            for k, v in montar([q[:4] for q in g], 256, "rehand", mao == {"L"}).items():
                r[f"{ses}/{k}"] = v
        np.savez(f"{saida}/rehand_s{s:02d}.tmp.npz", **r)
        os.replace(f"{saida}/rehand_s{s:02d}.tmp.npz", f"{saida}/rehand_s{s:02d}.npz")
        print(f"{pessoa}: {len(S)} sessões; exemplos válidos {sum(v.sum() for k, v in r.items() if k.endswith('/valida'))} de {sum(len(v) for k, v in r.items() if k.endswith('/valida'))} {notas or ''}", flush=True)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def rehand(lista, saida, processos=4):
    os.makedirs(saida, exist_ok=True)
    with open(lista) as f:
        T = [(x["name"][:-4], x["id"], x["size"], x["computed_md5"], saida) for x in json.load(f) if re.fullmatch(r"P\d+\.zip", x["name"])]
    assert len(T) == 19
    with get_context("spawn").Pool(processos, maxtasksperchild=1) as p:
        for _ in p.imap_unordered(_rehand, T):
            pass


# ------------------------------------------------------------------ "sexto dedo"
def ler_set(arq):
    """Lê só os campos usados: o caminho gravado no arquivo tem caracteres que o leitor padrão não abre. Sinal em µV no .fdt."""
    d = loadmat(arq, variable_names=["nbchan", "pnts", "srate", "trials", "chanlocs", "event", "EEG"], squeeze_me=True, struct_as_record=False)
    d = vars(d["EEG"]) if "EEG" in d else d
    assert float(d["srate"]) == 250 and int(d["trials"]) == 1
    nomes = [str(c.labels).strip().lower() for c in d["chanlocs"]]
    x = np.fromfile(arq[:-4] + ".fdt", "<f4").reshape(int(d["pnts"]), int(d["nbchan"])).T[[nomes.index(c.lower()) for c in MOTOR]]
    e = [(round(float(q.latency)) - 1, int(float(q.type))) for q in np.atleast_1d(d["event"]) if re.fullmatch(r"\s*\d+(\.0)?\s*", str(q.type))]
    t0, tm, ant = [], [], None
    for am, v in sorted(e):
        if v == 1:
            ant = am
        elif v in (2, 3) and ant is not None:
            t0.append(ant)
            tm.append(am)
            ant = None
    return x, np.array(t0), np.array(tm), None


def _sexto(a):
    zipado, s, arqs, esquerda, saida = a
    dest = f"{saida}/sexto_s{s:02d}.npz"
    if os.path.exists(dest):
        return
    r, tmp, notas = {}, f"{saida}/tmp_{s:02d}", []
    os.makedirs(tmp, exist_ok=True)
    with zipfile.ZipFile(zipado) as z:
        for ses, k in (("pre", 0), ("post", 1), ("follow", 2)):
            g = []
            for nome in sorted(n for n in arqs if f"/{ses}/" in n and n.endswith(".set")):
                L = [f"{tmp}/{os.path.basename(n)}" for n in (nome, nome[:-4] + ".fdt")]
                for n, l in zip((nome, nome[:-4] + ".fdt"), L):
                    with open(l, "wb") as f:
                        f.write(z.read(n))
                q = ler_set(L[0])
                for l in L:
                    os.remove(l)
                d = (q[2] - q[1]) / 250
                if len(d) == 0:                          # Emenda 1: gravação sem nenhum par repouso-imaginação
                    notas.append(f"{os.path.basename(nome)}: sem tentativas, fora")
                    continue
                g.append(q)
                if len(d) != 20 or not np.allclose(d, 8.6, atol=0.2):
                    notas.append(f"{os.path.basename(nome)}: {len(d)} tentativas, intervalo de {d.min():.2f} a {d.max():.2f} s")
            if g:
                for c, v in montar(g, 250, "sexto", esquerda).items():
                    r[f"{k}/{c}"] = v
    os.rmdir(tmp)
    np.savez(dest + ".tmp.npz", **r)
    os.replace(dest + ".tmp.npz", dest)
    print(f"sexto {s:02d}: exemplos válidos {sum(v.sum() for k, v in r.items() if k.endswith('/valida'))} de {sum(len(v) for k, v in r.items() if k.endswith('/valida'))} {notas or ''}", flush=True)


def sexto(lista, participantes, saida, processos=4):
    os.makedirs(saida, exist_ok=True)
    with open(lista) as f:
        x = next(x for x in json.load(f) if x["name"] == "sourcedata.zip")
    with open(participantes, encoding="utf-8-sig") as f:
        lado = {int(l["subject_id"][-2:]): l["Hemiplegia_side"].strip()[0] == "L" for l in csv.DictReader(f, delimiter="\t")}
    z = f"{saida}/sourcedata.zip"
    if not os.path.exists(z) or hashlib.file_digest(open(z, "rb"), "md5").hexdigest() != x["computed_md5"]:
        baixar_md5(f"https://ndownloader.figshare.com/files/{x['id']}", z, x["size"], x["computed_md5"])
    nomes = zipfile.ZipFile(z).namelist()
    with get_context("spawn").Pool(processos) as p:
        p.map(_sexto, [(z, s, [n for n in nomes if f"sub-{s:02d}/" in n], lado[s], saida) for s in sorted(lado)], chunksize=1)
    os.remove(z)


if __name__ == "__main__":
    dict(rehand=rehand, sexto=sexto)[sys.argv[1]](*sys.argv[2:])
