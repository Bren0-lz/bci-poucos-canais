# Fase 7: protocolo (controle por SSVEP que saiba ficar parado)

Enviado **antes** de baixar qualquer EEG das duas bases. Só metadados, artigos e o código do MOABB foram lidos. O Breno aprovou a [proposta, versão 2](proposta.md), com os limites sugeridos.

## O que mudou em relação à proposta, antes de qualquer dado

1. **Teste principal.** A proposta comparava os falsos de `concorre` e `limiar_confirma`. Mas as duas têm o limiar fixado para o mesmo teto de falsos no dia 1, então os falsos empatariam por construção. O teste passa a ser sobre os **comandos corretos** com esse mesmo teto. A comparação de falsos, como estava na proposta, continua relatada como secundária.
2. **Olhar parado (C):** no Kalunga2016 a marca do evento vem antes da resposta útil. O MOABB usa de 2 a 4 s depois dela, e a tentativa marcada dura 6 s. Uso de 2 a 6 s. São 2 s de decisão por repouso, cerca de **8 min no total**, e não 12.
3. **Nota de cada luz:** passa a ser medida em relação ao repouso das outras pessoas, porque a correlação de base difere entre frequências.

## Critério

**Teste principal, único:** `concorre` entrega mais comandos corretos que `limiar_confirma`, no dia 2 do Lee2019. Unidade: pessoa. Wilcoxon pareado bilateral, uma só vez.

**Sucesso exige os três:**
1. diferença média de corretos positiva e p < 0,05;
2. `concorre` com média de até 1 falso por minuto em **A**, em **B** e em **C**;
3. `concorre` com ao menos 80% de comandos corretos e no máximo 5% trocados, no Lee2019.

O que interessa ao produto são os itens 2 e 3; eles são relatados em separado, mesmo que o 1 falhe. Nada será ajustado e rodado de novo.

## Bases

- **Lee2019, SSVEP:** Lee et al., GigaScience, 2019, doi:10.1093/gigascience/giz002. NEMAR `nm000273` v1.0.8, metadados no commit `fd9760e`, CC-BY-4.0. 54 pessoas; `ses-0` é o dia 1 e `ses-1`, o dia 2. 100 tentativas por dia, 1000 Hz, fase de treino da gravação original.
  Luzes: 5,45 Hz embaixo, 6,67 à direita, 8,57 à esquerda e 12 em cima. A pessoa olha a luz destacada por 4 s; depois, cerca de 6,5 s sem luzes.
- **Kalunga2016:** Kalunga et al., Neurocomputing, 2016, doi:10.1016/j.neucom.2016.01.007. NEMAR `nm000123` v1.0.3, commit `aad54c3`, CC-BY-4.0. 12 pessoas, 30 gravações, 256 Hz. LEDs de 13, 17 e 21 Hz e 240 repousos olhando para um ponto fixo, com os LEDs piscando.

A ordem dos dias no Lee2019 é a da numeração dos autores.

## Sinal

- **Canais:** O1, Oz, O2, PO3, POz, PO4. Secundário: O1, Oz, O2. Controle: Fp1, Fp2.
- Butterworth de ordem 4, 3 a 45 Hz, **só de ida**, no registro contínuo. Lee2019: uma amostra a cada quatro depois do filtro (250 Hz).
- **Janela de 2 s, uma decisão a cada 0,25 s.** Tentativa: 9 decisões, com a janela toda dentro das luzes. Lee2019: de 2 a 4 s após a pista. Kalunga2016: de 4 a 6 s após a marca.
- **Intervalo (B):** janelas que começam ao menos 0,5 s depois de as luzes apagarem; 15 decisões, de 6,5 a 10 s após a pista (3,5 s).
- **CCA** entre os canais e seno e cosseno da frequência e do segundo harmônico, como no artigo do Lee2019. Não usa a fase nem o instante em que a luz acendeu.
- **Nota da luz** = (arco-tangente hiperbólico da correlação − média) ÷ desvio-padrão; média e desvio de cada frequência vêm do repouso das **outras** pessoas: intervalos do dia 1 (Lee2019) ou repousos (Kalunga2016).

## Regra de ação

Cada frequência do Lee2019 faz o papel de **neutra** uma vez; as outras três comandam. Todo resultado é a média das 4 rodadas de papéis. No Kalunga2016, as três comandam.

