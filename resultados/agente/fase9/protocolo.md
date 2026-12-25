# Fase 9: protocolo (o método em outro dia, com pacientes)

Enviado **antes** de baixar qualquer EEG das avaliações novas. O Breno pediu a fase em 25/12/2026.

## Pergunta

Quem calibrou uma vez consegue usar o sistema em outro dia, sem calibrar de novo? E qual forma de treinar funciona melhor?

## Dados

Liu2025 ([doi](https://doi.org/10.1038/s41597-025-04618-4)), arquivos originais na cópia do NEMAR (`nm000270`, commit `51c6000`), imaginar andar x repouso, ordem sorteada.

| Avaliação | Pessoas | Uso |
|---|---|---|
| Primeira | 27 | **já usada na Fase 8**: ajuste e calibração |
| Depois do tratamento | 23 | **teste**, nunca aberta |
| Acompanhamento | 23 | **teste**, nunca aberta |

- **Intervalo entre avaliações: desconhecido.** Os arquivos não trazem datas, e o artigo não informa. Supõe-se que a numeração das gravações siga a ordem real.
- **Pessoas 23 e 24 ficam fora dos testes.** A primeira avaliação das duas é a mesma gravação, e não se sabe de quem é. Restam **21 pessoas**. A gravação entra uma vez como fonte para as outras.
- As pessoas são as mesmas da Fase 8. Só as gravações são novas.
- Conferido em uma gravação já usada: o arquivo original traz o mesmo sinal da Fase 8 (diferença abaixo de 0,02 µV).

## Ajuste, feito só com a primeira avaliação

Até aqui, a calibração da pessoa pesava como uma entre dezenas de fontes. Testei outros pesos, uma gravação de fora por vez, com 26 pessoas (`ajuste.txt`):

| Peso da própria pessoa | 1 (até aqui) | 2 | 4 | 8 | 16 | 32 | só ela |
|---|---|---|---|---|---|---|---|
| Acerto | 65,3 | 65,9 | 66,5 | 69,3 | 70,7 | 72,0 | **72,0** |

**Regra: maior média. Escolhido: treinar só com a própria pessoa.** O número é otimista: vem do mesmo dia e serviu para escolher.

O mesmo ajuste não mostrou vantagem da área motora sobre a parte de trás da cabeça: −1,6 ponto [−5,9; 2,7].

## Testes principais

Unidade: pessoa. Medida: acerto por tentativa, **média das duas avaliações novas**, da segunda gravação em diante. Wilcoxon bilateral, uma só vez, Holm para quatro.

| | Teste | Passa se |
|---|---|---|
| **T1** | Calibrado na primeira avaliação, só atualizando o alinhamento: acerto contra 50% | média acima de 50% e p de Holm < 0,05 |
| **T2** | Treino só com a própria pessoa − peso 1 | diferença positiva e p de Holm < 0,05 |
| **T3** | Recalibrar com 20 tentativas do dia − não recalibrar | diferença positiva e p de Holm < 0,05 |
| **T4** | Área motora sem o que a parte de trás explica − parte de trás sem o que a motora explica | diferença positiva e p de Holm < 0,05 |

**Poder:** com 21 pessoas, detecta-se um efeito de 0,65 desvio-padrão (0,80 no pior caso da correção). Não passar **não** prova que não há efeito.

**Leitura do T4.** Só se passar direi que o sinal é principalmente motor. Comparar cada região com 50% não basta: como o EEG tem ruído, retirar uma região da outra é sempre incompleto, e sobra um resto acima do acaso. A diferença entre os dois sentidos é mais justa.

## Método

- **Sinal, janelas e decisão iguais aos da Fase 8:** 8–30 Hz, filtro só de ida, janela de 2 s, 7 canais motores, treino em 1, 2 e 3 s, decisão pela média de 9 janelas de 1 a 3 s. CSP (6 filtros) + LDA, potência absoluta.
- **Parte de trás:** O1, Oz, O2, PO3, POz e PO4, na mesma faixa.
- **Retirar uma região da outra:** regressão linear entre os canais, com os pesos tirados da própria matriz de alinhamento.
- **Alinhamento no dia novo:** começa na média da primeira avaliação, com peso de 10 janelas, e se atualiza com as janelas de 2 s já encerradas. Teto de 3 vezes a mediana da potência **até ali**.
- **Opções:** `nada` (alinhamento da primeira avaliação, fixo); `atualiza`; `recalibra` (atualiza e também treina com a primeira gravação do dia, 20 tentativas; os dois dias pesam igual).
- As 20 primeiras tentativas do dia novo nunca são pontuadas, em nenhuma opção. Assim, todas usam as mesmas tentativas de teste.
- Cada avaliação nova parte da primeira. A do acompanhamento não usa a de depois do tratamento.
- Tentativa inválida: valor não finito ou canal parado, de −4 a 5 s. Avaliação com mais de 20% de inválidas sai; a pessoa fica com a outra.

## Integridade, antes de pontuar

1. **Cópias:** todas as gravações das três avaliações, duas a duas, em 8–30 Hz, limite 0,9. Cópia entre pessoas: as duas saem dos testes. Cópia entre avaliações da mesma pessoa: ela sai. Se saírem mais de duas pessoas, **paro**.
2. **Antes da pista:** treino na primeira avaliação e teste nas novas, na janela de −3,25 a −1,25 s. Se p < 0,05 contra 50%, **paro**.
3. **Rótulos embaralhados** no treino, 5 sorteios: perto de 50%.

## Secundários: descritivos, sem correção, lista fechada

1. `atualiza` − `nada`.
2. Os quatro testes em cada avaliação.
3. Treinar só com as 20 tentativas do dia, sem a primeira avaliação.
4. Acerto só com: parte de trás; os 13 canais; olhos (0,5–8 e 8–30 Hz); área motora em 4–8 Hz.
5. Treino e teste no mesmo dia, nas avaliações novas, uma gravação de fora por vez: mede quanto se perde ao trocar de dia.
6. AUC, pessoas acima do acaso e acerto por início da janela.

## Ordem

Protocolo, código e testes sintéticos → download → integridade → congelamento → uma pontuação → conferência por código separado.

## O que não se poderá concluir

- Benefício clínico, ou efeito do tempo separado do efeito do tratamento.
- Que o sinal seja imagética motora, se o T4 não passar.
- Quantos dias a calibração dura.

## Emenda 1, depois do download e antes de qualquer acerto principal

Uma pessoa tem **uma só gravação no acompanhamento**. Como a primeira gravação do dia nunca é pontuada, não sobra tentativa de teste. Essa avaliação sai, e a pessoa fica com a outra, como na regra das avaliações inválidas. Nada mais muda.
