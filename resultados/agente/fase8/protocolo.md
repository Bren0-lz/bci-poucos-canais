# Fase 8: protocolo (o método em pacientes depois do AVC)

Enviado **antes** de baixar qualquer EEG das três bases. O Breno aprovou a [proposta](proposta.md) com o desenho sugerido. Aqui ficam os detalhes que ela deixava em aberto.

## Testes principais

Unidade: pessoa. Medida: acerto por tentativa. Wilcoxon bilateral, uma só vez, com Holm para os três (m = 3).

| | Teste | Passa se |
|---|---|---|
| **T1** | Liu2025, imaginar x repouso, canais motores: acerto contra 50% | média acima de 50% e p de Holm < 0,05 |
| **T2** | Liu2025, mesmas tentativas: canais motores − canais visuais e dos olhos | diferença positiva e p de Holm < 0,05 |
| **T3** | Liu2024, esquerda x direita, sem calibrar: acerto contra 50% | média acima de 50% e p de Holm < 0,05 |

Leitura do conjunto, como na proposta: T1 e T2 passam → detecta imagética em pacientes; só T1 → há sinal, mas ele pode vir da tela ou dos olhos; T1 não passa → não se transfere. T3 sozinho não prova imagética, por causa do vídeo e da ordem fixa.

## Bases e exclusões

| | Liu2025 | Liu2024 | HEFMI-ICH |
|---|---|---|---|
| NEMAR, commit | `nm000270`, `51c6000` | `nm000158`, `23e80bd` | `nm000347`, `902dc7f` |
| Referência | doi:10.1038/s41597-025-04618-4 | doi:10.1038/s41597-023-02787-8 | doi:10.1038/s41597-025-06100-7 |
| Fora desde já | ninguém | 5, 15 e 49 (possíveis cópias) | ninguém |

- **Tentativa inválida:** valor não finito ou canal motor parado, de −4 s ao fim da tarefa (no Liu2024, de 0 a 4 s, porque a primeira pista vem aos 2 s). Pessoa com mais de 20% de tentativas inválidas sai.
- **Cópias:** gravações de pessoas diferentes são comparadas duas a duas, dentro de cada base. Correlação mediana entre os canais, nas mesmas tentativas, acima de 0,9 marca cópia. De cada par novo, fica a pessoa de menor número, e o achado é relatado.
- Artefatos não são removidos. Ninguém sai por desempenho.

## Sinal, igual ao da Fase 6

- Butterworth de ordem 4, 8–30 Hz, **só de ida**. Depois, 250 Hz (256 no HEFMI-ICH). Janela de 2 s, covariância OAS.
- **Canais motores:** FC3, FC4, C3, Cz, C4, CP3, CP4. No HEFMI-ICH: FC5, FC6, C3, Cz, C4, CP5, CP6.
- **Canais visuais e dos olhos (T2):** O1, Oz, O2, PO3, POz e PO4 em 8–30 Hz, mais o olho horizontal (HEOR − HEOL) e o vertical (VEOU − VEOL) em 0,5–8 e em 8–30 Hz. São 10 sinais contra 7, com o mesmo classificador. O controle é exigente de propósito: canais da parte de trás também captam um pouco da área motora.
- **Alinhamento:** média das janelas de 2 s, sem sobreposição, de todo o registro, com o teto de 3 vezes a mediana da potência. Atualiza com as janelas já encerradas no começo da tarefa. Fontes: a própria média.
- **CSP (6 filtros) + LDA.** Imaginar x repouso com potência absoluta; esquerda x direita com potência relativa. Pesos iguais para as classes.
- **Treino:** janelas que começam 1, 2 e 3 s depois do início da tarefa. **Decisão da tentativa:** sinal da média das notas nas 9 janelas que começam de 1 a 3 s, de 0,25 em 0,25 s. No Liu2024, com 4 s de tarefa: treino em 1 e 2 s; decisão nas 5 janelas de 1 a 2 s.

## Treino e teste

