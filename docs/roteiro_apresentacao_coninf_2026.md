# Roteiro — Apresentação CONINF 2026 (15 minutos)

**Trabalho #3371 — Calibração curta em interfaces cérebro-computador de imagética motora**
Base: `Apresentacao_CONINF_2026_BCI` (Drive › Eventos › CONINF), resumo aceito e `verificacao_revisao.txt`.

---

## 0. O fio condutor (leia antes de ensaiar)

**Pergunta que abre e fecha a apresentação:** *"Quanto custa ouvir um cérebro?"*

O "preço" de uma BCI se paga em **duas moedas**, e é isso que amarra a redução de eletrodos à calibração:

| Moeda | De onde vem o custo | O que tentamos cortar |
|---|---|---|
| **Dinheiro** (e tempo de montagem) | Cada eletrodo é um canal a mais no amplificador, mais gel, mais tempo vestindo a touca | **Menos eletrodos** (20 → 8 → 3) |
| **Tempo do usuário** | Cada pessoa nova precisa "ensinar" o sistema por vários minutos | **Calibração mais curta** (transferência + regra de parada) |

**A amarração em uma frase:** *tirar eletrodos barateia o equipamento, mas deixa o sistema "mais surdo" — e um sistema mais surdo normalmente precisa escutar a pessoa por mais tempo. Então não dá para estudar uma moeda sem a outra.* Isso transforma a redução de eletrodos de "detalhe técnico" em parte central da pergunta.

**Analogia que acompanha a fala inteira:** os eletrodos são **microfones** do lado de fora de um estádio (o crânio). A gente não ouve cada torcedor (neurônio), só o "coro" da torcida. Calibrar é o sistema **aprender o sotaque** daquela torcida.

**Os três atos:**
1. **Início (slides 1–2):** quanto custa ouvir um cérebro? Duas moedas, uma troca.
2. **Meio (slides 3–9):** três perguntas, três respostas — duas boas notícias e um resultado negativo explicado.
3. **Fim (slides 10–13):** voltamos ao preço. Dinheiro e tempo baixaram; descobrimos que a conta que falta pagar é outra: **fazer funcionar para todo mundo**.

**Separação "nós × literatura":** ao longo do roteiro, as falas estão marcadas:
- 📚 **[LITERATURA]** — o que já se sabia, lido em trabalhos de outros pesquisadores.
- 🔬 **[NOSSO]** — o que *esta pesquisa* encontrou, rodando e analisando os experimentos.

Na fala, use sempre os marcadores verbais: *"o que a área já sabe é…"* e *"o que **nós** encontramos foi…"*. Repetir isso é proposital: a plateia nunca vai achar que vocês coletaram dados.

---

## 1. Ordem e tempo

> **Sugestão de ordem:** troque os slides 3 e 4 (Objetivos antes do Pipeline). A narrativa fica "problema → pergunta → como respondemos". O roteiro abaixo já segue essa ordem.

| # | Slide | Tempo | Acumulado | Ato |
|---|---|---|---|---|
| 1 | Título | 0:45 | 0:45 | Início |
| 2 | Introdução | 2:00 | 2:45 | Início |
| 4 | Objetivos (as 3 perguntas) | 0:45 | 3:30 | Meio |
| 3 | Visão geral — como fizemos | 1:30 | 5:00 | Meio |
| 5 | Materiais e Métodos | 0:45 | 5:45 | Meio |
| 6 | Resultados: calibração e canais | 2:00 | 7:45 | Meio |
| 7 | Resultados: critérios de parada | 2:15 | 10:00 | Meio |
| 8 | Pós-submissão: curvas | 1:00 | 11:00 | Meio |
| 9 | Pós-submissão: achados | 1:15 | 12:15 | Meio |
| 10 | Conclusões | 1:00 | 13:15 | Fim |
| 11 | Próximos passos | 1:00 | 14:15 | Fim |
| 12–13 | Referências / Obrigado | 0:30 | 14:45 | Fim |

