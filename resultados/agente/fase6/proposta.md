# Fase 6: proposta de protocolo para uso contínuo e estado neutro

**Proposta para decisão do Breno.** Nada foi executado: nenhum EEG novo foi baixado e nenhuma acurácia foi calculada. Só metadados públicos foram lidos. Os limites numéricos são **sugestões**.

## 1. Pergunta

O sistema consegue **ficar parado quando a pessoa está em repouso** e agir só quando há um comando, com confirmação antes de agir? Medem-se comandos falsos por minuto, comandos perdidos e tempo até o comando.

## 2. Por que 68% ou 73% não respondem isso

Nas fases anteriores, o programa sabia quando a tentativa começava e só escolhia entre esquerda e direita. Em uso contínuo não há pista, e a maior parte do tempo é "nenhum dos dois". Um decodificador que sempre escolhe um lado transforma todo repouso em comando falso.
Como referência de terceiros, o projeto `realtime-mi-bci` relata de 75 a 90 comandos falsos por minuto em repouso (citado no guia, não medido aqui).

## 3. Bases candidatas

Fonte: descrição e eventos no espelho NEMAR, contados aqui, salvo indicação. As páginas originais (Zenodo, figshare, PhysioNet, bbci.de) estão bloqueadas neste ambiente.

| Base | Pessoas, dias | Repouso | Olhos (EOG) | Licença | Avaliação |
|---|---|---|---|---|---|
| **Zhou2020** (`nm000237`) | 20; 7 dias (1 pessoa com 6) | **instruído**: cerca de 60 tentativas de 5 s por dia, misturadas às mãos e aos pés; registro contínuo | **sim**, 2 canais | CC-BY-4.0 | **recomendada**; tem os 8 canais; 18,7 GB |
| Stieger2021 (`nm000339`) | 62; 7 ou 11 | "descansar" move o cursor para baixo, com retorno visual: é um comando | não no espelho | CC-BY-NC-4.0 | 399 GB; só como extensão |
| Wang2026 (`nm000335`) | 38 no espelho; 5 a 9 | idem | não | CC-BY-NC-4.0 | já vem cortada em tentativas; não serve para uso contínuo |
| PhysioNet MI (`on004362`) | 109; 1 dia (descrição do MOABB) | entre tarefas, e 1 min de olhos abertos | não verificado | ODC-By (MOABB) | não testa entre dias |
| BCI IV, base 1 | 7 (busca) | períodos sem intenção de controle, sem pista | não verificado | não verificada | pequena; página bloqueada |

**O que as bases já usadas permitem:**
- **Lee2019:** existem gravações de repouso antes e depois das tarefas, mas não foram baixadas. **Duração e instrução: não verificadas.** Serviria como segunda medida de comandos falsos, com 54 pessoas e 2 dias.
  O intervalo entre tentativas **não é repouso instruído**. As licenças citadas divergem (artigo CC-BY, espelho GPL-3.0).
- **WBCIC-SHU:** não tem repouso instruído, só cerca de 2 s nominais entre tentativas. Já não é base intocada.

**Pontos a checar na Zhou2020 antes de congelar:** qual sinal indicava o repouso; por que 374 intervalos entre eventos (cerca de 1%) são menores que o normal de 9 s; a ordem dos dias, porque o espelho traz **a mesma data em todas as sessões**.

## 4. Desenho sugerido (Zhou2020, 8 canais)

- **Divisão:** calibração no dia 1, com as 40 primeiras tentativas de mão e os repousos intercalados (cerca de 20). Teste nos dias 2 a 7. Fontes: as outras 19 pessoas. Unidade: **pessoa**, com a média dos dias.
- **Tentativas de pés:** fora do treino e da métrica; só descrição.
- **Só o passado:** janelas de 2 s, uma decisão a cada 0,25 s, `R` atualizada como na Fase 1. O filtro atual é de fase zero e usa o futuro: **não serve ao vivo**. Precisa virar causal, de ida só, com o atraso relatado. Isso exige refazer a base com o filtro novo.
- **Regra de ação:** a nota passa de um limiar; o mesmo lado vence por 1 s seguido (**confirmação**); depois do comando, 2 s de pausa. Sem isso, o sistema **se abstém**.
- **Limiar fixado no dia 1**, por blocos de tempo, para acertar 60% dos comandos. Assim os métodos são comparados no mesmo ponto. Não muda depois.

**Métrica principal, única:** comandos falsos por minuto de repouso instruído, nos dias 2 a 7.
**Junto, sempre:** comandos corretos, trocados e perdidos, e tempo até o comando. Um sistema que nunca age teria zero falsos.

