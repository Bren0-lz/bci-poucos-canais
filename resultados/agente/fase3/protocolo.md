# Fase 3: protocolo (por que parte das gravações fica perto do acaso?)

Escrito e enviado antes de calcular qualquer medida nova. **Fase descritiva:** não há família de Holm e nada aqui recebe o rótulo "candidato".
Os perfis descrevem **a gravação e o método**, nunca a pessoa.

**Já conhecido** (Fases 1 e 2, 8 canais, 40 tentativas): `fixo` 65,9%, com 22 de 54 em até 58%; `cumulativo` 68,3%, com 15; `cumulativo` com 20 canais, 70,6%; médias dos
outros classificadores. Ainda não calculado: acerto dentro da sessão, cruzamento por pessoa, indicadores da calibração.

## Dados e recortes

Lee2019, 54 pessoas, covariâncias em cache (`<CACHE>`), 100 tentativas por dia, 50 por classe, ordem cronológica verificada. O sinal bruto **não** será usado.
Montagem principal: 8 canais. As 54 pessoas são classificadas; dois recortes são relatados:

- **Recorte A:** até 58% no dia 2 com `fixo` (as 22 da pergunta do guia).
- **Recorte B:** até 58% no dia 2 com `cumulativo` (as 15 da base atual). Será listado quem do A já saiu da faixa com `cumulativo`.

## Medida 1: acerto dentro da sessão

Em cada dia, separadamente: 5 blocos contíguos de 20 tentativas. Testa-se um bloco e treina-se com os outros quatro, **sem as 2 tentativas vizinhas** de cada lado do bloco testado
(76 a 78 tentativas de treino). Cada tentativa é testada uma vez: n = 100 por dia. É diagnóstico: o treino pode vir depois do teste.

- `propria`: CSP+LDA só com as tentativas de treino da pessoa, sem alinhamento, como `intra`.
- `transf`: fontes das outras 53 pessoas mais as de treino da pessoa (`conjunto_treino`), alinhadas pela média **das tentativas de treino**; o bloco testado usa essa mesma média fixa.

**Há sinal no dia d?** Estatística: o maior acerto entre `propria` e `transf`. Nula: 1.000 permutações dos rótulos da pessoa **dentro de cada bloco**, refazendo treino e teste dos dois
métodos (os rótulos das fontes não mudam). `p_d = (1 + nº de permutações com máximo maior ou igual) / 1001`. O máximo já paga pela escolha entre os dois métodos.
Relatam-se também os dois métodos em separado, com o limiar binomial (59 acertos em 100, p = 0,044), porque 76 tentativas próprias podem falhar por falta de treino.

## Medida 2: outro método recupera o dia 2?

Lista fixa, 8 canais, 40 tentativas, todos causais, já definidos nas Fases 1 e 2: `ts_lr`, `mdm`, `rpa_sem_rot`, `rpa_ts_lr`; no recorte A, também `cumulativo` (CSP+LDA). Nenhum método será acrescentado.
Estatística: o maior acerto da lista. Nula: as mesmas permutações dos rótulos do dia 2; as previsões não dependem deles, então não há retreino. `p_M` é calculado como acima.

## Perfis e precedência

Para quem **não** está no recorte (59 acertos ou mais com a base do recorte): "acerta no dia 2". Para os demais, vale a primeira regra que se aplicar:

1. **Recuperada por outro método** (a "falha do decodificador" do guia): `p_M` < 0,05. No recorte A, informa-se se `cumulativo` sozinho já recupera; nesse caso o que muda é o alinhamento entre dias, não o classificador.
2. **Falha entre dias:** `p_1` < 0,05 **e** `p_2` < 0,05: há sinal dentro dos dois dias, mas não de um para o outro.
3. **Sem sinal detectado com estes métodos:** `p_1` ≥ 0,20 **e** `p_2` ≥ 0,20.
4. **Indefinido:** o resto. Subtipos: sinal só no dia 1, sinal só no dia 2, limítrofe.

"Não detectado" não é "não existe". Será informada a chance de detectar o sinal quando o acerto verdadeiro é 60, 65 e 70%.
**Sensibilidade, declarada antes:** (a) regra 2 antes da 1; (b) medida 1 só com `propria`; (c) só com `transf`. A tabela cruzada completa `p_M` x `p_1` x `p_2` será publicada.

## Quanto disso é acaso?

