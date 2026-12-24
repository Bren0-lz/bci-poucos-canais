# Fase 6: protocolo (ficar parado em repouso)

Enviado **antes** de baixar qualquer EEG da Zhou2020. Até aqui só foram lidos metadados e o artigo. O Breno aprovou a Fase 6 com esta base, os limites sugeridos na [proposta](proposta.md) e a calibração também do repouso.

## Teste principal, único

**`repouso_confirma` dispara menos comandos falsos que `limiar_confirma`**, com 8 canais, calibração no dia 1 e teste nos dias 2 a 7.

- **Métrica:** comandos falsos por minuto de repouso instruído. Unidade: pessoa, com a média simples dos dias válidos.
- **Teste:** Wilcoxon pareado bilateral, uma só vez.
- **Sucesso exige os três:** (a) diferença média negativa e p < 0,05; (b) média de `repouso_confirma` de até 1 falso por minuto; (c) ao menos 50% dos comandos de mão corretos em `repouso_confirma`, na média das pessoas.
- Cumprir só (a) não é sucesso. O resultado sai de qualquer forma, e nada será ajustado e rodado de novo.
- Falsos e acertos aparecem **sempre juntos**: reduzir os falsos por agir menos não é avanço.

**Expectativa registrada:** (b) é difícil. Um falso por minuto equivale a disparar em 1 de cada 30 repousos. No artigo, mão direita x repouso, dentro do dia, com 26 canais, fica em 69% (relatado por terceiros).

## Base

**Zhou2020:** Zhou et al., *Relative Power Correlates With the Decoding Performance of Motor Imagery Both Across Time and Subjects*, Front. Hum. Neurosci. 15:701091, 2021, doi:10.3389/fnhum.2021.701091. Espelho NEMAR `nm000237`, versão 1.1.0, metadados no commit `6d13c4e`, CC-BY-4.0.
20 pessoas, 500 Hz, 833 gravações (18,7 GB), tamanho e SHA-256 pela chave de cada arquivo. O bruto é apagado depois da extração.

Resolvido desde a proposta, no artigo e no código do MOABB:
- **O repouso tem pista própria:** seta para cima, com a instrução de relaxar e não pensar em nada. Mãos: seta para a esquerda ou a direita. Pés: para baixo. A pista difere entre as classes, então a confusão visual da Fase 5 é possível aqui.
- Cada tentativa: 1 s de cruz, 5 s de tarefa a partir da seta, 3 s de intervalo.
- A referência fica no topo da cabeça, sem posição exata. Cz existe como canal; será conferido se não está parado.
- A correção publicada do artigo trata só das afiliações.

**Suposição que não dá para conferir:** `ses-0` a `ses-6` são os dias 1 a 7. A numeração é dos autores (`session_1` a `session_7`), mas o espelho traz a mesma data em tudo. Se estiver trocada, continua sendo teste em outro dia. A pessoa 20 tem 6 dias.

## Dados e separação

- **Canais:** FC3, FC4, C3, Cz, C4, CP3, CPz, CP4. EOG horizontal e vertical só nos controles.
- **Calibração do alvo:** dia 1, as 40 primeiras tentativas de mão e os repousos intercalados até a última delas (cerca de 20). Ao vivo, sem os pés, seriam cerca de 9 minutos.
- **Fontes:** o **dia 1** das outras 19 pessoas, inteiro. **Nenhum dado dos dias 2 a 7, de ninguém, entra em treino, limiar ou decisão de projeto.**
- **Pés:** fora do treino e das métricas. O sinal deles entra na referência de alinhamento, que não usa rótulo.
- **Ordem:** o dia 1 é baixado primeiro; os dias 2 a 7, só depois do congelamento enviado.

**Exclusões, sem olhar desempenho:** tentativa com outro evento a menos de 6 s, antes ou depois; valor não finito ou algum dos 8 canais parado entre −2 e +5 s. Dia com mais de 20% de tentativas inválidas ou menos de 20 repousos válidos sai.
Pessoa com o dia 1 inválido, ou menos de 4 dias de teste válidos, sai do teste principal. Artefatos de amplitude **não** são removidos: no uso real eles existem.

## Processamento, todo causal

- **Filtro:** Butterworth de ordem 4, 8–30 Hz, **só de ida**, no registro contínuo de cada gravação. Atraso relatado. Depois do filtro, uma amostra a cada duas (250 Hz).
- **Janela:** 2 s, covariância OAS. Uma decisão a cada 0,25 s. A primeira janela começa **1 s depois da pista**. As decisões saem de 3,0 a 5,0 s: 9 por tentativa.
- **Referência de alinhamento sem pista nem rótulo:** média das janelas de 2 s, sem sobreposição, de **todo** o registro. `R0` = trecho de calibração, com `n0` janelas. No dia de teste, `R = (n0·R0 + soma das janelas já encerradas antes da pista) / (n0 + quantas)`. Recomeça de `R0` a cada dia. Fontes: a própria média do dia 1.
  É o princípio da Fase 1; muda a unidade, de tentativa para janela, porque em uso contínuo não há tentativa.
- **Classificadores:** CSP (6 filtros) + LDA com encolhimento, como na base. Um separa esquerda x direita; outro, repouso x mão, com peso igual para as duas classes. Treino com janelas que começam 1, 2 e 3 s após a pista. O alvo é repetido até pesar como uma fonte, regra já usada.

## Regra de ação e variantes

