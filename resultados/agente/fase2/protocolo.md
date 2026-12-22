# Fase 2: protocolo (classificadores Riemannianos)

Escrito e enviado antes de calcular qualquer acurácia dos classificadores novos. Já era conhecido, da Fase 1, o valor da base:
CSP+LDA com alinhamento `cumulativo`, 68,31% (8 canais, 40 tentativas) e 69,50% (zero tentativas).

## Hipóteses (família de Holm, m = 3)

Todas com 8 canais, 40 tentativas, 54 pessoas do Lee2019, contra a mesma base `csp_lda`. Métrica: acurácia por pessoa nas 100
tentativas do dia 2. Teste: Wilcoxon pareado bilateral.

- **H3 (principal).** `ts_lr` supera `csp_lda`. Mesmo alinhamento `cumulativo` dos dois lados: muda só o classificador.
- **S1 (secundária).** `mdm` supera `csp_lda`. Mesmo alinhamento dos dois lados.
- **S2 (secundária).** `rpa_ts_lr` supera `csp_lda`. RPA **é** um alinhamento, então aqui mudam alinhamento e classificador: S2 mede o
  pacote, sem atribuir causa. A atribuição é exploratória, pelos pares `rpa_ts_lr` x `ts_lr` (mesmo classificador) e
  `rpa_ts_lr` x `rpa_sem_rot` (efeito da rotação).

**Exploratório** (IC95 e p sem correção, sem rótulo): zero, 20 e 80 tentativas; 20 e 3 canais; `rpa_sem_rot`; `rpa_teto`; os pares acima.

## Dados e treino comuns

Covariâncias em cache (`<CACHE>`), 54 pessoas, sem exclusões. Fontes: as outras 53 pessoas, dois dias. Calibração: as `n` primeiras tentativas do
dia 1. O conjunto de treino é o de `conjunto_treino("transf", ...)`: fontes mais a calibração repetida `round(200 / n)` vezes (5 vezes com
40 tentativas). A repetição vale para todos os classificadores e para as médias do treino. Sem sorteio: uma única semente.

**Alinhamento `cumulativo`** (`csp_lda`, `ts_lr`, `mdm`): igual ao da Fase 1. Fontes alinhadas pela média aritmética de cada sessão; calibração pela
média das `n` tentativas (`R0`); dia 2 por `R_t = (1 - a_t) R_(t-1) + a_t C_t`, com `a_t = 1/(n0 + t + 1)`, `t = 0..99`, `n0 = 40`,
**incluindo a tentativa atual**. Com zero tentativas, `R0` é a média das outras pessoas e `n0 = 10` (`zero_cumulativo`).
Os três classificadores recebem exatamente as mesmas matrizes.

## Variantes (seis, contando a base)

| Variante | Definição | Papel |
|---|---|---|
| `csp_lda` | `treinar()` original | base |
| **`ts_lr`** | *tangent space* + regressão logística | **H3** |
| `mdm` | média Riemanniana de cada classe no treino; vence a de menor distância Riemanniana | S1 |
| `rpa_ts_lr` | centralizar, escalar e rotacionar (abaixo) + o mesmo TS+LR | S2 |
| `rpa_sem_rot` | igual, sem a rotação | exploratória |
| `rpa_teto` | igual a `rpa_ts_lr`, com centro e escala do dia 2 inteiro | **não causal**, diagnóstico |

**TS+LR, fixado antes:**

- Referência: média Riemanniana (afim-invariante) de **todo o conjunto de treino**, com as repetições. O dia 2 não entra. Mapa logarítmico
  Riemanniano, com o triângulo superior e os termos fora da diagonal vezes raiz de 2 (`tangent_space` do pyRiemann).
- Regressão logística com L2, **C = 1,0**, intercepto, `lbfgs`, `tol = 1e-4`, `max_iter = 1000`. **Sem padronização** dos atributos, que já estão na mesma
  unidade. C = 1,0 é o padrão do scikit-learn e do `TSClassifier` do pyRiemann; não foi escolhido por acurácia e não será ajustado.
