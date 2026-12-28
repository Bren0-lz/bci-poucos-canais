# Fase 10: quanto dá para encurtar a calibração em pacientes?

**Muito: nestas duas bases, calibrar trouxe pouco.** Sem nenhuma calibração, usando só dados de outros pacientes, o acerto foi 63,9%. Com 160 exemplos da própria pessoa, foi de 64,0% a 65,9%, conforme a mistura.

**Uma recomendação da Fase 9 não se confirmou.** "Treinar só com a própria pessoa" não foi melhor nestes 40 pacientes. O mais seguro é **misturar sempre** com dados de outros.

**E um alerta:** em uma das bases (ReHand), o nosso método quase não funciona (53 a 55%). Encurtar a calibração ali não custa nada porque há pouco a perder.

> **Nota de 27/12/2026, depois da Fase 11.** Este resumo diz que, no ReHand, nem treinando na mesma sessão havia sinal (54,3%). Isso dependia da forma de alinhar: com a média da sessão inteira, são 67,9%. O sinal existe dentro da sessão; o que falha é passá-lo de um dia para outro. Ver o [resumo da Fase 11](../fase11/resumo.md).

## Testes principais (medido aqui)

40 pacientes que o projeto nunca tinha usado: 19 do ReHand-BCI, até 30 sessões cada, e 21 do sexto dedo. Código congelado, uma única rodada, correção de Holm para três testes.

| | Resultado [IC95] | p corrigido | |
|---|---|---|---|
| **T1.** Com 10 exemplos: usar os outros − só a própria pessoa | **+5,5** [2,0; 8,9] | 0,0002 | **passa** |
| **T2.** Com 80 exemplos: só a própria pessoa − misturar (peso 1) | −1,3 [−3,4; +0,8] | 0,21 | **não passa** |
| **T3.** 40 exemplos misturados − 80 só da pessoa (não perder mais de 3) | +1,8 [0,3; 3,3] | < 0,0001 | **passa** |

| Por base | ReHand | Sexto dedo |
|---|---|---|
| T1 | +1,4 [0,3; 2,4] | +9,2 [2,9; 15,5] |
| T2 | +1,0 [−0,6; 2,6] | −3,4 [−7,1; 0,3] |
| T3 | +0,1 [−1,6; 1,8] | +3,3 [1,0; 5,6] |

- **T1:** com pouca calibração, os dados dos outros ajudam bastante.
- **T2:** o ganho da Fase 9 (+3,5) não se repetiu. Pode ser próprio do Liu2025.
- **T3:** 40 exemplos bastam, mas o motivo não é bem encurtar. A referência, 80 exemplos só da pessoa, era fraca. O ganho vem da mistura.

## A curva completa (descritivo)

Acerto por quantidade de calibração (exemplos: metade repouso, metade imaginação) e peso da própria pessoa:

| Exemplos | Tempo aproximado | peso 1 | peso 4 | peso 16 | só a própria pessoa |
|---|---|---|---|---|---|
| **0** | nenhum | **63,9** | | | |
| 10 | 1,5 min | 64,2 | 64,3 | 63,0 | 58,8 |
| 20 | 3 min | 64,2 | 64,7 | 64,1 | 60,5 |
| 40 | 6 min | 64,2 | 64,6 | 64,5 | 62,2 |
| 80 | 12 min | 64,0 | 64,1 | 65,1 | 62,7 |
| 160 | 24 min | 64,0 | 64,5 | 65,9 | 64,5 |

- **10 exemplos não superam nenhum:** +0,4 [−0,2; 1,0].
- **O ganho de calibrar é pequeno:** mesmo com 160 exemplos e peso 16, 2,5 pontos no ReHand [0,7; 4,4] e 1,5 no sexto dedo [−0,8; 3,8].
- **Peso 16 é a escolha mais estável** a partir de 80 exemplos. No Liu2025, ele perdia 1,8 ponto para "só a própria pessoa"; aqui, ganha. Isso é leitura posterior, não um teste.

## O ajuste automático ao dia não é sempre bom

Na Fase 9, atualizar o alinhamento valeu +7,4 pontos. Aqui, não se repetiu de forma geral (exploratório, por base):

| Atualizar − manter fixo | Com 80 exemplos próprios | Sem calibração |
|---|---|---|
| ReHand | **−5,1** [−7,8; −2,5] | −3,3 [−6,3; −0,3] |
| Sexto dedo | +2,0 [−0,2; 4,3] | **+11,5** [7,2; 15,8] |

