# Fase 3: por que parte das gravações fica perto do acaso?

**Não há uma causa única.** Das 22 gravações que ficavam em até 58% com o alinhamento `fixo`, 10 são recuperadas por outro método, 7 delas já só com a atualização da Fase 1;
3 não têm sinal detectado; e 9 ficam indefinidas. **Nem a "falha entre dias" nem a "ausência de sinal" domina.** Com 100 tentativas por dia, boa parte dessas gravações não pode ser classificada com segurança.

Fase descritiva: nada aqui é "candidato". Os perfis descrevem a gravação e o método, nunca a pessoa. Lee2019, 54 pessoas, 8 canais, 40 tentativas de calibração.

## Perfis

| Perfil | Recorte A: 22 com `fixo` | Esperado em 22 se nenhuma tivesse sinal | Recorte B: 15 com `cumulativo` | Esperado em 15 se nenhuma tivesse sinal |
|---|---|---|---|---|
| Recuperada por outro método | **10** | 0,5 | **5** | 0,3 |
| Falha entre dias | **0** | 0,0 | **0** | 0,0 |
| Sem sinal detectado com estes métodos | **3** | 15,6 | **3** | 10,7 |
| Indefinido | **9** | 5,9 | **7** | 4,0 |

Os 9 indefinidos do A: 4 têm sinal só no dia 1 e 5 são limítrofes. Os 7 do B: 4 e 3.

- **O zero de "falha entre dias" depende da precedência.** Cinco das 22 tinham sinal nos dois dias (pessoas 2, 10, 17, 22 e 53), mas outro método as recupera. Com a ordem inversa, declarada antes, a contagem é 5 recuperadas e 5 entre dias.
  Em 4 dessas 5, a atualização do alinhamento já basta para passar de 58%. No recorte B, só 1 das 15 tinha sinal nos dois dias.
- **As 3 sem sinal detectado** (11, 35 e 50) são as mesmas nos dois recortes. Medindo dentro da sessão só com um dos métodos, seriam de 2 a 4.
- **"Não detectado" não é "não existe".** Um acerto verdadeiro de 60% só seria detectado em 38% dos dias; de 65%, em 77%; de 70%, em 97%.

## Quem saiu da faixa com `cumulativo`

Das 22, **8 passaram de 58%**: 2, 4, 7, 10, 15, 17, 40 e 53 (de 54,9% para 63,4% em média). Quatorze continuam e uma entrou (25), o que dá as 15.

## Quanto é ruído?

| Medida | Observado | Esperado só por ruído [95%] |
|---|---|---|
| A: recuperadas por algum método | 10 | 4,5 [1; 8] |
| A: passam de 58% com `cumulativo` | 8 | 3,6 [1; 7] |
| **B: recuperadas por algum método** | 5 | **4,8 [2; 8]** |
| A: passariam de 58% em um novo teste, sem mudar nada | não medido | 6,5 de 22 |
| B: o mesmo | não medido | 3,8 de 15 |

- **No A, a recuperação passa do ruído.** Isso combina com o ganho da Fase 1.
- **No B, não passa.** As cinco recuperações são o que se espera ao escolher o melhor entre quatro métodos de mesma habilidade. Não há evidência de que trocar o classificador resolva essas gravações, o que combina com a Fase 2.

## Dentro da sessão e entre dias

| 8 canais | 54 pessoas [IC95] | 22 do A | 15 do B |
|---|---|---|---|
| Dia 1, só dados próprios | 67,6 [63,6; 71,6] | 57,8 | 56,2 |
| Dia 1, com transferência | 69,3 [65,4; 73,1] | 59,9 | 59,4 |
| Dia 2, só dados próprios | 69,1 [64,9; 73,2] | 58,5 | 53,4 |
| Dia 2, com transferência | **69,6** [65,9; 73,3] | 59,1 | 55,9 |
| Entre dias, `cumulativo`, 80 tentativas do dia 1 | **68,6** | 56,2 | 52,6 |

**Custo de mudar de dia:** treinar no próprio dia 2, com número parecido de tentativas, rende só +1,0 ponto [−0,2; +2,3] nas 54. No A são +2,9 [+0,5; +5,2] e no B +3,3 [+0,1; +6,6], mas esses grupos foram escolhidos
pelo mau resultado no mesmo dia 2, o que enviesa a comparação. Depois da Fase 1, resta pouco a recuperar da mudança de dia com esta família de métodos.

## 8 x 20 canais (exploratório, p sem correção)

| 20 menos 8 canais | 54 pessoas | 22 do A | 15 do B |
|---|---|---|---|
| Entre dias, `cumulativo` | +2,3 [+0,9; +3,6], p < 0,001 | +2,5 [0,0; +5,0] | +2,9 [+0,5; +5,4] |
| Dentro do dia 2, transferência | +2,8 [+1,6; +3,9], p < 0,001 | +1,4 [−0,6; +3,4] | +0,1 [−2,1; +2,3] |

