# Roteiro — Apresentação CONINF 2026 (15 minutos)

**Trabalho #3371 — Calibração curta em interfaces cérebro-computador de imagética motora**
Base: `Apresentacao_CONINF_2026_BCI (objetivos revisados)` (Drive › Eventos › CONINF), resumo aceito e `verificacao_revisao.txt`.

> Este roteiro está **sincronizado com o deck atual (12 slides)**. A numeração abaixo é a do deck. A antiga ordem "Pipeline → Objetivos" já foi trocada no deck, e o antigo slide "Materiais e Métodos" não existe mais: o conteúdo de método foi absorvido pelo slide 4 ("Como fizemos").

---

## 0. O fio condutor (leia antes de ensaiar)

**Pergunta que abre e fecha a apresentação:** *"Quanto custa ouvir um cérebro?"* — ela agora está **escrita no título do slide 2 (Introdução) e do slide 9 (Conclusões)**, então a plateia vê o fio na tela.

O "preço" de uma BCI se paga em **duas moedas**, e é isso que amarra a redução de eletrodos à calibração:

| Moeda | De onde vem o custo | O que tentamos cortar | Onde aparece no deck |
|---|---|---|---|
| **Dinheiro** (e tempo de montagem) | Cada eletrodo é um canal a mais no amplificador, mais gel, mais tempo vestindo a touca | **Menos eletrodos** (20 → 8 → 3) | Slide 3, "Pergunta 02 · Dinheiro"; slide 9, "Dinheiro:" |
| **Tempo do usuário** | Cada pessoa nova precisa "ensinar" o sistema por vários minutos | **Calibração mais curta** (transferência + regra de parada) | Slide 3, "Pergunta 01 · Tempo" e "03 · Tempo, no limite"; slide 9, "Tempo:" |

**A amarração em uma frase** (está resumida no bloco JUSTIFICATIVA do slide 2): *tirar eletrodos barateia o equipamento, mas deixa o sistema "mais surdo" — e um sistema mais surdo normalmente precisa escutar a pessoa por mais tempo. Então não dá para estudar uma moeda sem a outra.*

**Analogia que acompanha a fala inteira:** os eletrodos são **microfones** do lado de fora de um estádio (o crânio). A gente não ouve cada torcedor (neurônio), só o "coro" da torcida. Calibrar é o sistema **aprender o sotaque** daquela torcida.

**Os três atos:**
1. **Início (slides 1–2):** quanto custa ouvir um cérebro? Duas moedas, uma troca.
2. **Meio (slides 3–8):** três perguntas, três respostas — duas boas notícias e um resultado negativo explicado.
3. **Fim (slides 9–12):** voltamos ao preço. Dinheiro e tempo baixaram; a conta que falta pagar é outra: **fazer funcionar para todo mundo** ("O preço que falta", no slide 9).

**Separação "nós × literatura":** as falas estão marcadas, e o deck usa os **mesmos selos**:
- 📚 **[LITERATURA]** — o que já se sabia. No slide 4, os blocos verdes 1 e 2 têm o selo "📚 Literatura".
- 🔬 **[NOSSO]** — o que *esta pesquisa* encontrou. No slide 4, o bloco azul 3 tem "🔬 Esta pesquisa"; os slides 5 a 8 têm o selo "🔬 Esta pesquisa" no canto superior direito.

Na fala, use sempre os marcadores verbais: *"o que a área já sabe é…"* e *"o que **nós** encontramos foi…"*. Quando citar a literatura dentro de um slide 🔬 (Varoquaux no 6, Kübler no 8), a citação está escrita no próprio slide: aponte para ela.

---

## 1. Ordem e tempo

| # | Slide (título no deck) | Tempo | Acumulado | Ato |
|---|---|---|---|---|
| 1 | Título | 0:45 | 0:45 | Início |
| 2 | Introdução: quanto custa ouvir um cérebro? | 2:00 | 2:45 | Início |
| 3 | Objetivos: três perguntas | 0:45 | 3:30 | Meio |
| 4 | Como fizemos: sem coletar nenhum EEG | 1:45 | 5:15 | Meio |
| 5 | Resultados: Calibração e Canais | 2:15 | 7:30 | Meio |
| 6 | Resultados: Critérios de Parada | 2:30 | 10:00 | Meio |
| 7 | Atualização Pós-Submissão: Curvas | 1:00 | 11:00 | Meio |
| 8 | Atualização Pós-Submissão: Achados | 1:15 | 12:15 | Meio |
| 9 | Conclusões: quanto custa ouvir um cérebro? | 1:00 | 13:15 | Fim |
| 10 | Próximos Passos | 1:00 | 14:15 | Fim |
| 11–12 | Referências e Agradecimentos / Obrigado | 0:30 | 14:45 | Fim |

