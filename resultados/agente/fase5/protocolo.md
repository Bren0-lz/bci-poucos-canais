# Fase 5: protocolo (confirmação em base intocada)

Primeira versão enviada **antes** de qualquer resultado com 7 canais e antes de baixar EEG da base nova. Da base nova só foram lidos metadados (canais, eventos, cabeçalhos em JSON).
A seção "Congelamento" será preenchida pela regra de entrada; depois disso, nada muda.

## Teste principal, único

**`eegnet` supera `base`** na WBCIC-SHU, com 7 canais, calibração nas 40 primeiras tentativas do **dia 1** e teste no **dia 3**.

- Unidade: uma pessoa. Métrica: acurácia nas tentativas válidas do dia 3; em `eegnet`, média de 3 sementes.
- Teste: Wilcoxon pareado bilateral, uma só vez, sem correção (um único teste).
- **Confirma se** a diferença média for positiva **e** p < 0,05. Senão, não confirma. O resultado é relatado de qualquer forma; nada será ajustado e rodado de novo.
- Também se relatam IC95, medianas, melhoram/pioram, TOST ±5 e ±2 e se o ganho chega a 2 pontos. Isso não muda a decisão.

**Regra de entrada, fixada agora.** Antes do download, os dois métodos rodam no Lee2019 com 7 canais. Se a diferença média `eegnet` − `base` (40 tentativas, dia 2) for **≤ 0**, o método a confirmar passa a ser `cumulativo`
x `fixo` (CSP+LDA, 40 tentativas, dia 3, mesmo teste). Caso contrário, fica `eegnet`. Os 7 canais no Lee2019 não servem para ajustar nada.

## Secundários, só descritivos

IC95 e p sem correção, **nunca "confirmado"**. Lista fechada:

1. `eegnet` x `base`, 40 tentativas, dia 2.
2. `cumulativo` x `fixo` (CSP+LDA), 40 tentativas, dias 2 e 3.
3. Zero tentativas, dias 2 e 3: `eegnet` x `base`; `cumulativo` x `fixo`.
4. `eegnet_ens` (média das probabilidades das 3 sementes) x `base`, 40 e zero tentativas, dias 2 e 3.
5. Cada semente de `eegnet`, 40 tentativas, dia 3; pessoas com 70% ou mais e com até 58%.

`base` é o CSP+LDA com `cumulativo`.

## Base de dados

**WBCIC-SHU** (`Yang2025`): Yang et al., *A multi-day and high-quality EEG dataset for motor imagery brain-computer interface*, Scientific Data, 2025, doi:10.1038/s41597-025-04826-y. 51 pessoas, 3 dias, mão esquerda x direita, 1000 Hz.
- **Fonte:** espelho NEMAR `nm000348`, versão 1.0.6 (doi:10.82901/nemar.nm000348), metadados no commit `d1543c7`. O guia previa o zip do figshare, que recusou o acesso (AccessDenied): **troca de fonte registrada**.
- **Licença:** CC-BY-4.0 nos metadados; o README original menciona ODC-BY. As duas exigem atribuição. O EEG não entra no repositório.
- **Integridade:** 153 arquivos (68,0 GB); tamanho e SHA-256 vêm da chave de cada arquivo. Um arquivo por vez em cada processo: baixa, confere, extrai os recortes dos 7 canais e apaga o bruto.
- `ses-0`, `ses-1` e `ses-2` são os dias 1, 2 e 3. Que a numeração siga a ordem de gravação é **suposição** apoiada na descrição da base.

**Canais:** FC3, FC4, C3, Cz, C4, CP3, CP4. A base não tem CPz.

## Janela

No Lee2019, a imagética começa com a pista, e a janela é de 0,5 a 2,5 s após ela. Na WBCIC-SHU há 1,5 s de pista em vídeo e depois 4 s de imagética. Nos metadados da versão 1.0.6, `onset` é o início da pista, sem o antigo deslocamento de +1,5 s
(anotado no arquivo `CHANGES`). A janela equivalente, de 0,5 a 2,5 s **da imagética**, é de **2,0 a 4,0 s após `onset`**.

**Margem do filtro: 2 s de cada lado, nas duas bases e nos dois métodos.** Na WBCIC-SHU o recorte vai de 0 a 6 s após `onset`. O intervalo mínimo entre pistas é 7,994 s, então o recorte só contém amostras da própria tentativa; com os 3 s da Fase 4, encostaria na vizinha.
Checado no sinal do Lee2019, sem acurácia: com 2 s, a janela filtrada difere menos de 0,001% da obtida com o registro contínuo. No Lee2019 o recorte passa a ser de −1,5 a +4,5 s.

## Processamento e métodos

Iguais aos da Fase 4b; muda só o que está dito aqui.

