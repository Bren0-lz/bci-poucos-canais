# Relatório final: o que os experimentos mostraram

22/12/2026, atualizado em 29/12/2026 com as Fases 6 a 15. Escrito para quem não acompanhou a execução. Cobre as Fases 0 a 6 do [guia](../../docs/guia_agente_experimentos.md) e as Fases 7 a 15, acrescentadas depois.

**A meta era 70% de acerto em outro dia, com 8 eletrodos e até 40 tentativas de calibração. Partimos de 65,9% e chegamos a 68,3% com um método simples: 2,4 dos 4,1 pontos que faltavam.**

- **O que funcionou:** corrigir o alinhamento do sinal aos poucos, durante o uso, sem pedir nada a mais à pessoa. A direção se repetiu nas cinco bases testadas.
- **O que ficou em aberto:** uma rede neural pequena, a EEGNet, chegou a 70,7%. O teste em uma base nova deu positivo, mas o ganho desapareceu longe da pista visual. **Não recomendo adotá-la ainda.**
- **O que impede usar a imagética como controle contínuo:** ela não sabe ficar parada. Com a pessoa em repouso, o sistema disparou 21,5 comandos falsos por minuto, e a meta era 1. Os testes anteriores só escolhiam entre esquerda e direita, com o início da tentativa já conhecido.
- **O caminho mais promissor para controlar um aparelho:** SSVEP, com uma luz piscando para cada comando. Ficou em até 0,6 comando falso por minuto, mas só 68% dos comandos saíram corretos, e a meta era 80%.
- **Em pacientes depois do AVC:** o método separa "imaginando" de "descansando" em 66,3% das vezes, mas não dá para afirmar que o sinal seja imagética motora.
- **Em outro dia, com os mesmos pacientes:** quem calibrou uma vez mantém 66,3% sem recalibrar, com o alinhamento atualizado pelo sinal do dia.
- **Com 40 pacientes novos:** calibrar quase não mudou o acerto (63,9% sem nada; no máximo 65,9% com 160 exemplos). O melhor é misturar sempre com dados de outros pacientes.
- **Tentativa de ler melhor o sinal:** ganhou 5,5 pontos nas bases da escolha e **não se confirmou** em 34 pacientes novos (−2,0). Há sinal dentro de cada sessão, mas ele quase não passa de um dia para outro.
- **Calibrar no próprio dia recupera parte disso:** 66,1% com 6 a 9 minutos do dia, contra 62,2% com a calibração de outro dia, em 95 pacientes. Em 62 pessoas saudáveis, com um teste limpo, o ganho se confirmou, mas foi pequeno: 1,5 ponto.
- **É a imaginação ou é a tela?** Ainda não se sabe. O programa não lê só a altura do alvo, mas os eletrodos dos olhos mostram o mesmo padrão dos motores.

Como ler: **[medido]** foi calculado neste projeto; **[terceiros]** é relato de outros autores; **[suposição]** não foi testado.
Salvo indicação, os números são do Lee2019: 54 pessoas, 8 canais, 40 tentativas no dia 1, teste no dia 2. Entre colchetes está o intervalo de confiança de 95%.

## 1. O caminho até 70%

| Método | Acerto, 40 tentativas | Acerto, sem calibrar | Situação |
|---|---|---|---|
| Ponto de partida: CSP+LDA, alinhamento fixo | 65,9% | 66,7% | reproduzido exatamente |
| **CSP+LDA com alinhamento atualizado no uso** | **68,3%** (+2,4 [+1,2; +3,7]) | **69,5%** (+2,8 [+1,3; +4,3]) | **base recomendada** |
| EEGNet com o mesmo alinhamento | 70,7% (mais +2,5 [+1,0; +4,0]) | 72,3% (mais +2,8 [+1,5; +4,2]) | promissora, sem confirmação limpa |

Tudo **[medido]**. Os ganhos da EEGNet são contra a linha do meio, recalculada do sinal bruto (68,2% e 69,5%).

