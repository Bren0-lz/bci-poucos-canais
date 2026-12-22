"""
Testes do leitor e do baixador da Fase 5 com arquivos BDF GERADOS AQUI (sinais sintéticos). Não usa a base nova nem a rede.
    python experimentos/testes/teste_fase5_dados.py [arquivo_de_saida]
"""
import hashlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fase5_dados as f5  # noqa: E402
import numpy as np  # noqa: E402

SAIDA, FS, SEG = [], 1000, 130
NOMES = [f"X{i}" for i in range(57)] + f5.CANAIS          # 64 canais; os 7 de interesse ficam no fim e fora de ordem
NOMES[57:] = ["CP4", "Cz", "FC3", "C4", "CP3", "FC4", "C3"]


def diz(nome, ok, detalhe):
    SAIDA.append(f"[{'PASSA' if ok else 'FALHA'}] {nome}: {detalhe}")
    print(SAIDA[-1], flush=True)
    return bool(ok)


def escrever_bdf(arq, x, nomes, fs=FS, pmax=400000.0):
    """Escritor mínimo de BDF (24 bits, blocos de 1 s), independente do leitor testado. x em uV."""
    n, seg = len(nomes), x.shape[1] // fs
    campo = lambda v, t: str(v).ljust(t)[:t].encode("ascii")
    cab = b"\xffBIOSEMI" + campo("teste", 80) + campo("teste", 80) + campo("01.01.26", 8) + campo("00.00.00", 8)
    cab += campo(256 * (n + 1), 8) + campo("24BIT", 44) + campo(seg, 8) + campo(1, 8) + campo(n, 4)
    for val, t in ((nomes, 16), ([""] * n, 80), (["uV"] * n, 8), ([-pmax] * n, 8), ([pmax] * n, 8), ([-8388608] * n, 8), ([8388607] * n, 8), ([""] * n, 80), ([fs] * n, 8), ([""] * n, 32)):
        cab += b"".join(campo(int(v) if isinstance(v, float) else v, t) for v in val)
    i = np.clip(np.round((x + pmax) * (2 ** 24 - 1) / (2 * pmax) - 8388608), -8388608, 8388607).astype("<i4")
    b = i.reshape(n, seg, fs).transpose(1, 0, 2).copy().view(np.uint8).reshape(-1, 4)[:, :3]
    with open(arq, "wb") as f:
        f.write(cab + b.tobytes())


