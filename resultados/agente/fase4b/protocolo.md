# Fase 4b: protocolo (EEGNet com alinhamento euclidiano)

Escrito e enviado antes de treinar qualquer rede. Já conhecido, da Fase 4a: a base (CSP+LDA, 8–30 Hz, `cumulativo`, refeita do bruto) tem 68,24% com 40 tentativas e 69,46% com zero, 8 canais.

## Hipóteses (família de Holm, m = 2)

Lee2019, 54 pessoas, 8 canais, entre dias, 100 tentativas do dia 2. **Métrica por pessoa: média de 3 sementes.** Teste: Wilcoxon pareado bilateral contra a base treinada com as outras 53 pessoas.

- **H4 (principal):** `eegnet` supera `base` com 40 tentativas de calibração.
- **H7 (secundária):** `eegnet` supera `base` com zero tentativas.

**Exploratório** (IC95 e p sem correção, sem rótulo): as demais variantes, cada semente em separado, contagem em até 58%. Não serão executadas outras montagens nem outros tamanhos de calibração, por custo.

## Divisão das pessoas

- **6 grupos de 9:** a pessoa `s` fica no grupo `(s - 1) mod 6`. A rede é treinada sem nenhuma pessoa do grupo de teste.
- Das 45 restantes, a semente (0, 1 ou 2) sorteia **5 para validação** e **40 para treino**. A validação serve só para parar o treino e escolher o número de épocas do ajuste.
- A pessoa-alvo e as outras 8 do seu grupo não entram em treino, validação nem referência de alinhamento.
- A base usa 53 fontes e a rede, 40. A desvantagem é da rede; `base_40` mede quanto disso vem do número de fontes.

## Variantes (cinco, contando a base)

| Variante | Definição | Papel |
|---|---|---|
| `base` | CSP+LDA da Fase 4a, 53 fontes | base |
| **`eegnet`** | rede treinada nas 40 fontes; com 40 tentativas, ajustada na calibração do alvo | **H4, H7** |
| `eegnet_sem_ajuste` | a mesma rede, só com o alinhamento feito pela calibração | separa alinhamento de ajuste (só com 40 tentativas) |
| `eegnet_ens` | média das probabilidades das 3 sementes de `eegnet` | conjunto |
| `base_40` | a base treinada **exatamente com as mesmas 40 pessoas** da rede em cada semente, média das 3 | separa modelo de número de fontes |

## Sinal

Recorte da Fase 4a (−2,5 a +5,5 s, cada tentativa isolada, fase zero, Butterworth de ordem 4), agora em **4–40 Hz** para a rede; reamostragem do recorte para 128 Hz; janela de 0,5 a 2,5 s após a pista (8 x 256 amostras).
A base continua em 8–30 Hz. Portanto H4 compara os dois métodos completos, cada um com a sua banda.

## Alinhamento causal, no tempo

`X' = R^(-1/2) X`, com `R` calculada do **mesmo sinal que entra na rede** (4–40 Hz, 128 Hz, janela), por covariâncias OAS de cada tentativa:

- fontes (treino e validação): média de cada sessão;
- calibração: média das 40 tentativas; dia 2: `R_t = (1 - a_t) R_(t-1) + a_t C_t`, `a_t = 1/(n0 + t + 1)`, incluindo a tentativa atual, `n0 = 40`;
- zero tentativas: `R0` = média das tentativas das 40 pessoas de treino, `n0 = 10`.

Nenhuma outra normalização. Nada do dia 2 inteiro: na previsão, a rede fica em modo de avaliação, com as estatísticas de *batch norm* do treino.

## Rede e treino, fixados antes

**EEGNet-8,2** (Lawhern et al., *EEGNet: a compact convolutional neural network for EEG-based brain–computer interfaces*, J. Neural Eng. 15:056013, 2018), implementação própria em PyTorch.

- **Conferido hoje no código dos autores** (`vlawhern/arl-eegmodels`, lido, não copiado): F1 = 8, D = 2, F2 = 16; núcleo temporal de 32 amostras a 128 Hz quando o sinal tem passa-alta em 4 Hz; convolução separável de 16; *pooling* 4 e 8; ELU; sem
  viés nas convoluções; norma máxima de 1 nos filtros espaciais e de 0,25 na saída.
- **De memória, não confirmado:** *dropout* de 0,25 entre pessoas; Adam com taxa 0,001; parar pela menor perda de validação. Do Keras: *batch norm* com momento 0,99 e épsilon 0,001; pesos iniciais de Glorot.
- **Escolhas deste projeto:** lotes de 64; no máximo 200 épocas; paciência de 30; ficam os pesos da época de menor perda de validação (entropia cruzada nas 5 pessoas, dois dias).

**Ajuste com 40 tentativas:** todas as camadas, Adam novo com taxa 0,0001, lotes de 8, *dropout* ativo, estatísticas de *batch norm* congeladas. Número de épocas escolhido entre **0, 5, 10, 20 e 40**, uma vez por rede, **só com as 5 pessoas de validação**: cada
uma simula o alvo (ajusta nas 40 primeiras tentativas do dia 1, alinha o dia 2 de forma causal) e vence a menor perda média no dia 2 delas; empate fica com menos épocas. O zero permite que a rede conclua que ajustar não compensa.

Não haverá piloto para escolher configuração nem busca de hiperparâmetros. Sementes fixas, algoritmos determinísticos, 2 linhas de execução por processo.

## Decisão

- Rótulos da seção 4.4, com a precedência das fases anteriores; ganho mínimo relevante de 2 pontos; TOST ±5 e ±2.
- **H4 candidata:** `eegnet` vira candidata a base e o custo de uso é relatado junto. **Caso contrário:** a base continua `csp_lda` com `cumulativo`.
- Ganho médio acima de 8 pontos: auditar antes de relatar. Nenhuma variante será acrescentada depois.

## Custo (relatado, não é critério)

Número de parâmetros, tempo de treino e de ajuste, tempo por tentativa em CPU com 1 linha de execução (alinhamento e previsão), para a rede e para a base.

## Testes de sanidade

| Teste | Passa se |
|---|---|
| Futuro do dia 2 trocado no **sinal bruto** depois de `t` | previsões até `t` idênticas nas variantes da rede, com zero e 40 tentativas |
| Controles positivos | o teste acusa `R` do dia 2 inteiro e *batch norm* em modo de treino |
| Prever uma tentativa por vez ou em lote | mesmas previsões; notas iguais até 1e-5 |
| Rótulos do dia 2 trocados; calibração não usada trocada | previsões idênticas |
| Alvo e grupo de teste fora de treino, validação e referência | 0 pessoas em comum nas 18 redes; um alvo posto de propósito é acusado |
| Rótulos embaralhados em treino, validação e calibração, 6 grupos, 1 semente, **5 épocas, sem parada** (por custo) | média das 54 pessoas entre 47% e 53% |
| Reprodutibilidade | dois treinos curtos com a mesma semente dão pesos idênticos |

O limite de 47% a 53% é mais largo que nas outras fases porque há só uma semente. Os testes de causalidade usam uma rede treinada por poucas épocas: a propriedade não depende do acerto.
Depois, piloto com as pessoas 1 e 2, rede de 1 época, só para achar erros e medir o tempo. Pesos e EEG ficam fora do repositório.
