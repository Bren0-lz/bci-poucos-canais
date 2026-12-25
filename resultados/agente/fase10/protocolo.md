# Fase 10: protocolo (encurtar a calibração em pacientes)

Enviado **antes** de baixar qualquer EEG das bases novas. O Breno pediu a fase em 25/12/2026.

## Pergunta

Quantas tentativas de calibração bastam para um paciente usar o sistema em outros dias? E quando vale usar dados de outros pacientes?

## Bases novas

| | **ReHand-BCI** | **Sexto dedo** |
|---|---|---|
| Fonte | Figshare [32319159](https://doi.org/10.6084/m9.figshare.32319159), versão 2 | Figshare [30509165](https://doi.org/10.6084/m9.figshare.30509165), versão 11; [artigo](https://doi.org/10.1038/s41597-026-07787-y) |
| Pessoas | 19 pacientes depois do AVC | 24 pacientes depois do AVC |
| Calibração | sessão 0, sem robô | antes do tratamento |
| Teste | até 30 sessões, em 6 semanas | 2 semanas depois e 1 mês após o tratamento (5 pessoas não têm a última) |
| Tentativa | 4 s de repouso, depois 5 s imaginando fechar a mão afetada | 7 s de repouso, 1 s de aviso, 6 s imaginando a mão afetada ou um "sexto dedo" |
| Por sessão | 80 tentativas, em geral | 80 tentativas |

- Já li: artigos ou descrições, listas de arquivos, planilhas de pacientes e código dos autores. **Nenhum EEG.**
- A licença não aparece no cadastro lido. Uso só para análise, sem redistribuir.
- As pessoas do sexto dedo são do mesmo hospital do Liu2025. Não dá para excluir que alguém esteja nas duas bases.

## Limite importante: o repouso vem sempre antes

Nas duas bases, cada tentativa começa pelo repouso e termina na imaginação. O classificador pode aprender a ordem, a tela ou o cansaço, e não só a imaginação. No ReHand, o robô também mexe a mão durante a tarefa.

Por isso, **esta fase não mede se o sistema detecta imagética.** Ela compara calibrações entre si, nas mesmas tentativas de teste. O viés é comum às duas pontas da comparação, mas pode não se anular por completo.

## A regra, escolhida só com o Liu2025 (já usado)

Calibração com as primeiras tentativas da primeira avaliação, teste nas duas seguintes, 21 pessoas (`ajuste.txt`):

| Exemplos de calibração | peso 1 | peso 4 | peso 16 | só a própria pessoa |
|---|---|---|---|---|
| 0 | 63,1 | | | |
| 10 | 62,4 | **64,9** | 62,4 | 59,4 |
| 20 | 63,1 | 64,1 | **64,1** | 63,3 |
| 40 | 63,0 | 64,4 | **65,9** | 64,1 |
| 60 | 63,2 | 63,4 | 65,1 | **66,3** |
| 80 | 62,9 | 63,0 | 65,0 | **66,8** |

**Regra: a maior média de cada linha.** Peso em pessoas-fonte: com peso 4, a pessoa conta como 4 dos outros.

**Exemplo** é um período de repouso ou de imaginação, metade de cada. No Liu2025, cada tentativa dá um exemplo; nas bases novas, dá dois. Assim, 80 exemplos são 40 tentativas novas, cerca de 11 a 13 minutos; 40 são cerca de 6; 10 são 5 tentativas, perto de 1,5 minuto.

## Testes principais

Unidade: pessoa, **43 no total**. Medida: acerto por exemplo, média das sessões de teste. Wilcoxon bilateral, Holm para três.

| | Teste | Passa se |
|---|---|---|
| **T1** | 10 exemplos: com os outros (peso 4) − só a própria pessoa | diferença positiva e p de Holm < 0,05 |
| **T2** | 80 exemplos: só a própria pessoa − peso 1. Repete, com outras pessoas, o T2 da Fase 9 | diferença positiva e p de Holm < 0,05 |
| **T3** | 40 exemplos (peso 16) − 80 exemplos: **não perder mais de 3 pontos** | diferença + 3 positiva e p de Holm < 0,05 |

**Poder (80%):** efeito de 0,52 desvio-padrão no pior caso. Com os desvios do Liu2025: 5,5 pontos no T1 e 2,7 no T2. O T3 teria 84% de chance de passar se a perda real for a do ajuste (0,85). A margem de 3 pontos é uma escolha minha; não vem da literatura.

Se uma base e a outra discordarem, o resultado conjunto é relatado com essa ressalva.

## Método

- **Igual ao da Fase 9:** 7 canais motores, 8–30 Hz, filtro só de ida, janelas de 2 s, CSP + LDA com potência absoluta, alinhamento atualizado durante a sessão com peso inicial de 10 janelas. Taxas originais de 256 e 250 Hz.
- **Janelas:** repouso a partir de 0,5 s no ReHand e de 3 s no sexto dedo; imaginação a partir de 1 s. Treino em 2 janelas (0 e 0,5 s depois desse ponto); decisão pela média de 3 (0; 0,25; 0,5).
- **Espelho:** quando a mão afetada é a esquerda, os canais são trocados de lado. É uma escolha nova, não testada antes, igual em todas as comparações.
- **Fontes:** a sessão de calibração das outras pessoas da mesma base.
- **As 20 primeiras tentativas de cada sessão nunca são pontuadas.** Elas só ajustam o alinhamento, sem rótulos.
- **Exemplo inválido:** valor não finito ou canal parado, de 2 s antes até o fim das janelas. Sessão com mais de 20% de inválidos sai. As marcas de artefato dos autores não são usadas.

## Integridade, antes de pontuar

1. **Cópias** entre todas as gravações de cada base, em 8–30 Hz, limite 0,9. As pessoas envolvidas saem. Se forem mais de duas, **paro**.
2. **Rótulos embaralhados** no treino, 5 sorteios. Se a média se afastar mais de 3 pontos de 50%, **paro**.

## Secundários: descritivos, sem correção, lista fechada

1. A curva completa: 0, 10, 20, 40, 80 e 160 exemplos, com os quatro pesos, por base.
2. 10 exemplos pela regra − nenhum.
3. Alinhamento atualizado − fixo.
4. **ReHand: o acerto da calibração inicial cai ao longo das 6 semanas?** Por semana e pela inclinação de cada pessoa.
5. ReHand, grupo em que o robô agia ao acaso: imaginação reconhecida com o robô ligado x desligado aos 5 s. Mede quanto o robô atrapalha a leitura.
6. Sexto dedo, controle do tempo: o classificador distingue o começo do fim do repouso? Se sim, a simples passagem do tempo já ajuda.

## Ordem

Protocolo, código e testes sintéticos → download → integridade → congelamento → uma pontuação → conferência por código separado.

## Emenda 1, depois do download e antes de qualquer acerto

Só questões de leitura do sexto dedo:

- **Pessoa 15, segunda gravação do acompanhamento:** tem só 5 marcas de repouso e nenhuma de imaginação. Sai a gravação; as outras três ficam.
- O leitor padrão não abre os cabeçalhos, por causa de caracteres no caminho gravado. Troquei por uma leitura direta dos campos necessários.
- A imaginação começa 8,55 s depois do repouso, e não 8 s, como diz o artigo. As janelas usam as marcas do arquivo, então nada muda.

## Emenda 2, depois da primeira verificação de integridade e antes de qualquer acerto

**A regra de parada disparou:** cópias envolvendo três pessoas do sexto dedo, e o limite era duas. O registro está em `integridade_1.txt`. O que a investigação mostrou, sem calcular nenhum acerto:

- **Pessoas 21 e 22:** a primeira avaliação é a mesma gravação, nas quatro partes. A idade delas na planilha é diferente.
- **Pessoa 2:** a segunda e a terceira avaliações são a mesma gravação.
- **O problema está delimitado.** Pelos códigos de verificação do depósito, são 8 dos 268 arquivos originais, só esses. Entre as demais gravações, a maior correlação é 0,12. No ReHand, nenhuma cópia em 2.372 gravações.

**Decisão: as três saem, como a regra já mandava, e a fase continua com 40 pessoas** (19 do ReHand e 21 do sexto dedo). **Isto afrouxa a parte da regra que mandava parar.** O limite de duas existia para o caso de cópias espalhadas e sem explicação, e aqui dá para listar todas. Quem não aceitar a mudança pode ler só o ReHand, que é relatado à parte em cada teste.

Com 40 pessoas, detecta-se um efeito de 0,54 desvio-padrão no pior caso, e o T3 teria 81% de chance de passar.