Folga de 15 s. Se estiver atrasado, **corte no slide 5** (métodos) e no **slide 8** (curvas) — nunca no 7 nem no fechamento.

---

## 2. Roteiro falado

### Slide 1 — Título (0:45)

> Boa tarde! Eu sou o Breno, do IFF Bom Jesus.
>
> Queria começar com uma pergunta meio estranha: **quanto custa ouvir um cérebro?**
>
> Não estou falando de psicólogo — embora também não seja barato. Estou falando de colocar sensores na cabeça de alguém e transformar o que essa pessoa **pensa** em um comando para o computador. Para quem perdeu os movimentos, isso pode ser a diferença entre se comunicar ou não. Nos próximos 15 minutos eu quero mostrar quanto custa isso hoje — e onde dá para economizar.

*Transição:* "Primeiro, o que é essa tecnologia."

---

### Slide 2 — Introdução (2:00)

📚 **[LITERATURA]**
> Isso se chama **interface cérebro-computador**, ou BCI. A versão que eu estudei funciona assim: a pessoa **imagina** que está mexendo a mão esquerda ou a direita — sem mexer nada. Só de imaginar, o cérebro muda um "ritmo" elétrico sobre a região que controla o movimento. Sensores no couro cabeludo, os **eletrodos**, captam isso — é o famoso eletroencefalograma, o EEG.
>
> Pensem nos eletrodos como **microfones do lado de fora de um estádio**. Ninguém ouve cada torcedor; a gente ouve o coro. E o computador precisa aprender a diferença entre o coro "mão esquerda" e o coro "mão direita".
>
> Essa tecnologia é estudada para pessoas com ELA ou sequelas de AVC, que perderam o controle dos músculos mas continuam pensando.

> Agora, o **preço**. Ele é pago em duas moedas.
>
> **A primeira é dinheiro.** Equipamentos de pesquisa usam dezenas de eletrodos. Cada eletrodo é um canal a mais no amplificador, mais gel, mais tempo arrumando a touca na cabeça. Menos eletrodos significa um equipamento mais barato, mais rápido de colocar e mais próximo de ser usado em casa.
>
> **A segunda moeda é tempo.** O cérebro de cada pessoa tem o seu "sotaque" — e muda até de um dia para o outro na mesma pessoa. Então, antes de usar, cada usuário novo precisa **calibrar**: ficar vários minutos imaginando "esquerda, direita, esquerda, direita…" para o sistema aprender. É basicamente fazer abdominal mental. E, normalmente, essa calibração tem duração fixa, igual para todo mundo.

> E aqui está o nó do problema: **as duas moedas brigam entre si.** Se eu tiro microfones para baratear, o sistema fica mais "surdo" — e, em geral, precisa escutar a pessoa por **mais** tempo. Economizo dinheiro, pago em tempo. Por isso eu não podia estudar a redução de eletrodos separada da calibração.
>
> A literatura já tinha uma ferramenta para a moeda do tempo: aproveitar dados de **outras pessoas** para o usuário novo não começar do zero — a chamada **transferência entre usuários**. O que eu **não** encontrei foi alguém comparando sistematicamente se o próprio sistema consegue **decidir sozinho, pessoa por pessoa, quando já aprendeu o suficiente**. Essa foi a lacuna.

*Transição:* "Daí saíram três perguntas."

---

### Slide 4 — Objetivos (0:45) *(apresentar antes do slide 3)*

> São três perguntas, e cada uma puxa a próxima:
>
> **Um:** usar dados de outras pessoas encurta mesmo a calibração? — isso é uma **replicação**, eu quis confirmar com os meus próprios testes algo que a literatura já mostrou.
>
> **Dois:** se a resposta for sim, dá para tirar eletrodos — ir de 20 para 8 e para 3 — **sem** perder desempenho? É a moeda do dinheiro.
>
> **Três:** dá para o sistema decidir **sozinho** a hora de parar a calibração de cada pessoa, em vez de um tempo fixo? É a moeda do tempo, levada ao limite.

*Transição:* "Antes das respostas, um esclarecimento importante sobre de onde vêm os dados."

