# Fase 11: protocolo (ler melhor o sinal dos pacientes)

O Breno pediu a fase em 27/12/2026. O protocolo tem duas partes: a **escolha** das mudanças, em bases já usadas, e a **confirmação**, em bases nunca abertas.

# Parte 1: como a escolha será feita

Enviada **antes** de qualquer resultado desta fase.

## Bases de desenvolvimento, todas já usadas

| Base | Pessoas | Calibração | Teste | Ordem |
|---|---|---|---|---|
| Liu2025 | 21 | primeira avaliação | duas seguintes | **sorteada** |
| ReHand-BCI | 19 | sessão 0 | até 30 sessões | repouso sempre antes |
| Sexto dedo | 21 | antes do tratamento | duas seguintes | repouso sempre antes |

Pessoas com gravações repetidas ficam fora, como nas Fases 9 e 10.

## Cenário

80 exemplos de calibração, misturados com os outros pacientes da mesma base (peso 16), e uso em outros dias. As 20 primeiras tentativas de cada dia não são pontuadas. É a recomendação da Fase 10.

## O que pode mudar

| Fator | Ponto de partida | Alternativas |
|---|---|---|
| **Eletrodos** | 7 | todos os que cada base nova tem na região: 11 (HS-Stroke) ou 12 (mão afetada); e 16, só para referência |
| **Frequências** | uma faixa, 8–30 Hz | banco de 6 faixas (4–8, 8–12, 12–16, 16–20, 20–24, 24–30 Hz); ou 8–30 e 4–8 Hz juntas |
| **Classificador** | CSP + LDA | espaço tangente + LDA |
| **Alinhamento** | atualiza com todo o sinal do dia | fixo; ou atualiza **só com os trechos de tarefa e repouso**, sem as pausas |

A última alternativa testa a hipótese da Fase 10: as pausas, em que o paciente se mexe, atrapalhariam o alinhamento.

Detalhes fixos: 6 filtros CSP por faixa quando há uma ou duas, 4 no banco; mesma regularização; janelas de 2 s; filtro só de ida.

## Regra de escolha

1. Medida: média do acerto por pessoa em cada base, e depois **média simples das três bases**, para nenhuma dominar.
2. Parte-se do ponto de partida e testa-se **uma mudança por vez**. Entra a que mais aumenta a medida. Repete-se a partir dela.
3. Para quando nenhuma mudança aumentar ao menos **0,5 ponto**.
4. Para "mais eletrodos", vale a média dos resultados com 11 e com 12.
5. Tudo o que for testado é relatado.

Os números desta parte servem para escolher e são otimistas. Não provam nada.

## Emenda 1 à Parte 1, antes de qualquer resultado com dados reais

Os testes com sinal **sintético** mostraram um problema que eu não tinha previsto. Quando a amplitude muda de um dia para o outro, o programa continua ordenando bem os exemplos (AUC de 0,98), mas o **ponto de corte** sai do lugar e o acerto cai. A Fase 9 já tinha um sinal parecido.

Entra um quinto fator:

| Fator | Ponto de partida | Alternativa |
|---|---|---|
| **Corte** | fixo em zero | **recentrado:** cada nota menos a média das 20 notas anteriores do mesmo dia |

A primeira versão, com a média do dia inteiro, piorou no sinal sintético (de 87% para 73%), porque o começo do dia tem um desvio grande. Por isso, 20 vizinhas.

Não usa rótulos nem o futuro, mas supõe repouso e imaginação em partes iguais. Isso vale nestas bases e em sessões guiadas; **não vale em uso livre.**

# Parte 2: confirmação

Será escrita depois da escolha e **antes** de baixar o EEG das bases novas:

- **HS-Stroke:** 14 pacientes, cerca de 20 sessões, 11 eletrodos ([artigo](https://doi.org/10.1038/s41597-026-07742-x)).
- **Mão afetada com robô:** 20 pacientes, primeira e última sessões, 12 dos 16 eletrodos ([Figshare 34516350](https://doi.org/10.6084/m9.figshare.34516350)).

Um único teste principal: o conjunto de mudanças escolhido contra o ponto de partida, nas 34 pessoas.