def cenario(defeito, pasta, s, ses):
    """Monta metadados e arquivo como no espelho (link com a chave SHA256E). Devolve o sinal, os eventos e os rótulos."""
    rng = np.random.default_rng([s, ses])
    t = np.arange(SEG * FS) / FS
    x = np.stack([1000 * np.cos(i) + 20 * np.sin(2 * np.pi * (8 + i % 20) * t + i) for i in range(64)]) + rng.normal(size=(64, len(t)))
    am = 3001 + 7994 * np.arange(15) + rng.integers(0, 4, 15).cumsum()
    y = rng.permutation([0, 1] * 8)[:15]
    nomes = list(NOMES)
    if defeito == "constante":                            # Cz parado nas tentativas 2 e 5
        for k in (2, 5):
            x[NOMES.index("Cz"), am[k] - 10:am[k] + 6100] = 7.0
    if defeito == "muito constante":
        x[NOMES.index("C3"), am[8]:] = 0.0
    if defeito == "sem canal":
        nomes[NOMES.index("CP3")] = "ZZ"
    if defeito == "curto":
        x = x[:, :am[-1] // FS * FS + 3000]
    d = f"{pasta}/meta/sub-{s}/ses-{ses}/eeg"
    os.makedirs(d)
    os.makedirs(f"{pasta}/obj", exist_ok=True)
    escrever_bdf(f"{pasta}/tmp.bdf", x, nomes)
    with open(f"{pasta}/tmp.bdf", "rb") as f:
        dados = f.read()
    if defeito == "ilegivel":
        dados = b"isto nao e um BDF" * 100
    chave = f"SHA256E-s{len(dados)}--{hashlib.sha256(dados).hexdigest()}.bdf"
    with open(f"{pasta}/obj/{chave}", "wb") as f:
        f.write(dados[:-1] + b"\x01" if defeito == "sha" else dados)
    base = f"{d}/sub-{s}_ses-{ses}_task-imagery_run-0_"
    os.symlink(f"../../../.git/annex/objects/aa/bb/{chave}/{chave}", base + "eeg.bdf")
    with open(base + "events.tsv", "w", encoding="utf-8-sig") as f:
        f.write("onset\tduration\ttrial_type\tvalue\tsample\n" + "".join(
            f"{a / 1000}\t0\t{['left_hand', 'right_hand'][c]}\t{c + 1}\t{a}\n" for a, c in zip(am, y)))
    return x, am, y


if __name__ == "__main__":
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        casos = {(1, 0): "bom", (1, 1): "constante", (1, 2): "muito constante", (2, 0): "sem canal", (2, 1): "curto", (2, 2): "ilegivel"}
        sinais = {k: cenario(v, tmp, *k) for k, v in casos.items()}
        url = f"file://{tmp}/obj/"
        f5.baixar(f"{tmp}/meta", f"{tmp}/saida", 2, url, (1, 2), espera=0)
        Z = {k: dict(np.load(f"{tmp}/saida/s{k[0]:02d}_d{k[1] + 1}.npz")) for k in casos}
        x, am, y = sinais[1, 0]
        z = Z[1, 0]
        ok &= diz("rótulos, forma e validade", np.array_equal(z["y"], y) and z["ep"].shape == (15, 7, 1500) and z["valida"].all() and str(z["invalida"]) == "", f"{z['ep'].shape}")
        # referência independente: a senoide de cada canal, conhecida em forma fechada, no instante de cada amostra a 250 Hz
        erro = 0.0
        for j, c in enumerate(f5.CANAIS):
            i = NOMES.index(c)
            for k in range(15):
                tt = (np.round(am[k] / 4) * 4 + 4 * np.arange(1500)) / 1000
                ref = 20 * np.sin(2 * np.pi * (8 + i % 20) * tt + i)
                e = z["ep"][k, j] - ref
                erro = max(erro, (e - e.mean()).std())
        ok &= diz("canal, unidade e instante certos", erro < 1.0, f"resíduo de {erro:.2f} uV contra a senoide conhecida de 20 uV (ruído somado: 1 uV)")
        v = Z[1, 1]["valida"]
        ok &= diz("canal constante invalida só as tentativas atingidas", np.flatnonzero(~v).tolist() == [2, 5] and str(Z[1, 1]["invalida"]) == "", f"inválidas {np.flatnonzero(~v).tolist()}")
        ok &= diz("mais de 20% de inválidas invalida a sessão", "tentativas inválidas" in str(Z[1, 2]["invalida"]), str(Z[1, 2]["invalida"]))
        for k, t in (((2, 0), "sem os canais ['CP3']"), ((2, 1), "registro mais curto"), ((2, 2), "ilegível")):
            ok &= diz(f"sessão inválida: {casos[k]}", t in str(Z[k]["invalida"]), str(Z[k]["invalida"]))
        ok &= diz("o bruto é apagado", not [a for a in os.listdir(f"{tmp}/saida") if "tmp" in a], f"{len(os.listdir(tmp + '/saida'))} arquivos na saída")
        antes = {k: os.path.getmtime(f"{tmp}/saida/s{k[0]:02d}_d{k[1] + 1}.npz") for k in casos}
        f5.baixar(f"{tmp}/meta", f"{tmp}/saida", 2, url, (1, 2), espera=0)
        ok &= diz("retomada não refaz", all(os.path.getmtime(f"{tmp}/saida/s{k[0]:02d}_d{k[1] + 1}.npz") == t for k, t in antes.items()), "seis sessões puladas")
        cenario("sha", tmp, 3, 0)
        try:
            f5._sessao((f"{tmp}/meta", f"{tmp}/saida", 3, 0, url, 0))
            parou = False
        except RuntimeError as e:
            parou = "não baixou íntegro em 5" in str(e)
        ok &= diz("SHA-256 errado: 5 tentativas e para", parou and not os.path.exists(f"{tmp}/saida/s03_d1.npz") and not os.path.exists(f"{tmp}/saida/tmp_03_1.bdf"), "nada gravado")
        # futuro: trocar o sinal depois do fim do recorte da tentativa 6 não muda os recortes até ela
        x2 = x.copy()
        x2[:, am[6] + 6000 + 41:] = np.random.default_rng(1).normal(size=x2[:, am[6] + 6041:].shape) * 300
        escrever_bdf(f"{tmp}/f.bdf", x2, NOMES)
        ep2 = f5.extrair(f"{tmp}/f.bdf", am, y)[0].astype(np.float32)
        ok &= diz("futuro do registro não muda recortes passados", np.array_equal(ep2[:7], z["ep"][:7]) and not np.array_equal(ep2[7:], z["ep"][7:]), "registro contínuo trocado a partir de 6,041 s após a pista 7")
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            f.write("\n".join(SAIDA) + "\n")
    sys.exit(0 if ok else 1)