---

### Slide 3 — Visão geral: como fizemos (1:30)

> Quero deixar isso bem claro: **eu não coletei nenhum dado de EEG.** Não teve voluntário na cadeira, não teve touca, não teve gel.
>
> 📚 **[LITERATURA]** Usei gravações que **outros grupos de pesquisa** fizeram e disponibilizaram publicamente: três bases, somando 72 pessoas, cada uma gravada em **dois dias diferentes**. Também uso métodos de classificação **clássicos** da área — não fui eu que inventei.
>
> 🔬 **[NOSSO]** O que eu construí foi uma espécie de **simulador de voo**: no computador, eu **reencenei** a chegada de cada pessoa como se ela fosse um usuário novo. O primeiro dia dela serve para calibrar, na ordem real em que foi gravado; o segundo dia serve só para a prova. E para "simular" equipamentos mais baratos, eu simplesmente **ignorei** eletrodos da gravação: fiquei só com 8, depois só com 3.
>
> Então a divisão é: os **dados** e o **classificador** vêm da literatura. **As perguntas, a simulação e as conclusões** sobre poucos eletrodos e regras de parada são desta pesquisa.

---

### Slide 5 — Materiais e métodos (0:45) — *cortável*

> Rapidamente, as regras do jogo. Cada "tentativa" é uma vez que a pessoa imagina o movimento; 40 tentativas dão uns **sete minutos**.
>
> Comparei o sistema treinado **só com a pessoa** contra o sistema que **também aprende com os outros**. E testei três regras automáticas de parada contra um tempo fixo de 40 tentativas.
>
> Um detalhe de honestidade científica: **eu fixei todas as regras antes** de olhar as bases de teste. E combinei antes quanto de perda eu aceitaria para chamar algo de "equivalente": **até 5 pontos percentuais**. Equivalente não é "igual" — é "comprovadamente não pior que 5 pontos".

*Transição:* "Primeira resposta."

---

### Slide 6 — Resultados: calibração e canais (2:00)

🔬 **[NOSSO]**
> **Pergunta um: aprender com os outros ajuda?** Na maior base, com 54 pessoas, sim. Com só 20 tentativas — uns três minutos — o sistema que aprende com os outros acertou **4 pontos a mais** do que o que só conhecia a pessoa. Isso confirma o que a literatura já dizia. Nas bases pequenas, com 9 pessoas, a tendência existe mas os números são incertos demais para afirmar.
>
> E o dado mais interessante: com essa ajuda, **40 tentativas — uns sete minutos — foram equivalentes à calibração completa**, que usa o dia inteiro de gravação. Menos da metade do tempo, sem perda além da margem.

> **Pergunta dois: e os eletrodos?** Aqui as duas moedas se encontram. Com a ajuda dos outros e os mesmos sete minutos, **8 eletrodos foram equivalentes aos 20** — diferença de menos de 1 ponto. Ou seja: a transferência paga a conta de tempo que tirar eletrodos ia cobrar.
>
> Com **3** eletrodos, a perda foi de uns 3 pontos, e aí eu já não consigo garantir equivalência — o resultado é **inconclusivo**. E sendo transparente: na base pequena de 9 pessoas, nenhuma redução se confirmou. Então a frase justa é: **8 eletrodos, sim, na base grande; 3, ainda não dá para dizer.**

*Transição:* "Duas boas notícias. Agora a terceira pergunta — e aqui a resposta foi não."

---

### Slide 7 — Resultados: critérios de parada (2:15) — *o coração da apresentação*

🔬 **[NOSSO]**
> **Pergunta três: o sistema sabe a hora de parar?** Eu testei três regras automáticas. Todas tentam detectar quando o sistema "parou de melhorar".
>
> Resultado: **nenhuma das três foi melhor do que simplesmente parar em 40 tentativas**, em nenhuma das três bases. E pior: o momento em que cada regra mandava parar **não tinha relação** com o melhor momento real de cada pessoa. Eu comparei com um "vidente" — um gabarito que sabe a resposta certa, que só existe na simulação — e a correlação foi praticamente **zero**.