| Variante | Quando age |
|---|---|
| `direto` | sempre, na luz de comando com maior nota |
| `limiar_confirma` | a maior nota entre os comandos passa do limiar, a mesma luz, por 5 decisões seguidas (1 s) |
| `concorre` | a maior nota entre **todas** as luzes é de um comando e supera a segunda pelo limiar, a mesma luz, por 5 decisões seguidas |
| `treinada` | regressão logística com as 4 notas, treinada no dia 1 da própria pessoa (4 luzes e "nada", com os intervalos); a probabilidade de um comando passa do limiar por 5 decisões seguidas. Só no Lee2019 |
| `acaso` | o mesmo número de comandos da principal, em tentativas e luzes sorteadas (valor esperado) |
| `so_testa` | a principal com Fp1 e Fp2. Só no Lee2019 |

- Depois de um comando, 2 s de pausa. O estado recomeça a cada tentativa e a cada intervalo.
- **Limiar, um por pessoa e variante:** o menor em que a média das **outras** pessoas fica em até 1 falso por minuto. No Lee2019, no dia 1, em A **e** em B. No Kalunga2016, em C. Passo de 0,05; em `treinada`, de 0,01, com validação em 4 blocos dentro do dia 1.
- **Falsos por minuto** = comandos ÷ tempo de decisão (2 s por tentativa; 3,5 s por intervalo). Em A: tentativas em que a pessoa olha para a luz neutra.
- **Comando:** vale o primeiro da tentativa: correto, trocado (outra luz de comando) ou perdido.

## Exclusões, sem olhar desempenho

Tentativa com valor não finito ou canal parado, entre os 6 principais, de 0 a 4 s (Kalunga2016: 2 a 6 s). Dia com mais de 20% de tentativas inválidas sai. Sem dia 1 válido, a pessoa não entra nem como referência. Artefatos não são removidos.

## Separação e ordem

1. Este protocolo; código e testes com sinal sintético.
2. Só o dia 1 do Lee2019. Do Kalunga2016, só a pessoa 1, **apenas para conferir a leitura do arquivo**; nenhuma nota será calculada.
3. **Regra de parada no dia 1:** não seguir se (a) as 4 luzes forem distinguidas em menos de 70%, pela maior nota média das 9 decisões; ou (b) `concorre`, com o limiar das outras pessoas, acertar menos de 50% dos comandos.
4. Congelamento enviado. Só então: dia 2 do Lee2019 e o restante do Kalunga2016. Uma rodada, pontuada uma vez.
5. Decisões principais refeitas por código separado.

## Secundários: descritivos, lista fechada

1. Todas as variantes: falsos, corretos, trocados, perdidos e tempo; por luz neutra.
2. Falsos de `concorre` x `limiar_confirma` (o teste da proposta).
3. Três canais: `concorre` só com O1, Oz e O2, nas duas bases.
4. Quantas pessoas cumprem sozinhas os limites (até 1 falso/min em A e B; 80% corretos).
5. SSVEP (maior nota média, 4 luzes) x imagética (`cumulativo` da Fase 1, 2 lados) nas mesmas pessoas, dia 2.
6. Híbrido: uma luz liga, a imagética escolhe o lado. Corretos = proporção em que liga x acerto da pessoa na imagética.
7. **Limiar ideal**, escolhido no teste (**não utilizável**): corretos com até 1 falso por minuto.
8. Kalunga2016 com os repousos em bloco e misturados, em separado.

## O que não se poderá concluir

- Uso ao vivo, com pacientes, com aparelho real ou por horas. Pessoas jovens e saudáveis.
- **Que a resposta venha só do cérebro.** Cada luz fica sempre na mesma posição, e o olhar acompanha. Se `so_testa` funcionar, os olhos bastam em parte.
- Que o EEG seja melhor que um rastreador de olhos: não há comparação.
- C tem 12 pessoas e cerca de 8 min: medir 1 falso por minuto teria intervalo de aproximadamente 0,4 a 2,0.

## Emenda 1, antes de baixar qualquer EEG

**Margem na calibração.** O limiar passa a ser o menor em que a média das outras pessoas fica em até **0,5** falso por minuto, e não 1. Mirar exatamente o limite faria o teste passar ou falhar quase por sorteio, em A, B e C ao mesmo tempo. O limite avaliado continua sendo 1. O secundário "limiar ideal" também usa 1.
