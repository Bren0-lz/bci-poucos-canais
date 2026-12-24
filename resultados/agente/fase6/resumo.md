# Fase 6: o sistema consegue ficar parado em repouso?

**Não com este método.** O detector de repouso reduziu os comandos falsos de 26,3 para 21,5 por minuto, mas a meta era 1. Só 46,9% dos comandos de mão saíram corretos, e a meta era 50%. **Critério não atendido.**

O problema não é o ajuste do limiar: mesmo com o limiar ideal, escolhido olhando o teste, ficar em até 1 falso por minuto deixaria passar só 7% dos comandos.

## Teste principal, único (medido aqui)

Zhou2020, 20 pessoas, 8 canais, tudo causal. Calibração no dia 1, com 40 tentativas de mão e cerca de 20 de repouso. Teste em 119 dias, com média de cada pessoa.

| | Falsos por minuto [IC95] | Corretos [IC95] | Trocados | Perdidos |
|---|---|---|---|---|
| `repouso_confirma` (detector de repouso) | **21,5** [19,2; 23,9] | **46,9%** [42,7; 51,2] | 35,4% | 17,6% |
| `limiar_confirma` (base) | 26,3 [24,3; 28,4] | 50,7% [46,9; 54,5] | 38,2% | 11,2% |
| **Diferença** | **−4,8** [−7,7; −1,9], p = 0,002 | −3,7 [−5,6; −1,8] | | |

| Critério fixado antes | Resultado |
|---|---|
| (a) menos falsos que a base, p < 0,05 | sim: 17 pessoas com menos, 2 com mais, 1 igual |
| (b) até 1 falso por minuto | **não** |
| (c) ao menos 50% de comandos corretos | **não** |

- **Parte da redução vem de agir menos:** os comandos corretos também caíram.
- Nenhuma pessoa cumpriu (b) e (c) ao mesmo tempo. A menor taxa foi de 12,3 falsos por minuto.
- Com confirmação, o máximo possível é 30 por minuto. A base fica perto disso: quase todo repouso virava comando.

## Todas as variantes

| Variante | Falsos/min | Corretos | Tempo até o comando |
|---|---|---|---|
| `direto`: sempre age | 60,0 | 57,8% | 3,0 s |
| `limiar` | 45,7 | 54,0% | 3,0 s |
| `limiar_confirma` | 26,3 | 50,7% | 4,0 s |
| **`repouso_confirma`** | **21,5** | **46,9%** | 4,0 s |
| `acaso`: mesmo número de comandos, sorteados | 23,7 | 39,4% | não se aplica |
| `so_olhos` | 25,0 | 45,3% | 4,0 s |

A variante principal fica pouco acima do acaso: 2 falsos a menos por minuto e 7,5 pontos a mais de comandos corretos.

## Por que falhou

1. **Esquerda x direita é fraco nesta base:** 56,9% [53,6; 60,1] em outro dia, contra cerca de 68% no Lee2019. Para acertar 60% dos comandos na calibração, o limiar teve de ficar muito baixo. Só 4 das 20 pessoas chegaram a 60%.
2. **Repouso e mão se parecem para o classificador:** AUC de 0,65 [0,57; 0,73], em que 0,5 é sorte e 1 é perfeito. Um falso por minuto exigiria disparar em só 1 de cada 30 repousos.

**Não dá para dizer quanto da queda no acerto vem da base e quanto vem das mudanças para uso ao vivo** (filtro causal, fontes só com o dia 1, várias janelas). Elas não foram testadas em separado.

### Com até 1 falso por minuto, o que restaria? (exploratório, limiar escolhido no teste)

| | Corretos com até 1 falso/min | Corretos com até 5 falsos/min |
|---|---|---|
| `limiar_confirma` | 2,4% | 9,7% |
| `repouso_confirma` | 7,4% [3,1; 11,8] | 19,9% [13,2; 26,5] |
| Melhor pessoa, `repouso_confirma` | 35,9% | 54,7% |

## O que os controles mostram (descritivo)