> Um resultado negativo só vale se a gente entende **por quê**. E o porquê foi o achado de que eu mais gosto.
>
> Entre a 32ª e a 48ª tentativa, a melhora **real** do sistema a cada 4 tentativas foi de **0,2 ponto**, no máximo. Só que a **estimativa** que as regras usam para decidir — a validação cruzada — balançava de **3 a 8 pontos** no mesmo intervalo. O ruído era pelo menos **25 vezes maior** que o sinal.
>
> É como tentar **pesar um grão de arroz numa balança de caminhão.** O grão está lá, ele pesa alguma coisa — mas a balança não foi feita para enxergar isso.
>
> 📚 **[LITERATURA]** E isso conversa com um problema que a área de aprendizado de máquina já conhecia: com poucas amostras, as estimativas de acerto têm barras de erro enormes (Varoquaux, 2018). Com 40 tentativas, a incerteza é de uns 7,5 pontos — e as regras tentavam enxergar ganhos de 2.
>
> 🔬 **[NOSSO]** A conclusão prática: **com poucos dados da própria pessoa, não existe informação suficiente para decidir quando parar.** Um tempo fixo e curto, apoiado nos dados dos outros, é a opção mais robusta.

*Transição:* "Isso me deixou com uma pulga atrás da orelha. Se aprender com os outros ajuda tanto… quanto o usuário novo precisa calibrar, afinal?"

---

### Slide 8 — Pós-submissão: curvas (1:00) — *cortável*

> Por isso, **depois** de enviar o resumo ao CONINF, eu continuei analisando. *(Deixe claro que é análise posterior.)*
>
> 🔬 **[NOSSO]** Esse gráfico mostra o acerto conforme a calibração aumenta. A linha azul é o sistema que aprende com os outros: ela **já começa perto do teto**. E esse ponto verde aqui *(apontar)* é com **zero** tentativas — nenhuma calibração — e ele está na mesma altura de 40.

---

### Slide 9 — Pós-submissão: achados (1:15)

🔬 **[NOSSO]**
> Em números, com 8 eletrodos: **sem calibrar nada, 66,4%; com sete minutos de calibração, 65,9%.** Não encontrei evidência de que calibrar ajudou. A melhor calibração foi a que não aconteceu — com ressalvas, claro, é uma base e é um tipo de classificador.
>
> Também apertei o rigor: 8 eletrodos continuam equivalentes aos 20 mesmo com uma margem mais exigente, de 3 pontos.
>
> Mas tem um número que muda a história. **A média de acerto ficou entre 64 e 67%.** 📚 **[LITERATURA]** A área considera que é preciso uns **70%** para uma BCI servir para comunicação (Kübler, 2001). 🔬 **[NOSSO]** E **19 a 22 das 54 pessoas** não ficaram, de forma comprovada, acima do chute — o 50%, cara ou coroa. 📚 Isso tem nome na literatura: são usuários "não responsivos", e a própria base Lee2019 foi publicada estudando esse fenômeno.

*Transição:* "Então vamos voltar à pergunta do começo."

---

### Slide 10 — Conclusões (1:00) — *volta ao início*

> Eu comecei perguntando **quanto custa ouvir um cérebro.**
>
> Na moeda do **dinheiro**: dá para ouvir com **8 microfones** em vez de 20, sem perda comprovada, desde que o sistema aprenda com outras pessoas. Com 3, ainda não sabemos.
>
> Na moeda do **tempo**: sete minutos bastaram — e talvez nem isso. E tentar fazer o sistema decidir sozinho quando parar **não funciona** com tão poucos dados, porque o ruído engole o sinal.
>
> Mas o que essa pesquisa realmente me ensinou é que **o preço mais caro não era nem dinheiro nem tempo.** Era o sistema **funcionar** — para mais gente, e com acerto suficiente. Quase 4 em cada 10 pessoas não conseguiram controlar essa BCI. Economizar na touca não adianta se ela não funciona na cabeça de quem precisa.

---

### Slide 11 — Próximos passos (1:00)

