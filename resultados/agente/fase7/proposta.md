# Fase 7: proposta de controle por luzes (SSVEP) que saiba ficar parado

**Aprovada e executada em 24/12/2026: ver o [resumo](resumo.md) e o [protocolo](protocolo.md), que muda o teste principal.** O texto abaixo é o da proposta, escrito antes de qualquer dado.

**Versão 2, de 24/12/2026.** O Breno definiu que o produto é para **controlar um aparelho**, e não para reabilitação. O caminho principal deixou de ser "luz que liga, imagética que escolhe o lado" e passou a ser **uma luz para cada comando, sem imagética**. A versão 1 está no histórico do Git.

*SSVEP: ao olhar para uma luz que pisca 12 vezes por segundo, a parte de trás da cabeça responde nesse mesmo ritmo.*

## 1. Pergunta

Na [Fase 6](../fase6/resumo.md), a imagética disparou 21,5 comandos falsos por minuto em repouso. **Um controle só por SSVEP acerta o comando e, ao mesmo tempo, fica parado quando a pessoa não quer agir?**

**Por que sem imagética:** ela acerta 68% do lado no Lee2019. Mesmo com um interruptor que ligasse em 90% das vezes, só cerca de 61% dos comandos sairiam certos (conta ilustrativa). Para controle, ela seria o elo fraco.

## 2. O que já se sabe (relatado por terceiros)

Fonte dos artigos: PubMed. Foram lidos os resumos; do Lee2019, também o texto.