- **O sinal não vem só da pista.** Antes da seta, a AUC é de 0,49, como deve ser. Depois, fica entre 0,63 e 0,64 até o fim da tentativa. Aqui não aparece a queda vista na Fase 5.
- **Nem só dos olhos.** Descontar o EOG não muda nada (AUC de 0,65). Mas os olhos sozinhos também informam um pouco: 0,58 [0,52; 0,64].
- **Nem de 4–8 Hz:** nessa faixa, a AUC é de 0,53 e o lado fica em 50,2%.
- **Atualizar o alinhamento ajudou de novo:** +1,7 ponto [+0,4; +3,0] em esquerda x direita. É a quinta base com a mesma direção. Em repouso x mão, +0,01 de AUC [0,00; 0,02].
- **Sem piora clara ao longo dos dias:** a AUC vai de 0,64 a 0,67, do dia 2 ao 7. O acerto do lado cai de 58,4% para 54,5%; a tendência não foi testada.
- **No intervalo entre tentativas**, sem instrução, foram 22,2 falsos por minuto, parecido com o repouso instruído.
- **As pessoas variam muito:** a AUC vai de 0,26 a 0,91. Cinco passam de 0,80. Na pessoa 7, o detector funciona ao contrário.

## Verificações

| Item | Resultado |
|---|---|
| Decisões refeitas do sinal bruto por código separado | 0 de 57.234 diferem; limiares iguais nas 20 pessoas |
| Protocolo e congelamento | enviados antes do download dos dias 2 a 7; 9 arquivos sem alteração; pontuado uma vez |
| Futuro não muda o passado; rótulos do teste não entram na decisão | verificado com sinal sintético |
| Dias 2 a 7 fora do treino e do limiar | verificado: fontes e calibração só leem o dia 1 |
| Rótulos embaralhados, dia 1 | AUC de 0,486 no EEG e 0,494 nos olhos |
| Exclusões | nenhuma pessoa e nenhum dia; poucas tentativas inválidas |
| Regra de parada no dia 1 | seguiu **no limite**: 11 de 20 pessoas, com mínimo de 11 |

A conferência usa os mesmos arquivos extraídos e os mesmos rótulos. Ela não refaz o download nem os controles.

## O que não dá para concluir

- **Que nenhum método consiga.** Testamos CSP+LDA com 8 canais. Redes neurais, mais canais ou outro tipo de sinal não foram testados aqui.
- Que a taxa no dia a dia seja esta. Fala e movimento tendem a piorá-la, e uma pessoa treinada com retorno visual poderia melhorá-la.
- Que a ordem dos dias esteja certa: ela segue a numeração dos autores, sem data para conferir.

## O que isso muda

- **Imagética motora com 8 canais, sozinha, não serve hoje como comando contínuo.** Funciona melhor quando o sistema sabe que a pessoa vai comandar.
- Não recomendo procurar outra configuração nesta base: os dias de teste já foram vistos.
- Caminho sugerido: um "liga e desliga" separado da imagética, como SSVEP ou P300, testado com a mesma métrica. **É hipótese**, não resultado.

## Base e reprodução

Zhou, Q. et al. *Relative Power Correlates With the Decoding Performance of Motor Imagery Both Across Time and Subjects*. Front. Hum. Neurosci. 15:701091, 2021. [doi:10.3389/fnhum.2021.701091](https://doi.org/10.3389/fnhum.2021.701091), consultado pelo PubMed. Dados: NEMAR `nm000237` v1.1.0, doi:10.82901/nemar.nm000237, CC-BY-4.0.

```bash
python experimentos/testes/teste_fase6.py <PASTA_NOVA> testes.txt
python experimentos/fase6_dados.py baixar   <METADADOS> <SINAIS> 1-7
python experimentos/fase6_dados.py preparar <SINAIS> <COVS> 1 && python experimentos/fase6_dados.py preparar <SINAIS> <COVS> 2-7
python experimentos/fase6_neutro.py parada  <COVS> <SAIDA>
python experimentos/fase6_neutro.py rodar   <COVS> <DECISOES>
python experimentos/fase6_neutro.py relatar <DECISOES> <SAIDA>
python experimentos/testes/conferencia_fase6.py <SINAIS> <DECISOES>      # cerca de 8 min
```
