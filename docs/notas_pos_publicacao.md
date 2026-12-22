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

### Nota 2, de 22/12/2026: acurácia com zero tentativas (slides do CONINF e resumo do XX EAMC)

**O que foi apresentado:** 66,4% sem calibração, com 8 canais no Lee2019, e diferença de −0,5 ponto [−2,5; +1,5] para 40 tentativas.

**Esclarecimento: não é um erro.** Os arquivos em `resultados/agente/` trazem 66,7% e −0,8 [−2,6; +0,9] para a mesma situação. A diferença está
só na covariância usada para alinhar o usuário novo, calculada com as outras 53 pessoas:

| Referência de alinhamento | Acurácia | 40 tentativas menos zero [IC95] |
|---|---|---|
| só o dia 1 das outras pessoas (valor apresentado) | 66,37% | −0,48 [−2,48; +1,52] |
| os dois dias das outras pessoas (`rodar_zero()`, usada nas fases do agente) | 66,72% | −0,83 [−2,55; +0,88] |

**O que muda:** nada na conclusão. Nas duas versões não há evidência de que calibrar com 40 tentativas supere não calibrar no Lee2019 com este método.
Ao citar o número, convém dizer qual referência foi usada.

### Nota 3, de 22/12/2026: duração de 40 tentativas no Lee2019

**O que foi apresentado:** 40 tentativas correspondem a cerca de 6,7 minutos, supondo 10 s por tentativa.

**O que foi medido no sinal bruto:** o intervalo mediano entre pistas é de 11,1 s. Da cruz de fixação da primeira tentativa ao fim da
quadragésima passam **7,3 minutos** (de 7,3 a 7,4 nas 54 pessoas, dia 1). Não inclui a colocação da touca.

**O que muda:** só a conversão de tentativas em minutos no Lee2019. As acurácias são calculadas por número de tentativas e não mudam. "Cerca de
7 minutos" continua correto; "menos de 7 minutos" não vale para o ritmo de gravação desta base.
**Como conferir:** `experimentos/verificar_ordem_lee.py`, que também confirma que o cache preserva a ordem real de gravação nas 108 sessões.