Os 45 s do antigo slide de Métodos foram redistribuídos: +15 s no slide 4 (que agora mostra classificador e TOST), +15 s no 5 e +15 s no 6.

Folga de 15 s. Se estiver atrasado, **corte no bloco 2 do slide 4** (só aponte "classificador clássico, da literatura") e no **slide 7** (curvas) — nunca no 6 nem no fechamento.

---

## 2. Roteiro falado

### Slide 1 — Título (0:45)

> Boa tarde! Eu sou o Breno, do IFF Bom Jesus.
>
> Queria começar com uma pergunta meio estranha: **quanto custa ouvir um cérebro?**
>
> Não estou falando de psicólogo — embora também não seja barato. Estou falando de colocar sensores na cabeça de alguém e transformar o que essa pessoa **pensa** em um comando para o computador. Para quem perdeu os movimentos, isso pode ser a diferença entre se comunicar ou não. Então, nessa apresentação eu quero mostrar quanto custa isso hoje — e onde dá para economizar.

*Transição:* "Primeiro, o que é essa tecnologia."

---

### Slide 2 — Introdução: quanto custa ouvir um cérebro? (2:00)

*(Os quatro blocos do slide seguem a fala: CONTEXTO → PROBLEMA → JUSTIFICATIVA → LACUNA.)*

📚 **[LITERATURA]** — *bloco CONTEXTO*
> Isso se chama **interface cérebro-computador**, ou BCI. A versão que eu estudei funciona assim: a pessoa **imagina** que está mexendo a mão esquerda ou a direita — sem mexer nada. Só de imaginar, o cérebro muda um "ritmo" elétrico sobre a região que controla o movimento — os ritmos mu e beta que estão no slide. Sensores no couro cabeludo, os **eletrodos**, captam isso — é o eletroencefalograma, o EEG.
>
> Pensem nos eletrodos como **microfones do lado de fora de um estádio**. Ninguém ouve cada torcedor; a gente ouve o coro. E o computador precisa aprender a diferença entre o coro "mão esquerda" e o coro "mão direita".
>
> Essa tecnologia é estudada para pessoas com ELA ou sequelas de AVC, que perderam o controle dos músculos mas continuam pensando.

*Bloco PROBLEMA*
> O problema: o cérebro de cada pessoa tem o seu "sotaque" — e muda até de um dia para o outro na mesma pessoa. Então, antes de usar, cada usuário novo precisa **calibrar**: ficar vários minutos imaginando "esquerda, direita, esquerda, direita…" para o sistema aprender. É basicamente fazer abdominal mental. E essa calibração costuma ter duração fixa, igual para todo mundo.

*Bloco JUSTIFICATIVA — "O preço se paga em duas moedas"*
> Agora, o **preço**. Ele é pago em duas moedas.
>
> **A primeira é dinheiro.** Equipamentos de pesquisa usam dezenas de eletrodos. Cada eletrodo é um canal a mais no amplificador, mais gel, mais tempo arrumando a touca na cabeça. Menos eletrodos significa um equipamento mais barato e mais próximo de ser usado em casa.
>
> **A segunda moeda é tempo** — essa calibração que eu acabei de descrever.
>
> E aqui está o nó: **as duas moedas brigam entre si.** Se eu tiro microfones para baratear, o sistema fica mais "surdo" — e, em geral, precisa escutar a pessoa por **mais** tempo. Economizo dinheiro, pago em tempo. Por isso eu estudei as duas juntas.

*Bloco LACUNA*
> A literatura já tinha uma ferramenta para a moeda do tempo: aproveitar dados de **outras pessoas** para o usuário novo não começar do zero — a **transferência entre usuários**. O que eu **não** encontrei foi alguém comparando sistematicamente se o próprio sistema consegue **decidir sozinho, pessoa por pessoa, quando já aprendeu o suficiente**. Essa foi a lacuna.

