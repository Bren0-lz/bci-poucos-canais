# Fase 15: é a tarefa ou é a tela?

**Inconclusivo, pela leitura fixada antes.** O programa não lê só a altura do alvo. Mas os eletrodos da testa, que registram sobretudo os olhos, mostram **o mesmo padrão** dos motores. Por isso, não dá para dizer que o sinal vem da imaginação.

## O que foi feito

62 pessoas saudáveis da Stieger2021, sessões 2, 4 e 7. O programa aprendeu com cima (imaginar as duas mãos) x baixo (descansar). Depois recebeu, sem novo treino, uma tarefa nunca aberta, com alvos também **dos lados** (imaginar uma mão).

- Se lê a tarefa, os lados parecem com o alto.
- Se lê a altura na tela, os lados ficam no meio: índice zero.

## Testes principais (medido aqui)

Código congelado, uma rodada, Holm para dois. O índice vai de −1 a 1. No teste sintético, um sinal puro da tarefa dá 0,54, e um sinal puro da altura, 0,00.

| | Resultado [IC95] | p corrigido | |
|---|---|---|---|
| **T1.** Índice dos motores contra zero | **+0,076** [0,040; 0,112] | < 0,001 | positivo |
| **T2.** Índice dos motores − índice da testa | −0,030 [−0,090; 0,030] | 0,31 | **sem diferença** |

O protocolo dizia: *só T1 positivo é inconclusivo, porque um programa que lê os olhos daria parecido*. Foi o que aconteceu.

A condição foi cumprida: alto x baixo tem AUC de 0,696 [0,659; 0,732] nos motores.

## O que se vê nos detalhes (descritivo)

| Eletrodos | Alto x baixo | Lados x baixo | Alto x lados | Índice |
|---|---|---|---|---|
| Motores | 0,696 | 0,650 | 0,574 | +0,076 |
| Testa, 0,5–8 Hz (olhos) | 0,651 | 0,628 | 0,521 | +0,106 |
| Parte de trás | 0,657 | 0,622 | 0,546 | +0,077 |

(AUC: 0,5 é acaso; 1 é perfeito.)

- **O alvo de baixo é que é diferente dos outros, em toda a cabeça.** Lá se juntam duas coisas: descansar e olhar para baixo. Esta base não as separa, porque descansar é sempre embaixo.
- Quanto o programa diz "imaginando": alto 67%, lados 59 a 60%, baixo 37%.
- Esquerda e direita dão o mesmo índice (0,075 e 0,072).
- O padrão se repete com todas as tentativas e com janelas de 2 s.

## O que muda

- **Cai a explicação mais simples,** de que o programa mede só a altura do alvo.
- **Continua aberta a dúvida principal:** imaginação, esforço ou olhos. Os três são compatíveis com estes números.
- **Esta base não vai responder.** Ela sempre põe o descanso no mesmo lugar da tela. É preciso uma em que a pista fique no mesmo ponto para todas as tarefas, em ordem imprevisível e com registro dos olhos.

## Limites

- São pessoas saudáveis. Nada aqui vale para pacientes.
- A testa em 0,5–8 Hz também capta cérebro, não só olhos.
- Imaginar uma mão dá um sinal mais fraco que duas, o que puxa o índice para baixo.
- **Antes do alvo,** o índice foi −0,031 [−0,060; −0,001]. O controle passou pela regra fixada (p corrigido 0,14), mas há uma leve tendência contrária à hipótese da tarefa. A ressalva foi escrita antes de pontuar.
- São as pessoas das Fases 13 e 14, em uma tarefa nova.

## Verificações

| Item | Resultado |
|---|---|
| Controle e testes principais refeitos por código separado | 0 diferenças nas 62 pessoas |
| Leitura refeita do arquivo bruto, uma sessão | alvos iguais; diferença relativa de 0,00000002 |
| Rótulos de treino embaralhados | índice 0,004 nos motores e 0,012 na testa |
| Quartetos completos | 99,9%; uma sessão saiu pela regra |
| Testes sintéticos | 13 de 13 |

Base: Stieger et al., 2021, [doi](https://doi.org/10.1038/s41597-021-00883-1). Nenhum EEG foi publicado aqui.

```bash
python experimentos/testes/teste_fase15.py <PASTA_NOVA> testes.txt
python experimentos/fase15_dados.py baixar <LISTA.json> <COVS>
python experimentos/fase15_tela.py integridade <COVS> <SAIDA>
python experimentos/fase15_tela.py relatar <COVS> <SAIDA>
python experimentos/testes/conferencia_fase15.py decisoes <COVS> <SAIDA>/por_pessoa.csv
```
