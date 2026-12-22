# Fase 4a: o FBCSP supera CSP+LDA?

**Não.** Com 8 canais e 40 tentativas, o FBCSP acertou 67,0% e a base (CSP+LDA em 8–30 Hz, alinhamento `cumulativo`), 68,2%. A base continua a mesma.
A seleção automática escolheu as mesmas duas bandas, 8–12 e 12–16 Hz, para **todas** as 54 pessoas. Assim, o que se testou, na prática, foi trocar 8–30 Hz por 8–16 Hz, e não bandas escolhidas para cada usuário.

## Controle: o pipeline a partir do sinal bruto reproduz o cache

| | Tolerância fixada antes | Medido |
|---|---|---|
| Erro relativo das covariâncias, 8 canais (mediana / p99) | ≤ 2% / ≤ 10% | 0,26% / 1,05% |
| Idem, 20 canais | ≤ 2% / ≤ 10% | 0,27% / 1,10% |
| Base, 8 canais, 40 tentativas | 68,31% ± 0,5 | 68,24% (8 pessoas diferem, em 1 ponto) |

A pequena diferença era esperada: aqui cada tentativa é filtrada isoladamente, a 250 Hz; no cache, o filtro passou pelo registro contínuo.

## Comparações declaradas (Lee2019, 54 pessoas, 8 canais, base refeita do bruto, Holm m = 2)

| Hipótese | `fbcsp` x base | Diferença [IC95] | p | p de Holm | Melhoram / pioram / iguais | Rótulo |
|---|---|---|---|---|---|---|
| **H5**, 40 tentativas | 67,02 x 68,24 | −1,22 [−3,20; +0,76] | 0,19 | 0,27 | 21 / 31 / 2 | **sem ganho relevante** |
| H6, zero tentativas | 68,17 x 69,46 | −1,30 [−3,12; +0,53] | 0,13 | 0,27 | 19 / 32 / 3 | **sem ganho relevante** |

Em H5, medianas de 65,0 x 66,5; 21 x 23 pessoas com 70% ou mais; 16 x 15 em até 58%. Equivalente em ±5 pontos (TOST p < 0,001), não em ±2 (p = 0,22). Contra a base do cache: −1,30 [−3,28; +0,69] e −1,33 [−3,16; +0,49].

## O que ajudou e o que atrapalhou (exploratório, 8 canais, sem correção)

| Comparação | 40 tentativas | Zero tentativas |
|---|---|---|
| Mais bandas, sem seleção: `fb_sem_selecao` − base | +1,52 [−0,27; +3,31] | +0,94 [−0,70; +2,59] |
| Seleção: `fbcsp` − `fb_sem_selecao` | −2,74 [−4,11; −1,37] | −2,24 [−3,59; −0,89] |
| Só alargar a faixa: `banda_larga` (4–40 Hz) − base | −2,67 [−3,64; −1,69] | −3,31 [−4,34; −2,29] |
| Bancos x faixa larga única | +4,19 [+2,39; +5,98] | +4,26 [+2,63; +5,89] |
| Classificador original: `fbcsp_nbpw` − `fbcsp` | +0,24 [−0,06; +0,55] | −0,09 [−0,47; +0,28] |

- **A seleção é o que derruba o FBCSP aqui.** Os dados do usuário são cerca de 2% do treino (200 de 10.800 linhas, já com a repetição), então a seleção reflete as outras pessoas.
- **Dividir em bandas parece ajudar um pouco; alargar uma banda única atrapalha.** Com 8 canais, o ganho de `fb_sem_selecao` não se distingue de zero.
- **Com 20 canais,** `fb_sem_selecao` ficou acima da base: +2,80 [+1,20; +4,40] com 20 tentativas, +2,11 [+0,51; +3,72] com 40 e +2,11 [+0,29; +3,93] com 80. É o maior ganho de toda a fase, exploratório e sem correção entre 48 comparações.
  **Não é candidato** e não muda a base; é hipótese para dados novos.
- Com 3 canais, nenhuma variante se afastou da base para melhor de forma clara (de −2,3 a +0,9).

Todas as células, com IC95 e p, estão em `numeros.txt`.

## Gravações em até 58% (descritivo)

Das 15 da Fase 3, 5 passam de 58% com o FBCSP (22, 24, 25, 30 e 51), mas outras 6 entram na faixa (2, 4, 15, 17, 41 e 49), e o total vai de 15 para 16. Se os dois métodos tivessem a mesma habilidade, sairiam 3,5 [1; 7] só por ruído.
**As cinco saídas são compatíveis com o acaso.**

## O que isso muda e o que não dá para concluir

- A hipótese da Fase 3, de que o ganho viria de outras bandas, **não se confirmou** com o FBCSP clássico treinado em muitas pessoas.
- Não se testou a seleção de bandas para cada pessoa, que é o uso original do FBCSP. Por regra do protocolo, outra configuração não será procurada aqui.
- A referência externa do guia, de cerca de 2 pontos a favor do FBCSP, é relatada por terceiros, em outro protocolo e outra base.
- k = 4, a inclusão dos pares e a janela de Parzen vieram de memória: a rede não alcançou o artigo de Ang et al. (2012). O filtro é o da base, e não o Chebyshev causal do original.
- O filtro de fase zero usa até 3 s depois da janela da própria tentativa. É causal entre tentativas; ao vivo, a decisão sairia até 5,5 s após a pista. Vale para os dois lados.

## Lista contra vazamento

| Item | Situação | Evidência |
|---|---|---|
| Pessoa-alvo fora das fontes | verificado | treino capturado nas 54 pessoas: 0 com dados do alvo; alvo posto de propósito acusado em 54 de 54 |
| CSP e seleção só no treino | verificado | trocar o dia 2 ou a calibração não usada não muda previsões anteriores |
| Rótulos do dia 2 só pontuam | verificado | invertidos ou zerados: previsões idênticas nas 5 variantes |
| Futuro não muda o passado | verificado | **sinal bruto** trocado: 0 mudanças em 72 trocas por variante; o alinhamento pelo dia 2 inteiro, usado só no teste, é acusado em 64 de 72 |
| Hiperparâmetros não escolhidos no dia 2 | verificado | fixados no protocolo, enviado antes |
| Mesmas pessoas, tentativas, canais e filtro | verificado | pareado; o mesmo recorte e o mesmo tipo de filtro dos dois lados |
| Rótulos embaralhados | verificado | de 49,7% a 50,8%, 54 pessoas x 10 sementes |
| Teto não causal | não se aplica | nenhuma variante relatada usa o dia 2 inteiro |
| Todas as variantes relatadas | verificado | 5 variantes, 3 montagens, 4 calibrações |

## Como reproduzir

```bash
python experimentos/baixar_lee_bruto.py <BRUTO>                                   # cerca de 61 GB baixados, 2,9 GB guardados
python experimentos/fase4a_fbcsp.py covariancias <BRUTO> <PASTA_COV>              # 2,5 min
python experimentos/fase4a_fbcsp.py controle <CACHE> <PASTA_COV> <SAIDA>
python experimentos/testes/teste_fase4a.py <CACHE> <BRUTO> <PASTA_COV> testes.txt
python experimentos/fase4a_fbcsp.py rodar <CACHE> <PASTA_COV> <PASTA_NOVA>        # 2 min
python experimentos/fase4a_fbcsp.py relatar <PASTA_NOVA> <SAIDA>
```