*Transição:* "Daí saíram três perguntas."

---

### Slide 3 — Objetivos: três perguntas (0:45)

> O objetivo geral está aqui em cima: descobrir se dá para baratear uma BCI — menos eletrodos **e** menos tempo — sem perder desempenho, usando gravações públicas de 72 pessoas. São três perguntas, e cada uma puxa a próxima:
>
> **Um — tempo:** usar dados de outras pessoas encurta mesmo a calibração? Isso é uma **replicação**: eu quis confirmar com os meus próprios testes algo que a literatura já mostrou.
>
> **Dois — dinheiro:** dá para tirar eletrodos — ir de 20 para 8 e para 3 — **sem** perder desempenho?
>
> **Três — tempo, no limite:** dá para o sistema decidir **sozinho** a hora de parar a calibração de cada pessoa, em vez de um tempo fixo?

*Transição:* "Antes das respostas, um esclarecimento importante sobre de onde vêm os dados."

---

### Slide 4 — Como fizemos: sem coletar nenhum EEG (1:45)

> O título já diz: **eu não coletei nenhum dado de EEG.** Não teve voluntário na cadeira, não teve touca, não teve gel. Reparem nas cores: os dois blocos verdes vêm da literatura; o azul é desta pesquisa.

📚 **[LITERATURA]** — *bloco verde 1, "Dados de outros grupos"*
> Usei gravações que **outros grupos de pesquisa** fizeram e publicaram: três bases, somando 72 pessoas, cada uma gravada em **dois dias diferentes**, imaginando mão esquerda ou direita.

📚 **[LITERATURA]** — *bloco verde 2, "Classificador clássico"* *(cortável: se atrasado, só aponte)*
> O classificador também é clássico na área, não fui eu que inventei: um filtro nos ritmos de 8 a 30 Hz, o **alinhamento euclidiano** de He e Wu, que deixa os sinais de pessoas diferentes comparáveis, e CSP com LDA.

🔬 **[NOSSO]** — *bloco azul 3, "Simulador de usuário novo"*
> O que eu construí foi uma espécie de **simulador de voo**: no computador, eu **reencenei** a chegada de cada pessoa como se ela fosse um usuário novo. O primeiro dia serve para calibrar, na ordem real em que foi gravado; o segundo dia serve só para a prova. Para "simular" equipamentos mais baratos, eu simplesmente **descartei** eletrodos da gravação: 20, depois 8, depois 3. Testei três regras de parada contra um tempo fixo de 40 tentativas.
>
> E uma coisa de método que vai aparecer em todos os resultados: em vez de só perguntar "piorou?", eu defini **antes** a maior perda aceitável — 5 pontos percentuais — e usei um teste de **equivalência**, o TOST. "Equivalente" quer dizer que os dados mostram que a diferença cabe nessa margem.
>
> Resumindo a barra de baixo: **dados e classificador vêm da literatura; as perguntas, a simulação e as conclusões são desta pesquisa.**

---

### Slide 5 — Resultados: Calibração e Canais (2:15)

🔬 **[NOSSO]** *(selo "🔬 Esta pesquisa" no canto)*
> **Pergunta um: aprender com os outros ajuda?** Primeira coluna da tabela. Na maior base, a Lee2019, com 54 pessoas, sim. Com só 20 tentativas — uns três minutos — o sistema que aprende com os outros acertou **4 pontos a mais** do que o que só conhecia a pessoa. Isso confirma o que a literatura já dizia. Nas bases pequenas, com 9 pessoas, a tendência existe mas os intervalos são largos demais para afirmar.
>
> Segunda coluna, o dado mais interessante: com essa ajuda, **40 tentativas — uns sete minutos — foram equivalentes à calibração completa**, que usa o dia inteiro de gravação. Menos da metade do tempo, dentro da margem.

> **Pergunta dois: e os eletrodos?** Última coluna. Aqui as duas moedas se encontram. Com a ajuda dos outros e os mesmos sete minutos, **8 eletrodos foram equivalentes aos 20** — diferença de menos de 1 ponto. Ou seja: a transferência paga a conta de tempo que tirar eletrodos ia cobrar.
>
> Com **3** eletrodos, a perda foi de uns 3 pontos, e aí eu já não consigo garantir equivalência — **inconclusivo**. E sendo transparente: na base 2a, de 9 pessoas, nenhuma redução se confirmou. Então a frase justa é: **8 eletrodos, sim, na base grande; 3, ainda não dá para dizer.**