| Estudo | Resultado | O que ensina |
|---|---|---|
| Pfurtscheller et al., 2010, 6 pessoas ([doi](https://doi.org/10.1109/TNSRE.2010.2040837)) | SSVEP sozinho: **5,4** falsos/min em repouso; com um interruptor por imagética, **1,5** | nem o SSVEP garante a meta de 1. Lá os papéis eram invertidos: a imagética ligava, o SSVEP comandava |
| Pan et al., 2013 ([doi](https://doi.org/10.1109/TNSRE.2013.2253801)) | exigir que o botão vença outros botões que piscam reduz os falsos | inspira a variante principal |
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

## 4. Bases e o que cada uma mede

Contagens feitas aqui, nos eventos do espelho NEMAR.

| Base | Pessoas, dias | Papel |
|---|---|---|
| **Lee2019, SSVEP** (`nm000273`, 18,1 GB, CC-BY-4.0) | 54; 2 dias | **teste principal.** 4 luzes (5,45, 6,67, 8,57 e 12 Hz), 100 tentativas de 4 s por dia. Mesmas pessoas da imagética; esta parte nunca foi baixada no projeto |
| **Kalunga2016** (`nm000123`, 0,1 GB, CC-BY-4.0) | 12 | **teste do olhar parado.** 3 luzes (13, 17 e 21 Hz) e repouso com todas piscando à vista |
| Guttmann-Flury2025 (`nm000310`, 2,2 GB) | 11 no espelho; até 3 dias | fica de fora; útil depois, porque tem rastreador de olhos |

**Situações sem intenção de comandar:**

| Situação | Onde | Tempo útil de decisão | Limite |
|---|---|---|---|
| **A.** Olhando para uma luz neutra, que não comanda nada | Lee2019 | cerca de 3 min por pessoa | a pessoa olha para uma luz, não para o nada |
| **B.** Intervalo, sem luzes | Lee2019 | cerca de 6 min por pessoa | fácil para o SSVEP |
| **C.** Fixando um ponto, com todas as luzes piscando | Kalunga2016 | cerca de 12 min, somando as 12 pessoas | poucas pessoas e pouco tempo |

- **C é o caso mais parecido com o uso real.** Por isso, passar nele é obrigatório.
- **Defeito da Kalunga2016:** em 23 das 30 gravações, os repousos vêm **em bloco, no começo**, e as "sessões" ficam a minutos umas das outras (só uma, a 7 dias). Um método treinado poderia aprender o momento da gravação, e não o repouso. Por isso, ali só entram métodos **sem treino na pessoa**.

## 5. Desenho sugerido

- **3 comandos e 1 luz neutra.** No Lee2019, cada uma das 4 frequências faz o papel de neutra por vez, e o resultado é a média das 4.
- **Canais:** O1, Oz, O2, PO3, POz e PO4, que as duas bases têm. Depois, só O1, Oz e O2, para saber se a versão mais barata basta.
- **Sem calibrar a pessoa:** o limiar vem do dia 1 das **outras** pessoas. É o menor que mantém até 1 falso por minuto. Na Fase 6, o limiar mirava os acertos, e isso empurrou os falsos para cima.
- **Separação:** o dia 2 do Lee2019 só é baixado depois do congelamento. Uma rodada.
- **Kalunga2016:** o limiar vem das outras 11 pessoas, com regra e código já congelados.
- **Tudo causal:** janelas de 2 s, uma decisão a cada 0,25 s, confirmação de 1 s. O comando sai entre 3 e 4 s.

| Variante (máximo de 6) | Papel |
|---|---|
| 1. `direto`: age sempre, na luz mais provável | tamanho do problema |
| 2. `limiar_confirma`: a resposta à luz mais forte passa do limiar por 1 s | **base** |
| 3. `concorre`: a luz mais forte vence a segunda por uma margem, por 1 s | **principal** |
| 4. `treinada`: a principal, com exemplos do dia 1 da própria pessoa (só no Lee2019) | mostra se calibrar vale a pena |
| 5. `acaso`: o mesmo número de comandos, sorteados | referência |
| 6. `so_testa`: a principal com Fp1 e Fp2 (só no Lee2019) | controle: o movimento dos olhos sozinho bastaria? |

**Teste principal, único:** falsos por minuto na situação A, variante 3 contra a 2, no dia 2, 54 pessoas, Wilcoxon pareado.

**Sucesso sugerido, todos:**
1. menos falsos que a base, p < 0,05;
2. média de até 1 falso por minuto em A, em B **e** em C;
3. ao menos 80% dos comandos corretos e no máximo 5% trocados, no Lee2019.

**Parada sugerida, só com o dia 1:** parar se as 4 luzes forem distinguidas em menos de 70%, ou se, no limiar escolhido, menos da metade dos comandos sair correta.

**Precisão:** com cerca de 3 min por pessoa, zero falsos ainda é compatível com até 0,9 por minuto naquela pessoa; a conclusão vale para a média do grupo. Em C, medir 1 por minuto teria intervalo de 0,5 a 1,7. **Nada disso permite afirmar "um falso por hora".**
(A versão 1 contava os 4 s inteiros de cada tentativa e superestimava esse tempo.)

**Secundários, só descritivos:** 6 contra 3 canais; tempo até o comando; quantas pessoas não conseguem usar; SSVEP contra imagética nas mesmas 54 pessoas; e o híbrido da versão 1.

## 6. A concorrência é o rastreador de olhos

**SSVEP exige dirigir o olhar.** Quem consegue isso também pode usar um rastreador de olhos, que não precisa de touca nem de luz piscando. Antes de construir algo, vale responder: **para quem o EEG é melhor?**

Esta fase não compara os dois. O controle `so_testa` só mostra se o movimento dos olhos, sozinho, já entregaria a resposta. Isso é possível, porque no Lee2019 cada frequência fica sempre na mesma posição da tela.

## 7. Efeito no equipamento

- Os canais mudam de lugar: da área motora para a **parte de trás da cabeça**. O número pode cair de 8 para 6 ou até 3, se os secundários confirmarem.
- Entram luzes ou uma tela com ritmo estável.
- **Se der certo, o método de imagética das Fases 1 a 5 não entra no produto de controle.** Ele continua valendo como pesquisa e para usos guiados.

## 8. Limites, custo e decisões

**Limites.** Pessoas jovens e saudáveis, em laboratório, sem aparelho nem retorno ao vivo. A luz neutra é um substituto do repouso. O Lee2019 e a Kalunga2016 usam frequências diferentes, então o limiar não passa de uma para a outra. Nada permite conclusão clínica.

**A conferir antes de congelar:** a duração do repouso na Kalunga2016, porque a descrição fala em 5 s e o espelho marca 6 s; o que aparece na tela nos intervalos do Lee2019; e a licença, que difere entre as partes da base.

**Custo:** cerca de 18 GB de download e CPU, sem serviço pago. Execução de porte parecido com o da Fase 6.

**O Breno precisa decidir:**
1. Rodar a Fase 7 com este desenho?
2. Os limites servem: até 1 falso por minuto, ao menos 80% corretos e até 5% trocados?
3. Uma luz piscando é aceitável para o público pretendido?
4. Quem vai usar, e por que não um rastreador de olhos? Não impede o teste, mas define se vale construir.
