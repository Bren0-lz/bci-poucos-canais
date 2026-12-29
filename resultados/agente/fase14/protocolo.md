# Fase 14: protocolo (a calibração no próprio dia, com ordem imprevisível)

O Breno pediu a fase em 29/12/2026. Enviado **antes** de baixar o EEG das sessões usadas.

## Por que uma fase nova

A Fase 13 parou em um controle: com o sinal anterior ao alvo, o programa já acertava. O resultado principal **não foi visto**. Aqui a pergunta é a mesma, com outro desenho.

## A ordem das tentativas, descrita só pela sequência (sem EEG)

Na tarefa cima x baixo da Stieger2021, cada sessão tem dois blocos de 75 tentativas. Dentro do bloco, elas vêm em pares, e **todo par tem uma de cada classe** (100% em 372 blocos).

- A **segunda** do par é sempre o oposto da primeira: previsível.
- A **primeira** é um sorteio: troca em relação à anterior em 50,1% das vezes.

## O que muda em relação à Fase 13

| Problema | Solução |
|---|---|
| Ordem previsível | **Só a primeira de cada par é pontuada.** Nada do passado ajuda a acertá-la. A segunda serve para treino e alinhamento |
| Exclusão desigual de tentativas curtas | **Nenhuma tentativa é excluída.** As janelas terminam em 2,0 s, e a tentativa mais curta acaba em 2,04 s |
| Retorno na tela, que pode denunciar a classe | As janelas terminam quando o cursor começa a se mover |
| Controles já vistos nas sessões 4 e 7 | **Outras sessões, nunca abertas:** a 3 é a calibração antiga; a 5 e a 6 são os dias de uso |

**As pessoas são as mesmas 62 da Fase 13.** Os controles delas já foram vistos em outras sessões, e por isso o teste vale um pouco menos do que em pessoas intocadas.

## Método

Receita da Fase 12, com janelas mais curtas, necessárias para caber antes do cursor:

- 7 eletrodos, 8–30 Hz, filtro só de ida, CSP + LDA. **Janelas de 1 s**, com início em 0,5, 0,75 e 1,0 s depois do alvo. Treino na primeira e na última; decisão pela média das três.
- **ontem:** outras 61 pessoas + 80 exemplos da sessão 3 (peso 16), alinhamento atualizado só com o passado, em janelas de 1 s, de 2 s antes a 2 s depois do alvo.
- **só hoje, sem alinhar:** as 40 primeiras tentativas do dia.
- **hoje + ontem:** as duas coisas.
- Teste: primeiras de par, da 41ª tentativa em diante, cerca de 56 por sessão. Medida: média do acerto nas duas classes.
- Eletrodo parado em mais de 20% das tentativas sai do conjunto da pessoa.

## Testes principais

Unidade: pessoa, média das sessões 5 e 6. Wilcoxon bilateral, uma só rodada, Holm para dois.

| | Teste | Confirma se |
|---|---|---|
| **T1** | **só hoje (40), sem alinhar − ontem** | diferença positiva e p de Holm < 0,05 |
| **T2** | hoje (40) + ontem − ontem | idem |

Só chamo de útil um ganho médio de **2 pontos ou mais**. Poder com 62 pessoas: 0,40 desvio-padrão no pior caso.

**Condição para o teste informar algo.** Antes do cursor, a pessoa pode ainda não estar imaginando. Se o *teto* (treino e teste na sessão inteira) ficar abaixo de 55%, direi que **não há sinal suficiente nesse trecho para responder**, qualquer que seja o p.

## Integridade, antes de pontuar

1. **Antes do alvo:** mesma receita, com janelas em −1,5, −1,25 e −1,0 s, que terminam até o alvo, e a mesma regra de pontuar só a primeira do par. **Se p < 0,05 contra 50%, a fase termina, sem emenda.** Há 5% de chance de isso acontecer à toa.
2. **Pares:** sessão em que menos de 95% dos pares tenham as duas classes sai.
3. **Cópias** entre sessões, limite 0,9. As pessoas envolvidas saem; mais de três, **paro**.
4. **Rótulos embaralhados**, 5 sorteios: paro se *só hoje, sem alinhar (40)* ficar a mais de 3 pontos de 50%.

## Secundários: descritivos, sem correção, lista fechada

1. Todas as opções da Fase 12, com 20, 40 e 80 tentativas, AUC, cada sessão, e pessoas com 60% e 70% ou mais.
2. **Janelas de 2 s**, com os mesmos inícios, que incluem até 1 s de cursor. Mais parecidas com as da Fase 12, mas com retorno na tela.
3. A segunda do par, para medir quanto a previsibilidade infla.
4. De onde vem o sinal: testa em 0,5–8 Hz e parte de trás em 8–30 Hz, contra os motores.
5. Intervalo em dias entre as sessões.

## O que não se poderá concluir

- Que funcione em pacientes: são pessoas saudáveis.
- Que o sinal seja imagética motora, se a testa ou a parte de trás acertarem parecido. O alvo aparece no alto ou embaixo da tela, e só isso já muda a resposta visual e o olhar.
