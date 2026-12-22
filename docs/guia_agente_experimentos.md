# Guia do agente de experimentos

Documento de partida para um agente que vai rodar testes neste projeto de forma autônoma. Reúne o que já se sabe, o que testar, em que ordem e quando parar. Escrito em 22/12/2026; nenhum dos experimentos abaixo foi executado ainda.

**Leia tudo antes de rodar qualquer coisa.** Em caso de conflito, a instrução direta do Breno vale mais que este guia.

---

## 1. Missão

**Objetivo do projeto:** uma BCI de imagética motora (mão esquerda × direita) com **8 eletrodos**, **até 40 tentativas de calibração** (cerca de 7 min) e **pelo menos 70% de acerto médio em outro dia**.

**Situação atual:** 65,9% no Lee2019 (54 pessoas, 8 canais, 40 tentativas). Faltam cerca de 4 pontos.

**Pergunta central:** o que ainda segura o acerto entre dias, e quanto dá para recuperar sem pedir mais calibração ao usuário?

**Produto esperado:** resultados reproduzíveis, positivos ou negativos, com tamanho de efeito e intervalo de confiança. Um "não funciona" bem demonstrado é uma entrega válida. Aumentar o número a qualquer custo não é o objetivo.

---

## 2. O que já se sabe

### 2.1 Resultados do projeto

Acurácia média (%) no segundo dia, com calibração em ordem cronológica. `transf` usa dados de outras pessoas; `intra` usa só os da própria pessoa. Fonte: `resultados/cron_*_compacto.csv`.

| Base | Canais | intra 40 | transf 20 | transf 40 | transf completa | intra completa |
|---|---|---|---|---|---|---|
| Lee2019 (n=54) | 20 | 63,6 | 66,1 | 66,8 | 67,1 | 66,5 |
| **Lee2019 (n=54)** | **8** | 64,0 | 65,4 | **65,9** | 66,3 | 66,0 |
| Lee2019 (n=54) | 3 | 62,7 | 63,1 | 63,5 | 64,2 | 64,4 |
| BCI IV 2a (n=9) | 22 | 72,7 | 71,4 | 73,8 | 75,9 | 79,1 |
| BCI IV 2a (n=9) | 8 | 72,3 | 71,5 | 71,8 | 73,7 | 75,5 |
| BCI IV 2a (n=9) | 3 | 67,9 | 68,1 | 66,8 | 67,7 | 69,6 |
| BCI IV 2b (n=9) | 3 | 69,4 | 73,2 | 74,2 | 73,6 | 71,5 |

Conclusões que podem ser tratadas como ponto de partida:

1. **A curva de calibração é quase plana no Lee2019.** Com 8 canais: 66,4% com zero tentativas, 65,9% com 40 e 66,3% com a sessão completa. O valor de zero foi informado pelo Breno, e **o CSV dele não está no repositório** (ver Fase 0). Na 2a, calibrar ajudou; não generalize.
2. **8 canais equivalem a 20** no Lee2019 com transferência (−0,8 ponto; TOST ±5).
3. **3 canais perdem** 2,9 pontos no Lee2019 (IC95 de −4,7 a −1,1) e 8,3 na 2a.
4. **Nenhum dos três critérios automáticos de parada venceu o tempo fixo de 40 tentativas.** O sinal que eles usam oscila de 3 a 8 pontos por passo, contra um ganho real de cerca de 0,2 ponto. Assunto encerrado: **não crie novos critérios de parada**.
5. **O gargalo é por pessoa.** Com 8 canais, `transf` e 40 tentativas no Lee2019, 22 de 54 ficam em até 58% (o limite do acaso para 100 tentativas) e só 19 chegam a 70%.

### 2.2 A lacuna encontrada no código

Em `experimento_eamc_v3.py`, função `trajetoria()`, o alinhamento euclidiano (EA) do usuário novo usa a média `R` da **calibração no dia 1** e aplica a mesma `R` aos dados do **dia 2**:

```python
R = Ccal.mean(0)
Ccal, CE_ = alinhar(Ccal, R), alinhar(CE, R)
```

Já as pessoas-fonte são alinhadas **por sessão**, cada uma com a própria média (função `rodar()`). Portanto, a mudança do sinal entre o dia 1 e o dia 2 do usuário não é corrigida.