- **Sinal:** reamostragem de 1000 para 250 Hz no contínuo (`resample_poly`, FIR de fase zero, alcance de 0,04 s); recorte; Butterworth de ordem 4 ida e volta em cada recorte; 8–30 Hz para a base; 4–40 Hz e 128 Hz para a rede; covariância OAS da janela.
- **`base` e `fixo`:** CSP (3 pares, 6 filtros) + LDA com encolhimento; fontes = **todas as outras pessoas**, com todos os dias.
- **`eegnet`:** EEGNet-8,2 com 7 canais; 6 grupos, `(s - 1) mod 6`; de cada conjunto de fontes, 5 pessoas para validação (sorteio por semente) e as demais para treino; sementes 0, 1 e 2; Adam 0,001; lotes de 64; máximo de 200 épocas; paciência de 30;
  *dropout* 0,25; ajuste com taxa 0,0001, lotes de 8 e épocas entre 0, 5, 10, 20 e 40 escolhidas na validação.
- **Alinhamento:** cada sessão-fonte pela própria média. Alvo: `R0` = média das 40 tentativas de calibração, `n0 = 40`. Zero tentativas: `R0` = média das tentativas das fontes, `n0 = 10`.

**O que muda por haver 3 dias e 200 tentativas:**

- `n0` continua 40 e 10. No dia 3, `R` **recomeça de `R0` do dia 1**: nada do dia 2 do alvo é usado, nem no dia 2 se usa o dia 3.
- A calibração segue a regra de `conjunto_treino`: repetida `round(tentativas por fonte / tentativas de calibração)` vezes, isto é, pesa como uma pessoa. São 5 vezes no Lee2019 e 15 na WBCIC-SHU.
- Na validação, cada pessoa simula o alvo: ajusta no dia 1 e é avaliada nos outros dias, cada um recomeçando de `R0`; usa-se a média das perdas. No Lee2019 há só o dia 2, como na Fase 4b.

## Problemas técnicos, regras fixadas antes

Aplicadas pelo programa, sem olhar acurácia, e relatadas uma a uma. **Não há exclusão por desempenho nem por amplitude.**

- **Tentativas ausentes** (4 sessões com 199 e 1 com 195): usam-se as que existem. A calibração são as 40 primeiras **válidas** do dia 1, em qualquer proporção de classes, com ao menos 5 de cada.
- **Tentativa inválida:** valor não finito, ou algum dos 7 canais **constante** no recorte inteiro. Sai dos dois lados e de tudo (treino, `R_t`, pontuação).
- **Sessão inválida:** mais de 20% de tentativas inválidas, ou arquivo com SHA-256 correto mas ilegível, sem algum dos 7 canais, com taxa diferente de 1000 Hz ou mais curto que o último evento.
  Como fonte, a sessão sai e as outras da pessoa ficam. Como alvo, sem o dia 1 ou o dia 3 a pessoa sai do teste principal; sem o dia 2, sai só dos secundários do dia 2.
- **Arquivo que não baixa ou não confere:** até 5 tentativas; depois o programa para, sem seguir com dados incompletos.
- Canal ruidoso, mas não constante: fica. Relata-se, só como descrição, quantas sessões têm canal com desvio-padrão acima de 100 µV em 4–40 Hz.

## Execução

Etapas com retomada: `baixar`, `bases`, `treinar` e `pontuar`. As três primeiras **não calculam nem mostram acurácia em pessoa-alvo**, só a perda nas pessoas de validação. `pontuar` recusa rodar se faltar qualquer previsão e calcula tudo de uma vez.

## Testes antes do congelamento

- Regressão: com 8 canais e a margem de 3 s, o código desta fase reproduz a `base` e o `fixo` das fases anteriores e as previsões das redes da Fase 4b.
- Futuro do dia de teste trocado; controles positivos (`R` do dia inteiro e *batch norm* em modo de treino); rótulos do dia de teste; outro dia do alvo não usado.
- Alvo e grupo fora de treino, validação e referência, com 54 e com 51 pessoas.
- Rótulos embaralhados com 7 canais, como na Fase 4b.
- Leitor de BDF com arquivo **gerado aqui** (64 canais, 1000 Hz, sinais conhecidos), com defeitos plantados: canal constante, canal ausente, arquivo curto, SHA-256 errado.
- Execução de ponta a ponta com base **sintética** pequena de 3 dias: só testa o programa.

## Poder

Será calculado, com o desvio das diferenças no Lee2019 com 7 canais, o menor ganho detectável com 51 pessoas e 80% de poder. É informativo e não muda o protocolo.

---

# Congelamento

Preenchido depois dos 7 canais no Lee2019 e **antes** de baixar qualquer EEG da WBCIC-SHU. O texto acima não foi alterado.

## Sete canais no Lee2019 (medido aqui; 54 pessoas, 40 tentativas, dia 2)

| | Acerto [IC95] | 8 canais (Fase 4b) |
|---|---|---|
| `eegnet` | 70,65 [66,6; 74,7] | 70,73 |
| `base` | 68,31 [64,4; 72,2] | 68,24 |
| `eegnet` − `base` | **+2,34 [+0,77; +3,91]**; p 0,003; 35 melhoram, 16 pioram, 3 iguais | +2,49 |

