# Fase 12: vale a pena calibrar no começo de cada dia?

**Sim, nestas cinco bases, e a receita mais simples foi a melhor.** Usar só os primeiros minutos do próprio dia, **sem outros pacientes e sem ajuste de alinhamento**, recupera boa parte do que se perde ao trocar de dia.

| Calibração | Acerto |
|---|---|
| Só a de outro dia | 62,2% |
| **40 exemplos do dia** (6 a 9 minutos) | **66,1%** |
| Teto: a sessão inteira, com trechos futuros | 69,0% |

> **Nota de 29/12/2026.** A Fase 13 tentou confirmar isto em 62 pessoas saudáveis e parou em um controle, sem pontuar. A Fase 14, com um desenho melhor, confirmou o sentido do ganho, mas ele foi de só 1,5 ponto. Ver os resumos da [Fase 13](../fase13/resumo.md) e da [Fase 14](../fase14/resumo.md).

**É exploratório.** As bases já tinham sido usadas, e a melhor opção foi escolhida olhando estes mesmos resultados. Falta confirmar.

## Comparações principais (medido aqui)

95 pacientes de cinco bases, sempre nas mesmas tentativas de teste. Plano enviado antes; Holm para duas.

| | Diferença [IC95] | p corrigido |
|---|---|---|
| **Somar 40 exemplos do dia** à calibração antiga | **+2,9** [1,5; 4,3] | < 0,0001 |
| **Alinhar com a sessão inteira** (usa o futuro) | +1,6 [0,6; 2,6] | 0,005 |

A primeira passa da margem de 2 pontos que fixei antes: **vale a pena calibrar no dia.** O ganho vem quase todo de duas bases:

| | Liu2025 | ReHand | Sexto dedo | HS-Stroke | Mão afetada |
|---|---|---|---|---|---|
| Somar 40 exemplos do dia | +1,2 | **+6,2** | +1,5 | **+6,4** | +0,5 |

## Todas as opções

Teste do exemplo 41 em diante, 95 pessoas:

| Opção | Possível em uso real? | Acerto [IC95] | AUC |
|---|---|---|---|
| Só a calibração antiga, com os outros | sim | 62,2 [59,7; 64,6] | 0,68 |
| O mesmo, com o corte recentrado | sim, em sessão guiada | 64,1 [61,6; 66,6] | 0,68 |
| Antiga + 40 do dia | sim | 65,0 [62,6; 67,5] | 0,71 |
| Só 40 do dia, alinhando | sim | 64,8 [62,4; 67,2] | 0,71 |
| **Só 40 do dia, sem alinhar** | sim | **66,1** [63,7; 68,4] | 0,72 |
| Teto | não | 69,0 [66,6; 71,4] | 0,74 |

**Com 80 exemplos do dia** (de 11 a 13 minutos; ReHand, sexto dedo e HS-Stroke, 54 pessoas, teste do 81 em diante), a mesma receita chega a **70,2%** [67,4; 73,0], contra 63,1% da calibração antiga e 71,7% do teto.

**Pessoas com 70% ou mais:** de 23 para 37 das 95, com 40 exemplos; de 15 para 29 das 54, com 80.

## Onde se perde ao trocar de dia

- **ReHand: no alinhamento.** Conhecer a sessão inteira devolve 8,4 pontos. O ajuste gradual, usado desde a Fase 1, atrapalha ali.
- **HS-Stroke: no treino.** Alinhar melhor não ajuda (+0,3), mas exemplos do próprio dia sim. O padrão da pessoa muda de um dia para outro.
- **Liu2025 e sexto dedo:** perde-se pouco.
- **Mão afetada:** o sinal é fraco até no teto (59,8%).

Por que não alinhar funciona: com treino e teste no mesmo dia, o CSP + LDA dá o mesmo resultado com qualquer alinhamento fixo. O ajuste gradual só acrescenta variação.

## O que isso corrige das fases anteriores

- **Fase 9** ("recalibrar com 20 não ajuda") continua valendo para o Liu2025, mas não para todas as bases.
- **Fase 10** ("misturar sempre com outros pacientes") vale para calibração **de outro dia**. Com 40 exemplos ou mais do próprio dia, os outros pacientes deixam de ajudar.

## Limites

- **O acerto não prova imagética.** Em quatro das cinco bases, o repouso vem sempre antes. Treinar no próprio dia pode aprender melhor também o ruído, a tela ou a ordem.
- 66 a 70% ainda é pouco para controlar um aparelho. Para retorno em reabilitação, falta saber se basta.
- Calibrar todo dia custa de 6 a 13 minutos do paciente.
- Simulação com dados gravados.

## Verificações

| Item | Resultado |
|---|---|
| Opções das comparações principais refeitas por código separado | 0 diferenças em 32 das 95 pessoas, uma a cada três |
| Rótulos embaralhados | de 49,1% a 50,2% em todas as opções |
| Testes sintéticos | 9 de 9. Um envio intermediário (`e4bdfd1`) saiu com 8 de 9, antes de qualquer resultado real |
| Emenda 1 | antes dos resultados: "só hoje, sessão inteira" equivale a não alinhar, e é possível em uso real |

```bash
python experimentos/testes/teste_fase12.py testes.txt
python experimentos/fase12_dia.py relatar <COVS_DESENVOLVIMENTO_FASE_11> <COVS_NOVAS_FASE_11> <SAIDA>
python experimentos/testes/conferencia_fase12.py <COVS_DESENVOLVIMENTO> <COVS_NOVAS> <SAIDA>/por_pessoa.csv 3
```
