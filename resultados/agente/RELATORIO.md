# Relatório final: o que os experimentos mostraram

22/12/2026. Escrito para quem não acompanhou a execução. Cobre as Fases 0 a 6 do [guia](../../docs/guia_agente_experimentos.md).

**A meta era 70% de acerto em outro dia, com 8 eletrodos e até 40 tentativas de calibração. Partimos de 65,9% e chegamos a 68,3% com um método simples: 2,4 dos 4,1 pontos que faltavam.**

- **O que funcionou:** corrigir o alinhamento do sinal aos poucos, durante o uso, sem pedir nada a mais à pessoa. A direção se repetiu nas quatro bases testadas.
- **O que ficou em aberto:** uma rede neural pequena, a EEGNet, chegou a 70,7%. O teste em uma base nova deu positivo, mas o ganho desapareceu longe da pista visual. **Não recomendo adotá-la ainda.**
- **O que falta para uso real:** o sistema ainda não sabe ficar parado. Todos os testes só escolhem entre esquerda e direita, com o início da tentativa já conhecido.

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

## 3. O que foi descartado

| Ideia | Diferença para a base | Conclusão **[medido]** |
|---|---|---|
| Classificador Riemanniano (*tangent space*) | −0,1 [−1,1; +0,8] | empata com CSP+LDA, até na margem de ±2 pontos |
| Riemanniano mais simples (MDM) | −1,65 [−3,28; −0,02] | prejudica, com evidência fraca |
| Alinhamento Riemanniano com rotação (RPA) | −1,7 [−3,8; +0,3] | sem ganho; a rotação atrapalha com 40 tentativas |
| Várias faixas com seleção automática (FBCSP) | −1,2 [−3,2; +0,8] | sem ganho; a seleção escolheu as mesmas faixas para todos |
| Ajustar a EEGNet com as 40 tentativas da pessoa | +0,1 [−0,6; +0,9] | não ajudou |
| Prever quem vai falhar só pela calibração | não se aplica | informa, mas acusa por engano 13 de 39 pessoas que vão bem |

"Descartada" vale para a configuração testada. Duas variantes exploratórias ficaram um pouco acima da base e só merecem teste em dados novos: RPA sem rotação (+1,0) e nove faixas sem seleção (+1,5).

## 4. Quem fica perto do acaso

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

## 5. O que não dá para afirmar

- Que o sistema funcione em uso contínuo, ao vivo, com hardware barato ou com pacientes. Nada disso foi testado.
- Que o tempo de resposta seja o medido. A previsão leva cerca de 1 ms neste computador, mas o filtro usado olha alguns segundos à frente e **precisa ser trocado para funcionar ao vivo**. O acerto pode mudar.
- Que a EEGNet decodifique melhor a imagética motora em geral.
- Que as 40 tentativas levem menos de 7 minutos em qualquer protocolo. No Lee2019, foram **7,3 minutos [medido]**, sem contar a colocação da touca.

## 6. Próximo passo recomendado

1. **Adotar CSP+LDA com alinhamento atualizado como base.** É simples, treina em menos de 1 segundo, e o ganho apareceu nas quatro bases.
2. **Passar do "esquerda ou direita" para "agir ou ficar parado".** Um decodificador que sempre escolhe um lado dispara comandos com a pessoa em repouso. Outro projeto relata de 75 a 90 comandos falsos por minuto **[terceiros]**.
   O protocolo está pronto em [`fase6/proposta.md`](fase6/proposta.md) e **não foi executado**: depende da decisão do Breno.
3. **Trocar o filtro por um que funcione ao vivo** e refazer a base com ele. Já está previsto na proposta.
4. **Só depois voltar à EEGNet**, em outra base nova, com janela longe da pista e registro dos olhos declarados antes. A WBCIC-SHU não serve mais para confirmar.

Buscar mais décimos no Lee2019 tem pouco valor: a base já foi usada em todas as fases, e cada nova tentativa aumenta o risco de um ganho falso.

## 7. Como os resultados foram protegidos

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
| 6 | Como medir comandos falsos? | [proposta](fase6/proposta.md) |