A montagem de 20 canais rende mais na média das 54. Nos recortes, 10 das 22 e 4 das 15 passam de 58%, contra 8,6 de 20,9 e 2,8 de 13,9 esperadas sem diferença real entre as montagens. **Não há evidência de que os canais
extras resgatem justamente essas gravações.** O ganho parece ser geral.

## Dá para prever quem falhará, só com a calibração?

| Indicador | Spearman com o dia 2 [IC95] | AUC [IC95] | Sensibilidade | Especificidade |
|---|---|---|---|---|
| **`sep40` (principal)** | **+0,72 [+0,52; +0,84]** | 0,82 [0,68; 0,93] | 12/15 = 80% [55; 93] | 26/39 = 67% [51; 79] |
| `vc40` | +0,74 [+0,55; +0,85] | 0,86 [0,74; 0,95] | 12/15 = 80% [55; 93] | 26/39 = 67% [51; 79] |
| `sep100` (100 tentativas) | +0,74 [+0,57; +0,86] | 0,83 [0,70; 0,93] | 9/15 = 60% [36; 80] | 23/39 = 59% [43; 73] |

Leitura fixada antes: **informativo, mas insuficiente** para triagem, porque a especificidade ficou abaixo de 75%. O limiar foi escolhido fora da pessoa. A correlação é forte: quem separa bem as classes na calibração tende a ir bem no outro dia.
Mas 13 das 39 que acertam seriam acusadas por engano. É uma associação dentro do Lee2019, ainda sem confirmação em outra base.

## 70% parece alcançável só com algoritmo?

**Medido aqui** (média das 54 no Lee2019):
- 8 canais, 40 tentativas, entre dias: **68,3%** [64,4; 72,2]. Faltam 1,7 ponto. Treinar e testar no mesmo dia 2 dá 69,6% [65,9; 73,3], ainda abaixo de 70%.
- 20 canais, 40 tentativas, entre dias: 70,6% [66,8; 74,4], já conhecido desde a Fase 1.
- 8 canais, zero tentativas: 69,5% (`zero_cumulativo`, H2 da Fase 1) e 70,7% (`rpa_sem_rot`, exploratório na Fase 2). O segundo só passa de 70% por ser destacado depois entre várias células, e a variante não foi promovida.
- As 15 do B têm média de 51,9%; as outras 39, de 74,6%. As 3 sem sinal detectado pesam pouco: 49,3%.

**Hipótese, não resultado:**
- Chegar a 70% **de média** com 8 canais parece possível, mas com esta família (covariância de 8–30 Hz, CSP ou Riemann) o espaço que resta é de 1 a 2 pontos. Só em conta, bastaria que as 15 subissem 6 pontos, até 58%, com as demais iguais.
- Esse ganho precisaria vir de informação que as covariâncias em cache não têm: outras bandas ou padrões no tempo (Fase 4). Nada aqui garante que ela exista nessas gravações.
- Chegar a 70% **para cada pessoa** não parece realista só com algoritmo: 31 de 54 estão abaixo disso com a base atual, e 29 de 54 continuam abaixo treinando no próprio dia 2.

## O que não dá para concluir

- Que as 3 gravações não tenham sinal. Outros métodos, bandas ou montagens podem encontrá-lo.
- A causa de cada caso. "Indefinido" é o que os dados permitem dizer sobre 9 das 22 gravações.
- Que os dias sejam equivalentes: o acerto dentro da sessão usa 76 a 78 tentativas, pode treinar com tentativas posteriores ao teste e não é um limite máximo.

## Verificações

| Item | Situação | Evidência |
|---|---|---|
| Bases iguais às Fases 1 e 2 | verificado | 9 medidas, 54 pessoas, diferença 0 |
| Pessoa-alvo fora das fontes | verificado | pessoas 1, 27 e 54 nesta fase; nas 54 com a mesma função na Fase 2 |
| Blocos contíguos, 2 vizinhas de cada lado fora do treino | verificado | teste direto dos índices |
| Rótulos e dados do bloco testado não influem | verificado | 18 casos cada; trocar os rótulos do treino muda a previsão em 18 de 18 |
| Rótulos permutados perto de 50% | verificado | de 48,8% a 51,7% |
| Limiares fixados antes | verificado | protocolo enviado antes das medidas novas |
| Todas as medidas relatadas | verificado | `numeros.txt` e `por_pessoa.csv` |

As médias sob permutação não são exatamente 50% porque a proporção das classes varia entre os blocos (de 5 a 14 tentativas de uma classe em 20) e a permutação preserva isso. Os p usam a própria permutação; já o limiar binomial de 59, usado
nos métodos em separado, é aproximado.

## Como reproduzir

```bash
python experimentos/testes/teste_fase3.py <CACHE> testes.txt
python experimentos/fase3_perfis.py rodar <CACHE> <PASTA_NOVA>        # cerca de 53 min, 4 processos
python experimentos/fase3_perfis.py relatar <PASTA_NOVA> <SAIDA>
```
