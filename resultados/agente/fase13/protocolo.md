# Fase 13: protocolo (confirmar a calibração no próprio dia)

O Breno pediu a fase em 29/12/2026. Enviado **antes** de baixar qualquer EEG da base.

## O que se confirma

Na Fase 12, exploratória, usar só os 40 primeiros exemplos do dia, sem alinhar e sem outras pessoas, deu 66,1%, contra 62,2% da calibração de outro dia. A receita foi escolhida olhando aqueles resultados. Aqui ela é testada, sem nenhum ajuste, em pessoas novas.

## Base

**Stieger2021** ([artigo](https://doi.org/10.1038/s41597-021-00883-1), [Figshare 13123148](https://doi.org/10.6084/m9.figshare.13123148)), 62 pessoas **saudáveis**. Até aqui só li o artigo, a descrição e a lista de arquivos.

- **Tarefa usada:** mover um cursor para cima, **imaginando as duas mãos**, ou para baixo, **descansando** ("limpe a mente"). São cerca de 150 tentativas por sessão. As tarefas de esquerda/direita e em duas dimensões ficam fora.
- **Ordem misturada** dentro de cada bloco. O alvo aparece no alto ou embaixo da tela por 2 s; depois, o cursor se move por até 6 s.
- **Três sessões por pessoa**, por causa do tamanho (377 GB ao todo): a **2** é a calibração antiga; a **4** e a **7** são os dias de uso. A 1 ficou fora por ser anterior, cerca de 8 semanas.

**Diferenças em relação aos pacientes:** pessoas saudáveis; o repouso é um comando; há retorno na tela; os olhos podem ir para cima ou para baixo.

## Método, igual ao da Fase 12

- 7 eletrodos, 8–30 Hz, filtro só de ida, janelas de 2 s, CSP + LDA.
- Tempo contado **a partir do aparecimento do alvo**: janelas que começam em 1,0, 1,25 e 1,5 s. A última termina em 3,5 s. Tentativa com menos de 1,5 s de cursor sai, para todas as opções.
- Cada tentativa é filtrada à parte, desde 2 s antes do alvo. O alinhamento usa só as tentativas desta tarefa.
- Cada tentativa dá **um** exemplo. São 40 tentativas, entre 5 e 7 minutos.
- **ontem:** outras 61 pessoas + 80 exemplos da sessão 2 (peso 16), alinhamento atualizado só com o passado.
- Teste: do exemplo 41 em diante, as mesmas tentativas para todas as opções. Sessão com menos de 20 exemplos de teste sai.
- As marcas de artefato e de canal ruidoso dos autores não são usadas. Eletrodo parado em mais de 20% dos exemplos sai do conjunto da pessoa.

## Testes principais

Unidade: pessoa, média das sessões 4 e 7. Wilcoxon bilateral, uma só rodada, Holm para dois.

| | Teste | Confirma se |
|---|---|---|
| **T1** | **só hoje, 40 exemplos, sem alinhar − ontem** | diferença positiva e p de Holm < 0,05 |
| **T2** | hoje (40) + ontem − ontem | idem |

**Relevância:** só chamo de útil um ganho médio de **2 pontos ou mais**, a margem da Fase 12.

**Poder:** com 62 pessoas, detecta-se 0,40 desvio-padrão no pior caso. Com a variação da Fase 12 no T1 (8,7 pontos), são cerca de 3,5 pontos.

## Integridade, antes de pontuar

1. **Antes do alvo:** de 2 s antes até o alvo aparecer, treino nos 40 primeiros e teste no resto. A ordem é misturada, então tem de dar 50%. Se p < 0,05, **paro**.
2. **Cópias** entre todas as sessões, limite 0,9. As pessoas envolvidas saem; mais de três, **paro**.
3. **Rótulos embaralhados**, 5 sorteios. Paro se *só hoje, sem alinhar (40)* ficar a mais de 3 pontos de 50%. As outras opções são só relatadas: em *ontem*, todas as pessoas usam quase as mesmas fontes, e um sorteio desloca o grupo inteiro junto.

## Secundários: descritivos, sem correção, lista fechada

1. Todas as opções da Fase 12, com 20, 40 e 80 exemplos (com 80, teste do 81 em diante), AUC, e cada sessão.
2. Pessoas com 60% e 70% ou mais.
3. **De onde vem o sinal**, com a receita de 40 exemplos: eletrodos da testa em 0,5–8 Hz (olhos) e da parte de trás da cabeça em 8–30 Hz (visão e atenção), contra os motores.
4. Intervalo em dias entre as sessões, se os arquivos trouxerem datas (só o intervalo será publicado).

## O que não se poderá concluir

- **Que funcione em pacientes.** São pessoas saudáveis.
- Que o sinal seja imagética motora, se a testa ou a parte de trás acertarem parecido.
