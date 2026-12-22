# Fase 1: atualizar o alinhamento durante o dia 2 ajuda?

**Sim, no Lee2019.** Atualizar a matriz de alinhamento a cada tentativa do dia 2, sem rótulos e só com o passado e a tentativa atual,
levou o acerto de 65,9% para **68,3%** com 8 canais e 40 tentativas. Sem nenhuma calibração, foi de 66,7% para **69,5%**.
As duas hipóteses são **candidatas**: falta confirmar em base intocada (Fase 5).

## Comparações principais (medidas aqui; 54 pessoas, 8 canais, Holm m = 2)

| Hipótese | Método x base | Diferença [IC95] | p de Holm | Melhoram / pioram / iguais | Até 58% | 70% ou mais | Rótulo |
|---|---|---|---|---|---|---|---|
| H1, 40 tentativas | `cumulativo` 68,3 x `fixo` 65,9 | +2,43 [+1,20; +3,65] | 0,0009 | 34 / 17 / 3 | 22 → 15 | 19 → 23 | **candidato** |
| H2, zero tentativas | `zero_cumulativo` 69,5 x `zero_fixo` 66,7 | +2,78 [+1,29; +4,26] | 0,0009 | 32 / 15 / 7 | 16 → 11 | 17 → 24 | **candidato** |

Medianas: H1 de 60,5 para 66,5; H2 de 63,0 para 67,5. Os dois ganhos médios passam de 2 pontos, mas o IC95 admite ganho verdadeiro
menor que isso. TOST ±5: p < 0,01 nas duas; TOST ±2: não equivalentes (p > 0,7).

**Leitura declarada no protocolo: 1, `cumulativo` ganha** e vira a linha de base das fases seguintes.

## Todas as variantes, diferença para a base em pontos (exploratório, sem correção)

| Variante | 8 canais, calib. 20 | **8 canais, calib. 40** | 8 canais, calib. 80 | 20 canais, calib. 40 | 3 canais, calib. 40 |
|---|---|---|---|---|---|
| `cumulativo` | +2,6 | **+2,4** | +2,2 | +3,8 | +1,5 |
| `cumulativo_n10` | +3,2 | +2,6 | +2,3 | +5,4 | +2,0 |
| `ewma64` | +2,4 | +2,1 | +2,0 | +3,7 | +1,4 |
| `riemann` | +2,9 | +2,7 | +2,4 | +3,5 | +1,7 |
| `teto` (**não causal**) | +3,9 | +3,5 | +3,1 | +5,9 | +2,1 |

Zero tentativas: `zero_cumulativo` +4,7 (20 canais), +2,8 (8) e +1,9 (3); `zero_teto`, **não causal**, +4,6, +2,7 e +1,5.
Nenhuma variante piorou na média em nenhuma célula. O maior ganho foi de 6,7 pontos (`teto`, 20 canais, 20 tentativas), abaixo do limite de
auditoria de 8. IC95 e p de todas as células estão em `numeros.txt`.

## Ao longo do dia 2 (8 canais, exploratório)

| Diferença para a base | 1–25 | 26–50 | 51–75 | 76–100 | 4º − 1º quarto [IC95] |
|---|---|---|---|---|---|
| `cumulativo` | +1,6 | +2,1 | +2,8 | +3,2 | +1,6 [−1,0; +4,2] |
| `zero_cumulativo` | +2,3 | +0,4 | +3,5 | +4,9 | +2,6 [−0,3; +5,5] |

O ganho médio de `cumulativo` sobe a cada quarto, mas o IC95 da tendência inclui zero: **o crescimento não foi demonstrado**.

**Maior bloco da mesma classe no dia 2:** mediana de 5 tentativas (de 4 a 7). As memórias testadas são muito maiores. Só descreve; nada foi ajustado.

## O que isso muda

- Faltavam 4,1 pontos para 70% com 8 canais e 40 tentativas; faltam 1,7. Foram 2,4 pontos sem pedir mais calibração.
- `cumulativo` recuperou 2,4 dos 3,5 pontos do `teto`. O `teto` é um diagnóstico, não um limite máximo comprovado.
- Zero calibração com atualização (69,5%) ficou numericamente acima de 40 tentativas com atualização (68,3%). Essa comparação não foi
  declarada nem testada: é hipótese para outra fase.

## O que não dá para concluir

- **Que valha em outra base.** O Lee2019 é base de desenvolvimento. A 2a e a 2b ficaram pendentes: a rede recusou `lampx.tugraz.at`.
- **Que a causa seja a mudança entre dias.** Uma média com mais tentativas também estima melhor `R`, e em H2 a correção é entre pessoas.
- **Que uma variante seja melhor que outra.** Elas não foram comparadas entre si, e `cumulativo_n10` e `riemann` não devem ser promovidas por estes números.
- **Novidade.** O alinhamento causal já existe na literatura.
- Que a ordem do dia 2 no cache seja a cronológica continua **suposição**.

## Lista contra vazamento

| Item | Situação | Evidência |
|---|---|---|
| Pessoa-alvo fora das fontes | verificado | trocar o dia 1 do alvo não muda as variantes `zero_*`; bases idênticas às da Fase 0 (648 valores, 0 pessoas diferem) |
| CSP e LDA ajustados só no treino | verificado | um modelo por pessoa e `n`, treinado sem o dia 2; trocar a calibração futura não muda nada |
| Rótulos do dia 2 só pontuam | verificado | rótulos invertidos ou zerados: previsões idênticas nas 9 variantes |
| Futuro não muda o passado | verificado | 36 trocas por variante: 0 mudanças nas 7 causais; o teste acusa `teto` (28) e `zero_teto` (27) |
| Hiperparâmetros não escolhidos no dia 2 | verificado nesta fase | fixados no guia e no protocolo, enviados antes dos resultados; os herdados seguem como relato |
| Mesmas pessoas, tentativas e canais | verificado | pareado, 54 pessoas e 100 tentativas em toda célula |
| Rótulos embaralhados | verificado | de 49,7% a 50,5% nas 9 variantes |
| Teto marcado como não causal | verificado | coluna `causal` em `por_pessoa.csv` |
| Todas as variantes relatadas | verificado | 9 variantes, 3 montagens, 4 tamanhos de calibração em `numeros.txt` |

Auditoria extra, feita depois dos resultados: H1 e H2 recalculadas sem importar o código do projeto deram os mesmos valores nas 54 pessoas.

## Como reproduzir

```bash
python experimentos/testes/teste_fase1.py <CACHE> testes.txt
python experimentos/fase1_realinhamento.py rodar <CACHE> <PASTA_NOVA>
python experimentos/fase1_realinhamento.py relatar <CACHE> <PASTA_NOVA> <SAIDA>
python experimentos/testes/conferencia_fase1.py <CACHE>
```
