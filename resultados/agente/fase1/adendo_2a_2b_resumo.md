# Adendo: direção do efeito na 2a e na 2b

**A atualização causal melhorou a média nas duas bases e nas quatro montagens**, com 40 tentativas e com zero. São 9 pessoas por base: isso mostra a direção, não confirma
o efeito. Exploratório, sem teste de significância. Antes, `fixo` reproduziu os valores publicados: 108 na 2a e 36 na 2b, diferença 0.

## Fase 1: `cumulativo` x `fixo`

| Base, canais | 40 tentativas | Diferença | Melhoram / pioram | Zero tentativas | Diferença | Melhoram / pioram |
|---|---|---|---|---|---|---|
| 2a, 22 | 73,8 → 75,1 | +1,2 | 5 / 3 | 67,2 → 72,6 | +5,4 | 8 / 1 |
| 2a, 8 | 71,8 → 73,8 | +2,0 | 8 / 1 | 66,7 → 70,5 | +3,7 | 7 / 1 |
| 2a, 3 | 66,8 → 68,0 | +1,2 | 4 / 3 | 65,9 → 67,8 | +1,9 | 5 / 2 |
| 2b, 3 | 74,2 → 75,0 | +0,8 | 3 / 2 | 73,1 → 76,3 | +3,2 | 7 / 1 |

`cumulativo_n10`, `ewma64`, `riemann` e `teto` também ficaram acima de `fixo` nas quatro montagens.

## Fase 2: diferença para `csp_lda`, 40 tentativas

| Base, canais | `ts_lr` | `mdm` | `rpa_ts_lr` | `rpa_sem_rot` | `rpa_teto` (**não causal**) |
|---|---|---|---|---|---|
| 2a, 22 | −2,6 | −3,5 | +1,0 | +0,7 | +1,2 |
| 2a, 8 | −0,2 | −1,8 | +0,2 | +0,1 | +0,5 |
| 2a, 3 | +0,7 | −0,5 | +0,4 | +1,1 | +0,5 |
| 2b, 3 | −0,1 | −0,3 | −2,2 | +1,1 | −1,0 |

`ts_lr` não tem direção constante, o que combina com o resultado do Lee2019. Zero tentativas e a faixa individual de cada diferença estão em `adendo_2a_numeros.txt` e `adendo_2b_numeros.txt`.

A 2a e a 2b já tinham sido usadas neste projeto; não são bases intocadas. A confirmação continua reservada para a Fase 5.

Reproduzir: `MNE_DATA=<PASTA_MNE> python experimentos/adendo_2a_2b.py 2a|2b <SAIDA>`.