- Com a base recomendada, **faltam 1,7 ponto** para a meta.
- A EEGNet passa de 70% na média, mas o intervalo vai de 66,7% a 74,7%. **A meta foi atingida no valor médio de uma base, não demonstrada.**
- 70% de média não quer dizer 70% para cada pessoa. Com a base recomendada, 23 das 54 pessoas chegam lá; com a EEGNet, também 23.
- Não calibrar deu números um pouco maiores que calibrar com 40 tentativas. Essa comparação não foi planejada nem testada com o alinhamento novo: é **[suposição]** para outro estudo.

### Por que o alinhamento atualizado é o resultado mais sólido

O sinal muda de um dia para outro. Antes, o sistema usava no dia 2 a referência medida no dia 1. Agora, ele a corrige a cada tentativa, só com o que já aconteceu e sem precisar saber a resposta certa.

| Base | Pessoas | Ganho com 40 tentativas | Ganho sem calibrar | Tipo de evidência |
|---|---|---|---|---|
| Lee2019, 8 canais | 54 | +2,4 | +2,8 | comparação declarada antes |
| BCI IV 2a, 8 canais | 9 | +2,0 | +3,7 | só a direção |
| BCI IV 2b, 3 canais | 9 | +0,8 | +3,2 | só a direção |
| WBCIC-SHU, 7 canais, última sessão | 50 e 51 | +3,7 [+2,0; +5,3] | +3,1 [+1,7; +4,5] | descritivo, declarado como secundário |
| Zhou2020, 8 canais, dias 2 a 7 | 20 | +1,7 [+0,4; +3,0] | não medido | descritivo, declarado como secundário |

Tudo **[medido]**. A técnica já existe na literatura: **não é uma novidade deste projeto**. O que medimos foi o tamanho do ganho com poucos canais e pouca calibração.

## 2. O teste em uma base nova

A Fase 5 usou uma base que o projeto nunca tinha tocado, a WBCIC-SHU: 51 pessoas, 3 sessões, 7 dos 8 canais. O código foi congelado antes do download, e o teste rodou uma única vez.

**Resultado [medido]:** EEGNet 73,2% e CSP+LDA 59,2%, +14,0 pontos [+10,6; +17,3], em 50 pessoas. O critério fixado antes foi **atendido**.

Um ganho desse tamanho pede desconfiança. A auditoria não achou vazamento nem erro de programa. Depois, a rede foi retreinada em outras condições para entender de onde vinha o acerto:

| Base e condição | CSP+LDA | EEGNet | Diferença |
|---|---|---|---|
| Base nova, sem a faixa de 4–8 Hz | 59,2% | 67,8% | +8,6 [+6,0; +11,2] |
| Base nova, janela 1 s mais tarde | 58,1% | 57,6% | −0,5 [−1,9; +0,9] |
| Base nova, janela 1 s mais tarde e sem 4–8 Hz | 58,1% | 58,2% | +0,1 [−1,3; +1,5] |
| Lee2019, sem 4–8 Hz | 68,3% | 70,9% | +2,6 [+1,0; +4,3] |
| Base nova, condição original (repetição do teste) | 59,2% | 73,0% | +13,8 [+10,4; +17,2] |

Exploratório e posterior ao resultado **[medido]**: código separado, uma rede por grupo de pessoas, 40 tentativas. Detalhes em [`fase5/wbcic/diagnostico_retreino.txt`](fase5/wbcic/diagnostico_retreino.txt).

- **O resultado do teste se repetiu** com outro código e outro sorteio: +13,8 pontos, contra +14,0.
- **Na base nova, a vantagem da rede só existe perto da pista.** Com a janela 1 segundo mais tarde, ainda durante a imagética, os dois métodos empatam perto de 58%.
- **Não é só a faixa lenta, de 4–8 Hz.** Sem ela, a rede ainda ganha 8,6 pontos, em vez de 14. O primeiro diagnóstico, sem retreino, sugeria uma dependência maior.
- **A causa não foi determinada.** Pode ser resposta ao vídeo, que é diferente para cada mão, movimento dos olhos, preparo do movimento ou o próprio início da imagética.
- **No Lee2019 a vantagem é menor, mas resiste.** Ela se mantém na mesma faixa de frequência do CSP+LDA (+2,6) e, sem retreino, na janela tardia (+2,4).

