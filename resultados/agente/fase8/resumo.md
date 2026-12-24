# Fase 8: o método funciona em pacientes depois do AVC?

**Ele distingue "imaginando" de "descansando": 66,3% em 26 pacientes. Mas não dá para dizer que o sinal é imagética motora.** A parte de trás da cabeça, sozinha, acerta quase o mesmo.

Esquerda x direita **não funcionou** de forma útil: 52,6% em 47 pacientes, menos do que o acerto obtido *antes* de a tarefa começar.

## Testes principais (medido aqui)

Código congelado antes, uma única rodada, correção de Holm para três testes.

| | Resultado [IC95] | p corrigido | Pelo critério | Como leio |
|---|---|---|---|---|
| **T1.** Imaginar andar x repouso, 26 pacientes | **66,3%** [60,4; 72,1]; AUC 0,72 | 0,0002 | passa | o método detecta uma diferença real |
| **T2.** Canais motores − visuais e dos olhos | +12,9 pontos [6,8; 19,0] | 0,0006 | passa | **controle fraco; não usar como prova** |
| **T3.** Esquerda x direita, 47 pacientes, sem calibrar | 52,6% [49,9; 55,2] | 0,043 | passa por pouco | **não é evidência de imagética** |

No T1, 15 dos 26 pacientes superam o acaso, e 11 chegam a 70%. Os acertos vão de 42% a 95%.

## Por que o T2 não vale como prova

O controle juntava canais da parte de trás da cabeça e dos olhos, e deu 53,4%. Depois do resultado, separei os canais (exploratório):

| Só com | Acerto [IC95] |
|---|---|
| Área motora, 8–30 Hz (o método) | 66,3% [60,4; 72,1] |
| Área motora, 4–8 Hz | 64,3% [60,9; 67,8] |
| **Parte de trás da cabeça, 4–8 Hz** | **63,9%** [59,5; 68,3] |
| **Parte de trás da cabeça, 8–30 Hz** | **63,2%** [57,7; 68,7] |

- A área motora supera a de trás por 3,1 pontos [−0,5; +6,7], p = 0,08. **Não demonstrado.**
- Os canais dos olhos, somados, atrapalharam o classificador do controle. O erro foi meu, no desenho.
- **O que pode explicar:** na imagética, a tela mostra números com um círculo laranja; no repouso, um círculo preto. A pessoa também presta mais atenção. As duas coisas mudam o sinal na parte de trás da cabeça.
- O sinal cerebral se espalha entre eletrodos, então a área motora também pode vazar para trás. Estes dados não separam as duas hipóteses.

## Por que o T3 não vale como prova

Nas duas bases de esquerda x direita, os lados **sempre alternam**. O teste com a janela anterior à pista mostra o problema:

| Base | Antes da pista | Durante a imagética |
|---|---|---|
| Liu2024, 47 pacientes | **55,1%** [53,1; 57,0], p < 0,001 | 52,6% [49,9; 55,2] |
| HEFMI-ICH, 17 saudáveis | **53,7%** [50,4; 57,0], p = 0,02 | 55,5% [51,3; 59,7] |
| HEFMI-ICH, 19 pacientes | 50,0% [46,0; 54,0] | 51,2% [46,0; 56,4] |
| Liu2025, 26 pacientes, ordem **sorteada** | 49,5% [47,2; 51,9] | 66,3% |

Acertar o lado antes de ele ser pedido indica que a pessoa já sabia o que vinha, ou que restava sinal da tentativa anterior. Onde a ordem é sorteada, isso não acontece. **Resultados publicados com essas duas bases precisam desse controle.**

### Adendo de 24/12/2026: três testes a mais sobre a ordem (exploratório)

Números em `diagnostico_ordem.txt`.

- **Corrigindo para as quatro bases (Holm), só o Liu2024 se mantém** (p < 0,001). O dos saudáveis do HEFMI-ICH deixa de ser significativo (p = 0,07). A frase acima sobre as "duas bases" vale com firmeza só para o Liu2024.
- **Não é o fim da tentativa anterior.** A janela usada pegava 0,25 s da imagética anterior. Sem esse trecho, de −4 a −2 s, o acerto no Liu2024 sobe para 57,9% [55,6; 60,3].
- **Não é o mesmo padrão da imagética.** O classificador treinado durante a tarefa fica em 51,1% [49,1; 53,0] antes da pista. Não sei se o sinal é preparo, resto da tentativa anterior ou movimento dos olhos.

## Pacientes repetidos

- **Liu2025: os pacientes 23 e 24 são a mesma gravação**, bit a bit, nas quatro partes da primeira avaliação, com os mesmos eventos. Os arquivos já são idênticos no depósito que o espelho copiou. Não achei aviso sobre isso. Usei 26 pacientes.
- **Liu2024:** confirmei as três cópias já avisadas pelo espelho: 5 = 4, 15 = 11 e 49 = 47.
- Em dados sintéticos sem nenhum sinal, deixar uma cópia da pessoa no treino elevou o acerto de 51% para 57%.

