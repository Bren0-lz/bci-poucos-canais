# Fase 15: protocolo (é a tarefa ou é a tela?)

Escrito em 29/12/2026, a pedido do Breno, e enviado **antes** de baixar os arquivos.

## Pergunta

Na tarefa cima x baixo, o programa separa *imaginar as duas mãos* (alvo no alto) de *descansar* (alvo embaixo). Ele lê **a tarefa** ou **a posição do alvo na tela**?

## A ideia

A Stieger2021 tem também uma tarefa com quatro alvos:

| Alvo | Posição vertical | O que a pessoa faz |
|---|---|---|
| Alto | alto | imagina as duas mãos |
| **Lados** | **meio** | **imagina uma mão** |
| Baixo | baixo | descansa |

O programa aprende só com cima x baixo e recebe os quatro alvos, sem novo treino.

- Se lê a **tarefa**, os lados devem parecer com o alto: longe do descanso.
- Se lê a **posição**, os lados devem ficar no meio.

## Medida

Com a nota que o programa dá a cada tentativa, em cada sessão:

- *lados x baixo*: chance de uma tentativa de lado ter nota maior que uma de baixo (AUC);
- *alto x lados*: chance de uma de alto ter nota maior que uma de lado;
- **índice de tarefa = (lados x baixo) − (alto x lados).** Positivo: os lados estão mais perto do alto. Zero: no meio. Negativo: mais perto do descanso.

## Dados e método

- 62 pessoas, sessões 2, 4 e 7. A tarefa de quatro alvos **nunca foi aberta** em sessão nenhuma. Nestas três sessões, da tarefa cima x baixo só vi controles (Fase 13).
- Em toda sessão, as gravações se alternam na mesma ordem: 3 de lados, 3 de cima/baixo, 3 de quatro alvos, duas vezes.
- **Treino:** as 150 tentativas de cima x baixo da mesma sessão. **Teste:** a tarefa de quatro alvos da mesma sessão. Sem alinhamento e sem outras pessoas.
- 7 eletrodos, 8–30 Hz, filtro só de ida, CSP + LDA, janelas de 1 s em 0,5, 0,75 e 1,0 s depois do alvo, como na Fase 14. Terminam antes de o cursor se mover.
- **Só conta a primeira tentativa de cada quarteto**, cerca de 38 por sessão. Os alvos vêm em grupos de quatro, um de cada; só o primeiro é imprevisível. Medido pela sequência, sem EEG.
- Sessão com menos de 95% dos quartetos completos sai. Tentativa com eletrodo parado sai.
- Unidade: pessoa, média das sessões.

**Régua dos olhos.** O mesmo é feito com a testa em 0,5–8 Hz, que registra sobretudo olhos. Ela mostra, na prática, que índice dá um programa que lê o olhar.

## Testes principais (Wilcoxon bilateral, uma rodada, Holm para dois)

| | Teste |
|---|---|
| **T1** | índice de tarefa dos eletrodos motores contra zero |
| **T2** | índice dos motores − índice da testa |

## Como vou ler, decidido agora

| Resultado | Leitura |
|---|---|
| T1 e T2 positivos, p de Holm < 0,05 | O programa lê **mais a tarefa que a posição vertical** |
| Só T1 positivo | Inconclusivo: um programa que lê os olhos daria parecido |
| T1 negativo, p < 0,05 | Os lados parecem descanso: **não** reconhece imaginar uma mão |
| T1 sem significância | Inconclusivo. **Não** prova que é a tela |

**Condição:** *alto x baixo* nos quatro alvos precisa ter AUC média de 0,55 ou mais nos motores. Abaixo disso, não há sinal para responder.

## Integridade, antes de pontuar

1. **Antes do alvo:** o mesmo programa treinado, aplicado às janelas de −1,5, −1,25 e −1,0 s. T1 e T2 refeitos ali. **Se algum tiver p de Holm < 0,05, a fase termina, sem emenda.**
2. **Rótulos de treino embaralhados**, 5 sorteios: paro se o índice médio passar de 0,03, para mais ou para menos.
3. Cópias: os arquivos são os mesmos da Fase 13, pelo MD5, onde não houve nenhuma. Não repito.

## Secundários: descritivos, sem correção, lista fechada

1. As três AUCs para motores, testa e parte de trás; índice da parte de trás.
2. Lado esquerdo e direito em separado.
3. Proporção de tentativas classificadas como *imaginando*, por alvo.
4. Todas as tentativas, e não só a primeira do quarteto.
5. Janelas de 2 s, que incluem até 1 s de cursor.

## O que não se poderá concluir, mesmo com T1 e T2 positivos

- **Que seja imagética motora.** Imaginar também exige mais atenção e esforço que descansar, e isso muda o ritmo do cérebro inteiro.
- Que a posição não pese nada. O teste compara os dois, não exclui um.
- Que valha para pacientes: são pessoas saudáveis.
- Uma mão dá um sinal mais fraco que duas. Isso puxa o índice **para baixo**, contra a hipótese da tarefa.
- O índice cresce com a força do sinal. Se a testa separar *alto x baixo* bem pior que os motores, o T2 pode dar positivo só por isso. Por essa razão, as duas AUCs de *alto x baixo* aparecem junto do T2 na leitura.
