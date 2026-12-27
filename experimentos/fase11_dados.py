"""
Fase 11, dados: covariâncias de até 16 canais em 7 faixas. Protocolo: resultados/agente/fase11/protocolo.md. Não treina nem mede desempenho.

    python experimentos/fase11_dados.py liu    <CLONE_NM000270> <COVS>                    desenvolvimento
    python experimentos/fase11_dados.py rehand <LISTA_32319159.json> <COVS>               desenvolvimento
    python experimentos/fase11_dados.py sexto  <LISTA_30509165.json> <PARTICIPANTES> <COVS>   desenvolvimento
    python experimentos/fase11_dados.py hs     <LISTA_30747806.json> <COVS>               confirmação, só depois do protocolo completo
    python experimentos/fase11_dados.py mao    <LISTA_34516350.json> <PARTICIPANTES> <COVS>   confirmação, só depois do protocolo completo

O EEG bruto é apagado depois de lido; nada vai para o repositório.
"""
import csv
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from multiprocessing import get_context

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy.io import loadmat

import fase10_dados as d10
from fase5_dados import baixar_conferindo
from fase6_dados import chave
from fase8_dados import BASES as B8, URL, covs, filtrar
from fase9_dados import ler_eventos

CANAIS = ["FC3", "FC4", "C3", "Cz", "C4", "CP3", "CP4", "C5", "C1", "C2", "C6", "F3", "F4", "P3", "P4", "FCz"]      # os 7 primeiros são os de sempre
ONZE, DOZE = CANAIS[:11], CANAIS[:7] + CANAIS[11:]
FAIXAS = [(8, 30), (4, 8), (8, 12), (12, 16), (16, 20), (20, 24), (24, 30)]
JANELAS = np.array([0, 0.25, 0.5])


def espelho(canais):
    par = {"3": "4", "4": "3", "1": "2", "2": "1", "5": "6", "6": "5"}
    return [canais.index(c[:-1] + par.get(c[-1], c[-1])) for c in canais]