Isso não é um erro: é a escolha conservadora, que não usa nada do dia 2. Mas `R` não precisa de rótulos, então pode ser atualizada durante o uso, só com o passado. **Essa é a primeira hipótese a testar: é a mais barata e ataca diretamente o problema.**

### 2.3 O que outros projetos mostraram

Números dos próprios autores, exceto onde indicado. Servem para gerar hipóteses, **não** como resultado deste projeto. "Lido em parte" quer dizer que só README e trechos do código foram vistos.

| Projeto | O que interessa | Licença | Verificação |
|---|---|---|---|
| [ECE590-MI-BCI](https://github.com/tacticalECHO/ECE590-MI-BCI) | Lee2019, 54 pessoas. Entre pessoas: EEGNet 72,2% × CSP+LDA 64,7%. **Entre sessões da mesma pessoa: EEGNet 59,9% × CSP+LDA 61,7%.** ICA não ajudou. A semente de treino sozinha muda até 1,8 ponto. | **sem licença** | curva de calibração recalculada do CSV |
| [eegmmidb-csp-baseline](https://github.com/ramzm-pixel/eegmmidb-csp-baseline) | Método quase igual em 105 pessoas: 68,4% sem calibração com EA; 60,0% sem alinhamento. | MIT | recalculado do CSV |
| [eegdrift](https://github.com/EsmeAbha/eegdrift) | Alinhamento causal sem rótulos: +1,9 ponto na 2a com 4 classes, 9 de 9 pessoas. **Piora quando a memória é menor ou igual ao bloco de tentativas da mesma classe.** | MIT | lido em parte |
| [mi-bci-failure-diagnosis](https://github.com/Larryzpl123/mi-bci-failure-diagnosis) | Separa três falhas: decodificador, transferência entre dias e ausência de sinal utilizável. Inclui o Lee2019. | MIT | lido em parte |
| [wbcic-shu](https://github.com/jumping158/wbcic-shu-motor-imagery-eeg) | 51 pessoas, 3 dias. Entre dias: 52,6% direto, 57,2% adaptado. FBCSP 60,9% × CSP 59,0%. | MIT | recalculado do CSV |
| [bci-cross-session-recalibration](https://github.com/x9-y/bci-cross-session-recalibration) | Compara EA, Riemann e CORAL entre sessões. Usa a sessão de teste inteira: é teto, não uso ao vivo. | MIT | lido em parte |
| [brainfold](https://github.com/Drew-Wagner/brainfold) | Treina muitas EEGNet/ATCNet em paralelo na GPU; receita para o Lee2019. | MIT | lido em parte |
| [DeepTransferEEG](https://github.com/sylyoung/DeepTransferEEG) | Transferência com redes; T-TIME adapta ao vivo sem rótulos. | MIT | lido em parte |
| [realtime-mi-bci](https://github.com/josecarita/realtime-mi-bci) | 75 a 90 falsos comandos por minuto em repouso: o tamanho do problema do estado neutro. | **sem licença** | lido em parte |

Bibliotecas já usadas pelo projeto que cobrem boa parte do plano: [MOABB](https://github.com/NeuroTechX/moabb) e [pyRiemann](https://github.com/pyRiemann/pyRiemann) (ambas BSD).

**Leitura conjunta:** a mudança entre dias aparece como problema em quatro desses projetos. Redes parecem render ao treinar com muitas pessoas, não ao treinar com uma só. Os 72,2% do ECE590 **não são comparáveis** aos 65,9% daqui: protocolo, divisão dos dados e conjunto de canais são diferentes.

---

## 3. Regras invioláveis

### 3.1 Ciência

1. **Declare antes de rodar.** Cada fase começa com um commit do arquivo `resultados/agente/faseN/protocolo.md`: hipótese, variantes, parâmetros, métrica principal, teste e regra de decisão. Só depois vêm os resultados.
2. **Causalidade.** Para decidir a tentativa `t` do dia 2, só entram dados do dia 2 até `t`, sem rótulos. Tudo que usa a sessão inteira chama-se **teto não causal** e nunca é o resultado principal.
3. **Rótulos do dia 2 servem só para pontuar.** Nunca para treinar, alinhar, escolher hiperparâmetro, canal, banda ou pessoa.
4. **A unidade estatística é a pessoa**, não a tentativa, a semente ou a dobra.
5. **O Lee2019 é base de desenvolvimento.** Ele já foi visto muitas vezes. Ganho nele é candidato; confirmação só na Fase 5, em base intocada.
6. **Relate tudo o que rodou**, inclusive o que piorou. Não exclua pessoas pelo desempenho.
7. **Não afirme novidade** sem busca na literatura. O alinhamento causal já existe; o que este projeto pode acrescentar é o regime de poucos canais, calibração curta e 54 pessoas.

### 3.2 Repositório e terceiros

1. Trabalhe em branch próprio. **Não** faça push em `main`, não abra pull request, não comente em issues e não contate ninguém sem pedido do Breno.
2. **Não altere** `resultados/cron_*`, `docs/resumo_coninf_2026.pdf` nem o comportamento padrão de `experimento_eamc_v3.py`. Código novo vai em `experimentos/`; saídas, em `resultados/agente/`.
3. **O repositório é público.** Nada de EEG bruto, `.npz`, credenciais, e-mail ou caminhos pessoais.
4. **Sem licença = ler e citar, nunca copiar código.** MIT, BSD e Apache: reutilize com atribuição e aviso de licença. GPL: não incorpore, pois este projeto é "todos os direitos reservados".
5. Leia o código de terceiros antes de executá-lo e fixe o commit usado.
6. Nada de hardware, estímulo ou teste em pessoas. O escopo é análise de dados públicos.
7. Não contrate GPU, armazenamento ou serviço pago.

---

## 4. Preparação

### 4.1 Dados

| Base | Uso | Como obter | Atenção |
|---|---|---|---|
| Lee2019 (covariâncias) | Fases 0 a 3 | **Preferível:** o Breno copia do Drive a pasta `eamc_lee2019` (54 arquivos `sujeito_XX.npz`) para fora do repositório | contém só a banda 8–30 Hz |
| Lee2019 (bruto) | Fase 4, ou se não houver cache | MOABB, `s3.ap-northeast-1.wasabisys.com` | cerca de 61 GB no total; processe uma pessoa por vez |
| BCI IV 2a e 2b | checagens | MOABB, `lampx.tugraz.at` | só 9 pessoas cada |
| WBCIC-SHU (`Yang2025`) | **Fase 5 apenas** | MOABB, `ndownloader.figshare.com` | zip único de 65,6 GB |

No ambiente em nuvem em que este guia foi escrito, wasabisys e lampx estavam **bloqueados** pela rede, assim como `plus.figshare.com` (`ndownloader.figshare.com` não foi testado). A máquina tinha 4 núcleos, 15 GB de RAM, cerca de 60 GB livres e **nenhuma GPU**: o zip da Fase 5 não cabe ali. Se faltar acesso, peça a liberação do host ou o cache ao Breno. **Nunca substitua dados ausentes por sintéticos nos resultados.**

Para recriar o cache, uma pessoa por vez e com retomada automática:

```bash
python experimento_eamc_v3.py lee-baixar /caminho/fora/do/repo/eamc_lee2019
```

### 4.2 Detalhes do código que causam erro

- `experimento_eamc_v3.py` lê `sys.argv` ao ser importado. Defina-o antes do `import`, por exemplo `sys.argv = ["x", "lee", CACHE, "--ordem=cron"]`.
- O padrão é ordem **aleatória**. Os resultados principais usam `--ordem=cron`.
- `rodar()` reaproveita CSVs de `progresso_cron/` dentro do cache. Use uma pasta nova ao mudar o método, ou lerá resultados antigos.
- O cache tem as chaves `C_{T|E}_{20_canais|8_canais|3_canais}` e `y_{T|E}`; `T` é o dia 1, `E` é o dia 2; `1` é mão direita.
- **Ordem do dia 2:** métodos causais dependem de ordem cronológica. O cache do Lee2019 preserva a ordem entregue pelo MOABB, o que parece correto, mas não foi verificado. Confira pelos tempos dos eventos em ao menos 3 pessoas quando houver acesso ao bruto; até lá, registre como suposição.
- `tmin` e `tmax` do MOABB contam a partir do início do intervalo da base, não da pista.
- Fixe as versões em `resultados/agente/ambiente.txt` (`pip freeze`). O MOABB 1.7.2 exige Python 3.11 ou mais novo.

### 4.3 Organização

```text
experimentos/              código novo, um script por fase
  comum.py                 carga, métricas e estatística compartilhadas
  testes/                  testes de causalidade, vazamento e sanidade
resultados/agente/
  DIARIO.md                registro cronológico (modelo na seção 8)
  ambiente.txt
  faseN/
    protocolo.md           commit ANTES dos resultados
    por_pessoa.csv         método, canais, n_calib, semente, sujeito, acc
    resumo.md
```

### 4.4 Estatística padrão

- **Métrica principal:** acurácia por pessoa no dia 2, com 8 canais e 40 tentativas.
- **Relatar sempre:** diferença pareada média, IC95 por t pareado, Wilcoxon, quantas pessoas melhoram e pioram, mediana, quantas chegam a 70% e quantas ficam em até 58%.
- **Correção de Holm** dentro de cada fase, sobre todas as comparações declaradas. Reaproveite `holm`, `ic`, `wil` e `tost` de `analise_estatistica.py`.
- **Ganho mínimo relevante: 2 pontos.**
- **Equivalência:** use TOST. "p > 0,05" não prova igualdade. Margem de ±5 para comparar com o que já foi publicado; relate também ±2.
- **Poder:** com 54 pessoas e desvio das diferenças de 4 a 8 pontos (faixa vista nos dados atuais), o menor efeito detectável com 80% de poder fica entre 1,5 e 3 pontos. Com 9 pessoas, a 2a e a 2b servem só de checagem.
- **Métodos com sorteio:** ao menos 3 sementes, com média por pessoa antes do teste.

**Classificação de cada comparação:**

| Rótulo | Critério |
|---|---|
| **Candidato** | ganho médio ≥ 2 pontos e p de Holm < 0,05 |
| **Ganho pequeno** | p de Holm < 0,05, mas menos de 2 pontos |
| **Sem ganho relevante** | IC95 inteiro abaixo de +2 pontos, sem p de Holm < 0,05 a favor |
| **Inconclusivo** | nenhum dos anteriores |
| **Prejudica** | IC95 inteiro abaixo de zero |

---

## 5. Plano de experimentos

Siga a ordem. As Fases 1 a 3 usam só as covariâncias em cache, rodam em CPU e devem ser leves.

### Fase 0: reproduzir a linha de base (obrigatória)

1. Rode o experimento atual no Lee2019 com `--ordem=cron`, em pasta separada, e compare com `resultados/cron_lee_compacto.csv`, pessoa a pessoa.
2. Refaça o ponto de **zero tentativas**. A função `rodar_zero()` já existe no branch `dev/affectionate-hypatia-vq056v` (commit `cf3f092`); reaproveite-a sem fazer merge. Ela usa como referência a média das outras pessoas.
3. Crie os testes de sanidade: rótulos embaralhados na calibração **e nas fontes** dão cerca de 50%; alterar o futuro não muda previsões passadas; a pessoa-alvo nunca aparece entre as fontes.

**Passa se:** a média com 8 canais e 40 tentativas ficar a até 0,5 ponto de 65,9%. **Se não passar, pare**, descubra a causa (versões, ordem, cache) e avise. Nada depois disso tem valor sem essa etapa.

### Fase 1: realinhamento causal no dia 2 (prioridade máxima)

**H1.** Atualizar `R` durante o dia 2, sem rótulos, supera a `R` fixa do dia 1.
**H2.** O mesmo recurso melhora o cenário de zero calibração.

O modelo treinado não muda; só muda a matriz que alinha as tentativas do dia 2.

| Variante | Como funciona | Papel |
|---|---|---|
| `fixo` | `R` do dia 1 | linha de base |
| **`cumulativo`** | média que começa em `R` do dia 1, com peso `n0 = 40`, e incorpora cada tentativa nova | **principal (H1)** |
| `ewma64` | média exponencial com memória de 64 tentativas | sensibilidade |
| `cumulativo_n10` | igual ao principal, com `n0 = 10` | sensibilidade |
| `riemann` | `cumulativo` com atualização pela geodésica Riemanniana | sensibilidade |
| `zero_fixo` / `zero_cumulativo` | referência inicial das outras pessoas; `n0 = 10` | **H2** |
| `teto` | média do dia 2 inteiro | **não causal**, só diagnóstico |

```python
def referencias_causais(CE, R0, n0=40.0, memoria=None):
    """R_t de cada tentativa do dia 2: só o passado e a tentativa atual, sem rótulos."""
    R, saida = R0.copy(), np.empty_like(CE)
    for t, C in enumerate(CE):
        a = 1.0 / (n0 + t + 1) if memoria is None else 1.0 - np.exp(-1.0 / memoria)
        R = (1 - a) * R + a * C
        saida[t] = R
    return saida

def alinhar_causal(CE, Rs):
    return np.stack([alinhar(C[None], R)[0] for C, R in zip(CE, Rs)])
```

O trecho foi testado **só em dados sintéticos** (causalidade e média final corretas). Isso não diz nada sobre ganho em EEG real.

Protocolo:

- Comparações da família de Holm: H1 com 8 canais e 40 tentativas; H2 com 8 canais. As demais (20 e 3 canais; 20 e 80 tentativas; variantes) são exploratórias e devem ser rotuladas assim.
- Meça o maior bloco seguido de tentativas da mesma classe no dia 2. Memórias curtas perto desse tamanho tendem a apagar o sinal da classe.
- Mostre o acerto por quartos do dia 2: se a ideia funciona, o ganho deve crescer ao longo da sessão.
- Cheque a direção do efeito na 2a e na 2b, sem teste de significância.

**Leitura do resultado:**

- `cumulativo` ganha: vira a nova linha de base das fases seguintes.
- Só o `teto` ganha: a mudança entre dias existe, mas adaptar ao vivo é lento demais. Investigue o começo da sessão.
- Nem o `teto` ganha: o deslocamento da média **não** é o gargalo. É um achado importante; siga para a Fase 3 antes da 2.

### Fase 2: classificadores Riemannianos

**H3.** Trocar CSP+LDA por *tangent space* + regressão logística melhora o acerto com 8 canais e 40 tentativas.

- Principal: *tangent space* + regressão logística com regularização fixa e declarada, sobre os mesmos dados alinhados.
- Secundários: MDM; RPA (centralizar, escalar e rotacionar; a rotação só usa rótulos do dia 1).
- Compare sempre com o mesmo alinhamento dos dois lados, para não confundir classificador com alinhamento.
- Ajuste o ponto de referência do *tangent space* só com dados de treino.

### Fase 3: por que 22 pessoas ficam perto do acaso?

Fase descritiva, que orienta onde vale investir. Classifique cada pessoa do Lee2019 com 8 canais:

| Perfil | Sinal |
|---|---|
| **Falha entre dias** | acerta dentro da própria sessão, em blocos de tempo separados, mas cai no outro dia |
| **Falha do decodificador** | um método melhor recupera o acerto |
| **Sem sinal utilizável com estes métodos** | perto do acaso até dentro da sessão |

- Fixe os limiares no `protocolo.md` antes de olhar os resultados.
- Compare 8 e 20 canais: quem melhora com 20 tem sinal que a montagem perde.
- Teste se um indicador da calibração sem o dia 2 (por exemplo, a separação entre classes) prevê quem falhará. Relate a correlação com IC95.
- O rótulo descreve a gravação e o método, **nunca a pessoa**.

**Entrega principal:** quantas das 22 pessoas caem em cada perfil. Se a maioria não tem sinal nem dentro da sessão, o limite de 70% talvez não seja alcançável só com algoritmo, e isso muda o rumo do projeto.

### Fase 4: métodos que precisam do sinal bruto

Só comece com acesso ao Lee2019 bruto.

- **4a. FBCSP (CPU).** Várias bandas entre 4 e 40 Hz, com seleção de atributos feita só no treino. A referência externa sugere cerca de 2 pontos.
- **4b. EEGNet + EA (GPU).** Hipótese **H4:** pré-treinada em 53 pessoas e com o alinhamento da melhor fase anterior, supera o melhor método clássico com 8 canais **entre dias**. Avalie zero e 40 tentativas de ajuste. Se treinar 54 vezes for caro, use grupos de pessoas (por exemplo, 6 grupos de 9) e declare isso. Pare o treino usando pessoas-fonte, nunca o alvo.

Sem GPU, deixe o código pronto e testado em 2 pessoas, registre a pendência e siga.

### Fase 5: confirmação em base intocada (rodar uma única vez)

Só com um **candidato** das fases anteriores e **autorização do Breno**.

- Base: WBCIC-SHU (`Yang2025`), pessoas 1 a 51, mão esquerda × direita, 3 dias, 200 tentativas por dia.
- Congele **um** método e a linha de base em um commit antes de baixar os dados.
- Calibração: 40 primeiras tentativas do dia 1. Teste principal: dia 3. Secundário: dia 2.
- **Atenção aos canais:** a base **não tem CPz**. Use os 7 restantes (FC3, FC4, C3, Cz, C4, CP3, CP4) e rode antes, no Lee2019, a versão de 7 canais.
- **Atenção à janela:** o intervalo dessa base começa 1,5 s após a pista. Confirme a janela equivalente antes de congelar.
- **Confirma se:** diferença média positiva e p < 0,05 em um único teste pareado. Relate o resultado qualquer que seja; não ajuste e rode de novo.

### Fase 6: uso contínuo e estado neutro (só com pedido explícito)

Repouso × comando, confirmação antes de agir e falsos comandos por minuto. É o segundo gargalo do projeto, mas exige definir o que conta como repouso em bases que não foram gravadas para isso. Entregue apenas uma proposta de protocolo.

---

## 6. Autonomia e paradas

**Pode fazer sozinho:** Fases 0 a 3; 4a se houver sinal bruto; testes, correções no próprio código, commits no próprio branch.

**Pare e pergunte quando:**

- a Fase 0 não reproduzir a linha de base;
- faltarem dados, acesso à rede, disco ou GPU;
- quiser começar a Fase 5 ou 6, ou testar algo fora deste guia;
- um ganho passar de **8 pontos**: trate como suspeita de vazamento, audite e só então relate;
- encontrar um erro que afete os resultados já publicados do CONINF. Descreva-o, sem corrigir por conta própria.

**Limite de tentativas:** no máximo 6 variantes por hipótese, todas declaradas. Se nenhuma for candidata, registre e avance. Não procure variações até uma dar certo.

**Execuções longas:** salve por pessoa, com retomada. Teste antes com 2 pessoas. Um erro repetido três vezes é motivo para parar e relatar.

**Término:** Fases 0 a 3 relatadas (e 4a, se possível), ou bloqueio que só o Breno resolva. Não fique rodando sem uma hipótese declarada.

---

## 7. Lista contra vazamento

Confira antes de relatar qualquer número:

- [ ] A pessoa-alvo está fora das fontes, do pré-treino e da validação.
- [ ] CSP, seleção de atributos, normalização e referência do *tangent space* foram ajustados só no treino.
- [ ] Nenhum rótulo do dia 2 foi usado antes da pontuação.
- [ ] Alterar tentativas futuras não muda previsões passadas.
- [ ] Hiperparâmetros não foram escolhidos pelo acerto no dia 2.
- [ ] A comparação usa as mesmas pessoas, tentativas e canais dos dois lados.
- [ ] Rótulos embaralhados levam o acerto a cerca de 50%.
- [ ] O que usa a sessão inteira está marcado como teto não causal.
- [ ] Todas as variantes executadas aparecem no relatório.

---

## 8. Relatórios

**Entrada do `DIARIO.md`**, uma por experimento:

```markdown
## AAAA-MM-DD | Fase N | nome curto
- Commit do protocolo / commit do código:
- Comando:
- Dados: base, nº de pessoas, canais, tentativas
- Resultado: método X% × base Y%; diferença [IC95]; p; p de Holm; melhoram/pioram
- Rótulo: candidato | ganho pequeno | sem ganho relevante | inconclusivo | prejudica
- Problemas e desvios do protocolo:
- Próximo passo:
```

**`resumo.md` de cada fase**, em português, até uma página: a resposta em uma frase; a tabela principal; o que isso muda para o projeto; o que não dá para concluir; como reproduzir.

**Relatório final** em `resultados/agente/RELATORIO.md`: quanto do caminho de 65,9% até 70% foi percorrido, quais ideias foram descartadas, os perfis das pessoas que falham e a recomendação do próximo passo.

Escreva para quem não acompanhou a execução. Diferencie sempre **medido aqui**, **relatado por terceiros** e **suposição**.

---

## 9. Mensagem inicial sugerida para o agente

> Leia `docs/guia_agente_experimentos.md` inteiro e siga-o. Comece pela Fase 0. O cache do Lee2019 está em `<CAMINHO>`. Trabalhe em um branch próprio, registre tudo em `resultados/agente/DIARIO.md` e pare nos pontos da seção 6. Não faça push em `main`, não abra pull request e não comente em issues.
