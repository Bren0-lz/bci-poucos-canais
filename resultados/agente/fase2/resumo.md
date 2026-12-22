# Fase 2: classificadores Riemannianos superam CSP+LDA?

**Não.** Com o mesmo alinhamento `cumulativo` dos dois lados, 8 canais e 40 tentativas, *tangent space* + regressão logística acertou 68,2% e
CSP+LDA, 68,3%. Os dois são **equivalentes até na margem de ±2 pontos**. MDM e RPA também não ajudaram. A linha de base continua sendo CSP+LDA com `cumulativo`.

## Comparações declaradas (medidas aqui; Lee2019, 54 pessoas, 8 canais, 40 tentativas, Holm m = 3)

Base `csp_lda`: 68,31%; mediana 66,5; 23 pessoas com 70% ou mais; 15 com até 58%.

| Hipótese | Método | Acerto | Diferença [IC95] | p | p de Holm | Melhoram / pioram / iguais | ≥70% / ≤58% | Rótulo |
|---|---|---|---|---|---|---|---|---|
| **H3** | `ts_lr` | 68,17 | −0,15 [−1,07; +0,77] | 0,90 | 0,90 | 25 / 21 / 8 | 23 / 14 | **sem ganho relevante** |
| S1 | `mdm` | 66,67 | −1,65 [−3,28; −0,02] | 0,11 | 0,32 | 18 / 28 / 8 | 19 / 16 | **prejudica** |
| S2 | `rpa_ts_lr` | 66,59 | −1,72 [−3,75; +0,31] | 0,13 | 0,32 | 18 / 26 / 10 | 17 / 18 | **sem ganho relevante** |

- TOST: `ts_lr` é equivalente em ±5 e em ±2 (p < 0,001); `mdm` e `rpa_ts_lr`, só em ±5.
- O rótulo de `mdm` segue a regra do guia (IC95 inteiro abaixo de zero), mas por 0,02 ponto e sem significância no Wilcoxon. É um "prejudica" frágil.
- Pela regra do protocolo, a fase se encerra aqui, sem procurar outra configuração.

## Por que a RPA não ajudou (exploratório, sem correção)

| Par, 8 canais, 40 tentativas | Diferença [IC95] |
|---|---|
| Efeito da rotação: `rpa_ts_lr` − `rpa_sem_rot` | −2,70 [−4,66; −0,74] |
| Centro e escala: `rpa_sem_rot` − `ts_lr` | +1,13 [+0,23; +2,03] |
| `rpa_sem_rot` − `csp_lda` | +0,98 [−0,21; +2,18] |
| `rpa_teto` (**não causal**) − `csp_lda` | −0,41 [−2,44; +1,62] |

A queda vem da rotação. Suposição: 40 tentativas são poucas para estimar uma matriz 8 x 8. A perda diminui com mais calibração, o que combina com isso.

Sem a rotação, a diferença média para CSP+LDA foi positiva nas 12 células (3 montagens x 4 calibrações), de +0,9 a +1,8 ponto. Nenhuma chega a 2 pontos,
e a variante foi declarada exploratória: **não é candidata** e não muda a base. É a hipótese mais plausível para confirmar em dados novos.

## Outras montagens e calibrações (exploratório), diferença para `csp_lda`

| | 20 canais, zero | 20 canais, 40 | 8 canais, zero | 8 canais, 20 | 8 canais, 80 | 3 canais, 40 |
|---|---|---|---|---|---|---|
| `ts_lr` | +0,8 | +0,4 | −0,1 | −0,3 | 0,0 | 0,0 |
| `mdm` | −5,5 | −3,0 | −1,3 | −1,8 | −1,0 | −0,3 |
| `rpa_ts_lr` | não existe | −3,9 | não existe | −3,0 | −1,1 | +0,1 |
| `rpa_sem_rot` | +1,4 | +1,6 | +1,1 | +1,0 | +1,2 | +1,3 |
| `rpa_teto` (**não causal**) | +2,2 | −2,3 | +1,8 | −2,2 | 0,0 | +0,6 |

O maior ganho em qualquer célula foi de 2,2 pontos, longe do limite de auditoria de 8. Todas as células, com IC95 e p, estão em `numeros.txt`.

## O que isso muda e o que não dá para concluir

- Trocar o classificador, com estes atributos (covariância de 8–30 Hz), não rendeu. Vale investir em outra informação do sinal (Fase 4) e em entender quem falha (Fase 3).
- C = 1,0 foi fixado sem ajuste. Outra regularização poderia dar outro número; isso não foi testado, por regra.
- A RPA avaliada é a definida no protocolo: gira o alvo, com distância euclidiana. Outras versões não foram testadas.
- O Lee2019 é base de desenvolvimento. O adendo na 2a e na 2b (`../fase1/adendo_2a_2b_resumo.md`) é só descritivo.

## Lista contra vazamento

| Item | Situação | Evidência |
|---|---|---|
| Pessoa-alvo fora das fontes | verificado | 324 conjuntos: 0 com dados do alvo; um alvo posto de propósito foi acusado em 162 de 162 |
| CSP, referência do *tangent space* e rotação só no treino | verificado | trocar o dia 2 não muda previsões anteriores; calibração não usada não muda nada |
| Rótulos do dia 2 só pontuam | verificado | invertidos ou zerados: previsões idênticas nas 6 variantes |
| Futuro não muda o passado | verificado | 0 mudanças nas 5 causais (72 trocas; 36 em `rpa_ts_lr`); o teste acusa `rpa_teto` em 62 de 72 |
| Hiperparâmetros não escolhidos no dia 2 | verificado | fixados no protocolo, enviado antes; nada foi ajustado |
| Mesmas pessoas, tentativas e canais | verificado | pareado; `csp_lda` igual à Fase 1 (648 valores, 0 pessoas diferem) |
| Rótulos embaralhados | verificado | de 50,0% a 50,8%, 54 pessoas x 10 sementes |
| Teto marcado como não causal | verificado | coluna `causal` em `por_pessoa.csv` |
| Todas as variantes relatadas | verificado | 6 variantes, 3 montagens, 4 calibrações em `numeros.txt` |

**Notas técnicas.** A regressão convergiu sempre (até 37 iterações). Em 551 de 972 otimizações da rotação, o pyRiemann parou no limite de 10.000 passos; na pessoa
examinada, a perda já estava estável (mudança relativa de até 2 em 1 milhão entre 1.000 e 10.000 passos), e rotações conhecidas foram desfeitas com resíduo de até 0,71% do contraste entre
as classes. Os demais avisos são de depreciação do parâmetro `C` no scikit-learn.

## Como reproduzir

```bash
python experimentos/testes/teste_fase2.py <CACHE> testes.txt
python experimentos/fase2_riemann.py rodar <CACHE> <PASTA_NOVA>          # cerca de 41 min, 4 processos
python experimentos/fase2_riemann.py relatar <CACHE> <PASTA_NOVA> <SAIDA>
```