- **Liu2025:** fontes = os outros pacientes, inteiros. Calibração = primeira gravação da pessoa (20 tentativas), que também dá a referência inicial. Teste = as demais gravações.
- **Liu2024:** fontes = os outros pacientes. Sem calibração: a referência inicial é a média das fontes, com peso de 10 janelas, como na Fase 1. Teste = as 40 tentativas.
- **HEFMI-ICH, descritivo:** fontes = as outras pessoas do mesmo grupo. Calibração = primeira gravação. Teste = as seguintes, do mesmo dia.

## Integridade, antes de pontuar

1. Cópias, nas três bases.
2. **Janela antes da pista no Liu2025:** treino e teste com a janela de −3,25 a −1,25 s; o texto da tarefa aparece em −1 s. **Se diferir de 50% (Wilcoxon, p < 0,05), paro e não pontuo.** Há 5% de chance de parar à toa.
3. Rótulos embaralhados perto de 50%.

Só esses controles podem ser vistos antes do congelamento. Nenhum acerto principal será calculado antes dele.

## Secundários: descritivos, sem correção, lista fechada

1. Alinhamento atualizado x fixo, em T1 e T3.
2. AUC; pessoas acima do acaso (37 de 60 no Liu2025; 26 de 40 no Liu2024).
3. Acerto conforme o início da janela, de 0 a 3 s, e antes da pista, nas três bases.
4. Só 4–8 Hz, no Liu2025.
5. Liu2024 com fontes saudáveis (54 pessoas do Lee2019, já usadas no projeto) e com as duas; e com as três possíveis cópias incluídas.
6. HEFMI-ICH: saudáveis x pacientes.
7. **Auditoria da avaliação, Liu2025**, só com dados da própria pessoa, metades de 2,5 s como no artigo, CSP+LDA, 7 canais e 37 canais centrais:
   a. metades sorteadas em 10 partes; b. o mesmo, com as metades da mesma tentativa sempre juntas; c. uma gravação inteira de fora por vez; d. treino nas gravações 1 a 3 e teste na 4.
   (a) e (b) repetidos com 10 sorteios. Inflação = a − d. A diferença entre (a) e (b) isola o efeito de separar metades da mesma tentativa. (c) e (d) treinam com um pouco menos de dados, e isso é dito junto.

A auditoria usa o classificador deste projeto, não o código dos autores. Mede o efeito da **forma de avaliar**, não refaz o número do artigo.

## Ordem

Protocolo → código e testes sintéticos → download → integridade → congelamento → uma pontuação → conferência por código separado.

## O que não se poderá concluir

Benefício clínico, funcionamento em outro dia, uso com o braço (no T1) ou com pacientes mais graves. Se o T2 passar, o sinal é mais forte na área motora do que nos canais visuais; isso não exclui toda influência da tela.

## Emenda 1, antes de baixar qualquer EEG

**Liu2024, sem calibração:** cada janela usada no alinhamento é dividida pela própria potência total. Sem dados da pessoa para fixar a escala, uma fonte com sinal muito mais alto dominaria a referência. O classificador de esquerda x direita já usa só potência relativa, então a escala não carrega informação. As outras bases têm calibração e seguem como na Fase 6.

## Emenda 2, depois da primeira verificação de integridade e antes de qualquer acerto principal

A primeira verificação mandou **parar**, por cópias não previstas. O registro dela está em `integridade_1.txt`. Investiguei só o sinal e os arquivos:

1. **Liu2025: os pacientes 23 e 24 são a mesma gravação**, bit a bit, nas quatro partes, com os mesmos eventos. Os arquivos de sinal têm o mesmo SHA-256 já no depósito copiado pelo espelho. Pela regra do protocolo, fica a pessoa de menor número: **o 24 sai**. São **26 pacientes**, e não 27.
2. **O detector estava errado nos demais pares.** Ele comparava o sinal bruto, e uma deriva lenta comum a várias gravações criava correlação falsa de até 0,98. Agora ele compara o sinal em 8–30 Hz. Assim, os pares verdadeiros dão 1,000 e nenhum outro passa de 0,28.
3. A regra de parada vale para cópias além das listadas: 24 no Liu2025; 5, 15 e 49 no Liu2024.

Nenhum outro parâmetro muda. Ao tirar o 24, a potência cai um pouco: detecta-se um efeito de 0,57 desvio-padrão ou mais.
