# Fase 9: o método funciona em outro dia, com pacientes?

**Sim. Quem calibrou uma vez manteve 66,3% de acerto em outras avaliações, sem calibrar de novo.** As 21 pessoas ficaram acima de 50%.

**Duas coisas fizeram diferença:** treinar só com os dados da própria pessoa e deixar o sistema se ajustar ao sinal do dia. Recalibrar com 20 tentativas não ajudou.

**Continua em aberto** se o sinal é da área motora.

> **Nota de 25/12/2026, depois da Fase 10.** Em 40 outros pacientes, duas conclusões daqui não se repetiram: treinar só com a própria pessoa não foi melhor do que misturar (−1,3 [−3,4; 0,8]), e atualizar o alinhamento ajudou em uma base e atrapalhou na outra. O T1 desta fase continua valendo para o Liu2025. Ver o [resumo da Fase 10](../fase10/resumo.md).

## Testes principais (medido aqui)

21 pacientes, média de duas avaliações nunca abertas antes. Código congelado, uma única rodada, correção de Holm para quatro testes.

| | Resultado [IC95] | p corrigido | |
|---|---|---|---|
| **T1.** Outro dia, sem recalibrar, contra 50% | **66,3%** [60,6; 72,1] | 0,0002 | **passa** |
| **T2.** Treinar só com a própria pessoa − misturar com outros pacientes | 66,3 x 62,9: **+3,5** [0,7; 6,3] | 0,040 | **passa** |
| **T3.** Recalibrar com 20 tentativas − não recalibrar | 66,1 x 66,3: −0,2 [−2,3; +1,9] | 0,79 | não passa |
| **T4.** Área motora sem o que a de trás explica − o inverso | 64,6 x 59,7: +4,9 [0,2; 9,6] | 0,11 | não passa |

14 das 21 pessoas superam o acaso, e 7 chegam a 70%. Os acertos vão de 52% a 94%.

## O que cada um significa

- **T1: a calibração dura.** Na Fase 8, as mesmas 21 pessoas acertaram 66,7% com teste no mesmo dia. Trocar de dia quase não custou, com o ajuste automático ligado.
- **T2: vale mais ouvir a própria pessoa.** Até a Fase 8, o método dava muito peso aos outros pacientes. Com 80 tentativas próprias, é melhor deixá-los de fora. O ganho foi menor que o do ajuste (6,7 pontos no mesmo dia), como se espera. **Não vale para calibrações curtas:** com poucas tentativas, os outros ainda podem ajudar.
- **T3: não achamos ganho em recalibrar.** O intervalo exclui ganhos acima de 1,9 ponto na média, com 20 tentativas. Mais tentativas não foram testadas.
- **T4: não decidido.** A diferença aponta para a área motora, mas não passa pela correção. No ajuste, com a primeira avaliação, ela apontava para o outro lado (−1,3). **Não dizemos que o sinal é imagética motora.**

## Secundários (descritivos, sem correção)

| O que muda | Acerto | Leitura |
|---|---|---|
| Sem atualizar o alinhamento | 59,0% | **atualizar vale +7,4 pontos** [2,5; 12,3] |
| Só com as 20 tentativas do dia | 64,8% | bom, sem nenhuma calibração anterior |
| Treino e teste no mesmo dia | 69,7% | trocar de dia custa cerca de 3,4 pontos [1,0; 5,8]; aqui o treino pode usar gravações posteriores |
| Só a parte de trás da cabeça | 62,6% | ainda acerta bastante |
| Os 13 canais juntos | 67,4% | +1,1 [−1,7; +3,9] sobre os 7 |
| Área motora, 4–8 Hz | 62,8% | |
| Só os olhos | 52,5% [49,4; 55,6] | **os olhos explicam pouco** |

- **Por que atualizar ajuda:** sem isso, o sistema ainda ordena bem as tentativas (AUC 0,71 contra 0,72), mas o ponto de corte sai do lugar.
- **Nas duas avaliações, o T1 se repete:** 66,5% depois do tratamento e 66,8% no acompanhamento. T2 e T4 apontam para o mesmo lado nas duas, mas não são firmes em cada uma. O T3 muda de sinal.

## Para o projeto

- **Uma receita mais simples:** uma calibração de 80 tentativas (cerca de 19 minutos) e, nos outros dias, só alguns minutos de sinal, sem dizer ao sistema o que a pessoa fez.
- **Não é uso sem preparo.** Antes do teste, o sistema viu a primeira gravação do dia, de cerca de 4,6 minutos, com imaginação e repouso em partes iguais. Em um uso livre, essa mistura seria outra, e isso não foi testado.
- 66% ainda é pouco para controlar um aparelho.

## Limites

- As pessoas são as mesmas da Fase 8. Só as gravações são novas. **Falta repetir com outros pacientes.**
- **Não se sabe quantos dias separam as avaliações**, e houve tratamento entre elas.
- As classes têm telas diferentes, então parte do acerto pode vir da tela ou da atenção.
- Simulação com dados gravados, sem uso ao vivo.

## Verificações

| Item | Resultado |
|---|---|
| Acertos refeitos do sinal por código separado | 0 diferenças nos quatro testes (41 avaliações, 5 variantes) |
| Janela antes da pista | 49,1% [47,0; 51,3] |
| Rótulos embaralhados | 49,5% |
| Cópias | nenhuma nova; 23 e 24 são pessoas diferentes nas avaliações novas |
| Emenda 1 | a pessoa 26 tem uma só gravação no acompanhamento; usa-se a outra avaliação |
| Avisos numéricos na pontuação | só no controle dos olhos: em uma avaliação da pessoa 13, um sinal parado impediu o cálculo |

## Reprodução

```bash
python experimentos/testes/teste_fase9.py <PASTA_NOVA> testes.txt
python experimentos/fase9_dados.py pre <SINAIS_FASE_8> <COVS>
python experimentos/fase9_dias.py ajustar <COVS> <SAIDA>
python experimentos/fase9_dados.py baixar <CLONE_NM000270> <SINAIS> && python experimentos/fase9_dados.py preparar <SINAIS> <COVS>
python experimentos/fase9_dias.py integridade <SINAIS_FASE_8> <SINAIS> <COVS> <SAIDA>
python experimentos/fase9_dias.py relatar <COVS> <SAIDA>
python experimentos/testes/conferencia_fase9.py <SINAIS_FASE_8> <SINAIS> <SAIDA>/por_pessoa.csv
```

Base: Liu et al., 2025, [doi](https://doi.org/10.1038/s41597-025-04618-4). NEMAR `nm000270`. Nenhum EEG foi publicado aqui.
