# Fase 1: protocolo (realinhamento causal no dia 2)

Escrito e enviado antes de calcular qualquer acurácia dos métodos novos. Já eram conhecidos os resultados
da Fase 0: `fixo` 65,89% (8 canais, 40 tentativas) e `zero_fixo` 66,72% (8 canais).

## Hipóteses (família de Holm, m = 2)

- **H1.** `cumulativo` supera `fixo`: 8 canais, 40 tentativas de calibração.
- **H2.** `zero_cumulativo` supera `zero_fixo`: 8 canais, zero tentativas.

Métrica: acurácia por pessoa nas 100 tentativas do dia 2. Teste: Wilcoxon pareado bilateral, 54 pessoas, com Holm (m = 2).
Todo o resto é **exploratório**: 20 e 3 canais, 20 e 80 tentativas, demais variantes, `teto` e quartos. Esses itens saem com IC95 e
p sem correção, sem rótulo da seção 4.4.

## Dados

Lee2019, 54 pessoas, covariâncias 8–30 Hz em cache (`<CACHE>`), sem exclusões. Fontes: as outras 53 pessoas, cada sessão
alinhada pela própria média, como na Fase 0. A ordem do dia 2 é a do cache; que ela seja cronológica é **suposição**.
Checagem na 2a e na 2b: **pendente**. Uma tentativa pelo MOABB foi recusada pela rede (`lampx.tugraz.at`, HTTP 403).

## Modelo e alinhamento

Por pessoa, montagem e número de calibração `n`, treina-se **um** modelo CSP+LDA (condição `transf`), idêntico ao da Fase 0. As
variantes usam esse mesmo objeto e mudam só a matriz `R_t` aplicada ao dia 2: `C'_t = R_t^(-1/2) C_t R_t^(-1/2)`.
Em toda variante causal, `R_t` **inclui a tentativa atual** `C_t` (sem rótulo), o que é possível ao vivo: a decisão sai depois do
fim da tentativa. Com `t = 0, 1, ..., 99`: `R_t = (1 - a_t) R_(t-1) + a_t C_t`, partindo de `R_(-1) = R0`.

| Variante | R0 | Peso `a_t` | Papel |
|---|---|---|---|
| `fixo` | média aritmética das `n` primeiras tentativas do dia 1 | 0 | base de H1 |
| **`cumulativo`** | igual | `1/(40 + t + 1)` | **H1** |
| `cumulativo_n10` | igual | `1/(10 + t + 1)` | exploratória |
| `ewma64` | igual | `1 - exp(-1/64)`, constante | exploratória |
| `riemann` | igual (média aritmética) | `1/(40 + t + 1)`, na geodésica: `R_t = R^(1/2) (R^(-1/2) C_t R^(-1/2))^(a_t) R^(1/2)`, com `R = R_(t-1)` | exploratória |
| `teto` | não usa | `R` = média aritmética das 100 tentativas do dia 2 | **não causal**, diagnóstico |
| `zero_fixo` | média das tentativas das outras 53 pessoas, dois dias | 0 | base de H2 |
| **`zero_cumulativo`** | igual a `zero_fixo` | `1/(10 + t + 1)` | **H2** |
| `zero_teto` | não usa | igual a `teto`, com o modelo de zero tentativas | **não causal**, diagnóstico |

`n0 = 40` é mantido também com 20 e 80 tentativas de calibração. Nenhum parâmetro será ajustado e nenhuma variante será acrescentada
depois dos resultados. O método não tem sorteio: uma única semente.

## Condição para prosseguir

`fixo` (20/40/80) e `zero_fixo`, nas 3 montagens, têm de coincidir com `fase0/por_pessoa.csv` nas 54 pessoas (diferença até 1e-9).
Se não coincidirem: parar.

## Análise

1. **Principais:** diferença pareada, IC95 por t, Wilcoxon, Holm, melhoram/pioram/iguais, medianas, pessoas com 70% ou mais e com até
   58%, TOST ±5 e ±2, rótulo da seção 4.4 (precedência da Fase 0: candidato, ganho pequeno, prejudica, sem ganho relevante, inconclusivo).
2. **Quartos do dia 2:** tentativas 1–25, 26–50, 51–75 e 76–100. Acurácia de cada variante e diferença para a respectiva base em cada
   quarto. Tendência: por pessoa, (diferença no 4º quarto) − (diferença no 1º), com IC95 e Wilcoxon. "O ganho cresce" só será dito se
   o IC95 dessa tendência ficar acima de zero.
3. **Maior bloco** seguido de tentativas da mesma classe no dia 2, por pessoa. Usa rótulos do dia 2 **só para descrever**; nenhuma memória
   será ajustada por ele.
4. **Auditoria obrigatória** antes de relatar se alguma variante tiver ganho médio acima de 8 pontos em qualquer célula.

## Leitura, decidida por H1 (8 canais, 40 tentativas)

Verificar nesta ordem; vale a primeira que se aplicar:

1. **`cumulativo` ganha:** diferença > 0 e p de Holm < 0,05 (candidato ou ganho pequeno). Vira a linha de base das fases seguintes.
2. **Só o `teto` ganha:** a leitura 1 não vale, e `teto` − `fixo` tem IC95 inteiro acima de zero e Wilcoxon p < 0,05 (sem correção).
   A mudança entre dias existe, mas adaptar ao vivo é lento. Próximo passo: o começo da sessão.
3. **Nem o `teto` ganha:** 1 e 2 não valem, e o IC95 de `teto` − `fixo` fica inteiro abaixo de +2 pontos. O deslocamento da média
   não é o gargalo. A Fase 3 vem antes da 2.
4. **Indefinida:** nenhuma das anteriores. O IC95 do `teto` ainda admite ganho relevante; nenhuma das três leituras do guia será
   afirmada, e a ordem das fases fica para o Breno.

H2 é relatada à parte e não muda a leitura. Se H2 ganhar e H1 não, `zero_cumulativo` é candidato só para o cenário sem calibração.

## Testes de sanidade (antes da execução completa)

| Teste | Passa se |
|---|---|
| Futuro do dia 2: trocar as tentativas depois de `t`, no pipeline inteiro | previsões até `t` idênticas em toda variante causal |
| Controle positivo do teste acima | o mesmo teste **acusa** `teto` e `zero_teto` |
| Rótulos do dia 2 trocados | previsões idênticas em todas as variantes |
| Pessoa-alvo: trocar o dia 1 inteiro | previsões das variantes `zero_*` idênticas |
| Futuro da calibração: trocar o dia 1 depois de `n` | previsões idênticas |
| Rótulos embaralhados nas fontes e na calibração, 8 canais, 54 pessoas, 3 sementes | média entre 48% e 52% em cada variante |
| Fórmulas (matrizes sintéticas) | `cumulativo` igual à média ponderada fechada; `riemann` igual à geodésica do pyRiemann |

Depois, piloto com as pessoas 1 e 2 só para achar erros e medir o tempo.