> Por isso, o próximo passo mira nesse novo gargalo. O objetivo é uma BCI de **8 eletrodos** com pelo menos 70% de acerto e calibração de até 7 minutos. Em quatro frentes:
>
> **Um**, classificadores mais robustos — métodos que a literatura já propôs, como geometria Riemanniana e redes neurais leves, testados agora no cenário de 8 canais.
> **Dois**, triagem: descobrir **cedo** quem não vai responder à imaginação de movimento e oferecer outro caminho, como estímulos visuais.
> **Três**, uso contínuo sem acionamentos acidentais — menos de um falso alarme por minuto em repouso.
> **Quatro**, validar em outras bases e, um dia, em um equipamento real de baixo custo.

---

### Slides 12–13 — Referências / Obrigado (0:30)

> Agradeço ao IFF e, principalmente, aos grupos que **gravaram e publicaram esses dados de graça** — sem eles esta pesquisa simplesmente não existiria.
>
> Então, quanto custa ouvir um cérebro? Menos do que eu pensava em eletrodos e em minutos. A conta que ainda está em aberto é fazer ele ser ouvido **por todo mundo**. Obrigado!

---

## 3. Ajustes sugeridos nos slides

**Slide 3 (Visão geral do pipeline)** — é o que mais sugere coleta própria. Sugestões de texto:

| Hoje | Sugerido |
|---|---|
| Título "Visão Geral do Pipeline" | "Como fizemos — 100% no computador, sem coletar EEG" |
| "1. Dados Públicos (EEG) • 72 voluntários de 3 bases abertas" | "1. Gravações **de outros grupos** • 72 voluntários gravados e publicados por 3 equipes (BCI Competition IV e Lee2019)" |
| "Simulamos 20, 8 e 3 sensores" | "Montagens mais baratas simuladas **descartando** eletrodos da gravação (20 → 8 → 3)" |
| Rodapé "Origem: bases públicas da área" | Selo visual em cada bloco: 📚 **Literatura** (blocos 1 e 2) / 🔬 **Esta pesquisa** (bloco 3 e a simulação) |

**Slide 2 (Introdução)** — incluir no bloco JUSTIFICATIVA a troca de moedas, por exemplo:
"Menos eletrodos → equipamento mais barato e rápido de vestir, **mas** sinal mais pobre → tende a exigir calibração mais longa. Por isso estudamos os dois juntos."
Se quiser citar valores de equipamentos, confira preços atuais antes; o roteiro fala só em termos relativos.

**Slide 4 (Objetivos)** — texto reformulado, mesma estrutura (geral + 3 específicos):

- **Título:** Objetivos: três perguntas, uma puxando a outra
- **Objetivo geral:** Descobrir se dá para baratear uma BCI (menos eletrodos e menos tempo de calibração) sem perder desempenho, reanalisando gravações públicas de 72 pessoas.
- **Pergunta 01 · Aprender com os outros encurta a calibração?** *(moeda: tempo)*
  Replicar, com os nossos testes, um efeito já descrito na literatura: usar dados de outras pessoas (alinhamento euclidiano) com só 20, 40 e 80 tentativas.
  Selo: 📚 → 🔬 **Replicação**
- **Pergunta 02 · Dá para tirar eletrodos sem perder desempenho?** *(moeda: dinheiro)*
  Comparar 20, 8 e 3 eletrodos (C3, Cz, C4), já com a ajuda dos dados de outros usuários.
  Selo: 🔬 **Esta pesquisa**
- **Pergunta 03 · O sistema sabe sozinho a hora de parar?** *(moeda: tempo, no limite)*
  Testar 3 regras automáticas de parada, pessoa a pessoa, contra um tempo fixo de 40 tentativas (~7 min).
  Selo: 🔬 **Esta pesquisa · lacuna**
- **Rodapé:** Menos eletrodos → sinal mais pobre → mais calibração. Por isso as perguntas 02 e 03 dependem da resposta da 01.