1. **Perfis sob a nula:** a mesma permutação do dia 2 é aplicada a tudo que depende dos rótulos do dia 2 (base, lista de métodos, medida 1), e outra ao dia 1. Cada pessoa é reclassificada em cada uma
   das 1.000 permutações. Relata-se quantas das 54 cairiam em cada perfil se nenhuma gravação tivesse sinal, e a proporção esperada entre as que ficam em até 58%.
2. **Recuperações por ruído:** supondo que a base e os métodos da lista têm a mesma habilidade, trocam-se ao acaso, em cada tentativa, os acertos entre eles (10.000 sorteios), refazendo a seleção de até 58%.
   Relata-se o número esperado de pessoas na faixa e, delas, quantas seriam "recuperadas" (maior da lista acima do valor crítico de 5% da pessoa).
3. **Regressão à média:** modelo beta-binomial ajustado aos 54 acertos de `fixo`; quantas das 22 passariam de 58% em um novo teste independente, sem mudar nada. O mesmo para as 15.

## Medida 3: custo de mudar de dia

Pareado por pessoa, 8 canais: `transf` dentro do dia 2 (76 a 78 tentativas do próprio dia) contra `cumulativo` com 80 tentativas do dia 1. Diferença com IC95, nas 54 e nos dois recortes. Nos recortes, a seleção foi feita
com as mesmas tentativas do dia 2, o que enviesa a comparação; isso será dito.

## Medida 4: 8 x 20 canais

`cumulativo` com 40 tentativas, `propria` e `transf` dentro da sessão: 20 menos 8 canais, IC95 e Wilcoxon sem correção, nas 54, nas 22 e nas 15. As 22 e as 15 foram escolhidas pelo mau resultado com 8 canais, o que infla o
ganho. Correção: trocar ao acaso, em cada tentativa, os acertos de 8 e 20 canais (10.000 sorteios), refazer a seleção e relatar o ganho médio esperado sem diferença real. Informa-se quantas passam de 58% com 20 canais e
quantas passariam por ruído. As permutações da medida 1 não serão feitas com 20 canais.

## Medida 5: indicador da calibração, sem o dia 2

Alvo: acerto no dia 2 com `cumulativo` (40 tentativas) e, em forma binária, ficar em até 58%.

- **Principal, `sep40`:** o modelo treinado só com as outras 53 pessoas dá uma nota a cada uma das 40 tentativas de calibração, alinhadas pela média delas. Indicador: diferença entre as médias das notas das duas classes
  dividida pelo desvio-padrão combinado.
- **Secundário 1, `vc40`:** acerto de `transf` nas 40 tentativas, em 5 blocos contíguos de 8, sem 1 vizinha de cada lado.
- **Secundário 2, `sep100`:** `sep40` com as 100 tentativas do dia 1. Não é viável em 40 tentativas; mostra se o limite é o ruído do indicador.

Relata-se Spearman com IC95 por bootstrap de pessoas (10.000) e AUC para "até 58%", com IC95 igual. Sensibilidade e especificidade só com limiar escolhido **fora da pessoa**: para cada uma, o limiar que maximiza
sensibilidade + especificidade nas outras 53 (empate: o menor limiar).
**Leitura fixada antes:** "útil para triagem" se as duas forem de pelo menos 75% com `sep40`; "informativo, mas insuficiente" se o IC95 do Spearman ficar acima de zero sem isso; senão, "sem evidência de utilidade".

## Leitura sobre os 70%

A meta é a **média** de 70% com 8 canais e até 40 tentativas. Serão mostrados lado a lado, sem escolher o melhor depois: o que já foi medido entre dias, a média de `transf` dentro do dia 2 (referência de um cenário sem mudança de dia, **não** um
limite máximo) e o peso, na média, das gravações sem sinal detectado. Medido e hipótese ficam em listas separadas.

## Verificações antes da execução completa

- Bases e lista de métodos iguais a `fase1/por_pessoa.csv` e `fase2/por_pessoa.csv` nas 54 pessoas; senão, parar.
- Blocos: nenhuma tentativa testada, nem vizinha a até 2 posições, entra no treino. Trocar rótulos ou dados do resto do bloco testado não muda a previsão de uma tentativa. Controle positivo: trocar o treino muda.
- A pessoa-alvo não está entre as fontes. O treino rápido usado nas permutações é igual a `treinar()`.
- Acerto médio sob permutação entre 48% e 52%. A regra dos perfis é testada com casos construídos, um por perfil.
- Piloto com as pessoas 1 e 2 só para erros e tempo.
