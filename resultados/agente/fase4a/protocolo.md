# Fase 4a: protocolo (FBCSP, a partir do sinal bruto)

Escrito e enviado antes de calcular qualquer covariância ou acurácia a partir do sinal bruto. Já conhecido: base `csp_lda` com `cumulativo`, pelo cache, 8 canais:
68,31% com 40 tentativas (15 pessoas em até 58%) e 69,50% com zero.

## Hipóteses (família de Holm, m = 2)

Lee2019, 54 pessoas, 8 canais, acurácia por pessoa nas 100 tentativas do dia 2, Wilcoxon pareado bilateral.

- **H5 (principal):** `fbcsp` supera `base` com 40 tentativas de calibração.
- **H6 (secundária):** `fbcsp` supera `base` com zero tentativas.

**Exploratório** (IC95 e p sem correção, sem rótulo): as outras variantes, 20 e 80 tentativas, 20 e 3 canais, contagem das gravações em até 58%.

## Sinal e filtragem, iguais para a base e para o FBCSP

1. `<BRUTO>`: sinal contínuo do Lee2019, 20 canais motores, 250 Hz, com o instante de cada pista (`baixar_lee_bruto.py`).
2. Cada tentativa é recortada **com margem**: de −2,5 a +5,5 s em torno da pista. O intervalo mínimo entre pistas é 10,58 s, então os recortes não se sobrepõem.
3. Cada recorte é filtrado **isoladamente**: Butterworth de ordem 4, passa-banda, ida e volta (fase zero, `sosfiltfilt`). O filtro usa até 3 s depois da janela da **própria** tentativa e nada de outra:
   é causal entre tentativas, não amostra a amostra. Ao vivo, a decisão sairia até 5,5 s após a pista; a escolha vale igual para os dois lados.
4. Janela de 0,5 a 2,5 s após a pista (500 amostras), a mesma do projeto. As margens de 3 s descartam as bordas.
5. Covariância OAS por tentativa, banda e montagem, com a função usada no cache.

## Controle do pipeline (antes de qualquer variante nova)

Refaz-se a banda de 8–30 Hz a partir do bruto. Diferenças esperadas em relação ao cache: filtrar por tentativa e a 250 Hz, em vez de no contínuo a 1000 Hz, e o arredondamento do instante da pista.
**Tolerância, fixada agora:**

- covariâncias (8 e 20 canais): erro relativo de Frobenius por tentativa com mediana ≤ 2% e percentil 99 ≤ 10%;
- `base` com 40 tentativas a até 0,5 ponto de 68,31% na média.

Se falhar, a causa será investigada e explicada **antes** de calcular as variantes. A comparação principal é sempre contra a **base refeita do bruto**; a do cache também é relatada.

## Alinhamento causal, por banda

O `cumulativo` da Fase 1, aplicado a **cada banda em separado**: fontes alinhadas pela média de cada sessão; calibração pela média das `n` tentativas; dia 2 por `R_t = (1 - a_t) R_(t-1) + a_t C_t`, `a_t = 1/(n0 + t + 1)`,
incluindo a tentativa atual, `n0 = 40`. Com zero tentativas, `R0` é a média das outras 53 pessoas e `n0 = 10`. Treino: `conjunto_treino`, com a calibração repetida `round(200/n)` vezes.

## Variantes (cinco, contando a base)

| Variante | Bandas | Atributos | Classificador | Papel |
|---|---|---|---|---|
| `base` | 8–30 Hz | CSP, 3 pares, todos | LDA com encolhimento | base |
| **`fbcsp`** | 9 bandas de 4 Hz, de 4–8 a 36–40 | CSP, 2 pares por banda (36 atributos), seleção MIBIF com k = 4 | o mesmo LDA | **H5, H6** |
| `fb_sem_selecao` | as mesmas 9 | os 36 atributos | o mesmo LDA | separa "mais bandas" de "seleção" |
| `banda_larga` | 4–40 Hz, uma só | CSP, 3 pares, todos | o mesmo LDA | separa "faixa mais larga" de "bancos" |
| `fbcsp_nbpw` | como `fbcsp` | como `fbcsp` | Naive Bayes com janela de Parzen (NBPW) | versão mais próxima do FBCSP original |

