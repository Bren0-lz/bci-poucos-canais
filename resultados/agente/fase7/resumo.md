# Fase 7: o controle por SSVEP sabe ficar parado?

**Sim, quanto a ficar parado; ainda não, quanto a obedecer sempre.** Com uma luz por comando, os falsos ficaram em 0,1 a 0,6 por minuto, abaixo da meta de 1. Mas só 68% dos comandos saíram corretos, e a meta era 80%. **Critério completo: não atendido.**

Quase todo erro é **não responder a tempo**, e não fazer a coisa errada: 32% dos comandos se perderam e 0,2% saíram trocados.

## Resultado (medido aqui)

Lee2019, 54 pessoas, teste em outro dia. Kalunga2016, 12 pessoas. Seis canais na parte de trás da cabeça, **sem calibrar a pessoa**: o limiar vem das outras.

| Limites aprovados | `concorre` (principal) [IC95] | Atingido? |
|---|---|---|
| Até 1 falso/min olhando a luz neutra (A) | 0,07 [0,01; 0,13] | **sim** |
| Até 1 falso/min no intervalo, sem luzes (B) | 0,62 [0,34; 0,90] | **sim** |
| Até 1 falso/min fixando um ponto, com as luzes piscando (C) | 0,64 [−0,10; 1,37] | **sim, na média, com pouca certeza** |
| Ao menos 80% de comandos corretos | 68,2% [62,4; 74,0] | **não** |
| No máximo 5% trocados | 0,2% [0,0; 0,3] | **sim** |

**Teste principal, único:** `concorre` não entrega mais comandos corretos que `limiar_confirma`: 68,2% x 68,7%, −0,5 ponto [−2,4; +1,3], p = 0,89. Pelo critério fixado, isso também conta como não atendido.

**Em C, a certeza é baixa:** foram 7 falsos em 8 minutos, 4 deles de uma só pessoa. O intervalo admite mais de 1 por minuto.

## Todas as variantes no Lee2019

| Variante | Falsos/min A | Falsos/min B | Corretos | Trocados |
|---|---|---|---|---|
| `direto`: sempre age | 60,0 | 34,3 | 91,0% | 9,0% |
| `limiar_confirma` | 0,57 | 0,57 | 68,7% | 0,4% |
| **`concorre`** | **0,07** | **0,62** | **68,2%** | **0,2%** |
| `treinada` na própria pessoa | 0,10 | 1,04 | 79,5% [73,6; 85,5] | 0,2% |
| `acaso` | 15,4 | não calculado | 17,1% | 34,2% |
| `so_testa` (Fp1 e Fp2) | 0,55 | 0,12 | 1,7% | 1,2% |

- **Exigir que a luz vença as outras reduz os falsos em A:** −0,50 por minuto [−0,84; −0,16], p < 0,001. Era o teste da proposta original; aqui é secundário.
- **Calibrar na pessoa parece valer a pena:** +11,4 pontos de comandos corretos, com 46 pessoas melhorando e 5 piorando (exploratório, sem teste declarado). Ainda assim, ficou por muito pouco fora dos dois limites: 79,5% e 1,04 falso por minuto. **Não pode ser anunciada como sucesso.**

## O que mais os dados mostram (descritivo)

- **A resposta é forte.** Sabendo que a pessoa olha para uma das 4 luzes, o acerto é de 93,5% [90,5; 96,5]. Só 3 das 54 pessoas ficam abaixo de 70%.
- **Serve para quem não consegue usar a imagética.** Das 15 pessoas perto do acaso na imagética, 14 distinguem as luzes com 70% ou mais (observado depois do resultado).
- **3 canais quase bastam no Lee2019:** 63,4% de comandos corretos, com 0,1 e 0,7 falso por minuto. No Kalunga2016, a queda é grande: de 46,4% para 25,9%.
- **No Kalunga2016, os comandos corretos caem para 46,4%** [30,7; 62,2]. São outras frequências, LEDs em vez de tela e poucas pessoas para fixar o limiar.
- **O híbrido fica pior:** luz que liga mais imagética que escolhe o lado dá 46,8% de comandos corretos.
- **As pessoas variam:** os comandos corretos vão de 0 a 100%, com mediana de 69%. Treze das 54 cumprem todos os limites sozinhas.
- **O movimento dos olhos, visto na testa, não explica o resultado:** 1,7% de comandos corretos. Mas a pessoa precisa olhar para a luz, então o método depende do olhar.
- **Tempo:** o comando correto sai cerca de 3 s depois que a luz acende.