*Transição:* "Duas boas notícias. Agora a terceira pergunta — e aqui a resposta foi não."

---

### Slide 6 — Resultados: Critérios de Parada (2:30) — *o coração da apresentação*

🔬 **[NOSSO]** — *caixa "Resultado"*
> **Pergunta três: o sistema sabe a hora de parar?** Eu testei três regras automáticas. Todas tentam detectar quando o sistema "parou de melhorar".
>
> Resultado: **nenhuma das três foi melhor do que simplesmente parar em 40 tentativas**, em nenhuma das três bases. E pior: o momento em que cada regra mandava parar **não tinha relação** com o melhor momento real de cada pessoa. Eu comparei com um "vidente" — um oráculo que sabe a resposta certa, que só existe na simulação — e a correlação foi praticamente **zero**.

*Caixa "Por quê"* — **desacelere aqui**
> Um resultado negativo só vale se a gente entende **por quê**. E o porquê foi o achado de que eu mais gosto.
>
> Entre a 32ª e a 48ª tentativa, a melhora **real** do sistema a cada 4 tentativas foi de **0,2 ponto**, no máximo. Só que a **estimativa** que as regras usam para decidir — a validação cruzada — balançava de **3 a 8 pontos** no mesmo intervalo. O ruído era pelo menos **25 vezes maior** que o sinal — é o "sinal/ruído ≤ 0,04" do slide.
>
> É como tentar **pesar um grão de arroz numa balança de caminhão.** O grão está lá, ele pesa alguma coisa — mas a balança não foi feita para enxergar isso.
>
> 📚 **[LITERATURA]** *(apontar "Varoquaux, 2018" no fim da caixa)* E isso conversa com um problema que o aprendizado de máquina já conhecia: com poucas amostras, as estimativas de acerto têm barras de erro enormes. Com 40 tentativas, a incerteza é de uns 7,5 pontos — e as regras tentavam enxergar ganhos de 2.

🔬 **[NOSSO]** — *caixa "Implicação"*
> A conclusão prática: **com poucos dados da própria pessoa, não existe informação suficiente para decidir quando parar.** Um tempo fixo e curto, apoiado nos dados dos outros, é a opção mais robusta.

*Transição:* "Isso me deixou com uma pulga atrás da orelha. Se aprender com os outros ajuda tanto… quanto o usuário novo precisa calibrar, afinal?"

---

### Slide 7 — Atualização Pós-Submissão: Curvas (1:00) — *cortável*

> Por isso, **depois** de enviar o resumo ao CONINF, eu continuei analisando — está escrito no topo do slide.
>
> 🔬 **[NOSSO]** Esse gráfico mostra o acerto conforme a calibração aumenta. Olhem o painel da esquerda, o Lee2019. A linha azul é o sistema que aprende com os outros: ela **já começa perto do teto**. E esse ponto verde aqui *(apontar)* é com **zero** tentativas — nenhuma calibração — e ele está na mesma altura de 40.

---

### Slide 8 — Atualização Pós-Submissão: Achados (1:15)

🔬 **[NOSSO]** — *card 1, "Zero tentativas"*
> Em números, com 8 eletrodos: **sem calibrar nada, 66,4%; com sete minutos de calibração, 65,9%.** Não encontrei evidência de que calibrar ajudou. A melhor calibração foi a que não aconteceu — com ressalvas, claro: é uma base e é um tipo de classificador.

*Card 2, "Mais rigor"*
> Também apertei o rigor: 8 eletrodos continuam equivalentes aos 20 mesmo com uma margem mais exigente, de 3 pontos.

*Card 3, "Desempenho absoluto"*
> Mas tem um número que muda a história. **A média de acerto ficou entre 64 e 67%.** 📚 **[LITERATURA]** A área considera que é preciso uns **70%** para uma BCI servir para comunicação — é o Kübler, citado no card. 🔬 **[NOSSO]** E **19 a 22 das 54 pessoas** não ficaram, de forma comprovada, acima do chute — o 50%, cara ou coroa. 📚 Isso tem nome na literatura: usuários "não responsivos", e a própria base Lee2019 foi publicada estudando esse fenômeno.