Em uso real não há um vídeo diferente para cada mão antes do comando. Por isso, **os 73% não devem ser citados como desempenho esperado do sistema**.

## 3. O sistema consegue ficar parado?

Um decodificador que só conhece "esquerda" e "direita" transforma repouso em comando. A Fase 6 testou se dá para evitar isso, em outra base que o projeto nunca tinha usado: 20 pessoas, 7 dias, com repouso instruído. Tudo usou só o passado, como em uso ao vivo.

| Regra de ação | Comandos falsos por minuto | Comandos corretos |
|---|---|---|
| Agir sempre | 60,0 | 57,8% |
| Exigir confiança e 1 s de confirmação | 26,3 | 50,7% |
| **Detectar repouso primeiro e confirmar** | **21,5** [19,2; 23,9] | **46,9%** [42,7; 51,2] |
| Meta fixada antes | até 1 | ao menos 50% |

Tudo **[medido]**, em teste único com código congelado. **A meta não foi atingida.**

- O detector de repouso ajuda (−4,8 falsos por minuto, p = 0,002), mas muito pouco, e perde comandos corretos.
- **Não é questão de ajuste.** Mesmo com o limiar ideal, ficar em até 1 falso por minuto deixaria passar só 7% dos comandos (exploratório).
- Nesta base, esquerda x direita também foi mais fraco: 56,9% em outro dia. Não separamos o efeito da base do efeito das mudanças para uso ao vivo.
- Detalhes em [`fase6/resumo.md`](fase6/resumo.md).

## 4. E com outro tipo de sinal?

O Breno definiu que o produto é para controlar um aparelho. A Fase 7 testou então o SSVEP: a pessoa olha para uma luz que pisca, e cada luz é um comando. Seis canais na parte de trás da cabeça, sem calibrar a pessoa.

| | Meta | Medido |
|---|---|---|
| Falsos por minuto, olhando uma luz neutra (54 pessoas) | até 1 | **0,07** [0,01; 0,13] |
| Falsos por minuto, no intervalo sem luzes (54 pessoas) | até 1 | **0,62** [0,34; 0,90] |
| Falsos por minuto, fixando um ponto com as luzes piscando (12 pessoas) | até 1 | **0,64** [−0,10; 1,37] |
| Comandos corretos, em outro dia (54 pessoas) | ao menos 80% | **68,2%** [62,4; 74,0] |
| Comandos trocados | até 5% | **0,2%** |

Tudo **[medido]**, com código congelado e uma única rodada. **O critério completo não foi atendido.** A meta de ficar parado, sim.

- **O erro típico é não responder a tempo:** 32% dos comandos se perderam em luzes acesas por 4 s.
- **Calibrar na pessoa** levou a 79,5% de comandos corretos e 1,04 falso por minuto. Ficou por pouco fora dos dois limites e precisa de dados novos para confirmar.
- **Quem falha na imagética pode conseguir aqui:** 14 das 15 pessoas perto do acaso na imagética distinguem as luzes em 70% ou mais das vezes (observado depois do resultado).
- **Limites sérios:** exige dirigir o olhar, luz piscando pode provocar crises em quem tem epilepsia fotossensível, e o repouso com luzes à vista só foi medido por 8 minutos.
- Detalhes em [`fase7/resumo.md`](fase7/resumo.md).

## 5. E em pacientes depois do AVC?

A Fase 8 aplicou o mesmo método, sem ajuste, a três bases públicas de pacientes.