| Variante | Quando age | Papel |
|---|---|---|
| `direto` | sempre, no lado mais provável | tamanho do problema |
| `limiar` | a probabilidade do lado passa do limiar | separa o efeito da confirmação |
| `limiar_confirma` | o mesmo lado passa do limiar em 5 decisões seguidas (1 s) | **base** |
| `repouso_confirma` | a probabilidade de "mão" passa do limiar **e** o lado é o mesmo em 5 decisões seguidas | **principal** |
| `acaso` | o mesmo número de comandos da principal em cada dia, em tentativas de mão ou repouso sorteadas (valor esperado, por conta) | referência |
| `so_olhos` | a principal, só com EOG horizontal e vertical, em 0,5–8 e 8–30 Hz | controle |

- Depois de um comando, 2 s de pausa. O estado recomeça a cada tentativa.
- **Falsos por minuto** = comandos em repouso ÷ (2 s x repousos válidos). O mesmo denominador vale para todas. Com confirmação, o máximo possível é 30 por minuto.
- **Tentativa de mão:** vale o primeiro comando: correto, trocado ou perdido. Tempo contado da pista.
- **Limiar:** fixado no dia 1, por pessoa e por variante, com 4 blocos cronológicos de 10 tentativas de mão (treina com fontes e 3 blocos, mede no que ficou de fora). É o **maior** limiar, de 0,01 em 0,01, que acerta ao menos 60% dos comandos. Se nenhum chegar, o que acerta mais; no empate, o maior.

## Regra de parada, medida só no dia 1

Modelos treinados com fontes e calibração, testados no resto do dia 1. Nota da tentativa: média das 9 decisões. **Os dias 2 a 7 não serão baixados se:**
1. repouso x mão superar o acaso (Mann-Whitney unilateral, p < 0,05) em 10 ou menos das 20 pessoas; **ou**
2. a AUC média de `so_olhos` for igual ou maior que a do EEG.

O dia 1 serve ainda para conferir formato, rótulos e código. Nenhum parâmetro acima será escolhido por ele. Se algo precisar mudar por erro, a mudança é registrada antes do congelamento.

## Secundários: descritivos, sem correção, lista fechada

1. Cada variante: falsos/min, corretos, trocados, perdidos, tempo. Por dia e por pessoa.
2. AUC de repouso x mão e acerto de esquerda x direita por dia, com a referência atualizada e com `R0` fixo.
3. **Dependência da pista:** AUC conforme o início da janela, de −2 a +3 s. Com a janela toda antes da pista, tem de dar 50%. E `limiar_confirma` x `repouso_confirma` com tudo 1 s mais tarde: 5 decisões, de 4,0 a 5,0 s, denominador de 1 s.
4. **Olhos:** as duas variantes com o EOG descontado do EEG na mesma faixa, com coeficientes da calibração de cada um.
5. **Faixa:** as duas variantes só com 4–8 Hz.
6. **Limiar ideal**, escolhido olhando o teste (**não utilizável, só diagnóstico**): falsos/min quando 50% dos comandos estão corretos.
7. **Repouso não instruído:** as duas variantes no intervalo entre tentativas, com janelas inteiras depois do fim da tarefa (decisões de 7,0 a 9,0 s após a pista).

Se o acerto cair perto do acaso longe da pista, ou se `so_olhos` igualar o EEG, isso limita a conclusão, mesmo com o critério atendido.

## Verificações antes do congelamento

Dados sintéticos com resposta conhecida; trocar o futuro não muda decisões passadas; trocar rótulos do teste não muda decisões; alvo fora das fontes; rótulos embaralhados perto de 50%. Depois do resultado, as decisões principais são refeitas por código separado.

## O que não se poderá concluir

Uso ao vivo, com pacientes, com hardware barato ou por horas seguidas. Repouso de laboratório, sentado e em silêncio, é mais fácil que o dia a dia. São cerca de 12 minutos de repouso por pessoa: distingue 1 de 10 falsos por minuto, não "um por hora".

## Emenda 1, antes de baixar qualquer EEG

1. **Artefatos na referência.** `R` agora inclui o intervalo entre tentativas, onde há mais movimento, e uma só janela com potência enorme dominaria a média. Janela cuja potência total passa de 3 vezes a mediana da calibração (nas fontes, do próprio dia 1) é reduzida a esse teto **ao calcular `R`**. As janelas de decisão não mudam.
2. **Repouso x mão usa potência absoluta.** Os atributos da base dividem a potência de cada filtro pela soma, o que apaga a queda geral de potência durante a imagética, principal diferença esperada em relação ao repouso. Aqui, o classificador de repouso x mão usa o logaritmo da potência sem essa divisão; o alinhamento já a põe em relação à média do dia.
   Esquerda x direita continua como na base.
3. **Limiar da probabilidade de "mão":** de 0,00 a 0,99. O do lado: de 0,50 a 0,99. "Passar" é ser estritamente maior.

## Emenda 2, com o dia 1 baixado, antes de medir qualquer acerto e antes dos dias 2 a 7

O dia 1 foi conferido só quanto a formato, amplitude e sentido dos rótulos:
- Os rótulos são plausíveis: a potência de 8–30 Hz cai nas mãos em relação ao repouso, e cai mais do lado oposto à mão imaginada.
- **Cada gravação começa com um salto de amplitude** de cerca de 1 s, já presente no arquivo, com potência até 470 mil vezes a mediana. Está fora das tentativas. Na referência de alinhamento, o teto da Emenda 1 o contém.
- **Mudança:** no controle dos olhos (secundário 4), a regressão usa só o trecho de −2 a +5 s em torno das pistas da calibração. Com o registro inteiro, o salto, comum ao EEG e ao EOG, dominaria os coeficientes.

Nada mais muda. Tentativas com artefato continuam nos dados.
