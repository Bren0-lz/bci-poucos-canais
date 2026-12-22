# Fase 4b: a EEGNet supera CSP+LDA entre dias?

**Sim, no Lee2019.** Com 8 canais e 40 tentativas, a EEGNet com alinhamento causal acertou **70,7%**, contra 68,2% da base. Sem calibração, **72,3%** contra 69,5%.
As duas hipóteses são **candidatas**: falta confirmar em base intocada (Fase 5). É a primeira vez no projeto que uma comparação principal com 8 canais passa de 70% de média entre dias, mas o IC95 dessa média ainda inclui valores abaixo de 70%.

## Comparações declaradas (medidas aqui; 54 pessoas, 8 canais, média de 3 sementes, Holm m = 2)

| Hipótese | `eegnet` x base [IC95 da média] | Diferença [IC95] | p de Holm | Melhoram / pioram / iguais | Até 58% | 70% ou mais | Rótulo |
|---|---|---|---|---|---|---|---|
| **H4**, 40 tentativas | 70,73 [66,7; 74,7] x 68,24 [64,4; 72,1] | **+2,49 [+0,96; +4,03]** | 0,004 | 33 / 21 / 0 | 15 → 11 | 23 → 23 | **candidato** |
| H7, zero tentativas | 72,28 [68,6; 76,0] x 69,46 [65,8; 73,2] | **+2,82 [+1,47; +4,18]** | 0,001 | 36 / 15 / 3 | 11 → 8 | 24 → 28 | **candidato** |

Medianas: H4 de 66,5 para 68,2; H7 de 67,0 para 71,7. TOST ±5: p ≤ 0,001 nas duas; ±2: não equivalentes. O ganho médio passa de 2 pontos, mas o IC95 admite ganho verdadeiro menor.
Em H4, o número de pessoas com 70% ou mais **não mudou**, e 21 de 54 pioram.

## De onde vem o ganho (exploratório, sem correção)

| Comparação | 40 tentativas | Zero tentativas |
|---|---|---|
| Rede x base treinada com **as mesmas 40 pessoas** (`base_40`) | +2,51 [+0,95; +4,06] | +3,00 [+1,68; +4,32] |
| `base_40` x base com 53 | −0,01 [−0,44; +0,42] | −0,18 [−0,54; +0,18] |
| Ajustar a rede x só alinhar (`eegnet_sem_ajuste`) | +0,14 [−0,59; +0,86] | não se aplica |
| Conjunto das 3 sementes x base (`eegnet_ens`) | +3,09 [+1,45; +4,74] | +3,26 [+1,84; +4,68] |

- **O número de fontes não explica o ganho.** A base com 40 pessoas acerta o mesmo que com 53, e a rede usou menos pessoas que a base.
- **Ajustar com 40 tentativas não ajudou.** Em 7 das 18 redes, a validação escolheu zero épocas de ajuste.
- **O conjunto** dá 71,3% com 40 tentativas e 72,7% com zero. É exploratório: não substitui `eegnet`.
- H4 compara métodos completos: mudam o modelo **e** a banda (4–40 Hz na rede, 8–30 Hz na base). Na Fase 4a, alargar a banda do CSP para 4–40 Hz piorou 2,7 pontos; a banda sozinha não explica o ganho, mas os dois efeitos não foram separados.

## Cada semente contra a base

| Semente | 40 tentativas | Zero tentativas |
|---|---|---|
| 0 | 70,20 (+1,96 [+0,30; +3,63]) | 71,98 (+2,52 [+0,85; +4,19]) |
| 1 | 70,87 (+2,63 [+1,00; +4,26]) | 72,80 (+3,33 [+1,95; +4,72]) |
| 2 | 71,13 (+2,89 [+1,08; +4,70]) | 72,07 (+2,61 [+1,15; +4,07]) |

As três sementes ganham da base. Para uma mesma pessoa, o acerto varia em média 2,7 pontos (desvio-padrão) entre sementes, o que inclui o sorteio das pessoas de validação.
O treino é instável: a melhor época foi de 2 a 148, com mediana de 66.

## Gravações em até 58% com 40 tentativas (descritivo)

De 15 para 11. Saem 22, 25, 26, 30, 38 e 42; entram 15 e 54. A média de 3 sementes tem menos ruído que uma medida única, então esta contagem não é comparável à da Fase 3, e o esperado por acaso não foi calculado.

## Custo

