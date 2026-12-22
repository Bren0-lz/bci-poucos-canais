# Notas pós-publicação

Observações sobre trabalhos já publicados ou apresentados. Os documentos originais **não são alterados**:
cada nota diz o que foi encontrado depois, como conferir e o que muda.

## Resumo do 10º CONINF (`resumo_coninf_2026.pdf`)

### Nota 1, de 22/12/2026: contagem de participantes que não superaram o acaso

**O que o texto diz:** "No Lee2019, entre 17 e 21 dos 54 participantes, conforme a configuração, não atingiram
desempenho significativamente superior ao acaso (50%), considerando o limiar de 58% do teste binomial (α = 0,05)."

**O que foi encontrado:** a faixa de 17 a 21 conta só quem ficou *abaixo* de 58%. Com 100 tentativas de teste, 58 acertos
ainda não superam o acaso (teste binomial unilateral, p = 0,067); o mínimo é 59 (p = 0,044). Incluindo quem ficou em
exatamente 58%, a faixa é de **19 a 24 dos 54 participantes**.

| Montagem | Condição | Abaixo de 58% | Até 58% |
|---|---|---|---|
| 20 canais | intra / transf / adapt | 20 / 18 / 19 | 23 / 19 / 20 |
| 8 canais | intra / transf / adapt | 17 / 21 / 17 | 19 / 22 / 19 |
| 3 canais | intra / transf / adapt | 21 / 21 / 20 | 24 / 21 / 22 |

**O que muda:** só essa contagem. As acurácias, as comparações entre métodos e as demais conclusões não dependem dela.
A limitação descrita no resumo continua valendo e é um pouco maior do que o texto indica.

**Como conferir:** `resultados/cron_lee_compacto.csv`, linhas com `orcamento = completa`.