| Pergunta | Resultado **[medido]** | Leitura |
|---|---|---|
| Distingue imaginar andar de descansar? (26 pacientes) | 66,3% [60,4; 72,1] | sim, há uma diferença real |
| O sinal é da área motora? | a parte de trás da cabeça, sozinha, dá 63 a 64% | **não demonstrado**; pode ser a tela ou a atenção |
| Distingue esquerda de direita? (47 pacientes) | 52,6% [49,9; 55,2] | não de forma útil; *antes* da pista, o acerto era 55,1% |

O teste que comparava a área motora com o controle visual passou, mas um diagnóstico posterior mostrou que o controle era fraco. **Não usamos esse teste como prova.**

**O achado mais forte é sobre as próprias bases.** Junto com a Fase 5, a pesquisa encontrou três armadilhas que podem fazer um decodificador parecer melhor do que é:

1. **A pista visual**, quando a tela é diferente para cada classe (WBCIC-SHU; possível também no Liu2025).
2. **A ordem fixa**, quando os lados sempre alternam. O efeito é claro no Liu2024; no HEFMI-ICH, que tem a mesma ordem, não ficou demonstrado. Uma forma mais sutil, o sorteio em pares, apareceu depois na Stieger2021 (Fase 13).
3. **Pessoas repetidas** com números diferentes. No Liu2025, os pacientes 23 e 24 são a mesma gravação; no Liu2024, há três pares.

Detalhes em [`fase8/resumo.md`](fase8/resumo.md).

### E em outro dia?

A Fase 9 testou 21 desses pacientes em duas avaliações posteriores, nunca abertas antes.

| Pergunta | Resultado **[medido]** |
|---|---|
| Funciona sem recalibrar? | **sim:** 66,3% [60,6; 72,1], p < 0,001 |
| Treinar só com a própria pessoa é melhor do que misturar? | **sim, com 80 tentativas próprias:** +3,5 pontos [0,7; 6,3], p = 0,040 |
| Recalibrar com 20 tentativas ajuda? | não achamos ganho: −0,2 [−2,3; 1,9] |
| O sinal vem mais da área motora? | não decidido: +4,9 [0,2; 9,6], p = 0,11 |

Atualizar o alinhamento com o sinal do dia, sem rótulos, valeu 7,4 pontos [2,5; 12,3] (descritivo). Detalhes em [`fase9/resumo.md`](fase9/resumo.md).

### E com menos calibração, em outros pacientes?

A Fase 10 usou duas bases novas, com 40 pacientes.

| Pergunta | Resultado **[medido]** |
|---|---|
| Com 10 exemplos, os dados dos outros ajudam? | **sim:** +5,5 pontos [2,0; 8,9], p < 0,001 |
| Com 80 exemplos, é melhor treinar só com a própria pessoa? | **não se confirmou:** −1,3 [−3,4; 0,8] |
| 40 exemplos misturados perdem para 80 só da pessoa? | **não:** +1,8 [0,3; 3,3] |

- **A Fase 9 precisa ser lida com isso em mente.** O ganho de treinar só com a própria pessoa e o de atualizar o alinhamento não valem para qualquer base. Atualizar ajudou no sexto dedo e atrapalhou no ReHand.
- **Em uma das bases, o método quase não funciona:** 53 a 55% no ReHand.
- Nas duas, o repouso vem sempre antes da imaginação, então o acerto não prova imagética.
- **Mais gravações repetidas:** três pessoas do sexto dedo. É a terceira base de pacientes com esse problema.

Detalhes em [`fase10/resumo.md`](fase10/resumo.md).

### E lendo melhor o sinal?

A Fase 11 escolheu melhorias em três bases já usadas e as testou em 34 pacientes de duas bases novas.

| | Ponto de partida | Melhorado |
|---|---|---|
| Bases da escolha (média de três) | 65,4% | 71,0% |
| **Bases novas (34 pacientes)** | 55,6% | **53,6%** |

- **Não se confirmou:** −2,0 pontos [−4,2; 0,2]. O conjunto não deve ser adotado.
- **O sinal existe dentro da sessão** (68% na HS-Stroke e no ReHand), mas cai para 55% em outro dia. O gargalo é a transferência.