| | EEGNet | CSP+LDA |
|---|---|---|
| Parâmetros | 1.234 | 55 na previsão (48 dos filtros e 7 do LDA) |
| Treino | 7 min por rede (2 a 13), 2,2 h nas 18, em CPU | menos de 1 s |
| Previsão por tentativa, 1 linha de execução | 0,86 ms, mais 0,14 ms de alinhamento | 0,06 ms com o alinhamento |

Medido nesta máquina, sem filtragem, reamostragem e covariância. **Não prevê o tempo em um dispositivo barato.** Sem calibração, a rede é treinada uma vez e não precisa de ajuste por pessoa. O tempo do CSP+LDA usa pesos fictícios de mesmo tamanho.

## O que isso muda

- `eegnet` é a candidata a nova base. A meta de 70% de média com 8 canais e até 40 tentativas foi atingida **no valor médio do Lee2019**, não demonstrada: os IC95 vão de 66,7 a 74,7 (40 tentativas) e de 68,6 a 76,0 (zero).
- Zero tentativas ficou numericamente acima de 40 também aqui. Essa comparação não foi declarada nem testada. Ela mistura a referência de alinhamento e o peso `n0` (10 e 40).

## O que não dá para concluir

- **Que valha em outra base.** O Lee2019 é base de desenvolvimento, já usada em todas as fases.
- **Que a rede use só sinal cerebral.** A banda de 4–40 Hz pode incluir movimento dos olhos e músculo ligados à pista. Isso é uma hipótese, não foi testada e deve ser verificada antes de uso real.
- Que a EEGNet seja melhor para cada pessoa: em H4, 21 de 54 pioram.
- Que esta configuração seja a melhor. Nenhuma outra foi testada. *Dropout*, taxa e critério de parada vieram de memória do artigo; a arquitetura foi conferida no código dos autores.

## Lista contra vazamento

| Item | Situação | Evidência |
|---|---|---|
| Alvo e grupo de teste fora de treino, validação e referência | verificado | 18 redes: 0 pessoas e 0 tentativas em comum; alvo posto de propósito acusado em 18 de 18 |
| Parada e épocas de ajuste sem o alvo | verificado | escolhidas só nas 5 pessoas de validação |
| Rótulos do dia 2 só pontuam | verificado | a função de previsão nem os recebe; trocá-los não muda nada |
| Futuro não muda o passado | verificado | **sinal bruto** trocado: 0 mudanças em 12 trocas, com zero, só alinhamento e ajuste |
| Controles positivos | verificado | `R` do dia 2 inteiro e *batch norm* em modo de treino, acusados em 10 de 12 cada |
| Hiperparâmetros não escolhidos no dia 2 | verificado | fixados no protocolo, enviado antes; sem piloto de configuração |
| Mesmas pessoas, tentativas e canais | verificado | pareado; `base` é a da Fase 4a |
| Rótulos embaralhados | verificado, com limite | de 50,0% a 50,4% nas 54 pessoas; por custo, redes de 5 épocas e 1 semente |
| Reprodutibilidade | verificado | mesma semente, pesos idênticos (treino curto, na mesma máquina) |
| Todas as variantes e sementes relatadas | verificado | `numeros.txt` e `por_pessoa.csv` |

**Auditoria extra, feita depois dos resultados:** um código separado refez alinhamento e rede, uma tentativa por vez, do sinal bruto e dos pesos salvos. **0 de 32.400 previsões diferem** (zero e 40 sem ajuste, 54 pessoas, 3 sementes). Ele não refaz o treino nem o ajuste.

## Como reproduzir

```bash
# ambiente: resultados/agente/ambiente_torch.txt
python experimentos/fase4b_eegnet.py sinais  <BRUTO> <PASTA_SINAIS>
python experimentos/testes/teste_fase4b.py   <BRUTO> <PASTA_SINAIS> testes.txt
python experimentos/fase4b_eegnet.py treinar <CACHE> <PASTA_SINAIS> <PASTA_COV> <PASTA_NOVA>     # cerca de 1h10, 2 processos de 2 linhas
python experimentos/fase4b_eegnet.py relatar <PASTA_NOVA> <SAIDA>
python experimentos/fase4b_eegnet.py custo   <PASTA_SINAIS> <PASTA_NOVA> <SAIDA>
python experimentos/testes/conferencia_fase4b.py <BRUTO> <PASTA_NOVA>
```