def montar(grav, fs, canais, espelhar=False, pula=1):
    """grav: [(sinal, exemplos)], uma por trecho contínuo, em ordem. exemplos: [(início da 1ª janela, instante em que o exemplo começa, classe, tentativa)].
    Devolve covariâncias por exemplo (faixa, janela) e da grade de 2 s."""
    n, P, soma = 2 * fs, [], 0
    for i, (x, ex) in enumerate(grav):
        x = np.nan_to_num(np.asarray(x, float), nan=np.inf)
        if espelhar:
            x = x[espelho(canais)]
        ref, t0, y, tent = (np.array([e[k] for e in ex], int) for k in range(4))
        bom = np.zeros((len(ex), len(x)), bool)
        for j, r in enumerate(ref):
            w = x[:, max(0, r - n):r + n + fs // 2]
            if r >= 0 and r + n + fs // 2 <= x.shape[1]:
                bom[j] = np.isfinite(w).all(1) & (np.ptp(w, 1) > 0)
        x = np.where(np.isfinite(x), x, 0)
        ini, grade = ref[:, None] + np.round(JANELAS * fs).astype(int), np.arange(0, x.shape[1] - n + 1, n)
        C, G, am = [], [], None
        for lo, hi in FAIXAS:
            f = filtrar(x, lo, hi, fs)
            C.append(np.stack([covs(f, ini[:, k], 2.0, fs, pula) for k in range(3)], 1))
            G.append(covs(f, grade, 2.0, fs, pula))
            if am is None:
                m = t0[y == 1][:10]
                am = np.concatenate([f[:7, a:a + 3 * fs:pula] for a in m], 1)[:, ::2].astype(np.float32) if len(m) else np.zeros((7, 0), np.float32)
        P.append(dict(C=np.stack(C, 1).astype(np.float32), G=np.stack(G, 1).astype(np.float32), y=y, bom=bom, tentativa=tent, gravacao=np.full(len(ex), i), antes=soma + t0 // n,
                      amostra=am, n_grade=len(grade)))
        soma += len(grade)
    r = {k: np.concatenate([p[k] for p in P]) for k in ("C", "G", "y", "bom", "tentativa", "gravacao", "antes")}
    r["amostra"] = np.concatenate([p["amostra"] for p in P], 1)
    assert (np.diff(r["antes"]) >= 0).all()
    return r


def gravar(dest, sessoes, canais):
    r = {f"{s}/{k}": v for s, d in sessoes.items() for k, v in d.items()}
    np.savez(dest + ".tmp.npz", canais=np.array(canais), **r)
    os.replace(dest + ".tmp.npz", dest)
    print(f"{os.path.basename(dest)}: {len(sessoes)} sessões, {sum(len(d['y']) for d in sessoes.values())} exemplos, canais ruins em exemplos: "
          f"{ {canais[i]: int(n) for i, n in enumerate(sum((~d['bom']).sum(0) for d in sessoes.values())) if n} }", flush=True)


def pares(t0, tm, fs, desl0, desl1, primeira=0):
    """Repouso e imaginação de cada tentativa, em ordem."""
    return [e for k, (a, b) in enumerate(zip(t0, tm)) for e in ((a + round(desl0 * fs), a, 0, primeira + k), (b + round(desl1 * fs), b, 1, primeira + k))]


def em_paralelo(f, T, processos=4):
    with get_context("spawn").Pool(processos, maxtasksperchild=1) as p:
        for _ in p.imap_unordered(f, T):
            pass


# ------------------------------------------------------------------ desenvolvimento
def _liu(a):
    meta, s, saida = a
    dest = f"{saida}/liu_s{s:02d}.npz"
    if os.path.exists(dest):
        return
    S = {}
    for k, ses in enumerate(("pre", "post", "follow")):
        g, nt = [], 0
        for ev in sorted(glob.glob(f"{meta}/sourcedata/sub-{s:02d}/ses-{ses}/eeg/*_events.tsv"), key=lambda f: int(re.search(r"run-(\d+)_", f)[1])):
            c = chave(ev.replace("events.tsv", "eeg.eeg"))
            tam, sha = re.fullmatch(r"SHA256E-s(\d+)--([0-9a-f]{64})\.eeg", c).groups()
            with open(ev.replace("events.tsv", "channels.tsv"), encoding="utf-8-sig") as f:
                nomes = [l["name"].lower() for l in csv.DictReader(f, delimiter="\t")]
            tmp = f"{dest}.eeg"
            try:
                baixar_conferindo(URL.format(B8["marcha"]["id"]) + c, tmp, int(tam), sha)
                x = np.fromfile(tmp, "<f4").reshape(-1, len(nomes)).T[[nomes.index(q.lower()) for q in CANAIS]] * 0.1
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
            am, y = ler_eventos(ev)
            g.append((x, [(m + 1000, m, v, nt + j) for j, (m, v) in enumerate(zip(am, y))]))
            nt += len(am)
        if g:
            S[k] = montar(g, 1000, CANAIS, pula=4)
    gravar(dest, S, CANAIS)


def liu(meta, saida):
    assert os.popen(f"git -C '{meta}' rev-parse --short=7 HEAD").read().strip() == B8["marcha"]["commit"]
    os.makedirs(saida, exist_ok=True)
    em_paralelo(_liu, [(meta, s, saida) for s in range(1, 28)])


def _rehand(a):
    pessoa, fid, tam, md5, saida = a
    dest, tmp = f"{saida}/rehand_s{int(pessoa[1:]):02d}.npz", f"{saida}/{pessoa}.zip"
    if os.path.exists(dest):
        return
    d10.MOTOR = CANAIS                                   # o leitor da Fase 10 usa esta lista
    try:
        d10.baixar_md5(f"https://ndownloader.figshare.com/files/{fid}", tmp, tam, md5)
        z, N, S = zipfile.ZipFile(tmp), {}, {}
        for nome in z.namelist():
            if q := re.search(r"_S(\d+)_R(\d+)\.csv$", nome):
                N.setdefault(int(q[1]), {})[int(q[2])] = nome
        for ses in sorted(N):
            g, nt = [], 0
            for k in sorted(N[ses]):
                x, t0, tm, _, mao = d10.ler_csv(z.read(N[ses][k]))
                g.append((x, pares(t0, tm, 256, 0.5, 1.0, nt)))
                nt += len(t0)
            S[ses] = montar(g, 256, CANAIS, mao == "L")
        gravar(dest, S, CANAIS)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def lista(arq):
    with open(arq) as f:
        return {x["name"]: x for x in json.load(f)}


def rehand(arq, saida):
    os.makedirs(saida, exist_ok=True)
    em_paralelo(_rehand, [(n[:-4], x["id"], x["size"], x["computed_md5"], saida) for n, x in lista(arq).items() if re.fullmatch(r"P\d+\.zip", n)])


def pacote(x, arq):
    """Baixa um arquivo do Figshare, se ainda não estiver aqui íntegro."""
    if not os.path.exists(arq) or hashlib.file_digest(open(arq, "rb"), "md5").hexdigest() != x["computed_md5"]:
        d10.baixar_md5(f"https://ndownloader.figshare.com/files/{x['id']}", arq, x["size"], x["computed_md5"])
    return arq


def _sexto(a):
    zipado, s, esquerda, saida = a
    dest, tmp, S = f"{saida}/sexto_s{s:02d}.npz", f"{saida}/tmp_sexto_{s:02d}", {}
    if os.path.exists(dest):
        return
    d10.MOTOR = CANAIS
    os.makedirs(tmp, exist_ok=True)
    with zipfile.ZipFile(zipado) as z:
        for k, ses in enumerate(("pre", "post", "follow")):
            g, nt = [], 0
            for nome in sorted(n for n in z.namelist() if f"sub-{s:02d}/{ses}/" in n and n.endswith(".set")):
                for n, l in ((nome, f"{tmp}/a.set"), (nome[:-4] + ".fdt", f"{tmp}/a.fdt")):
                    with open(l, "wb") as f:
                        f.write(z.read(n))
                x, t0, tm, _ = d10.ler_set(f"{tmp}/a.set")
                if len(t0):
                    g.append((x, pares(t0, tm, 250, 3.0, 1.0, nt)))
                    nt += len(t0)
            if g:
                S[k] = montar(g, 250, CANAIS, esquerda)
    shutil.rmtree(tmp)
    gravar(dest, S, CANAIS)


def sexto(arq, participantes, saida):
    os.makedirs(saida, exist_ok=True)
    with open(participantes, encoding="utf-8-sig") as f:
        lado = {int(l["subject_id"][-2:]): l["Hemiplegia_side"].strip()[0] == "L" for l in csv.DictReader(f, delimiter="\t")}
    z = pacote(lista(arq)["sourcedata.zip"], f"{saida}/sexto.zip")
    em_paralelo(_sexto, [(z, s, lado[s], saida) for s in sorted(lado)])
    os.remove(z)


# ------------------------------------------------------------------ confirmação
def ler_hs(conteudo):
    """Um arquivo da HS-Stroke -> (sinal (tentativa, 11 canais, amostras), rótulos). Ordem dos canais dada pelos autores."""
    import io
    d = loadmat(io.BytesIO(conteudo), variable_names=["EEGdata", "EEGdatalabel"])
    ordem = ["FC3", "FC4", "C5", "C3", "C1", "Cz", "C2", "C4", "C6", "CP3", "CP4"]
    x = np.asarray(d["EEGdata"], float)
    x = x[:, :, None] if x.ndim == 2 else x
    assert x.shape[:2] == (11, 4352), x.shape
    return x.transpose(2, 0, 1)[:, [ordem.index(c) for c in ONZE]], np.asarray(d["EEGdatalabel"]).ravel().astype(int)


def _hs(a):
    zipado, s, saida = a
    dest, S = f"{saida}/hs_s{s:02d}.npz", {}
    if os.path.exists(dest):
        return
    with zipfile.ZipFile(zipado) as z:
        N = {}
        for n in z.namelist():
            if q := re.search(rf"sub-{s:02d}_ses-(\d+)_.*run-(\d+)_eeg\.mat$", n):
                N.setdefault(int(q[1]), {})[int(q[2])] = n
        for k, ses in enumerate(sorted(N)):              # sessões na ordem do número; a primeira é a calibração
            g, mao_ = [], []
            for run in sorted(N[ses]):
                x, lado = ler_hs(z.read(N[ses][run]))
                assert len(lado) == len(x) and set(lado) <= {1, 2}
                for t in x:                              # cada tentativa é um recorte de 17 s: repouso no começo, imaginação de 9 a 13 s
                    g.append((t, [(256, 0, 0, len(g)), (10 * 256, 9 * 256, 1, len(g))]))
                mao_ += list(lado)
            S[k] = montar(g, 256, ONZE)
            S[k]["lado"] = np.repeat(np.array(mao_) - 1, 2)          # 0 esquerda, 1 direita; igual nos dois exemplos da tentativa
    gravar(dest, S, ONZE)


def hs(arq, saida):
    os.makedirs(saida, exist_ok=True)
    z = pacote(lista(arq)["sourcedata.zip"], f"{saida}/hs.zip")
    em_paralelo(_hs, [(z, s, saida) for s in range(1, 15)])
    os.remove(z)


def exemplos_mao(t, limite, primeira=0):
    """t: inícios da imaginação, em s, com o último marcador anterior. Repouso de -5,0 a -2,5 s; imaginação de 1,0 a 3,5 s, antes do robô."""
    return [e for k, (a, ant, res) in enumerate(t) if a - 7 >= 0 and a - 5 - ant >= 0.5 and (res is None or res - a >= 3.5) and a + 4 <= limite
            for e in ((round((a - 5) * 250), round((a - 5) * 250), 0, primeira + k), (round((a + 1) * 250), round(a * 250), 1, primeira + k))]


def _mao(a):
    nome, x, esquerda, saida = a
    s = int(nome[4:7])
    dest, S = f"{saida}/mao_s{s:02d}.npz", {}
    if os.path.exists(dest):
        return
    arq = pacote(x, f"{saida}/{nome}")
    with zipfile.ZipFile(arq) as z:
        for k, ses in enumerate(("first", "last")):
            g, nt = [], 0
            for fdt in sorted(n for n in z.namelist() if f"ses-{ses}/" in n and n.endswith("_eeg.fdt") and "MACOSX" not in n and "deriv" not in n):
                ler = lambda suf: list(csv.DictReader(z.read(fdt.replace("_eeg.fdt", suf)).decode("utf-8-sig").splitlines(), delimiter="\t"))
                nomes = [l["name"].lower() for l in ler("_channels.tsv")]
                sinal = np.frombuffer(z.read(fdt), "<f4").reshape(-1, len(nomes)).T
                ev, t, ant = sorted((int(l["sample"]) / 250, int(l["value"])) for l in ler("_events.tsv")), [], -np.inf
                for i, (q, v) in enumerate(ev):
                    if v == 1:
                        t.append((q, ant, next((b for b, w in ev[i + 1:] if w != 1), None)))
                    ant = q
                g.append((sinal[[nomes.index(c.lower()) for c in DOZE]], exemplos_mao(t, sinal.shape[1] / 250, nt)))
                nt += len(t)
            S[k] = montar([q for q in g if q[1]], 250, DOZE, esquerda)
    os.remove(arq)
    gravar(dest, S, DOZE)


def mao(arq, participantes, saida):
    os.makedirs(saida, exist_ok=True)
    with open(participantes, encoding="utf-8-sig") as f:
        lado = {l["participant_id"]: l["hemiplegic_side"].strip().lower().startswith("left") for l in csv.DictReader(f, delimiter="\t")}
    T = [(n, x, lado[n[:-4]], saida) for n, x in sorted(lista(arq).items()) if re.fullmatch(r"sub-\d+\.zip", n)]
    assert len(T) == 20
    em_paralelo(_mao, T)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
