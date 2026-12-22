# Fase 0: protocolo (reproduzir a linha de base)

Escrito e enviado antes de qualquer resultado. Antes deste commit só foi medido o **tempo** de
`trajetoria()` em uma pessoa, sem imprimir acurácia: cerca de 10 s por pessoa nas três montagens.

**O que já era conhecido:** os números publicados (`resultados/cron_lee_*`) e o valor de zero tentativas
informado pelo Breno (66,4% com 8 canais). Esta fase é replicação, não descoberta.

## Perguntas

1. O código atual, com o cache informado, reproduz `resultados/cron_lee_compacto.csv` pessoa a pessoa?
2. Qual é a acurácia com zero tentativas do usuário novo? Confere com os 66,4% informados?
3. O código passa nos testes de sanidade (acaso, causalidade, pessoa-alvo fora das fontes)?

## Dados

Lee2019, 54 pessoas, covariâncias 8–30 Hz em cache (`<CACHE>`), 100 tentativas no dia 1 e 100 no dia 2.
Montagens de 20, 8 e 3 canais. Nenhuma pessoa é excluída.

## Execução

- `rodar()` de `experimento_eamc_v3.py`, **sem alteração**, com `--ordem=cron` e pasta de progresso nova e
  vazia, um processo por montagem, BLAS com 1 thread. A trajetória é completa: a validação cruzada
  **não** é omitida, porque o custo é baixo.
- `rodar_zero()` copiada do commit `cf3f092`, sem mudar o cálculo: treino e referência de alinhamento só com as
  outras 53 pessoas.
- Orçamentos extraídos com `acc_no_orcamento` e `acc_completa` de `analise_estatistica.py`.
- Nada é sorteado no método (ordem real, dobras com semente 0), então há uma única semente.

## Medidas e regras de decisão

1. **Reprodução (decide a fase).** Média de `transf`, 8 canais, 40 tentativas, a até 0,5 ponto de 65,9%.
   Se não passar: parar e investigar versões, ordem e cache.
2. **Pessoa a pessoa.** 3 montagens x intra/transf x 20/40/80/completa x 54 pessoas = 1.296 valores: maior diferença
   absoluta e número de pessoas que diferem (mais de 1e-9) por célula. Complemento: a mesma comparação na trajetória inteira
   (`acc_E`, `cv`, `preq`) contra `cron_lee_trajetorias.csv`. Uma tentativa vale 1 ponto.
3. **Zero tentativas.** Média, IC95, mediana, pessoas com 70% ou mais e com até 58%, nas 3 montagens.
   Confere se a média com 8 canais arredondar para 66,4%.
4. **Única comparação da família de Holm (m = 1):** `transf` 40 menos zero, 8 canais, mesmas 54 pessoas.
   Diferença pareada, IC95 por t, Wilcoxon, melhoram/pioram, TOST ±5 e ±2, rótulo da seção 4.4. Os rótulos podem
   se sobrepor; a ordem de precedência usada é candidato, ganho pequeno, prejudica, sem ganho relevante, inconclusivo.
   As médias dos dois lados já eram conhecidas, então o teste não é cego. As mesmas contas com 20 e 3 canais
   são **exploratórias**, sem correção.

## Testes de sanidade

| Teste | Passa se |
|---|---|
| Rótulos embaralhados na calibração **e** nas fontes, 8 canais, 40 tentativas (`intra`, `transf`) e zero; 54 pessoas, 3 sementes, embaralhamento dentro da sessão e independente por pessoa-alvo | média por pessoa entre 48% e 52% em cada condição |
| Controle positivo: o mesmo código sem embaralhar | igual ao valor de `trajetoria()` / `rodar_zero()` |
| Futuro do dia 2: trocar as tentativas depois de `t` | previsões até `t` idênticas |
| Futuro da calibração: trocar as tentativas do dia 1 depois de `n` | `acc_E` até `n` idêntica |
| Rótulos do dia 2 invertidos | `acc_E` vira exatamente `1 - acc_E`; `cv` e `preq` não mudam |
| Pessoa-alvo fora das fontes, 54 pessoas e 3 montagens, em `rodar()` e `rodar_zero()` | nenhuma covariância do alvo no treino; trocar os dados do alvo não muda o conjunto-fonte |

Antes da execução completa, piloto com as pessoas 1 e 2 só para achar erros e medir o tempo.

## O que esta fase não verifica

A ordem cronológica do dia 2 (exige o sinal bruto) e a geração do cache a partir do sinal bruto. As duas ficam como suposição.