**Sem calibração, no sexto dedo, ele foi decisivo; no ReHand, atrapalhou.** Uma hipótese, não testada: no ReHand há pausas em que o paciente se mexe, e o robô move a mão dele, e tudo isso entra na média.

## Por que não dá para dizer que o sistema detecta imagética

- **Sexto dedo, 74%:** o repouso vem sempre antes. O programa distingue o **começo do fim do repouso** em 59,4% das vezes [55,4; 63,4], sem ninguém imaginar nada. Parte do acerto vem do tempo ou da tela.
- **ReHand, 53 a 55%:** mesmo treinando e testando na mesma sessão, o acerto é 54,3% [53,1; 55,4]. Só 1 das 19 pessoas chega a 60%. Os autores relatam 67% no uso real, com 16 canais, janelas de 1 s e ajuste por pessoa. Não sei quanto da diferença vem de cada coisa.
- **O robô interfere:** no grupo em que ele agia ao acaso, a imaginação foi reconhecida em 59,8% das vezes com o robô ligado e em 55,7% com ele desligado (+4,1 [−0,2; 8,4]).

**A calibração dura 6 semanas?** Não dá para responder. No ReHand, o acerto vai de 54,3% na primeira semana a 53,3% na sexta (−0,7 ponto a cada 10 sessões [−1,6; 0,1]), mas estava perto do acaso desde o começo.

## Gravações repetidas, de novo

No sexto dedo, as pessoas 21 e 22 têm **a mesma primeira avaliação**, e a pessoa 2 tem a segunda igual à terceira. São 8 dos 268 arquivos originais. É a **terceira** base de pacientes, das cinco que abrimos, com esse problema. Não sei a causa e não atribuo intenção a ninguém.

Por causa disso, **a regra de parada disparou, e eu a afrouxei antes de ver qualquer acerto** (Emenda 2). As três pessoas saíram. A coluna do ReHand, sem cópias, não depende dessa decisão: nela, T1 e T3 também ficam a favor, com efeitos menores, e o T2 segue sem diferença clara.

## Para o projeto

> **Nota de 28/12/2026, depois da Fase 12.** "Misturar sempre" vale para calibração feita em **outro dia**. Com 40 exemplos ou mais do próprio dia, usar só eles foi igual ou melhor (exploratório). Ver o [resumo da Fase 12](../fase12/resumo.md).

1. **Misturar sempre** com dados de outros pacientes. Peso 4 até 20 exemplos; 16 a partir de 40.
2. **Testar o uso sem calibração primeiro.** Pode poupar o tempo do paciente.
3. **Não ligar o ajuste automático às cegas.** Falta descobrir quando ele ajuda.
4. **O limite agora não é a calibração, é o sinal.** Com 7 canais e este método, mais tentativas quase não mudam o acerto.

## Verificações

| Item | Resultado |
|---|---|
| Acertos refeitos por código separado | 0 diferenças (40 pessoas, 5 condições) |
| Leitura refeita do arquivo bruto, uma pessoa do ReHand | 640 exemplos, diferença relativa de 1e-11 |
| Rótulos embaralhados | 50,2% |
| Testes sintéticos | 14 de 14; pegaram um erro do leitor antes dos dados |
| Emenda 1 | uma gravação interrompida da pessoa 15, fora |

A conferência do sexto dedo parte das covariâncias, porque o arquivo original (5 GB) foi apagado depois de lido.

## Bases e reprodução

ReHand-BCI, [doi](https://doi.org/10.6084/m9.figshare.32319159), e o ensaio clínico, [doi](https://doi.org/10.3389/fnins.2025.1579988). Sexto dedo: Wang et al., 2026, [doi](https://doi.org/10.1038/s41597-026-07787-y). Nenhum EEG foi publicado aqui.

```bash
python experimentos/testes/teste_fase10.py <PASTA_NOVA> testes.txt
python experimentos/fase10_curva.py ajustar <COVS_FASE_9> <SAIDA>
python experimentos/fase10_dados.py rehand <LISTA_REHAND.json> <COVS>
python experimentos/fase10_dados.py sexto <LISTA_SEXTO.json> <PARTICIPANTES.tsv> <COVS>
python experimentos/fase10_curva.py integridade <COVS> <SAIDA>
python experimentos/fase10_curva.py relatar <COVS> <SAIDA>
python experimentos/testes/conferencia_fase10.py decisoes <COVS> <SAIDA>/por_pessoa.csv
python experimentos/testes/diagnostico_fase10.py <COVS>
```