*Transição:* "Então vamos voltar à pergunta do começo."

---

### Slide 9 — Conclusões: quanto custa ouvir um cérebro? (1:00) — *volta ao início*

*(As três caixas do slide são, literalmente, "Dinheiro", "Tempo" e "O preço que falta".)*

> Eu comecei perguntando **quanto custa ouvir um cérebro.**
>
> Na moeda do **dinheiro**: dá para ouvir com **8 microfones** em vez de 20, sem perda comprovada, desde que o sistema aprenda com outras pessoas. Com 3, ainda não sabemos.
>
> Na moeda do **tempo**: sete minutos bastaram — e talvez nem isso. E fazer o sistema decidir sozinho quando parar **não funciona** com tão poucos dados, porque o ruído engole o sinal.
>
> Mas o que essa pesquisa realmente me ensinou está na última caixa: **o preço que falta não era nem dinheiro nem tempo.** Era o sistema **funcionar** — para mais gente, e com acerto suficiente. Cerca de 4 em cada 10 pessoas não conseguiram controlar essa BCI. Economizar na touca não adianta se ela não funciona na cabeça de quem precisa.

---

### Slide 10 — Próximos Passos (1:00)

> Por isso, o próximo passo mira nesse novo gargalo. O objetivo final está no topo: uma BCI de **8 eletrodos** com pelo menos 70% de acerto entre sessões, calibração de até 7 minutos, menos usuários não responsivos e menos de um falso alarme por minuto. Em quatro frentes:
>
> **Um**, decodificadores mais robustos — métodos que a literatura já propôs, como geometria Riemanniana, FBCSP e a rede neural leve EEGNet, testados agora no cenário de 8 canais.
> **Dois**, triagem: descobrir **cedo** quem não vai responder à imaginação de movimento e oferecer outro caminho — estímulos visuais, o SSVEP, ou o P300.
> **Três**, uso contínuo e seguro: decodificar em janelas deslizantes, com uma trava de repouso, para ter menos de um acionamento acidental por minuto.
> **Quatro**, validar em outras bases e, um dia, em um equipamento real de baixo custo com 8 eletrodos.

---

### Slides 11–12 — Referências e Agradecimentos / Obrigado (0:30)

> Agradeço ao IFF e, principalmente, aos grupos que **gravaram e publicaram esses dados de graça** — sem eles esta pesquisa simplesmente não existiria.
>
> Então, quanto custa ouvir um cérebro? Menos do que eu pensava em eletrodos e em minutos. A conta que ainda está em aberto é fazer ele ser ouvido **por todo mundo**. Obrigado!

---

## 3. O que foi ajustado no deck para casar com este roteiro

| Slide | Antes | Agora |
|---|---|---|
| 2 | Título "Introdução"; JUSTIFICATIVA falava só de transferência e poucos canais | Título "Introdução: quanto custa ouvir um cérebro?"; JUSTIFICATIVA explica a troca das duas moedas |
| 4 | "Visão Geral do Pipeline", só com o bloco 1 ("Dados Públicos", "Simulamos 20, 8 e 3 sensores"); blocos 2 e 3 faltavam | "Como fizemos: sem coletar nenhum EEG", com três blocos: **1. Dados de outros grupos** e **2. Classificador clássico** (verdes, 📚 Literatura) e **3. Simulador de usuário novo** (azul, 🔬 Esta pesquisa, inclui descarte de eletrodos, regras de parada e TOST); barra final com a separação 📚/🔬 |
| 5–8 | Sem marcação de autoria | Selo "🔬 Esta pesquisa" no canto superior direito |
| 6 | "Por quê" sem citação | Termina com "(Varoquaux, 2018)" |
| 8 | Limiar de 70% sem citação | "(Kübler, 2001)" no card de desempenho absoluto |
| 9 | "Conclusões" com "Achado Principal / Parada Adaptativa / Limitação" | "Conclusões: quanto custa ouvir um cérebro?" com "Dinheiro / Tempo / O preço que falta" |

Ordem: Objetivos (3) antes de Como fizemos (4) — já estava assim no deck.

---

## 4. Alertas de consistência (para não ser pego de surpresa)