Detalhes em [`fase11/resumo.md`](fase11/resumo.md).

### E calibrando no começo de cada dia?

A Fase 12 comparou as opções nas cinco bases de imaginar x repouso, com 95 pacientes. **É exploratória:** todas já tinham sido usadas.

| Calibração | Acerto |
|---|---|
| Só a de outro dia, com outros pacientes | 62,2% [59,7; 64,6] |
| Somando 40 exemplos do dia | 65,0% [62,6; 67,5] |
| **Só 40 exemplos do dia, sem alinhar** | **66,1%** [63,7; 68,4] |
| Teto, com a sessão inteira | 69,0% [66,6; 71,4] |

Somar os exemplos do dia rende 2,9 pontos [1,5; 4,3], quase todos no ReHand e na HS-Stroke. Com 80 exemplos do dia, a receita mais simples chega a 70,2% nas três bases com sessões longas. Falta confirmar em uma base nova. Detalhes em [`fase12/resumo.md`](fase12/resumo.md).

### A confirmação

A Fase 13 tentou confirmar isso em 62 pessoas saudáveis (Stieger2021) e **parou antes de pontuar**. O controle com o sinal anterior ao alvo, que deveria dar 50%, deu 55,1%. A ordem das tentativas é sorteada em pares: as classes trocam em 75,1% das vezes, e a anterior dá pista da próxima. Com a conta corrigida, sobrou 51,6% (p = 0,003), e a regra mandava encerrar. Detalhes em [`fase13/resumo.md`](fase13/resumo.md).

A Fase 14 refez a pergunta em sessões novas, pontuando só as tentativas imprevisíveis e sem excluir nenhuma. O controle passou (50,1%).

| Calibração | Acerto | Ganho |
|---|---|---|
| De outro dia | 63,4% | |
| Só 40 tentativas do dia | 65,0% | +1,5 [0,0; 3,1], p = 0,048 |
| As duas juntas | 64,9% | +1,5 [0,6; 2,3], p = 0,008 |

**Confirma o sentido, mas não chega aos 2 pontos fixados como úteis.** Detalhes em [`fase14/resumo.md`](fase14/resumo.md).

### É a tarefa ou é a tela?

Na Fase 15, o programa aprendeu com imaginar (alvo no alto) x descansar (embaixo) e recebeu alvos dos lados, em que a pessoa imagina uma mão. Índice zero indica que ele lê só a altura; positivo, que os lados parecem com o alto.

| Eletrodos | Índice **[medido]** |
|---|---|
| Motores | +0,076 [0,040; 0,112], p < 0,001 |
| Testa (olhos) | +0,106 [0,059; 0,153] |
| Motores − testa | −0,030 [−0,090; 0,030], p = 0,31 |

**Inconclusivo:** não é só a altura, mas um sinal dos olhos daria o mesmo. Nesta base, descansar é sempre olhar para baixo, e as duas coisas não se separam. Detalhes em [`fase15/resumo.md`](fase15/resumo.md).

## 6. O que foi descartado

| Ideia | Diferença para a base | Conclusão **[medido]** |
|---|---|---|
| Classificador Riemanniano (*tangent space*) | −0,1 [−1,1; +0,8] | empata com CSP+LDA, até na margem de ±2 pontos |
| Riemanniano mais simples (MDM) | −1,65 [−3,28; −0,02] | prejudica, com evidência fraca |
| Alinhamento Riemanniano com rotação (RPA) | −1,7 [−3,8; +0,3] | sem ganho; a rotação atrapalha com 40 tentativas |
| Várias faixas com seleção automática (FBCSP) | −1,2 [−3,2; +0,8] | sem ganho; a seleção escolheu as mesmas faixas para todos |
| Ajustar a EEGNet com as 40 tentativas da pessoa | +0,1 [−0,6; +0,9] | não ajudou |
| Prever quem vai falhar só pela calibração | não se aplica | informa, mas acusa por engano 13 de 39 pessoas que vão bem |

