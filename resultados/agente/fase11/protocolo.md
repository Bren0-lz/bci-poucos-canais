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

Escrita depois da escolha e **antes** de baixar qualquer EEG das bases novas. Até aqui, delas só foram lidos artigo, descrições, listas de arquivos e registros de eventos.

## O que foi escolhido (`escolha.txt`)

| Passo | Mudança que entrou | Medida |
|---|---|---|
| Partida | 7 eletrodos, 8–30 Hz, CSP + LDA, alinhamento com todo o sinal, corte em zero | 65,4 |
| 1 | **alinhar só com os trechos de tarefa e repouso** | 68,6 |
| 2 | **juntar 4–8 Hz a 8–30 Hz** | 69,3 |
| 3 | **todos os eletrodos motores disponíveis** (11 ou 12) | 71,0 |
| 4 | nenhuma outra somou 0,5 ponto | fim |

Ganho no desenvolvimento: +5,5 pontos [3,9; 7,0], otimista por construção. O banco de faixas, o espaço tangente, o alinhamento fixo e o recentramento não entraram.

## Bases novas

| | **HS-Stroke** (Figshare 30747806, versão 6) | **Mão afetada com robô** (Figshare 34516350, versão 1) |
|---|---|---|
| Pessoas | 14 pacientes, cerca de 20 sessões | 20 pacientes, primeira e última sessões |
| Tarefa | imaginar a mão esquerda ou a direita | imaginar fechar a mão afetada |
| Eletrodos | 11 | 12 dos 30 |
| Repouso | de 1,0 a 3,5 s da preparação | de 5,0 a 2,5 s antes da imaginação, antes do aviso |
| Imaginação | de 1,0 a 3,5 s | de 1,0 a 3,5 s, **antes de o robô agir** |
| Calibração | primeira sessão | primeira sessão |

- Na HS-Stroke, cada tentativa é um recorte de 17 s, filtrado à parte. A preparação inclui toques com pincel até 7,5 s; não se sabe se há toque no trecho usado.
- Na outra, sai a tentativa sem repouso suficiente (menos de 0,5 s entre o marcador anterior e a janela), com robô ou falha antes de 3,5 s, ou perto do fim do registro.
- Espelho de lados só na segunda, em que a mão imaginada é a afetada.
- **Repouso sempre antes, nas duas.** Vale o limite da Fase 10: o acerto não prova imagética.

## Teste principal, único

**Conjunto escolhido − ponto de partida**, em acerto por exemplo, média das sessões de teste de cada pessoa, até 34 pessoas. Wilcoxon bilateral. **Passa se** a diferença média for positiva e p < 0,05. Sem correção, porque é um só teste.

**Poder:** detecta-se um efeito de 0,50 desvio-padrão, cerca de 3 pontos com a variação do desenvolvimento.

Cenário igual ao da Parte 1: 80 exemplos de calibração, peso 16, 20 primeiras tentativas de cada dia fora da conta. Quem tiver só até 20 tentativas na sessão de teste sai.

**Canal parado:** se um eletrodo falhar em mais de 20% dos exemplos de alguma sessão da pessoa, ele sai do conjunto dela, e as fontes usam os mesmos eletrodos.

## Integridade, antes de pontuar

1. **Cópias** entre todas as sessões de cada base, em 8–30 Hz, limite 0,9. As pessoas envolvidas saem. **Mais de três: paro.**
2. **Rótulos embaralhados** no treino, 5 sorteios, com o conjunto escolhido. Mais de 3 pontos longe de 50%: paro.

## Secundários: descritivos, sem correção, lista fechada

1. Cada base.
2. Cada mudança sozinha sobre o ponto de partida, e o conjunto sem cada uma.
3. O conjunto com o corte recentrado.
4. Sem nenhuma calibração, com o ponto de partida e com o conjunto.
5. AUC e pessoas acima do acaso.
6. **HS-Stroke, mão esquerda x direita:** só exemplos de imaginação, com os dois métodos. Aqui a ordem do repouso não ajuda, mas os toques com pincel e a tela podem.

## Cuidado com 4–8 Hz

Nas Fases 5 e 8, essa faixa apareceu ligada à tela e à atenção. Se o ganho vier dela, não direi que o sistema lê melhor a imagética, só que separa melhor tarefa de repouso.

## Ordem

Parte 2 e código → download → integridade → congelamento → uma pontuação → conferência por código separado.

## Emenda 2, depois do download e antes de qualquer acerto

**A amplitude da HS-Stroke varia demais entre sessões.** Em 8–30 Hz, o normal seria perto de 5 µV por canal. Há muitas sessões acima de 100 µV, que sugerem ruído ou mau contato, e algumas entre 0,1 e 0,3 µV, quase sem sinal. Na mesma pessoa, a amplitude chega a mudar mais de 100 vezes.

O alinhamento começa com a matriz do dia da calibração, com a amplitude dela. Se ela for muito maior, pode dominar a sessão inteira nos dois métodos.

- **O teste principal não muda**, para não ajustar o método depois de ver os dados. Nenhuma sessão é excluída por amplitude.
- **Entra um secundário:** a mesma comparação com a "escala do dia". A matriz da calibração traz só a forma, e a amplitude vem do próprio dia. Vale para os dois métodos.