- **Nos dados reais, a cópia quase não mudou o acerto** deste classificador: o paciente 23 vai de 50,0% para 51,7% com o 24 no treino, e nenhuma das três pessoas do Liu2024 melhora. Com redes profundas, não testei.

Não sei a causa das repetições e não atribuo intenção a ninguém.

## Auditoria: a forma de avaliar infla o acerto?

**Um pouco.** Liu2025, só dados da própria pessoa, metades de 2,5 s, com o classificador deste projeto:

| Forma de avaliar | 7 canais | 37 canais |
|---|---|---|
| a. Metades sorteadas entre treino e teste | 71,3% | 73,3% |
| b. Metades da mesma tentativa sempre juntas | 70,2% | 71,4% |
| c. Uma gravação inteira de fora | 69,0% | 69,9% |
| d. Treino no passado, teste na última gravação | 66,8% | 70,3% |

- Separar metades da mesma tentativa acrescenta 1,1 a 1,9 ponto (p < 0,001).
- Do modo mais frouxo ao mais rigoroso (a − d), são 4,4 pontos [1,3; 7,5] com 7 canais e 3,0 [−1,3; 7,4] com 37. Parte disso vem de treinar com menos dados.
- **A inflação existe, mas é menor do que eu esperava.** Ela não explicaria sozinha os 78,9% do artigo, que usa outro classificador. Não refiz o número deles.

## Outros secundários (descritivos)

- **Alinhamento atualizado x fixo:** +0,6 ponto [−0,7; +1,9] em imaginar x repouso e +1,6 [−0,2; +3,4] em esquerda x direita. Mesma direção de antes, sem demonstração aqui.
- **Treinar com saudáveis do Lee2019** em vez de pacientes não mudou: +0,4 [−2,6; +3,4].

## Verificações

| Item | Resultado |
|---|---|
| Acertos refeitos do sinal bruto por código separado | T1, T2 e T3: 0 diferenças, com a mesma regra para a primeira tentativa |
| Regra não prevista | em 2 gravações, a primeira tentativa começa a menos de 4 s do início. O código congelado a aceita; descartando-a, o T1 vai de 66,28% para 66,19% |
| Janela antes da pista, ordem sorteada | 49,5% |
| Rótulos embaralhados | 50,1% e 49,7% |
| Congelamento | enviado antes da pontuação. O script de conferência foi alterado depois, para testar a regra acima; ele não participa da pontuação |

A primeira verificação de integridade parou a fase por causa das cópias. As duas saídas estão guardadas (`integridade_1.txt` e `integridade.txt`).

## O que não dá para concluir

- **Que o método detecte imagética motora em pacientes.** Detecta "fazendo a tarefa" contra "descansando".
- Benefício clínico, funcionamento em outro dia, uso com o braço ou com pacientes mais graves.
- Que esquerda x direita seja impossível em pacientes: testamos um método, com 7 canais, sem calibrar.

## O que isso muda

- **Para um retorno em reabilitação**, 66% é um começo, mas é preciso garantir que o paciente seja recompensado por imaginar, e não por olhar para a tela. Isso exige telas iguais nas duas condições.
- **Para a pesquisa, o resultado mais forte é a auditoria.** Somada à [Fase 5](../fase5/resumo.md), mostra três armadilhas em bases públicas: a pista visual, a ordem fixa e as pessoas repetidas.
- O depósito do Liu2025 tem avaliações depois do tratamento e no acompanhamento. Daria para testar outro dia, com o controle visual corrigido.

## Bases e reprodução

Liu et al., 2025, [doi](https://doi.org/10.1038/s41597-025-04618-4); Liu et al., 2024, [doi](https://doi.org/10.1038/s41597-023-02787-8); Shi et al., 2025, [doi](https://doi.org/10.1038/s41597-025-06100-7). NEMAR `nm000270`, `nm000158` e `nm000347`. Nenhum EEG foi publicado aqui.

```bash
python experimentos/testes/teste_fase8.py <PASTA_NOVA> <DADOS_LEE_7> testes.txt
for b in marcha mao hefmi; do python experimentos/fase8_dados.py baixar <CLONES> <SINAIS> $b && python experimentos/fase8_dados.py preparar <SINAIS> <COVS> $b; done
python experimentos/fase8_avc.py integridade <SINAIS> <COVS> <SAIDA>
python experimentos/fase8_avc.py relatar <COVS> <DADOS_LEE_7> <SAIDA>
python experimentos/testes/conferencia_fase8.py <SINAIS> <SAIDA>/por_pessoa.csv
python experimentos/testes/diagnostico_fase8.py <SINAIS> <COVS>
```
