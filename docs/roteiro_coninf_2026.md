# Roteiro curto — CONINF 2026 (~10 minutos)

**Trabalho #3371 — Calibração curta em BCIs de imagética motora**
Deck: `Apresentacao_CONINF_2026_BCI (objetivos revisados)`. O slide "Atualização Pós-Submissão: Curvas" está **oculto** (não aparece ao apresentar). Restam 11 slides.

> Versão enxuta para pouco tempo de preparo. A versão completa (15 min, com banca e alertas detalhados) está no histórico do git deste arquivo.
>
> **Os tópicos de cada slide também estão nas anotações do apresentador.** Abra o deck em *Apresentar → Visualização do apresentador*: as anotações aparecem só na sua tela, não no telão.

## Antes de ensaiar: só 3 coisas para decorar

1. **Abertura:** "Quanto custa ouvir um cérebro?"
2. **Slide "Pergunta 3":** "É como pesar um grão de arroz numa balança de caminhão."
3. **Fechamento:** "Menos do que eu pensava em eletrodos e em minutos. A conta em aberto é fazer ele ser ouvido por todo mundo."

O resto é falar em cima do que está escrito no slide. Regra de ouro: **verde = literatura, azul/🔬 = nosso.**

## Tempo

| Slide | Tempo | Acumulado |
|---|---|---|
| Título | 0:30 | 0:30 |
| Introdução | 1:15 | 1:45 |
| Objetivos | 0:30 | 2:15 |
| Como fizemos | 1:00 | 3:15 |
| Perguntas 1 e 2 · Tempo e Dinheiro | 1:30 | 4:45 |
| Pergunta 3 · Tempo: quando parar? | 2:00 | 6:45 |
| Depois do resumo: o preço que falta | 1:00 | 7:45 |
| Conclusões | 1:00 | 8:45 |
| Próximos Passos | 0:30 | 9:15 |
| Referências → Obrigado | 0:15 | 9:30 |

Sobram ~5 min: isso vira folga para nervosismo e perguntas.

---

## Fala

### Título (0:30)
> Boa tarde, sou o Breno, do IFF Bom Jesus. Quero começar com uma pergunta: **quanto custa ouvir um cérebro?** Ou seja: quanto custa transformar o que uma pessoa pensa em comando para o computador.

### Introdução (1:15)
> Isso é uma interface cérebro-computador, uma BCI. A pessoa **imagina** mexer a mão esquerda ou a direita, e eletrodos na cabeça captam a mudança no EEG. É estudada para pessoas com ELA ou AVC.
>
> O preço se paga em **duas moedas**. **Dinheiro:** cada eletrodo encarece o equipamento. **Tempo:** cada usuário novo precisa calibrar por vários minutos. E elas brigam: tirar eletrodos deixa o sistema mais "surdo", e aí ele precisa de mais calibração. Por isso estudei as duas juntas.
>
> A área já sabia usar dados de **outras pessoas** para encurtar a calibração. O que faltava era testar se o sistema sabe **sozinho a hora de parar**.

### Objetivos (0:30)
> Três perguntas: **um**, dados de outras pessoas encurtam a calibração? **Dois**, dá para tirar eletrodos? **Três**, o sistema sabe a hora de parar?

### Como fizemos (1:00)
> Importante: **eu não coletei EEG.** Os blocos verdes são da literatura: gravações públicas de 72 pessoas, em dois dias cada, e um classificador clássico. O bloco azul é meu: um **simulador** que reencena a chegada de cada pessoa — o dia 1 calibra, o dia 2 testa — e descarta eletrodos para simular equipamentos mais baratos: 20, 8 e 3.

### Perguntas 1 e 2 · Tempo e Dinheiro (1:30)
> **Pergunta um:** sim. Na base grande, de 54 pessoas, aprender com os outros deu **4 pontos a mais** com só 20 tentativas. E com **40 tentativas, uns sete minutos**, foi equivalente à calibração completa.
>
> **Pergunta dois:** com essa ajuda, **8 eletrodos foram equivalentes aos 20**. Com **3**, o resultado foi **inconclusivo**. E nas bases pequenas, de 9 pessoas, nada se confirmou.

### Pergunta 3 · Tempo: quando parar? (2:00) — *desacelere*
> **Pergunta três:** não. **Nenhuma regra automática foi melhor do que parar em 40 tentativas**, e o ponto em que elas paravam não tinha relação com o melhor ponto de cada pessoa.
>
> O porquê: a melhora real a cada 4 tentativas era de **0,2 ponto**, mas a estimativa que as regras usam balançava de **3 a 8 pontos**. O ruído era **25 vezes maior** que o sinal. **É como pesar um grão de arroz numa balança de caminhão.**
>
> Conclusão: com poucos dados da pessoa, não dá para decidir quando parar. Um tempo fixo curto é mais seguro.

### Depois do resumo: o preço que falta (1:00)
> Depois do resumo, analisei mais. Com 8 eletrodos, **sem calibrar nada deu 66,4%; com sete minutos, 65,9%**. Calibrar não ajudou.
>
> Mas o problema maior é outro: a média ficou em **64 a 67%**, e a área considera **70%** o mínimo para comunicação. E **cerca de 4 em cada 10 pessoas** ficaram perto do chute.

### Conclusões (1:00)
> Então, quanto custa ouvir um cérebro? **Dinheiro:** dá para usar 8 eletrodos em vez de 20. **Tempo:** sete minutos bastaram, e regras automáticas de parada não funcionam com tão poucos dados. Mas **o preço que falta** é fazer a BCI **funcionar para todo mundo**.

### Próximos Passos (0:30)
> O próximo passo mira nisso: classificadores mais robustos, identificar cedo quem não responde e testar em equipamento real de 8 eletrodos.

### Referências → Obrigado (0:15)
> *(Passe direto pelas referências.)* Obrigado ao IFF e aos grupos que publicaram os dados. Quanto custa ouvir um cérebro? **Menos do que eu pensava em eletrodos e em minutos. A conta em aberto é fazer ele ser ouvido por todo mundo.** Obrigado!

---

## Cola para perguntas (só o essencial)

- **"Vocês coletaram os dados?"** — Não, são três bases públicas. É uma reanálise no computador.
- **"O que é equivalente?"** — Definimos antes a perda máxima aceitável, 5 pontos, e testamos se a diferença cabe nela (teste TOST).
- **"Zero tentativas igual a 40 quer dizer que não precisa calibrar?"** — Na base grande, com esse classificador, sim. Na base 2a, calibrar ajudou. Não é regra geral.
- **"Os números diferem do resumo."** — No slide recalculei contra uma referência única e mais exigente. Por isso 3 canais passou de equivalente para inconclusivo.
- **Qualquer outra coisa:** "Boa pergunta. Não testei isso, mas está entre os próximos passos."