- Se o ajuste atingir `max_iter`, isso será relatado.
- Médias Riemannianas: `mean_riemann` do pyRiemann, com tolerância e limite padrão.

**RPA, definição exata:**

1. **Centro e escala das fontes**, por sessão: `M` = média Riemanniana da sessão; `d` = média de `dist_R(C, M)^2`; `C' = (M^(-1/2) C M^(-1/2))^(1/raiz(d))`.
   Dispersão final 1, o padrão da biblioteca.
2. **Calibração:** a mesma transformação, com `M0` e `d0` das `n` tentativas do dia 1.
3. **Rotação `U`:** matriz ortogonal que minimiza `||G_0 - U T_0 U'||^2 + ||G_1 - U T_1 U'||^2`, em que `T_k` é a média Riemanniana da classe `k`
   na calibração e `G_k`, nas fontes, já centralizadas e escaladas. Classes com peso igual, distância euclidiana, otimizador do pyRiemann com
   os parâmetros padrão. Usa **só rótulos do dia 1** do alvo e das fontes. Gira-se o **alvo** (calibração e dia 2); as fontes não são giradas entre si.
4. **Dia 2, causal**, para cada `t`, nesta ordem, com o mesmo `a_t` de `cumulativo`: `M_t` = ponto na geodésica de `M_(t-1)` até `C_t`, fração `a_t`;
   `d_t = (1 - a_t) d_(t-1) + a_t dist_R(C_t, M_t)^2`; `C'_t = U (M_t^(-1/2) C_t M_t^(-1/2))^(1/raiz(d_t)) U'`. Só o passado e a tentativa atual, sem rótulos.
5. **Zero tentativas:** não há rótulo do alvo, logo não há rotação e só `rpa_sem_rot` e `rpa_teto` (com `U = I`) são executadas. `M0` = média Riemanniana de todas
   as tentativas das outras 53 pessoas; `d0` = média das dispersões das sessões-fonte; `n0 = 10`.
6. **`rpa_teto`:** `M` e `d` das 100 tentativas do dia 2; `U` continua vindo só do dia 1.

## Condição para prosseguir

`csp_lda` tem de coincidir com `fase1/por_pessoa.csv` (`cumulativo` com 20/40/80 e `zero_cumulativo`), nas 3 montagens e 54 pessoas, diferença até 1e-9.
Se não coincidir: parar.

## Regra de decisão

- Rótulos da seção 4.4, com a precedência das fases anteriores. Ganho mínimo relevante: 2 pontos. TOST ±5 e ±2 relatados.
- **H3 candidata:** `ts_lr` vira a linha de base das fases seguintes. **Caso contrário:** a base continua `csp_lda` com `cumulativo`, a hipótese é registrada
  com o seu rótulo e a fase se encerra, sem procurar outra configuração.
- S1 ou S2 candidata sem H3: registra-se o candidato; trocar ou não a base fica para o Breno.
- Nenhuma variante ou parâmetro será acrescentado depois dos resultados. Ganho médio acima de 8 pontos em qualquer célula: auditar antes de relatar.

## Testes de sanidade (antes da execução completa)

| Teste | Passa se |
|---|---|
| Futuro do dia 2 trocado depois de `t`, no pipeline inteiro | previsões até `t` idênticas nas 5 variantes causais |
| Controle positivo | o mesmo teste acusa `rpa_teto` |
| Rótulos do dia 2 trocados | previsões idênticas em todas |
| Calibração futura trocada; dia 1 inteiro trocado com zero tentativas | previsões idênticas |
| Pessoa-alvo fora das fontes, 54 pessoas e 3 montagens | nenhuma matriz do alvo entre as fontes; um alvo colocado de propósito é acusado |
| Rótulos embaralhados nas fontes e na calibração, 8 canais, 54 pessoas, **10 sementes** | média entre 48% e 52% em cada variante |
| Funções próprias x pyRiemann | iguais até 1e-8 |

São 10 sementes, e não 3, porque na Fase 1 o IC95 desse teste chegou a ±2 pontos, largo demais para o critério.
Depois, piloto com as pessoas 1 e 2 só para achar erros e medir o tempo.
