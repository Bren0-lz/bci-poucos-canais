# Fase 14: calibrar no próprio dia ajuda pessoas novas?

**Sim, mas pouco: cerca de 1,5 ponto.** Os dois testes passaram, com o controle que faltava na Fase 13. O ganho ficou **abaixo dos 2 pontos** que fixei antes como margem de utilidade.

**Não recomendo prometer esse ganho.** A calibração de outro dia já chegava perto: 63,4%, contra 65,0% com a do próprio dia e 67,2% do teto.

## Testes principais (medido aqui)

62 pessoas saudáveis da Stieger2021, sessões 5 e 6, nunca abertas antes. Imaginar as duas mãos x descansar. Código congelado, uma rodada, Holm para dois.

| | Acerto | Diferença [IC95] | p corrigido | Confirma? | Útil (2 pontos)? |
|---|---|---|---|---|---|
| **T1.** Só 40 tentativas do dia, sem alinhar | 65,0 x 63,4 | **+1,5** [0,0; 3,1] | 0,048 | sim, por pouco | **não** |
| **T2.** As 40 do dia + a calibração antiga | 64,9 x 63,4 | **+1,5** [0,6; 2,3] | 0,008 | sim | **não** |

- **O T1 está no limite:** o intervalo toca o zero.
- **O T2 é mais firme:** mesmo ganho médio, com menos variação entre pessoas. Entre as duas receitas, eu ficaria com ela.
- **A condição foi cumprida:** com teto de 67,2%, há sinal suficiente para o teste informar.

## O controle, desta vez, passou

**Antes do alvo, o acerto foi 50,1%** [49,1; 51,1], p = 0,64. Na Fase 13, tinha sido 55,1%.

Isso torna este o **teste mais limpo do projeto até aqui**: a ordem das tentativas pontuadas é imprevisível, nenhuma foi excluída, e as janelas terminam antes de o cursor se mover.

## Por que o ganho é menor do que nos pacientes?

Na Fase 12, foi de 2,9 a 3,9 pontos. Não dá para isolar o motivo, mas há candidatos:

- **A receita foi escolhida olhando aqueles dados.** É comum o ganho encolher na confirmação.
- **Lá, o ganho vinha de duas das cinco bases,** em que trocar de dia custava muito. Aqui, custa pouco.
- **Aqui, os dias são próximos:** 5 e 7 dias depois, na mediana.
- São pessoas saudáveis, e as janelas são mais curtas.

## Secundários (descritivos)

| | Só hoje − ontem | Hoje + ontem − ontem |
|---|---|---|
| Principal | +1,5 [0,0; 3,1] | +1,5 [0,6; 2,3] |
| Janelas de 2 s, já com o cursor | +2,1 [0,7; 3,6] | +1,7 [0,8; 2,5] |

- **Mais tentativas do dia não mudaram muito:** 65,2% com 80, da 81ª em diante, contra 64,3% com 40.
- **Pessoas com 70% ou mais:** de 18 para 21 ou 22, das 62.
- **A previsibilidade infla:** a segunda do par, sempre oposta à primeira, dá de 1,7 a 2,5 pontos a mais.

**De onde vem o sinal? Continua sem resposta.** Com a mesma receita:

| Eletrodos | Acerto |
|---|---|
| Motores | 65,0% |
| Parte de trás da cabeça | 62,9% [60,6; 65,3] |
| Testa, 0,5–8 Hz (olhos) | 60,3% [58,1; 62,5] |

Os motores superam a parte de trás por 2,0 pontos [−0,6; 4,7], o que **não basta** para falar em imagética. O alvo aparece no alto ou embaixo da tela, e isso já muda o olhar e a resposta visual.

## Limites

- Pessoas saudáveis. **Não vale como confirmação em pacientes.**
- São as mesmas pessoas da Fase 13, em sessões novas. Os controles delas já tinham sido vistos.
- As janelas principais pegam o início da tarefa, antes de o cursor se mover.

## Verificações

| Item | Resultado |
|---|---|
| Controle e testes principais refeitos por código separado | 0 diferenças nas 62 pessoas |
| Pares com uma tentativa de cada classe | 100% |
| Cópias; rótulos embaralhados | nenhuma; 50,1% |
| Testes sintéticos | 14 de 14, inclusive com resto das duas tentativas anteriores |
| Download | um dos 186 arquivos não tinha código calculado pelo Figshare; conferido contra o informado pelos autores |

Base: Stieger et al., 2021, [doi](https://doi.org/10.1038/s41597-021-00883-1). Nenhum EEG foi publicado aqui.

```bash
python experimentos/testes/teste_fase14.py <PASTA_NOVA> testes.txt
python experimentos/fase14_dados.py baixar <LISTA.json> <COVS>
python experimentos/fase14_confirma.py integridade <COVS> <SAIDA>
python experimentos/fase14_confirma.py relatar <COVS> <SAIDA>
python experimentos/testes/conferencia_fase14.py controle <COVS>
python experimentos/testes/conferencia_fase14.py decisoes <COVS> <SAIDA>/por_pessoa.csv
```