"Descartada" vale para a configuração testada. Duas variantes exploratórias ficaram um pouco acima da base e só merecem teste em dados novos: RPA sem rotação (+1,0) e nove faixas sem seleção (+1,5).

## 7. Quem fica perto do acaso

No ponto de partida, 22 das 54 gravações acertavam até 58%, o que não se distingue de sorte. Com o alinhamento atualizado, são 15. **Não há uma causa única [medido]:**

| Perfil | Das 22 iniciais | Das 15 que restam |
|---|---|---|
| Recuperada por outro método | 10 (7 só com o alinhamento atualizado) | 5, o que se espera por acaso |
| Funciona em cada dia, mas falha de um dia para outro | 0 | 0 |
| Sem sinal detectado com estes métodos | 3 | 3 |
| Indefinido | 9 | 7 |

- **A mudança de dia já não parece ser o principal obstáculo.** Treinar no próprio dia 2 renderia só +1,0 ponto [−0,2; +2,3].
- **Mais canais ajudam pouco e de forma geral.** Com 20 canais, o acerto sobe para 70,6% (+2,3 [+0,9; +3,6]), mas não há evidência de que isso resgate essas pessoas em particular.
- **"Sem sinal detectado" não é "sem sinal".** Uma gravação com acerto real de 60% só seria reconhecida em 38% dos dias.
- Os perfis descrevem a gravação e o método, nunca a capacidade da pessoa.

## 8. O que não dá para afirmar

- Que o sistema funcione ao vivo, com hardware barato ou com pacientes. Nada disso foi testado. Em uso contínuo simulado, com gravações, ele falhou.
- Que o tempo de resposta seja o medido. A previsão leva cerca de 1 ms neste computador, mas o filtro das Fases 0 a 5 olha alguns segundos à frente e não serve ao vivo. A Fase 6 usou um filtro que serve, e os comandos saíram cerca de 4 s depois da pista.
- Que a EEGNet decodifique melhor a imagética motora em geral.
- Que as 40 tentativas levem menos de 7 minutos em qualquer protocolo. No Lee2019, foram **7,3 minutos [medido]**, sem contar a colocação da touca.

## 9. Próximo passo recomendado

