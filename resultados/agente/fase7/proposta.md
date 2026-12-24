# Fase 7: proposta de um "liga e desliga" separado da imagética

**Proposta para decisão do Breno.** Nada foi executado: nenhum EEG baixado, nenhum acerto calculado. Foram lidos só metadados públicos e artigos. Os limites numéricos são **sugestões**.

**Recomendação:** testar um interruptor por SSVEP na parte de SSVEP do Lee2019, com as mesmas 54 pessoas da imagética, em outro dia. O P300 fica como plano B.

*SSVEP: ao olhar para uma luz que pisca 12 vezes por segundo, a parte de trás da cabeça responde nesse mesmo ritmo.*

## 1. Pergunta

Na [Fase 6](../fase6/resumo.md), o sistema disparou 21,5 comandos falsos por minuto em repouso. **Um interruptor visual consegue ficar em até 1 falso por minuto e ainda ligar quando a pessoa quer?**

E uma segunda pergunta, que decide o produto: **com esse interruptor funcionando, a imagética ainda é necessária para escolher o lado?**

## 2. O que já se sabe (relatado por terceiros)

Fonte dos artigos: PubMed. Foram lidos os resumos; do Lee2019, também o texto.

| Estudo | Resultado | O que ensina |
|---|---|---|
| Pfurtscheller et al., 2010, 6 pessoas ([doi](https://doi.org/10.1109/TNSRE.2010.2040837)) | SSVEP sozinho: **5,4** falsos/min em repouso; com um interruptor por imagética, **1,5** | nem o SSVEP garante a meta de 1. Lá os papéis eram invertidos: a imagética ligava, o SSVEP comandava |
| Pan et al., 2013 ([doi](https://doi.org/10.1109/TNSRE.2013.2253801)) | exigir que o botão vença outros botões que piscam reduz os falsos | é a variante principal sugerida aqui |
| Lee et al., 2019, 54 pessoas ([doi](https://doi.org/10.1093/gigascience/giz002)) | acerto médio: SSVEP 95,1%, P300 96,7%, imagética 71,1%; cerca de 10% das pessoas não controlam bem o SSVEP | o sinal visual é muito mais forte, mas não serve para todos |
| Pinegger et al., 2015, 21 pessoas ([doi](https://doi.org/10.1088/1741-2560/12/1/014001)) | P300 distingue "quer comandar" de "não quer" em mais de 95% | o P300 é alternativa real |

SSVEP com 4 opções acerta 95% **quando se sabe que a pessoa está olhando para uma delas**. Isso não mede falsos em repouso, que é o ponto desta fase.

## 3. Por que SSVEP primeiro

| | SSVEP | P300 |
|---|---|---|
| Canais | poucos, na parte de trás da cabeça | mais espalhados |
| Calibração | pode dispensar | costuma precisar |
| Tempo até ligar | 3 a 4 s no desenho abaixo | depende de várias repetições; não estimado aqui |
| Dados públicos para medir falsos | sim, com limites | não achei base aberta com a pessoa ignorando os estímulos |
| Incômodo | luz piscando cansa | menos, mas também cansa |

**Riscos do SSVEP que nenhum teste em gravações resolve:**
- Luz piscando pode provocar crise em pessoas com epilepsia fotossensível. Qualquer teste com gente exige triagem, profissional de saúde e comitê de ética.
- Depende de controlar o olhar. Parte dos pacientes não consegue.

## 4. Bases candidatas

Contagens feitas aqui, nos eventos do espelho NEMAR.

| Base | Pessoas, dias | Serve? |
|---|---|---|
| **Lee2019, SSVEP** (`nm000273`, 18,1 GB, CC-BY-4.0) | 54; 2 dias | **recomendada.** 4 luzes (5,45, 6,67, 8,57 e 12 Hz), 100 tentativas de 4 s por dia. São **as mesmas pessoas e os mesmos dias** da imagética. Esta parte nunca foi baixada neste projeto |
| Kalunga2016 (`nm000123`, 0,1 GB) | 12 | **não recomendo como teste principal.** É a única com repouso instruído e luzes piscando à vista, mas são só 8 repousos por gravação (de 1 a 3 min por pessoa). Em 23 das 30 gravações, eles vêm **em bloco, no começo**, e as "sessões" ficam a minutos umas das outras (só uma, a 7 dias) |
| Guttmann-Flury2025 (`nm000310`, 2,2 GB) | 11 no espelho; até 3 dias | pequena; útil depois, porque tem rastreador de olhos |

### O que o Lee2019 permite medir, e o que não permite

| Situação sem intenção de ligar | Quanto há por pessoa, no dia de teste | Dificuldade |
|---|---|---|
| **A.** Olhando para **outra** luz, com a do interruptor piscando ao lado | 75 tentativas, 5 min | alta |
| **B.** Intervalo entre tentativas | cerca de 10 min | média |
| **C.** Fazendo imagética motora, sem luzes | cerca de 18 min | baixa para o SSVEP |
| **D.** Luzes piscando e a pessoa olhando para o nada | **não existe** | é o caso mais comum no uso real |

**A falta de D é a principal limitação.** A é um substituto: a luz do interruptor está à vista, mas a pessoa atende a outra. O Kalunga2016 entraria só como descrição de D.

## 5. Desenho sugerido

- **Canais do interruptor:** só O1, Oz e O2.
- **Separação:** dia 1 para limiar e escolhas; dia 2 só para o teste. Limiar com os dados do dia 1, código congelado antes de baixar o dia 2, uma rodada.
- **Frequência do interruptor:** uma das 4, escolhida pelo dia 1 com todas as pessoas juntas. As de 8,57 e 12 Hz caem na faixa do ritmo alfa, que sobe em repouso e pode causar falsos.
- **Tudo causal:** janelas de 2 s, uma decisão a cada 0,25 s, confirmação de 1 s. O interruptor liga entre 3 e 4 s.

| Variante (máximo de 6) | Papel |
|---|---|
| 1. `cca`: a resposta na frequência do interruptor passa do limiar | tamanho do problema |
| 2. `cca_confirma`: a mesma, por 1 s seguido | **base** |
| 3. `cca_concorre`: passa do limiar **e** vence as outras 3 frequências, por 1 s | **principal** |
| 4. `treinada`: modelo com exemplos do dia 1 da própria pessoa | mostra se calibrar vale a pena |
| 5. `acaso`: o mesmo número de acionamentos, sorteados | referência |
| 6. `so_testa`: a principal com Fp1 e Fp2 | controle: os olhos sozinhos bastariam? |

**Teste principal, único:** falsos por minuto na situação A, variante 3 contra a 2, no dia 2, 54 pessoas, Wilcoxon pareado.

**Sucesso sugerido, todos:** (a) menos falsos que a base, p < 0,05; (b) média de até 1 falso por minuto em A **e** em B; (c) liga em ao menos 80% das tentativas em que deveria.

**Parada sugerida, só com o dia 1:** parar se as 4 luzes forem distinguidas em menos de 70% com 3 canais, ou se a mediana de falsos passar de 5 por minuto.

**O que a duração permite:** com 5 min por pessoa em A, zero falsos ainda é compatível com até 0,6 por minuto. Com 54 pessoas, detecta-se uma diferença de cerca de 0,4 desvio-padrão (80% de poder). **Não permite afirmar "um falso por hora".**

## 6. A segunda pergunta: para que serve a imagética depois disso?

**O interruptor evita disparos, mas não corrige o lado errado.** Se ele ligar em 90% das vezes e a imagética acertar 68% do lado, só cerca de **61%** dos comandos sairão certos (conta ilustrativa, não resultado).

Com as mesmas 54 pessoas, dá para comparar sem custo extra, de forma descritiva:

| Caminho | Como funciona | O que esperar |
|---|---|---|
| **Híbrido** | SSVEP liga, imagética escolhe o lado | limitado pelos 68% da imagética |
| **Só SSVEP** | uma luz para cada comando | provavelmente mais certeiro, mas a pessoa não imagina movimento |

Se o objetivo for **controlar um aparelho**, o SSVEP sozinho pode bastar. Se for **reabilitação**, a imagética é parte do exercício, e o interruptor serve para iniciar cada repetição. Essa escolha é do projeto, não do algoritmo.

## 7. Efeito no equipamento

A montagem atual tem 8 canais sobre a área motora e **nenhum** na parte de trás. Há duas saídas:
- **5 motores + 3 occipitais**, mantendo 8 canais. Falta saber quanto a imagética perde. Dá para medir no Lee2019, de forma descritiva.
- **8 + 3 = 11 canais**, com mais custo e mais tempo de montagem.

## 8. Limites, custo e decisões

**Limites.** O Lee2019 já foi muito usado na imagética; a parte de SSVEP é nova para o projeto, mas as pessoas são as mesmas. O híbrido seria montado juntando gravações separadas: ninguém fez as duas tarefas em sequência. Pessoas jovens e saudáveis, em laboratório. Nada permite conclusão clínica.

**A conferir antes de congelar:** quanto o olhar entrega a resposta, porque cada frequência fica sempre na mesma posição da tela (daí o controle `so_testa`); como o espelho marca o repouso de 1 minuto descrito no artigo; a licença, que difere entre as partes da base.

**Custo:** 18,1 GB de download e CPU, sem serviço pago. É uma execução de porte parecido com o da Fase 6.

**O Breno precisa decidir:**
1. Rodar a Fase 7 com o SSVEP do Lee2019?
2. Os limites servem: até 1 falso por minuto e ligar em ao menos 80% das vezes?
3. O produto é para **controle** ou para **reabilitação**? Isso define se o caminho híbrido faz sentido.
4. Uma luz piscando é aceitável para o público pretendido? Se não for, vale começar pelo P300 ou por outro tipo de interruptor.
