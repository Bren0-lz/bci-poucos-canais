# Fase 0: a linha de base se reproduz?

**Sim, exatamente.** O código recalculado do zero deu os mesmos valores publicados nas 54 pessoas:
65,89% com 8 canais, transferência e 40 tentativas (alvo: 65,9 ± 0,5). **Uma ressalva:** com zero tentativas
o resultado foi 66,7%, e não os 66,4% informados no guia.

## Resultados (medidos aqui, dia 2, 54 pessoas)

| Canais | zero | transf 20 | transf 40 | transf 80 | transf completa | intra 40 | intra completa |
|---|---|---|---|---|---|---|---|
| 20 | 68,0 | 66,1 | 66,8 | 67,3 | 67,1 | 63,6 | 66,5 |
| **8** | **66,7** | 65,4 | **65,9** | 66,4 | 66,3 | 64,0 | 66,0 |
| 3 | 64,0 | 63,1 | 63,5 | 64,2 | 64,2 | 62,7 | 64,4 |

- **Pessoa a pessoa:** 1.296 valores (3 montagens, intra e transf, 20/40/80/completa). Maior diferença absoluta: 0 ponto;
  0 de 54 pessoas diferem. Na trajetória inteira (7.452 linhas), `acc_E`, validação cruzada e acurácia prequencial também coincidem.
- **Com 8 canais e 40 tentativas:** IC95 de 62,1 a 69,7; mediana 60,5; 19 pessoas chegam a 70% e 22 ficam em até 58%.
- **Com 8 canais e zero tentativas:** IC95 de 63,1 a 70,3; mediana 63,0; 17 chegam a 70% e 16 ficam em até 58%.

**Calibrar 40 tentativas ajuda, frente a zero?** (`transf`, 8 canais; única comparação da família)
65,9% x 66,7%: −0,83 ponto [−2,55; +0,88], p de Wilcoxon e de Holm (m = 1) 0,30; 19 melhoram, 28 pioram, 7 iguais.
Rótulo: **sem ganho relevante**. Equivalente na margem de ±5 (TOST p < 0,001), mas não demonstrado em ±2 (p = 0,089).
Exploratório: −1,20 [−3,69; +1,29] com 20 canais e −0,48 [−2,51; +1,55] com 3.

## O que não fechou

1. **Zero tentativas: 66,7% medido x 66,4% informado.** A função original do commit `cf3f092`, executada sem alteração, dá
   os mesmos valores pessoa a pessoa que a cópia usada aqui. O CSV de origem dos 66,4% não está em nenhum branch, então
   a causa não foi determinada. Suposição: pode ser troca com `transf` 80, que vale 66,37%. A conclusão de curva plana não muda.
2. **Contagem no resumo do CONINF.** O texto diz que "entre 17 e 21 dos 54" não superaram o acaso, "considerando o limiar
   de 58%". Essa faixa coincide com a contagem de quem ficou **abaixo** de 58% com calibração completa, nas nove combinações
   de montagem e condição. Mas 58 acertos em 100 dão p = 0,067, que ainda não é significativo; o mínimo é 59 (p = 0,044).
   Contando quem ficou em **até** 58%, a faixa é **19 a 24**. Fonte: `resultados/cron_lee_compacto.csv`. Nada foi corrigido.
   Os "22 de 54" do guia já usam a contagem certa.

## Lista contra vazamento

| Item | Situação | Evidência |
|---|---|---|
| Pessoa-alvo fora das fontes | verificado | 486 conjuntos de treino capturados em `rodar()` e `rodar_zero()`: todos são exatamente as outras 53 pessoas |
| CSP e LDA ajustados só no treino | verificado | trocar dados do dia 2 ou da calibração futura não muda as previsões anteriores. Seleção de atributos e *tangent space*: não se aplicam |
| Rótulos do dia 2 só pontuam | verificado | rótulos invertidos dão exatamente 1 − acurácia, com as mesmas previsões |
| Futuro não muda o passado | verificado | 54 trocas (pessoas 1, 27 e 54; 3 montagens; intra e transf) |
| Hiperparâmetros não escolhidos no dia 2 | **não verificado** | nada foi ajustado nesta fase; que os valores originais foram fixados antes é relato do código e do resumo |
| Mesmas pessoas, tentativas e canais | verificado | pareamento um a um, 54 pessoas em todas as células |
| Rótulos embaralhados dão cerca de 50% | verificado | intra 49,9; transf 49,9; zero 49,6 (54 pessoas x 3 sementes) |
| Teto não causal marcado | não se aplica | nenhum método desta fase usa o dia 2 inteiro |
| Todas as variantes relatadas | verificado | as 3 montagens e todas as condições estão em `numeros.txt` e `por_pessoa.csv` |

## O que não dá para concluir

- A ordem cronológica do dia 2 e a geração do cache a partir do sinal bruto **não foram verificadas**: exigem o EEG bruto.
- Reproduzir o número mostra que a conta é a mesma, não que o método vale em outra base.
- "Sem ganho com 40 tentativas" vale para este método no Lee2019; na 2a, os dados publicados mostram ganho com calibração.

## Como reproduzir

```bash
python experimentos/testes/teste_fase0.py <CACHE> testes.txt                    # cerca de 3,5 min
python experimentos/fase0_linha_de_base.py rodar <CACHE> <PASTA_NOVA>           # cerca de 4,5 min, 3 processos
python experimentos/fase0_linha_de_base.py relatar <CACHE> <PASTA_NOVA> <SAIDA>
```