Tirar o CPz não mudou os resultados na média. Os demais números estão em `lee_7canais/numeros.txt`. As pessoas são as mesmas da Fase 4b: **isto não é uma confirmação**.

## Decisão pela regra de entrada

A diferença média foi maior que zero. **Método a confirmar: `eegnet` x `base`, 7 canais, 40 tentativas do dia 1, teste no dia 3.**

## Poder

O desvio das diferenças foi de 5,75 pontos. Com 51 pessoas e 80% de poder, o menor ganho detectável é de **2,3 pontos** (cálculo para o teste t pareado, próximo do Wilcoxon).

| Ganho verdadeiro | 1,0 | 1,6 | 2,0 | 2,3 | 3,0 |
|---|---|---|---|---|---|
| Chance de confirmar | 23% | 50% | 68% | 81% | 95% |

Na replicação do coordenador, com treino refeito, o ganho foi de 2,1 com 40 tentativas (sem ajuste) e 1,6 com zero. Se o ganho verdadeiro for menor que o medido aqui, como é comum depois de uma seleção, o teste pode falhar mesmo com efeito real:
**"não confirma" não quer dizer "não há efeito"**, e o IC95 será relatado para isso.

## O que está congelado

- Os arquivos listados em `congelamento.sha256`, com código, ambientes e este protocolo. `experimentos/fase5_rodar.sh` confere os SHA-256 e para se algo mudou.
- Uma só execução: `pontuar` recusa rodar se já houver resultado. Se um erro de programa interromper uma etapa, a correção será registrada no `DIARIO.md` **antes** de pontuar; depois de pontuar, nada é refeito.
- Previsão de custo: 68 GB baixados em sequência, cerca de 3 GB guardados; treino de 2 a 5 horas em 4 núcleos (estimativa pelo número de tentativas).

```bash
git clone https://github.com/nemarDatasets/nm000348 <METADADOS> && git -C <METADADOS> checkout d1543c7      # só metadados
PY=<python com mne> PYT=<python com torch> bash experimentos/fase5_rodar.sh <METADADOS> <PASTA_DE_TRABALHO>
```

---

# Emenda 1 (antes do download), 22/12/2026

Achada na auditoria do congelamento `34ab211` pelo coordenador. Só metadados foram lidos; **nenhum EEG da WBCIC-SHU foi baixado**. O texto acima não foi alterado; onde houver conflito, vale esta emenda.

**O que era suposto:** que `ses-0`, `ses-1` e `ses-2` seguissem a ordem de gravação.

**O que os metadados mostram:** a suposição é **falsa**. Em `sub-X_ses-Y_scans.tsv` há a data de cada gravação (`acq_time`). Só 26 das 51 pessoas estão na ordem da numeração. Das outras 25, a ordem real é (2,1,0) em 11, (1,0,2) em 5, (0,2,1) em 4, (1,2,0) em 4 e
(2,0,1) em 1. Não há data ausente nem repetida. Usar a numeração faria parte das pessoas calibrar num dia posterior ao do teste.

**O que muda:**

1. **Dia 1, 2 e 3 = ordem crescente de `acq_time`.** O teste principal calibra na sessão mais antiga e testa na mais recente. As duas caem em datas diferentes nas 51 pessoas (de 1 a 46 dias de intervalo, mediana de 2).
2. **O secundário "dia 2" passa a se chamar "sessão do meio".** Nas pessoas 12, 16 e 51 ela é do mesmo dia da calibração; em 19, 21, 22, 29, 39 e 41, do mesmo dia da última sessão. Ninguém é excluído por isso.
3. **Um descritivo extra, fixado agora:** a diferença principal separada entre as 26 pessoas cuja numeração coincide com a data e as outras 25, com IC95 e sem p. A versão "por numeração" não será executada.
4. **A ordem fica publicada** em `ordem_sessoes.csv` (pessoa, dia, `ses` e dias desde a primeira sessão; sem data nem hora) e entra na conferência de SHA-256. O programa para se faltar `acq_time`, se houver empate ou se a ordem calculada diferir da publicada.
5. **Nova etapa `datas`, depois do download:** compara a ordem com a data do cabeçalho de cada BDF, se houver. Ordem divergente **para antes de `bases`**. Sem data utilizável, só se relata.
6. **Erro de memória ou de disco interrompe o programa**, em vez de virar sessão inválida. Se alguma sessão for "ilegível", o programa **para depois de `sinais`**, antes de `bases`, para avaliação.

**O que não muda:** o teste único, os métodos, os hiperparâmetros, a janela, a divisão das pessoas e as regras técnicas. No Lee2019 com 7 canais, o código da emenda dá os mesmos recortes, sinais e previsões da base (0 diferenças), e uma das 18 redes, refeita do zero, saiu idêntica.

`acq_time` vem do espelho NEMAR, que teve campos de identificação dos cabeçalhos removidos; a etapa 5 é a única checagem independente possível, e pode não haver data nos cabeçalhos.
