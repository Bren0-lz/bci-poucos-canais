# Fase 11: dá para ler melhor o sinal dos pacientes?

**As melhorias não se confirmaram.** Nas três bases usadas para escolher, elas somavam 5,5 pontos. Em 34 pacientes novos, o método melhorado ficou em 53,6%, contra 55,6% do ponto de partida (−2,0 [−4,2; +0,2]).

**O que aprendemos:** o sinal existe **dentro de cada sessão** (68 a 71% na HS-Stroke), mas quase não passa de um dia ou de uma pessoa para outra. O gargalo é a transferência, e não a leitura.

## Teste principal, único (medido aqui)

34 pacientes que o projeto nunca tinha usado. Regra de escolha, conjunto e código fixados antes; uma única rodada.

| | Melhorado | Ponto de partida | Diferença [IC95] | p |
|---|---|---|---|---|
| **Todos (34)** | 53,6% | 55,6% | **−2,0** [−4,2; +0,2] | 0,0496, na direção contrária |
| HS-Stroke (14) | 54,8% | 55,4% | −0,6 [−3,0; +1,8] | 0,31 |
| Mão afetada (20) | 52,8% | 55,8% | −3,0 [−6,4; +0,5] | 0,06 |

**Não passa.** O critério pedia diferença positiva. Não recomendo adotar o conjunto.

## O que foi escolhido, e o que aconteceu

O conjunto juntava três mudanças: alinhar só com trechos de tarefa e repouso, usar 4–8 Hz junto com 8–30 Hz e usar 11 ou 12 eletrodos.

| | Ponto de partida | Melhorado |
|---|---|---|
| Liu2025 (escolha) | 67,0% | 70,2% |
| ReHand (escolha) | 54,7% | 63,5% |
| Sexto dedo (escolha) | 74,5% | 79,2% |
| **HS-Stroke (confirmação)** | 55,4% | 54,8% |
| **Mão afetada (confirmação)** | 55,8% | 52,8% |

Nas bases novas, nenhuma das três mudanças ajudou, sozinha ou no conjunto (`numeros.txt`). **É a lição da fase:** três bases não bastaram para achar algo que valesse em outras duas. Sem a confirmação, eu teria recomendado um método pior.

## Onde está o problema (exploratório)

Treinando e testando **na mesma sessão**, com o ponto de partida:

| Base | Mesma sessão | Outro dia, com mistura |
|---|---|---|
| Liu2025 | 71,0% | 67,0% |
| Sexto dedo | 78,3% | 74,5% |
| **ReHand** | **67,9%** | 54,7% |
| **HS-Stroke** | **68,0%** | 55,4% |
| Mão afetada | 59,0% | 55,8% |

- Em duas bases, perde-se perto de 13 pontos ao trocar de dia.
- **A comparação favorece a mesma sessão:** ela alinha com a sessão inteira, inclusive trechos futuros, e treina com tentativas vizinhas das testadas. Um uso real não teria isso.
- **Alerta:** na HS-Stroke, as sessões mais ruidosas (acima de 50 µV) acertam **mais** (71,0%) do que as limpas (66,3%). Parte do que o programa separa pode ser movimento ou contato do eletrodo, e não atividade do cérebro.

**Correção à Fase 10.** Lá escrevi que, na ReHand, nem na mesma sessão havia sinal (54,3%). Isso dependia da forma de alinhar. Alinhando com a sessão inteira, são 67,9%.

## Secundários (descritivos, sem correção)

- **Pessoas acima do acaso:** 14 de 34, com os dois métodos.
- **Sem calibração:** 52,1% no ponto de partida e 51,0% no conjunto. Aqui, calibrar parece ajudar um pouco (+2,7 [−0,5; 5,9] no conjunto).
- **Recentrar o corte:** +1,7 [0,0; 3,4] sobre o conjunto. Não chega a superar o ponto de partida.
- **Escala do dia** (Emenda 2): não mudou nada.
- **Mão esquerda x direita**, HS-Stroke: 52,2% [50,4; 53,9] e 52,6% [50,5; 54,6]. Acima do acaso por pouco, sem utilidade prática.

## O que não se pode concluir

- **Que o sinal seja imagética motora.** O repouso vem sempre antes nas duas bases novas.
- Que mais eletrodos ou outras faixas nunca ajudem. Testamos um conjunto, com 11 ou 12 eletrodos e este classificador.
- Que redes profundas não ajudariam. Os autores da HS-Stroke relatam, para mão esquerda x direita, até 82,7% separando tentativas ao acaso e de 52 a 53% em outra sessão. É a mesma queda. O primeiro número é anterior à retirada de tentativas repetidas da base.

## Verificações

| Item | Resultado |
|---|---|
| Teste principal refeito por código separado | 0 diferenças (34 pessoas, 2 métodos) |
| Leitura refeita do sinal bruto, uma pessoa | 250 exemplos, diferença relativa de 4e-8 |
| Cópias nas bases novas | nenhuma |
| Rótulos embaralhados | 49,7% |
| Testes sintéticos | 25 de 25 |
| Emendas | 1, do corte, antes de resultados reais; 2, da escala do dia, antes da pontuação e sem mudar o teste principal |

## Bases e reprodução

HS-Stroke: Lu et al., 2026, [doi](https://doi.org/10.1038/s41597-026-07742-x). Mão afetada com robô: [Figshare 34516350](https://doi.org/10.6084/m9.figshare.34516350), CC BY 4.0. Nenhum EEG foi publicado aqui.

```bash
python experimentos/testes/teste_fase11.py <PASTA_NOVA> testes.txt
python experimentos/fase11_dados.py liu|rehand|sexto ... <COVS>        # ver o cabeçalho do arquivo
python experimentos/fase11_sinal.py escolher <COVS> <SAIDA>
python experimentos/fase11_dados.py mao <LISTA.json> <PARTICIPANTES.tsv> <NOVAS>
python experimentos/fase11_dados.py hs <LISTA.json> <NOVAS>
python experimentos/fase11_sinal.py integridade <NOVAS> <SAIDA>
python experimentos/fase11_sinal.py relatar <NOVAS> <SAIDA>
python experimentos/testes/conferencia_fase11.py decisoes <NOVAS> <SAIDA>/por_pessoa.csv
python experimentos/testes/diagnostico_fase11.py <COVS> <NOVAS>
```