## Comparação com a imagética, com cuidado

| | Imagética (Fase 6) | SSVEP (Fase 7) |
|---|---|---|
| Falsos por minuto em repouso | 21,5 | 0,6 (Kalunga2016, luzes à vista) |
| Comandos corretos | 46,9% | 46,4% (Kalunga2016) e 68,2% (Lee2019) |

São pessoas, bases e formas de fixar o limiar diferentes. A diferença nos falsos é grande demais para vir só disso, mas **não é uma comparação pareada**.

## Verificações

| Item | Resultado |
|---|---|
| Medidas refeitas do sinal bruto por código separado | 0 diferenças em 456 linhas; limiares idênticos |
| Congelamento | enviado antes de baixar os dados de teste; 11 arquivos sem alteração; pontuado uma vez |
| Previsão registrada antes do teste | confirmada: abaixo de 80% e empate com `limiar_confirma` |
| Vazamento entre pessoas e dias; futuro sem efeito no passado | verificado com sinal sintético |
| Sem sinal, o sistema fica no acaso | verificado com sinal sintético |
| Exclusões | nenhuma pessoa nem dia |

A conferência cobre as duas variantes do teste principal, com 6 canais. Não refaz a `treinada`, os 3 canais nem o download.

**Mudanças em relação à proposta, todas anteriores aos dados:** o teste principal passou a comparar comandos corretos, porque os falsos empatariam por construção; e a calibração mirou 0,5 falso por minuto, para ter margem.

## O que não dá para concluir

- **Que os 32% perdidos fiquem perdidos no uso real.** Cada luz só ficou acesa por 4 s. Com mais tempo de olhar, parte deles talvez saísse, mais devagar. Isso não foi testado.
- **Que a pessoa possa ignorar luzes piscando por muito tempo.** Só C mede isso, com 12 pessoas e 8 minutos. Em 10 delas, o repouso foi todo gravado no começo; nas 2 com repousos misturados, a taxa foi maior (0,8 e 3,8), mas são poucas para concluir.
- Que funcione com aparelho real, ao vivo ou com pacientes.
- Que o EEG seja melhor que um rastreador de olhos.

## O que isso muda

- **Para controlar um aparelho, SSVEP é o caminho mais promissor entre os testados.** Ele cumpre o que a imagética não cumpriu: ficar parado.
- O ponto a melhorar agora é responder mais, sem voltar a disparar. A calibração na pessoa é a melhor pista, e precisa de **dados novos** para ser confirmada.
- As duas bases já foram usadas. Ajustar algo nelas e testar de novo não vale.

## Bases e reprodução

Lee et al., GigaScience, 2019, [doi](https://doi.org/10.1093/gigascience/giz002), NEMAR `nm000273` v1.0.8. Kalunga et al., Neurocomputing, 2016, [doi](https://doi.org/10.1016/j.neucom.2016.01.007), NEMAR `nm000123` v1.0.3. Ambas CC-BY-4.0.

```bash
python experimentos/testes/teste_fase7.py <PASTA_NOVA> testes.txt
python experimentos/fase7_dados.py lee <META_273> <SINAIS> 1-2 && python experimentos/fase7_dados.py kalunga <META_123> <SINAIS> 1-12
for q in lee1 lee2 kalunga; do python experimentos/fase7_dados.py preparar <SINAIS> <NOTAS> $q; done
python experimentos/fase7_ssvep.py parada  <NOTAS> <SAIDA>
python experimentos/fase7_ssvep.py relatar <NOTAS> <SAIDA>
python experimentos/testes/conferencia_fase7.py <SINAIS> <SAIDA>/por_pessoa.csv
```