**Slides 6–9** — usar os mesmos selos 📚/🔬 nos títulos ou cantos. Os slides 8 e 9 já marcam "pós-submissão", o que é ótimo.

**Ordem** — trocar slides 3 e 4.

---

## 4. Alertas de consistência (para não ser pego de surpresa)

Quem leu o resumo nos anais pode notar diferenças com os slides. Ambas estão corretas, mas medem coisas diferentes:

1. **8 e 3 canais.** O resumo compara *transferência completa em 8/3 canais × transferência completa na montagem completa* (Lee: −0,8 equiv.; −2,9 equiv.; 2a: −2,2 equiv.). O slide 6 compara *transferência com 40 tentativas em 8/3 canais × calibração intra completa com todos os canais* — uma referência única e mais exigente (Lee: −0,6 equiv.; −3,1 inconclusivo; 2a: −7,3 e −12,3). Resposta pronta: *"No slide eu recalculei tudo contra uma referência única e mais exigente, por isso o 3 canais passou de equivalente para inconclusivo. Preferi mostrar a versão mais conservadora."*
2. **Usuários perto do acaso.** Resumo: 17 a 21 de 54 (limiar 58%, sobre as várias configurações). Slide 9: 19 a 22 de 54 (≥ 59/100 acertos, transferência completa por montagem). Resposta: *"São recortes diferentes das mesmas análises; a faixa fica em torno de 1 em cada 3 pessoas."*
3. **Na fala**, diga "quase 4 em cada 10" ou "cerca de um terço" — os dois são defensáveis (19/54 ≈ 35%, 22/54 ≈ 41%).

---

## 5. Perguntas prováveis da banca — respostas curtas

- **"Vocês coletaram os dados?"** — Não. São três bases públicas; o trabalho é reanálise computacional simulando a chegada de usuários novos.
- **"Por que não testar com pessoas reais?"** — Primeiro dá para responder a pergunta com 72 pessoas já gravadas, sem custo e de forma reproduzível. A validação com EEG real de baixo custo é um dos próximos passos.
- **"Zero tentativas igual a 40 quer dizer que não precisa calibrar?"** — No Lee2019, com esse classificador, não achei evidência de ganho. Mas na base 2a, calibrar 40 tentativas ajudou com 22 e 8 canais (+6,6 e +4,6 pontos). Então depende da base; não é regra geral.
- **"O que é equivalência / TOST?"** — Definimos antes a maior perda aceitável (5 pontos). Equivalente = os dados mostram que a diferença está, com 90% de confiança, dentro dessa margem.
- **"Resultado negativo vale?"** — Vale e economiza o tempo de quem viria depois: mostramos não só *que* as regras falham, mas *por quê* (ruído ≈ 25× maior que o sinal).
- **"O que é transferência / alinhamento euclidiano?"** — Antes de juntar dados de pessoas diferentes, o método "recentraliza" os sinais de cada uma para ficarem comparáveis — como afinar os instrumentos antes da orquestra tocar junto. Método de He e Wu (2020), não criado por mim.
- **"Por que esses 8 eletrodos?"** — Ficam sobre a região motora das mãos (C3, C4 e vizinhos), onde o efeito da imaginação aparece.
- **"Por que a acurácia é baixa?"** — Parte é o classificador clássico, parte é a dificuldade real de alguns usuários (não responsivos). É exatamente o foco dos próximos passos.

---

## 6. Dicas de ensaio

- Cronometre o ensaio. A fala acima tem ~1.900 palavras: em ritmo calmo (~130 palavras/min) fecha em ~14:45.
- Decore **só** três frases: a abertura ("quanto custa ouvir um cérebro?"), a da balança de caminhão e o fechamento. O resto pode ser de memória livre.
- O humor está no tom, não em piadas: "abdominal mental", "balança de caminhão", "a melhor calibração foi a que não aconteceu". Diga com cara séria e siga em frente.
- No slide 7, **desacelere**. É o resultado mais original; deixe a analogia respirar um segundo.
- Ao dizer números, arredonde na fala ("uns 4 pontos", "sete minutos") e deixe a precisão no slide.