O LDA da base é mantido em `fbcsp` para que H5 meça os atributos, e não a troca de classificador. Com 3 canais, só cabe 1 par por banda (`min` já usado em `treinar()`).

**Atributos:** em cada banda, `log(v / soma de v)` das variâncias dos componentes selecionados, como em `atributos()`.

**MIBIF, ajustado só no treino** (fontes e calibração, com as repetições): informação mútua entre cada atributo e a classe, com densidades por janela de Parzen gaussiana, `h = sigma * (4 / (3 n))^(1/5)`; entram os 4 atributos de maior
informação e o **par** de cada um no CSP da mesma banda (de 4 a 8 atributos). As densidades serão calculadas em grade de 2.048 pontos com convolução, por custo; a seleção será conferida contra o cálculo direto em um teste.
**NBPW:** produto das densidades de Parzen dos atributos selecionados em cada classe, com a mesma `h`, vezes a proporção da classe no treino.

**Origem dos parâmetros.** Ang et al., *Filter bank common spatial pattern algorithm on BCI Competition IV datasets 2a and 2b*, Frontiers in Neuroscience, 6:39, 2012, doi:10.3389/fnins.2012.00039.
- Confirmado hoje pelo buscador: 9 bandas de 4 Hz entre 4 e 40 Hz, m = 2 na base 2a e m = 1 na 2b, MIBIF e classificação bayesiana.
- **De memória, não confirmado** (a rede não alcança o artigo): k = 4, inclusão dos pares, janela de Parzen e a fórmula de `h`.
- **Diferença conhecida:** o original usa filtros Chebyshev tipo II causais; aqui o filtro é o da base, para que a comparação não misture filtros.

Nada será ajustado por acurácia. Não há sorteio: uma única semente.

## Decisão

- Rótulos da seção 4.4, com a precedência das fases anteriores; ganho mínimo relevante de 2 pontos; TOST ±5 e ±2.
- **H5 candidata:** `fbcsp` vira a base das fases seguintes. **Caso contrário:** a base continua `csp_lda` com `cumulativo` e não se procura outra configuração.
- H6 é relatada à parte e não troca a base. Ganho médio acima de 8 pontos em qualquer célula: auditar antes de relatar.

## Gravações em até 58% (descritivo)

Quantas das 15 da Fase 3 passam de 58% com `fbcsp`, e o mesmo para as que ficam em até 58% com a base refeita. Comparação com o ruído pelo método da Fase 3: troca ao acaso, em cada tentativa, dos acertos de `base` e `fbcsp`
(10.000 sorteios), refazendo a seleção. Não é hipótese.

Relata-se também com que frequência cada banda é selecionada, só como descrição.

## Testes de sanidade, antes da execução completa

| Teste | Passa se |
|---|---|
| Futuro do dia 2 trocado depois de `t`, **no sinal bruto**, pipeline inteiro | previsões até `t` idênticas nas 5 variantes |
| Controle positivo | o mesmo teste acusa uma versão com `R` da média do dia 2 inteiro, usada só no teste |
| Rótulos do dia 2 trocados | previsões idênticas |
| Calibração futura trocada; dia 1 inteiro trocado com zero tentativas | previsões idênticas |
| Pessoa-alvo fora das fontes, 54 pessoas | nenhuma matriz do alvo; um alvo posto de propósito é acusado |
| Rótulos embaralhados nas fontes e na calibração, 8 canais, 54 pessoas, 10 sementes | média entre 48% e 52% em cada variante |
| MIBIF e Parzen | seleção igual à do cálculo direto; uma banda informativa plantada (dado sintético) é escolhida |

Depois, piloto com as pessoas 1 e 2 só para achar erros e medir o tempo.