| Variante (máximo de 6) | Papel |
|---|---|
| 1. `direto`: CSP+LDA esquerda x direita, sem abstenção | mostra o tamanho do problema |
| 2. `limiar`: só o limiar | separa o efeito da confirmação |
| 3. `limiar_confirma` | **base** |
| 4. `repouso_confirma`: primeiro repouso x mão, depois o lado, mais confirmação | **principal, contra a 3** |
| 5. `acaso`: o mesmo número de comandos da 4, em instantes sorteados | referência |
| 6. `so_olhos`: a variante 4 só com os 2 canais de EOG | controle |

Uma rede neural só entraria no lugar de outra variante, se o Breno quiser, com base no diagnóstico em andamento.

**Critério de sucesso sugerido (todos):** a variante 4 reduz os falsos da 3 (Wilcoxon pareado, p < 0,05); média de até 1 comando falso por minuto; ao menos 50% dos comandos corretos.
**Critério de parada sugerido:** parar se, dentro do dia 1, repouso x mão não superar o acaso na maioria das pessoas, ou se `so_olhos` for tão bom quanto o EEG. Uma só rodada, com código congelado antes.

### O que a duração permite estimar

Descontando o começo de cada tentativa, sobram cerca de 2 s de decisão em cada repouso: **2 min por dia e 12 min por pessoa** em 6 dias.

| Repouso útil | Se não houver nenhum falso, a taxa pode ser até | Se a taxa medida for 1/min, IC95 |
|---|---|---|
| 2 min (1 dia) | 1,5/min | 0,1 a 3,6 |
| 12 min (6 dias) | 0,25/min | 0,5 a 1,7 |

Conta otimista, pois supõe erros independentes. **Dá para distinguir 1 de 10 falsos por minuto, mas não para afirmar "um por hora".** Com 20 pessoas, só se detecta uma diferença média de cerca de 0,66 desvio-padrão ou mais (80% de poder).
O tempo entre tentativas pode ser relatado à parte, como repouso **não instruído**.

## 5. Lições da Fase 5 no desenho

- **Longe da pista:** a primeira janela começa 1 s depois dela, e tudo se repete com mais 1 s de atraso. Se o resultado depender do começo, isso é relatado como dependência da pista.
- **Pista diferente por classe:** as setas da Zhou2020 podem criar a mesma confusão. Declara-se antes uma análise do sinal médio preso à pista, por classe.
- **Olhos:** `so_olhos` e uma repetição do EEG com os olhos descontados, com coeficientes do dia 1.
- **Bandas:** 8–30 Hz é a análise principal; 4–8 Hz é relatada em separado. Se o acerto vier de 4–8 Hz, não se fala em imagética motora.
- **Dias:** a ordem das sessões é conferida antes, e não suposta.

## 6. Riscos, custo e decisões

**Riscos.** Repouso instruído no laboratório é mais fácil que o dia a dia, com fala e movimento: a taxa real tende a ser maior. Vinte pessoas é pouco. A confirmação reduz falsos, mas atrasa o comando: ele sai no mínimo 4 s depois da pista, numa tentativa de 5 s.
**Fica de fora:** teste com pessoas, uso sem pista e retorno ao vivo. Dependem de comitê de ética e de outro projeto. Nada aqui permite conclusão sobre uso clínico. Não foi feita busca de novidade na literatura.
**Custo estimado:** 18,7 GB de download, um arquivo por vez; CSP+LDA em minutos a poucas horas de CPU; uma rede, se entrar, mais algumas horas. Sem GPU e sem serviço pago.

**O Breno precisa decidir:**
1. Fazer a Fase 6 com a Zhou2020, ou parar aqui?
2. Os limites sugeridos (1 falso por minuto, 50% de comandos corretos) servem ao uso pretendido?
3. Aceita calibrar também o repouso? São cerca de 20 tentativas a mais que as 40 atuais.
4. Vale baixar de novo o Lee2019 (61 GB) pelo repouso, depois de verificar a duração?
5. Libera o acesso a Zenodo e aos artigos, para conferir a base na fonte original?

**Referência da base recomendada:** Zhou, Q. et al. *Relative Power Correlates With the Decoding Performance of Motor Imagery Both Across Time and Subjects*. Frontiers in Human Neuroscience, 15:701091, 2021. doi:10.3389/fnhum.2021.701091; NEMAR doi:10.82901/nemar.nm000237.