Quem leu o resumo nos anais pode notar diferenças com os slides. Ambas estão corretas, mas medem coisas diferentes:

1. **8 e 3 canais.** O resumo compara *transferência completa em 8/3 canais × transferência completa na montagem completa* (Lee: −0,8 equiv.; −2,9 equiv.; 2a: −2,2 equiv.). O slide 5 compara *transferência com 40 tentativas em 8/3 canais × calibração intra completa com todos os canais* — uma referência única e mais exigente (Lee: −0,6 equiv.; −3,1 inconclusivo; 2a: −7,3 e −12,3). Resposta pronta: *"No slide eu recalculei tudo contra uma referência única e mais exigente, por isso o 3 canais passou de equivalente para inconclusivo. Preferi mostrar a versão mais conservadora."* (A nota de rodapé do slide 5 já diz isso.)
2. **Usuários perto do acaso.** Resumo: 17 a 21 de 54 (limiar 58%, sobre as várias configurações). Slide 8: 19 a 22 de 54 (≥ 59/100 acertos, transferência completa por montagem). Resposta: *"São recortes diferentes das mesmas análises; a faixa fica em torno de 1 em cada 3 pessoas."*
3. **Na fala**, diga "cerca de 4 em cada 10" ou "cerca de um terço" — os dois são defensáveis (19/54 ≈ 35%, 22/54 ≈ 41%).
4. **Tempo de 40 tentativas.** O deck escreve "~6,7 min" (e "~7 min" no slide 3); na fala, "uns sete minutos".

---

## 5. Perguntas prováveis da banca — respostas curtas

- **"Vocês coletaram os dados?"** — Não. São três bases públicas; o trabalho é reanálise computacional simulando a chegada de usuários novos (slide 4).
- **"Por que não testar com pessoas reais?"** — Primeiro dá para responder a pergunta com 72 pessoas já gravadas, sem custo e de forma reproduzível. A validação com EEG real de baixo custo é a frente 04 dos próximos passos.
- **"Zero tentativas igual a 40 quer dizer que não precisa calibrar?"** — No Lee2019, com esse classificador, não achei evidência de ganho. Mas na base 2a, calibrar 40 tentativas ajudou com 22 e 8 canais (+6,6 e +4,6 pontos). Então depende da base; não é regra geral.
- **"O que é equivalência / TOST?"** — Definimos antes a maior perda aceitável (5 pontos). Equivalente = os dados mostram que a diferença está, com 90% de confiança, dentro dessa margem (Lakens, 2017).
- **"Resultado negativo vale?"** — Vale e economiza o tempo de quem viria depois: mostramos não só *que* as regras falham, mas *por quê* (ruído ≈ 25× maior que o sinal).
- **"O que é transferência / alinhamento euclidiano?"** — Antes de juntar dados de pessoas diferentes, o método "recentraliza" os sinais de cada uma para ficarem comparáveis — como afinar os instrumentos antes da orquestra tocar junto. Método de He e Wu (2020), não criado por mim.
- **"Por que esses 8 eletrodos?"** — Ficam sobre a região motora das mãos (C3, C4 e vizinhos), onde o efeito da imaginação aparece. Os 3 são C3, Cz e C4.
- **"Por que a acurácia é baixa?"** — Parte é o classificador clássico (CSP + LDA), parte é a dificuldade real de alguns usuários (não responsivos). É exatamente o foco dos próximos passos.

---

## 6. Dicas de ensaio

- Cronometre o ensaio. A fala acima tem ~2.000 palavras: em ritmo calmo (~135 palavras/min) fecha em ~14:45. Se passar, use os cortes da seção 1.
- Decore **só** três frases: a abertura ("quanto custa ouvir um cérebro?"), a da balança de caminhão e o fechamento. O resto pode ser de memória livre.
- O humor está no tom, não em piadas: "abdominal mental", "balança de caminhão", "a melhor calibração foi a que não aconteceu". Diga com cara séria e siga em frente.
- No slide 6, **desacelere**. É o resultado mais original; deixe a analogia respirar um segundo.
- No slide 4, use as cores como guia: "verde é literatura, azul é nosso". Isso economiza explicação.
- Ao dizer números, arredonde na fala ("uns 4 pontos", "sete minutos") e deixe a precisão no slide.