1. **Adotar CSP+LDA com alinhamento atualizado como base.** É simples, treina em menos de 1 segundo, e o ganho apareceu nas cinco bases.
2. **Não usar imagética motora sozinha como comando contínuo.** Com 8 canais e este método, ela só faz sentido quando o sistema já sabe que a pessoa vai comandar.
3. **Para controlar um aparelho, seguir com SSVEP.** Falta responder mais sem voltar a disparar. A calibração na pessoa é a melhor pista.
4. **Confirmar em dados novos**, com repouso longo e as luzes piscando à vista. Não achei base pública boa para isso. Gravar com pessoas exige comitê de ética e triagem de epilepsia.
5. **Para quem controla bem o olhar, comparar com um rastreador de olhos antes de construir.** O público definido pelo Breno em 24/12/2026 é esse, e a evidência favorece o rastreador **[terceiros, via PubMed]**:
   - Em 32 pessoas saudáveis, entre as 18 que usaram os três sistemas, o rastreador foi mais rápido e certeiro que o SSVEP (71 s e 98% contra 207 s e 91%). Mas 22% das pessoas não o controlaram; com o híbrido dos dois, foram 9% ([Stawicki et al., 2017](https://doi.org/10.3390/brainsci7040035)).
   - Em pessoas com deficiência motora grave, o rastreador superou um P300 em velocidade e facilidade de uso, com menos esforço ([Pasqualotto et al., 2015](https://doi.org/10.1177/1545968315575611)).
   - O rastreador não distingue olhar de querer, e o EEG poderia ajudar a confirmar. Mas a resposta do SSVEP é involuntária: mostra que a pessoa continua olhando, não que ela quer acionar. É preciso comparar com uma simples espera do mesmo tempo **[suposição, não medido aqui]**.
6. **EEGNet só em outra base nova**, com janela longe da pista e registro dos olhos declarados antes.

7. **Publicar a auditoria das bases.** Não depende de experimento novo e protege outros grupos do mesmo erro. **A pista visual já foi descrita** em redes profundas por [Trocellier et al., 2026](https://doi.org/10.3389/fnrgo.2026.1804143), e a repetição de tentativas, por [Amini et al., 2026](https://arxiv.org/abs/2612.07565), pré-print. O que este projeto acrescenta: pista em vídeo, ordem fixa e pessoas repetidas.

Lee2019, WBCIC-SHU, Zhou2020, Kalunga2016 e as sete bases de pacientes já foram usadas e não servem mais para confirmar. Buscar mais décimos nelas aumenta o risco de um ganho falso.

## 10. Como os resultados foram protegidos

- Cada protocolo foi enviado antes dos resultados. Todas as variantes foram relatadas, inclusive as que não funcionaram.
- Os testes de vazamento cobriram pessoa-alvo fora do treino, futuro sem efeito no passado e rótulos embaralhados perto de 50%.
- As conclusões principais foram recalculadas por código separado.
- **Erros encontrados no caminho e corrigidos antes de afetar resultados:** a numeração das sessões da base nova não seguia a data em 25 das 51 pessoas, e o código teve falhas de leitura e de tipo. Tudo está no [diário](DIARIO.md).
- Trabalhos já publicados não foram alterados. Três esclarecimentos estão em [`docs/notas_pos_publicacao.md`](../../docs/notas_pos_publicacao.md).

## Onde está cada coisa

| Fase | Pergunta | Resumo |
|---|---|---|
| 0 | A linha de base se reproduz? | [fase0](fase0/resumo.md) |
| 1 | Atualizar o alinhamento ajuda? | [fase1](fase1/resumo.md), [2a e 2b](fase1/adendo_2a_2b_resumo.md) |
| 2 | Riemann supera CSP+LDA? | [fase2](fase2/resumo.md) |
| 3 | Por que parte das gravações falha? | [fase3](fase3/resumo.md) |
| 4a, 4b | Várias faixas? Rede neural? | [fase4a](fase4a/resumo.md), [fase4b](fase4b/resumo.md) |
| 5 | O ganho se confirma em base nova? | [fase5](fase5/resumo.md) |
| 6 | O sistema consegue ficar parado? | [fase6](fase6/resumo.md), [protocolo](fase6/protocolo.md) |
| 7 | O controle por SSVEP sabe ficar parado? | [fase7](fase7/resumo.md), [protocolo](fase7/protocolo.md), [proposta](fase7/proposta.md) |
| 8 | O método funciona em pacientes depois do AVC? | [fase8](fase8/resumo.md), [protocolo](fase8/protocolo.md), [proposta](fase8/proposta.md) |
| 9 | Funciona em outro dia, com pacientes? | [fase9](fase9/resumo.md), [protocolo](fase9/protocolo.md) |
| 10 | Quanto dá para encurtar a calibração? | [fase10](fase10/resumo.md), [protocolo](fase10/protocolo.md) |
| 11 | Dá para ler melhor o sinal dos pacientes? | [fase11](fase11/resumo.md), [protocolo](fase11/protocolo.md) |
| 12 | Vale a pena calibrar no começo de cada dia? | [fase12](fase12/resumo.md), [plano](fase12/protocolo.md) |
| 13 | Isso se confirma em pessoas novas? Parou no controle | [fase13](fase13/resumo.md), [protocolo](fase13/protocolo.md) |
| 14 | E com um desenho sem esses problemas? | [fase14](fase14/resumo.md), [protocolo](fase14/protocolo.md) |
| 15 | O programa lê a tarefa ou a tela? | [fase15](fase15/resumo.md), [protocolo](fase15/protocolo.md) |
