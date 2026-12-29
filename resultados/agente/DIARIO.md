# Diário do agente de experimentos

## 2026-12-22 | Fase 0 | reprodução da linha de base
- Commit do protocolo / commit do código: `39cc160` / `c151202`
- Comando: `python experimentos/fase0_linha_de_base.py rodar <CACHE> <PASTA_NOVA>` e depois `relatar`; testes em `experimentos/testes/teste_fase0.py`
- Dados: Lee2019 (covariâncias em cache), 54 pessoas, 20/8/3 canais, zero a 100 tentativas
- Reprodução: 65,89% com 8 canais, `transf`, 40 tentativas (alvo 65,9 ± 0,5): **passa**. 1.296 valores comparados com o publicado, nenhum diferente
- Resultado: `transf` 40 65,9% x zero 66,7%; diferença −0,83 [−2,55; +0,88]; p 0,30; p de Holm 0,30 (m = 1); 19 melhoram, 28 pioram, 7 iguais
- Rótulo: sem ganho relevante
- Problemas e desvios do protocolo:
  - Nenhum desvio na execução. Os testes de sanidade passaram antes da execução completa.
  - **Critério não atendido:** zero tentativas deu 66,72%, que não arredonda para os 66,4% informados. Conferência acrescentada depois
    de ver o resultado: a função original de `cf3f092`, sem alteração, dá valores idênticos aos da cópia. Causa não determinada.
  - **Possível erro no resumo do CONINF** (contagem de pessoas que não superam o acaso: 17 a 21 no texto, 19 a 24 pelo limiar
    declarado). Análise acrescentada depois, descrita em `fase0/resumo.md`. Nada foi corrigido.
  - Não verificado: ordem cronológica do dia 2 e geração do cache a partir do bruto.
- Próximo passo: auditoria da Fase 0. A Fase 1 não foi iniciada. Perguntas ao Breno: de onde vieram os 66,4%, e o que fazer com a contagem do resumo.

## 2026-12-22 | Fase 1 | autorização e protocolo
- Autorização, repassada pelo agente coordenador: o Breno respondeu "Iniciar a Fase 1" à pergunta "Posso iniciar a Fase 1, usando 66,7%
  como referência de zero tentativas?". O coordenador auditou a Fase 0 e informou que confere.
- A contagem do resumo do CONINF continua pendente com o Breno; resumo e README não foram alterados.
- 2a e 2b: uma tentativa de download pelo MOABB, recusada pela rede (`lampx.tugraz.at`, HTTP 403). Checagem de direção pendente.

## 2026-12-22 | Fase 1 | realinhamento causal no dia 2
- Commit do protocolo / commit do código: `375866e` / `6c8bbc0`
- Comando: `python experimentos/fase1_realinhamento.py rodar <CACHE> <PASTA_NOVA>` e depois `relatar`
- Dados: Lee2019 (cache), 54 pessoas, 20/8/3 canais, 0/20/40/80 tentativas de calibração
- Resultado H1 (8 canais, 40 tentativas): `cumulativo` 68,3% x `fixo` 65,9%; +2,43 [+1,20; +3,65]; p 0,0005; p de Holm 0,0009; 34 melhoram, 17 pioram
- Resultado H2 (8 canais, zero): `zero_cumulativo` 69,5% x `zero_fixo` 66,7%; +2,78 [+1,29; +4,26]; p 0,0004; p de Holm 0,0009; 32 melhoram, 15 pioram
- Rótulo: candidato (H1) e candidato (H2). Leitura 1 do protocolo: `cumulativo` vira a linha de base
- Bases idênticas às da Fase 0 nas 54 pessoas; testes de causalidade passam e o controle positivo acusa os tetos
- Problemas e desvios do protocolo:
  - Nenhum desvio e nenhuma variante acrescentada. Recálculo independente de H1 e H2 acrescentado depois, só como auditoria: valores idênticos.
  - O crescimento do ganho ao longo do dia 2 não foi demonstrado (o IC95 da tendência inclui zero).
  - Pendente: direção do efeito na 2a e na 2b (rede). Não verificado: ordem cronológica do dia 2.
- Próximo passo: auditoria da Fase 1. Pela leitura 1, a ordem do guia se mantém: Fase 2, com `cumulativo` dos dois lados. Não iniciada.

## 2026-12-22 | Fase 2 | início e protocolo
- Base para seguir: a seção 6 do guia autoriza as Fases 0 a 3. O coordenador informou que a Fase 1 passou na auditoria, com uma reimplementação própria.
- Continuam sem resposta do Breno as perguntas sobre a contagem do CONINF e sobre a rede para a 2a e a 2b. Resumo e README não foram alterados.

## 2026-12-22 | pendências encerradas e novas informações (durante a Fase 2)
- **Zero tentativas, 66,4% x 66,7%: encerrada.** O coordenador achou a origem: aquela conta usava como referência só o dia 1 das outras pessoas (66,37%);
  `rodar_zero()` usa os dois dias (66,72%). Os dois valores são válidos e a suposição de troca com `transf` 80 estava errada. Ver `docs/notas_pos_publicacao.md`.
- **Contagem do CONINF: encerrada** pelo coordenador com uma nota datada no mesmo arquivo; o resumo original não mudou.
- 2a e 2b: o Breno liberou a rede. A checagem de direção vira adendo exploratório, com protocolo em `fase1/adendo_2a_2b_protocolo.md`, escrito antes dos resultados da Fase 2.
- Segundo o coordenador, o Breno autorizou seguir por todas as fases do plano, com parada para auditoria ao fim de cada uma.
- Fase 2, antes de qualquer acurácia: o otimizador da rotação (pyRiemann) para no limite de iterações com a perda já estável. O teste da rotação conhecida
  falhou com o limite de 1e-6 que eu havia posto no código (não constava do protocolo); passou a exigir resíduo menor que 1% do contraste entre as classes (medido: 0,71%).

## 2026-12-22 | ordem do dia 2 no cache: verificada
- O que as Fases 0 e 1 registravam como suposição (o cache do Lee2019 preserva a ordem cronológica) foi confirmado pelo coordenador no sinal bruto: nas 108
  sessões, os rótulos são idênticos e as 100 tentativas estão na mesma posição (`experimentos/verificar_ordem_lee.py`).

## 2026-12-22 | Fase 2 | classificadores Riemannianos
- Commit do protocolo / commit do código: `d6ed648` / `89ceec9`
- Comando: `python experimentos/fase2_riemann.py rodar <CACHE> <PASTA_NOVA>` e depois `relatar`
- Dados: Lee2019 (cache), 54 pessoas, 20/8/3 canais, 0/20/40/80 tentativas; alinhamento `cumulativo`; base `csp_lda` 68,3%
- Resultado H3: `ts_lr` 68,2%; −0,15 [−1,07; +0,77]; p 0,90; p de Holm 0,90; 25 melhoram, 21 pioram. Rótulo: **sem ganho relevante** (equivalente em ±2)
- Resultado S1: `mdm` 66,7%; −1,65 [−3,28; −0,02]; p de Holm 0,32; 18 melhoram, 28 pioram. Rótulo: **prejudica** (por margem mínima)
- Resultado S2: `rpa_ts_lr` 66,6%; −1,72 [−3,75; +0,31]; p de Holm 0,32; 18 melhoram, 26 pioram. Rótulo: **sem ganho relevante**
- A base continua CSP+LDA com `cumulativo`. Nenhuma variante foi acrescentada.
- Problemas e desvios do protocolo: nenhum desvio no método. O limite do teste extra da rotação foi mudado antes de qualquer acurácia (entrada anterior).
  O piloto falhou uma vez porque o numpy 2.5 devolve tipo complexo em `np.linalg.eig`; corrigido tomando a parte real, com checagem de que a imaginária é nula.
- Próximo passo: auditoria da Fase 2; depois, Fase 3.

## 2026-12-22 | Adendo às Fases 1 e 2 | direção na 2a e na 2b
- Commit do protocolo: `e21b640` (antes dos resultados da Fase 2). Comando: `python experimentos/adendo_2a_2b.py 2a|2b <SAIDA>`
- Dados: 9 pessoas por base; `fixo` reproduz os CSVs publicados (144 valores, diferença 0)
- Resultado: `cumulativo` − `fixo`, 40 tentativas: +1,2, +2,0 e +1,2 (2a, com 22, 8 e 3 canais) e +0,8 (2b). Zero tentativas: +5,4, +3,7, +1,9 e +3,2
- Rótulo: nenhum (exploratório, sem teste). A mesma direção do Lee2019 nas quatro montagens

## 2026-12-22 | auditoria da Fase 2 e início da Fase 3
- O coordenador aprovou a Fase 2 e o adendo. Ele reimplementou `ts_lr` e `mdm` de forma independente, com média de Karcher própria: 0 de 54 pessoas diferem.
- A base continua CSP+LDA com `cumulativo`. Fase 3 iniciada; protocolo em `fase3/protocolo.md`.

## 2026-12-22 | Fase 3 | perfis das gravações perto do acaso
- Commit do protocolo / commit do código: `76d2737` / `2d41046`
- Comando: `python experimentos/fase3_perfis.py rodar <CACHE> <PASTA_NOVA>` e depois `relatar`
- Dados: Lee2019 (cache), 54 pessoas, 8 canais (20 na comparação), 1.000 permutações por pessoa
- Resultado, 22 com até 58% em `fixo`: 10 recuperadas por outro método, 0 falha entre dias, 3 sem sinal detectado, 9 indefinidas. Com a precedência inversa: 5, 5, 3 e 9
- Resultado, 15 com `cumulativo`: 5, 0, 3 e 7; as 5 recuperações são o esperado só por ruído (4,8 [2; 8])
- 8 das 22 saem da faixa com `cumulativo` (esperado por ruído: 3,6 [1; 7])
- Custo de mudar de dia: +1,04 [−0,23; +2,30]. 20 menos 8 canais, entre dias: +2,30 [+0,95; +3,64] (exploratório)
- Indicador `sep40`: Spearman +0,72 [+0,52; +0,84]; sensibilidade 80%, especificidade 67%: informativo, mas insuficiente
- Rótulo: nenhum (fase descritiva)
- Problemas e desvios do protocolo:
  - Detalhe não previsto, corrigido no código antes da execução completa: na troca ao acaso de 8 x 20 canais, no recorte A, a troca inclui também o `fixo` de cada montagem, porque é ele que faz a seleção.
  - Consulta extra depois dos resultados: quais gravações do A tinham sinal nos dois dias, lida em `por_pessoa.csv`.
- Próximo passo: auditoria da Fase 3; depois, Fase 4a (sinal bruto).

## 2026-12-22 | auditoria da Fase 3 e início da Fase 4a
- O coordenador aprovou a Fase 3. Ele reimplementou `propria` e `transf` nos dois dias e o indicador `sep40`: 0 de 54 pessoas diferem. Os perfis recontados a partir do CSV são iguais. As permutações não foram recalculadas por ele.
- Fase 4a iniciada; protocolo em `fase4a/protocolo.md`. O artigo do FBCSP não pôde ser aberto pela rede; o protocolo separa o que foi confirmado do que veio de memória.

## 2026-12-22 | Fase 4a | FBCSP a partir do sinal bruto
- Commit do protocolo / commit do código: `a36c46f` / `02b1134`
- Comando: `python experimentos/fase4a_fbcsp.py covariancias|controle|rodar|relatar ...` (ordem em `fase4a/resumo.md`)
- Dados: Lee2019 bruto (20 canais, 250 Hz), 54 pessoas, 20/8/3 canais, 0/20/40/80 tentativas
- Controle do pipeline: passa. Erro mediano das covariâncias de 0,26%; base refeita 68,24% x 68,31% do cache
- Resultado H5 (40 tentativas): `fbcsp` 67,0% x base 68,2%; −1,22 [−3,20; +0,76]; p 0,19; p de Holm 0,27; 21 melhoram, 31 pioram. Rótulo: **sem ganho relevante**
- Resultado H6 (zero): 68,2% x 69,5%; −1,30 [−3,12; +0,53]; p de Holm 0,27; 19 melhoram, 32 pioram. Rótulo: **sem ganho relevante**
- A base continua CSP+LDA com `cumulativo`. A seleção escolheu 8–12 e 12–16 Hz para as 54 pessoas
- Problemas e desvios do protocolo: nenhum desvio e nenhuma variante acrescentada. O artigo de referência não pôde ser aberto (rede); os parâmetros vindos de memória estão marcados no protocolo.
- Próximo passo: auditoria da Fase 4a; depois, Fase 4b (EEGNet + EA). O código da 4b não foi iniciado.

## 2026-12-22 | auditoria da Fase 4a e início da Fase 4b
- O coordenador aprovou a Fase 4a. Ele refez `base`, `fbcsp` e `fb_sem_selecao` desde o sinal bruto, com código próprio: 0 de 54 pessoas diferem, e as mesmas duas bandas nas 54.
- A base continua CSP+LDA com `cumulativo`. Fase 4b iniciada; protocolo em `fase4b/protocolo.md`.

## 2026-12-22 | Fase 4b | EEGNet com alinhamento causal
- Commit do protocolo / commit do código: `0a70247` / `c15a15f`
- Comando: `python experimentos/fase4b_eegnet.py sinais|treinar|relatar|custo ...` (ordem em `fase4b/resumo.md`)
- Dados: Lee2019 bruto, 54 pessoas, 8 canais, zero e 40 tentativas; 6 grupos de 9, 40 pessoas de treino e 5 de validação, 3 sementes
- Resultado H4 (40 tentativas): `eegnet` 70,7% x base 68,2%; +2,49 [+0,96; +4,03]; p 0,0038; p de Holm 0,0038; 33 melhoram, 21 pioram. Rótulo: **candidato**
- Resultado H7 (zero): 72,3% x 69,5%; +2,82 [+1,47; +4,18]; p 0,0005; p de Holm 0,0010; 36 melhoram, 15 pioram. Rótulo: **candidato**
- `base_40`, com as mesmas pessoas da rede, acerta o mesmo que a base com 53: o número de fontes não explica o ganho
- Custo: 1.234 parâmetros; 0,86 ms por tentativa nesta máquina; 2,2 h de treino somadas
- Problemas e desvios do protocolo:
  - Nenhum desvio no método e nenhuma variante acrescentada.
  - Correção no relatório, depois de ver o resultado: a contagem descritiva de "até 58%" usava o corte de 58,5%, inadequado para médias de sementes. Passou a 58%; `eegnet` foi de 13 para 11. Não afeta H4 nem H7.
  - Auditoria acrescentada depois: previsões refeitas do bruto com código separado, 0 de 32.400 diferem.
- Próximo passo: auditoria da Fase 4b; depois, Fase 5, com um só método congelado. Nada da base WBCIC-SHU foi baixado.

## 2026-12-22 | auditoria da Fase 4b (feita pelo coordenador) e início da Fase 5a
- Estatística refeita por ele: igual. Permutação de sinais: p = 0,0017 (H4) e 0,0001 (H7).
- **Treino refeito do zero** por ele, com EEGNet reescrita, sinais refeitos do bruto, outra divisão de validação e 1 semente nova por grupo:
  - 40 tentativas, sem ajuste: 70,35%; +2,11 [+0,32; +3,90]; p 0,020; 33 melhoram, 18 pioram.
  - zero tentativas: 71,07%; +1,61 [−0,07; +3,29]; p 0,084; 30 melhoram, 22 pioram.
  - Mesma direção e ganho menor: **o tamanho do ganho com zero tentativas pode estar superestimado na Fase 4b.**
- **Diagnóstico de banda, depois dos resultados** (redes salvas, sem retreino; só o sinal de teste limitado à faixa; zero tentativas): 4–40 Hz 72,3%; 8–30 Hz 71,3%; 8–13 Hz 67,1%; 13–30 Hz 63,3%; 4–8 Hz 50,5%; 30–40 Hz 50,0%.
  Números do coordenador, confirmados aqui com `experimentos/testes/diagnostico_banda_fase4b.py`. A rede não acerta com teta nem gama isoladas, o que torna movimento dos olhos ou músculo uma explicação improvável, sem excluí-la.
- Segundo o coordenador, o Breno pediu para concluir todas as fases planejadas, o que inclui a Fase 5; o congelamento será auditado antes do download.
- Fase 5a (7 canais no Lee2019 e congelamento) iniciada; protocolo em `fase5/protocolo.md`. Nenhum EEG da base nova foi baixado.

## 2026-12-22 | Fase 5a | 7 canais no Lee2019 e congelamento
- Commit do protocolo / commit do código: `973a7aa` / `4d0505c`; o congelamento é o commit desta entrada
- Comando: `fase5_dados.py lee`, depois `fase5_confirmacao.py sinais|bases|treinar|pontuar`
- Dados: Lee2019, 54 pessoas, 7 canais (sem CPz), 40 e zero tentativas, dia 2
- Resultado: `eegnet` 70,65% x `base` 68,31%; +2,34 [+0,77; +3,91]; p 0,0028; 35 melhoram, 16 pioram. Rótulo: nenhum (serve à regra de entrada)
- Regra de entrada: diferença maior que zero, então o método a confirmar é `eegnet` x `base`, dia 3, teste único
- Poder: com 51 pessoas, 80% para detectar 2,3 pontos; cerca de 50% se o ganho verdadeiro for de 1,6
- Troca de fonte: o figshare recusou o acesso; a base virá do espelho NEMAR `nm000348` v1.0.6, com SHA-256 conferido
- Problemas e desvios do protocolo:
  - O teste de ponta a ponta com dados sintéticos achou um erro de tipo em `pontuar`, corrigido antes de qualquer resultado com 7 canais.
  - Depois dos 7 canais, o código só ganhou a lista de pessoas fora do teste, a trava contra pontuar duas vezes e o executor `fase5_rodar.sh`. Os testes foram refeitos e passaram.
  - O ensaio do executor com o Lee2019 achou mais dois erros, corrigidos antes do congelamento: contagem de sessões errada conforme o nome da pasta e leitura de arquivos parciais deixados por uma interrupção. Nenhum afetou os números do Lee2019.
  - `fase4b_eegnet.py`: a rede passou a aceitar outro número de canais. As previsões da Fase 4b se repetem: 0 de 32.400 diferem.
- **Nenhum EEG da WBCIC-SHU foi baixado.** Próximo passo: auditoria do congelamento.

## 2026-12-22 | Fase 5 | auditoria do congelamento e Emenda 1
- Auditoria do coordenador sobre `34ab211`. Conferido por ele: protocolo antes dos 7 canais; 12 SHA-256; `base` com 7 canais refeita do bruto com código próprio, com 40 e com zero tentativas (0 de 54 pessoas diferem);
  estatística de `eegnet` reproduzida; `sample` = `onset` x 1000 em todas as tentativas; ao menos 17,6 s de registro depois da última pista; o espelho responde (só cabeçalho HTTP).
- **Erro encontrado por ele, meu:** supus que a numeração das sessões seguia a ordem de gravação. Pelos metadados, isso só vale para 26 das 51 pessoas. Conferi e confirmo. A suposição estava escrita no protocolo, mas eu não a verifiquei nos arquivos `scans.tsv`, que já estavam disponíveis.
- Correção: dias definidos por `acq_time`, com a Emenda 1 em `fase5/protocolo.md`, a ordem em `fase5/ordem_sessoes.csv` e novas paradas (data divergente, sessão ilegível, erro de memória ou disco).
- Lee2019 com 7 canais: recortes, sinais e previsões da base idênticos; uma rede refeita do zero, idêntica.
- **Nenhum EEG da WBCIC-SHU foi baixado.** Próximo passo: conferência do segundo congelamento.

## 2026-12-22 10:25 UTC | Fase 5 | aprovação do Congelamento 2 e início da rodada única
- O coordenador aprovou o congelamento `c13aaeb` e liberou o download e a rodada única. Ele recalculou a ordem das sessões a partir dos metadados (153 linhas iguais) e conferiu os 13 SHA-256 e o texto do protocolo.
- Este registro foi enviado antes de baixar qualquer EEG da WBCIC-SHU.

## 2026-12-22 13:00 UTC | Fase 5 | rodada única pontuada, EM AUDITORIA
- Download: 153 arquivos, tamanho e SHA-256 conferidos. Datas dos cabeçalhos: 153 legíveis, nenhuma ordem divergente de `acq_time`.
- Qualidade: 1 sessão inválida (dia 1 da pessoa 35, canais parados em 120 de 200 tentativas) e 36 tentativas inválidas no dia 3 da pessoa 3. Teste principal com 50 pessoas.
- Código congelado, sem alteração; `pontuar` executado uma vez. Números em `fase5/wbcic/numeros.txt`: diferença principal de +13,96 pontos [+10,61; +17,30].
- **O ganho passa de 8 pontos: pela seção 6 do guia, é tratado como suspeita de vazamento até ser auditado.** Nenhuma conclusão antes disso. Nada do resultado será refeito; a auditoria é acrescentada à parte.

## 2026-12-22 13:11 UTC | Fase 5 | resultado e auditoria
- Congelamento: `c13aaeb`. Números publicados antes da auditoria: `12cd64f`. Comando: `fase5_rodar.sh`, em duas chamadas (`baixar datas sinais` e `bases treinar pontuar`), para ler `datas.txt` e `qualidade.txt` no meio
- Dados: WBCIC-SHU, 50 pessoas no teste principal, 7 canais, 40 tentativas da primeira sessão, teste na última
- Resultado: `eegnet` 73,2% x `base` 59,2%; +13,96 [+10,61; +17,30]; p < 0,0001; 42 melhoram, 8 pioram. **Critério congelado: confirma**
- Auditoria (ganho acima de 8 pontos): sem vazamento nem erro encontrado. Previsões refeitas por código separado: 0 diferenças; rótulos embaralhados perto de 50%
- **Ressalva que limita a conclusão:** nesta base, a rede depende de 4–8 Hz (68,9% só com essa faixa; 61,4% com 8–30 Hz) e do trecho logo após o vídeo da pista (54,1% com a janela 1 s mais tarde, contra 56,7% da base). No Lee2019, não.
  O ganho não deve ser lido como melhor decodificação da imagética motora
- Secundário, só descritivo: `cumulativo` − `fixo` +3,7 [+2,0; +5,3] na última sessão
- Problemas e desvios do protocolo: nenhum na rodada. A auditoria e os três diagnósticos foram escritos depois do resultado; nenhum altera arquivo congelado nem refaz a pontuação.
  A janela escolhida (0,5 a 2,5 s da imagética) pega o fim da resposta ao vídeo, o que não foi previsto no protocolo.
- Próximo passo: auditoria da Fase 5. A Fase 6 não foi iniciada.

## 2026-12-22 | Fase 5 | diagnóstico do coordenador, registrado ANTES de rodar
- Pergunta: treinada longe da pista, ou sem 4–8 Hz, a EEGNet ainda supera o CSP+LDA? O diagnóstico anterior usou redes sem retreino e não responde.
- Código próprio do coordenador, 7 canais, 1 semente nova por grupo de pessoas, sem ajuste fino, teste na última sessão, zero e 40 tentativas. Nos dois métodos a janela é a mesma. O CSP+LDA fica sempre em 8–30 Hz.
- Condições, todas serão relatadas: WBCIC-SHU com (1) janela 1 s mais tarde e 4–40 Hz, (2) janela 1 s mais tarde e 8–30 Hz, (3) janela original e 8–30 Hz, (4) janela original e 4–40 Hz, para conferir a rodada principal; Lee2019 com (5) janela original e 8–30 Hz.
- É **exploratório e posterior ao resultado**: não muda a decisão do teste único nem confirma nada.

## 2026-12-22 13:16 UTC | Fase 6 | só proposta de protocolo
- Entrega: `fase6/proposta.md`. Nada foi executado: nenhum EEG baixado, nenhuma acurácia calculada, nenhum arquivo congelado alterado.
- Metadados consultados no espelho NEMAR (`nm000237`, `nm000335`, `nm000338`, `nm000339`). Zenodo, figshare, PhysioNet, bbci.de e Crossref estão bloqueados pela rede; o que depende deles está marcado como não verificado.
- Sugestão: Zhou2020 (20 pessoas, 7 dias, repouso instruído, EOG). Métrica principal sugerida: comandos falsos por minuto de repouso.
- Ressalva encontrada: na Zhou2020 e na Stieger2021, o espelho traz a mesma data em todas as sessões, então a ordem dos dias não pode ser conferida por ali.
- Próximo passo: decisão do Breno. O `RELATORIO.md` não foi iniciado.

## 2026-12-22 17:20 UTC | Fase 5 | diagnóstico de retreino: 4 de 5 condições, e relatório final
- Números em `fase5/wbcic/diagnostico_retreino.txt`; adendo em `fase5/resumo.md`. Falta a conferência da condição original (4 de 6 grupos treinados).
- Longe da pista, retreinada, a rede não supera o CSP+LDA na WBCIC-SHU. Sem 4–8 Hz, na janela original, ainda supera (+8,6). No Lee2019 em 8–30 Hz: +2,6.
- **Correção de leitura:** a dependência de 4–8 Hz foi superestimada pelo diagnóstico sem retreino.
- Desvio: o limite de 2 h do ambiente interrompeu a terceira condição, que recomeçou do zero. O script publicado é uma versão reescrita e legível do que rodou; a conferência de que os dois dão o mesmo está em andamento.
- `RELATORIO.md` escrito.

## 2026-12-22 17:37 UTC | Fase 5 | diagnóstico de retreino concluído
- Quinta condição (WBCIC-SHU, original): 73,0% x 59,2%, +13,8 [+10,4; +17,2]. O número da rodada principal (+14,0) se repete com outro código e outra semente. Isso mostra que a conta é estável, não que a rede leia melhor a imagética.
- Script publicado x o que rodou: idênticos pessoa a pessoa nas 54 do Lee2019 em 8–30 Hz, rede e base. As outras condições não foram refeitas com a versão publicada.
- Fases 0 a 5 concluídas; Fase 6 só proposta, à espera da decisão do Breno.

## 2026-12-24 01:14 UTC | Fase 6 | aprovada; protocolo enviado antes dos dados
- O Breno aprovou rodar a Fase 6 com a Zhou2020, com os limites sugeridos (até 1 falso/min, ao menos 50% de comandos corretos) e com a calibração do repouso.
- Protocolo em `fase6/protocolo.md`. **Nenhum EEG da Zhou2020 foi baixado.**
- Diferenças em relação à proposta, decididas agora: as fontes usam só o dia 1; a referência de alinhamento usa todo o registro, sem saber onde estão as tentativas.
- Próximo passo: código e testes sintéticos; depois, só o dia 1.

## 2026-12-24 01:22 UTC | Fase 6 | dia 1, regra de parada e congelamento
- Commits: protocolo `749decd`; Emenda 1 e código `ac4c840`; Emenda 2 e congelamento, o desta entrada.
- Dia 1 baixado: 20 pessoas, todas válidas. O leitor de ponteiros do espelho teve de aceitar arquivo de texto; a primeira tentativa falhou antes de baixar algo.
- Emenda 2: a regressão dos olhos usa só o trecho das tentativas, porque cada gravação começa com um salto de amplitude.
- **Regra de parada: segue, no limite.** Repouso x mão acima do acaso em 11 de 20 pessoas (mínimo: 11). AUC média: EEG 0,657; olhos 0,604. Os olhos sozinhos também informam, o que vai limitar a conclusão.
- Rótulos embaralhados: AUC 0,486 (EEG) e 0,494 (olhos). Testes: 22 de 22.
- Congelados 9 arquivos em `fase6/congelamento.sha256`. **Nenhum EEG dos dias 2 a 7 foi baixado.** Próximo passo: baixar, rodar e pontuar uma única vez.

## 2026-12-24 01:27 UTC | Fase 6 | rodada única pontuada
- Congelamento `423e202` enviado antes do download dos dias 2 a 7. 833 gravações com tamanho e SHA-256 conferidos; 9 arquivos congelados sem alteração; `relatar` executado uma vez.
- 20 pessoas, 119 dias de teste válidos. `repouso_confirma` x `limiar_confirma`: 21,5 x 26,3 falsos/min, −4,82 [−7,72; −1,91], p 0,002; corretos 46,9% x 50,7%.
- **Critério: não atendido.** (a) sim; (b) até 1 falso/min: não; (c) ao menos 50% de corretos: não.
- Em andamento: conferência das decisões por código separado.

## 2026-12-24 01:33 UTC | Fase 6 | conferência e encerramento
- Código separado, do sinal bruto às decisões: 0 de 57.234 diferem; limiares iguais nas 20 pessoas (`fase6/conferencia_independente.txt`).
- Diagnóstico exploratório posterior (`fase6/diagnostico.txt`): com até 1 falso/min e limiar ideal, restam 7,4% dos comandos.
- Desvios do protocolo: nenhum na rodada. Emendas 1 e 2 são anteriores aos dias 2 a 7.
- **Todas as fases planejadas estão encerradas.** A Zhou2020 deixou de ser base intocada.

## 2026-12-24 01:40 UTC | Fase 7 | só proposta de protocolo
- Pedido do Breno: escrever a proposta do "liga e desliga" por SSVEP ou P300. Entrega: `fase7/proposta.md`. Nada foi executado; nenhum EEG baixado.
- Lidos: metadados de seis bases no espelho NEMAR e artigos pelo PubMed.
- Sugestão: SSVEP do Lee2019, com as mesmas 54 pessoas da imagética. Limitação principal: a base não tem a pessoa em repouso com as luzes piscando à vista.
- Achado: na Kalunga2016, o repouso vem em bloco no começo em 23 de 30 gravações, e as sessões ficam a minutos umas das outras, ao contrário do que diz a descrição.
- Próximo passo: decisão do Breno.

## 2026-12-24 01:43 UTC | Fase 7 | proposta, versão 2
- O Breno definiu o uso: controlar um aparelho. O caminho principal passa a ser só SSVEP, com uma luz por comando; o híbrido vira secundário.
- A Kalunga2016 entra como teste obrigatório do olhar parado, só com métodos sem treino na pessoa, por causa do repouso em bloco.
- Corrigido: a versão 1 superestimava o tempo útil de decisão (contava a tentativa inteira).
- Nada foi executado. Próximo passo: aprovação do Breno.

## 2026-12-24 01:45 UTC | Fase 7 | aprovada; protocolo enviado antes dos dados
- O Breno aprovou a versão 2, com os limites: até 1 falso/min, ao menos 80% corretos, até 5% trocados.
- **Correção minha, antes de qualquer dado:** o teste principal da proposta compararia falsos entre variantes calibradas para o mesmo teto de falsos. Passa a comparar comandos corretos. Os limites aprovados não mudam.
- Protocolo em `fase7/protocolo.md`. Nenhum EEG das duas bases foi baixado.

## 2026-12-24 01:51 UTC | Fase 7 | dia 1, regra de parada e congelamento
- Commits: protocolo `c90bccf`; código e Emenda 1 `b173e6e`; congelamento, o desta entrada.
- Emenda 1, antes de baixar: a calibração mira 0,5 falso/min, com margem; o limite avaliado continua 1.
- Dia 1 do Lee2019: 54 pessoas válidas. Do Kalunga2016, só a pessoa 1, para conferir a leitura; nenhuma nota calculada.
- **Regra de parada: segue.** 4 luzes 92,9%; `concorre` com 66,8% de comandos corretos no dia 1.
- **Registrado antes do teste:** o dia 1 indica que `concorre` deve ficar abaixo dos 80% e empatar com `limiar_confirma`, e que `treinada` (80,7%) iria melhor. A principal **não** foi trocada; `treinada` continua secundária.
- Congelados 11 arquivos. Nenhum EEG do dia 2, nem do restante do Kalunga2016, foi baixado.

## 2026-12-24 01:53 UTC | Fase 7 | rodada única pontuada
- Congelamento `b8a80c9` enviado antes dos dados de teste. 54 dias de teste e 12 pessoas do Kalunga2016 válidos; 11 arquivos sem alteração; `relatar` executado uma vez.
- `concorre` x `limiar_confirma`: 68,2% x 68,7% de comandos corretos, −0,51 [−2,35; +1,33], p 0,89.
- **Critério: não atendido.** 1: não. 2, até 1 falso/min: **sim em A (0,07), B (0,62) e C (0,64)**. 3: 68,2% corretos, abaixo de 80%; trocados 0,2%, dentro do limite.
- Em andamento: conferência por código separado.

## 2026-12-24 01:57 UTC | Fase 7 | conferência e encerramento
- Código separado, do sinal bruto às medidas: 0 diferenças em 456 linhas (`fase7/conferencia_independente.txt`).
- Observações feitas depois do resultado, marcadas como tal no resumo: ganho da `treinada` sobre a `concorre` por pessoa e desempenho das 15 pessoas perto do acaso na imagética.
- Desvios do protocolo: nenhum na rodada. As mudanças em relação à proposta são anteriores aos dados.
- Lee2019 (SSVEP) e Kalunga2016 deixaram de ser bases intocadas.

## 2026-12-24 02:11 UTC | Depois da Fase 7 | público definido e evidência sobre rastreador de olhos
- O Breno definiu que o usuário controla bem o olhar. Artigos consultados pelo PubMed, resumidos no passo 5 do `RELATORIO.md`: a evidência favorece o rastreador de olhos; o EEG poderia servir para confirmar a intenção.
- Nada foi executado.
- Correção de leitura: o SSVEP não mede intenção; a resposta à luz é involuntária. Um eventual híbrido precisa ser comparado com a simples espera.

## 2026-12-24 19:38 UTC | Fase 8 | só proposta de protocolo
- O Breno quer manter BCI e EEG. Sugestão aceita para detalhar: reabilitação depois do AVC. Entrega: `fase8/proposta.md`. Nada foi executado; nenhum EEG baixado.
- Lidos na íntegra os artigos das três bases. Achados: três possíveis cópias no Liu2024 (aviso do espelho); ordem sempre alternada no Liu2024 e no HEFMI-ICH; sessões do HEFMI-ICH no mesmo dia; Liu2025 com ordem sorteada, por isso é a principal.
- Próximo passo: decisão do Breno.

## 2026-12-24 19:40 UTC | Fase 8 | aprovada; protocolo enviado antes dos dados
- O Breno aprovou a proposta. Protocolo em `fase8/protocolo.md`. Nenhum EEG das três bases foi baixado.
- Os detalhes de janela, treino e canais seguem a Fase 6, sem ajuste nos pacientes.

## 2026-12-24 19:49 UTC | Fase 8 | integridade e congelamento
- Commits: protocolo `adabf20`; Emenda 1 e código `763f469`; Emenda 2 e congelamento, o desta entrada. 185 arquivos baixados, tamanho e SHA-256 conferidos.
- **A primeira verificação parou a fase**, como previsto: cópias não listadas. No Liu2025, os pacientes 23 e 24 são a mesma gravação, bit a bit, já nos arquivos originais do depósito. O 24 sai (26 pacientes).
- Os outros pares acusados eram erro do meu detector, que não filtrava a deriva lenta. Corrigido (Emenda 2). As duas saídas estão guardadas.
- Pelas assinaturas dos arquivos, há mais dois sinais repetidos em sessões que não uso: pessoa 1 (duas partes da mesma sessão) e pessoa 9 (partes de sessões diferentes).
- Achado para depois: o depósito copiado pelo espelho traz avaliações após o tratamento e no acompanhamento. Um teste em outro dia é possível, em outra fase.
- Segunda verificação: segue. Antes da pista, 49,5% (p 0,70); rótulos embaralhados, 50,1% e 49,7%. Testes: 17 de 17. **Nenhum acerto principal foi calculado.**

## 2026-12-24 19:54 UTC | Fase 8 | rodada única, conferência e encerramento
- Congelamento `958f1fc` enviado antes da pontuação. T1 66,28% (p de Holm 0,0002); T2 +12,90 (0,0006); T3 52,55% (0,043). Os três passam pelo critério.
- **Leitura rebaixada por mim depois do resultado:** no T2, o controle era fraco. A parte de trás da cabeça, sozinha, acerta 63 a 64% (`fase8/diagnostico.txt`). No T3, a janela antes da pista acerta mais (55,1%) que a da imagética.
- Conferência independente: 0 diferenças com a mesma regra para a primeira tentativa. Na primeira versão, 5 pacientes diferiam em 1 acerto; a causa são 2 tentativas a menos de 4 s do início do registro, caso que o protocolo não previa. O script de conferência foi alterado depois do congelamento; a pontuação, não.
- Falha de desenho a não repetir: juntar canais dos olhos e da parte de trás da cabeça em um só controle.

## 2026-12-24 20:03 UTC | Fase 8 | testes extras para a escrita e literatura
- Exploratório (`fase8/diagnostico_ordem.txt`): Holm para as quatro janelas antes da pista mantém só o Liu2024; janela de −4 a −2 s dá 57,9%; cópias reais quase não mudam o acerto.
- **Correção de leitura:** eu tinha chamado a auditoria de "resultado mais original". A parte da pista visual já está em Trocellier et al. (2026), e a de tentativas copiadas, em Amini et al. (2026, pré-print). Relatório ajustado.
- Rótulos dos pacientes 20 e 43 do Liu2024: a versão usada (1.0.6 do espelho) já traz a correção.
- Ambiente: `arxiv.org` liberado, com autorização do Breno.

## 2026-12-25 00:52 UTC | Fase 9 | protocolo, ajuste e código, antes de baixar
- Pedido do Breno: "Rodar a Fase 9". Pergunta: calibrar uma vez e usar em outro dia, com pacientes (Liu2025, avaliações depois do tratamento e no acompanhamento).
- Ajuste só com a primeira avaliação, já usada: treinar só com a própria pessoa deu 72,0%, contra 65,3% com o peso usado até aqui. Vira o T2.
- No mesmo ajuste, a área motora não supera a parte de trás da cabeça (−1,6 [−5,9; 2,7]).
- Arquivos sem datas: o intervalo entre as avaliações é desconhecido. Pessoas 23 e 24 fora dos testes.
- Testes sintéticos: 21 de 21.

## 2026-12-25 00:55 UTC | Fase 9 | integridade e congelamento
- 183 gravações baixadas, tamanho e SHA-256 conferidos. Nenhuma cópia nova: 23 e 24 são pessoas diferentes nas avaliações novas. Antes da pista, 49,1% (p 0,34); rótulos embaralhados, 49,5%.
- Emenda 1: a avaliação de acompanhamento da pessoa 26 tem uma só gravação e sai. **Nenhum acerto principal foi calculado.**

## 2026-12-25 00:57 UTC | Fase 9 | rodada única e conferência
- Congelamento `98838369` enviado antes. T1 66,34% (Holm 0,0002) e T2 +3,47 (0,040) passam; T3 −0,20 (0,79) e T4 +4,88 (0,11) não passam.
- Conferência independente: 0 diferenças em 205 linhas. Avisos numéricos: só no controle dos olhos, pessoa 13, acompanhamento.
- As três avaliações do Liu2025 deixam de ser intocadas. Restam nele só as gravações com estimulação elétrica.

## 2026-12-25 04:32 UTC | Fase 10 | protocolo, regra e código, antes de baixar
- Pedido do Breno: "Rodar a Fase 10". Bases novas: ReHand-BCI (19 pacientes, até 30 sessões) e sexto dedo (24 pacientes, 3 avaliações).
- Regra de peso escolhida só com o Liu2025. O teste sintético pegou um erro no leitor de CSV antes dos dados. Testes: 14 de 14.
- Ambiente: `api.figshare.com` e `www.nature.com` liberados, com autorização do Breno. A página da Nature estava fora do ar.

## 2026-12-25 04:41 UTC | Fase 10 | integridade e congelamento
- Baixado e conferido por MD5: ReHand (19 arquivos, 576 sessões) e sexto dedo (268 gravações). O bruto foi apagado.
- **A regra de parada disparou:** cópias no sexto dedo. Pessoas 21 e 22 têm a mesma primeira avaliação; pessoa 2 tem a segunda igual à terceira. É a terceira base de pacientes, em cinco, com gravações repetidas.
- **Afrouxei a regra na Emenda 2**, antes de qualquer acerto: as três saem e a fase segue com 40 pessoas. Motivos no protocolo.
- Emenda 1: uma gravação interrompida da pessoa 15 fora. Rótulos embaralhados: 50,2%. **Nenhum acerto principal foi calculado.**

## 2026-12-25 04:48 UTC | Fase 10 | rodada única, conferência e correções
- Congelamento `7fdea8bc` enviado antes. T1 +5,48 (Holm 0,0002) e T3 +1,78 com margem de 3 (< 0,0001) passam; T2 −1,30 (0,21) não passa.
- Conferência independente: 0 diferenças. Diagnóstico posterior em `fase10/diagnostico.txt`.
- **Correção de recomendações:** "treinar só com a própria pessoa" (Fase 9) não se repetiu, e atualizar o alinhamento atrapalhou no ReHand. Notas no resumo da Fase 9 e no relatório.
- ReHand e sexto dedo deixam de ser bases intocadas.

## 2026-12-27 02:42 UTC | Fase 11 | escolha e protocolo da confirmação, antes de baixar as bases novas
- Pedido do Breno: "Rodar a Fase 11". Regra de escolha enviada antes dos resultados (`25bbd2d`); Emenda 1, do corte recentrado, também (`78ab2ee`).
- Escolhido no Liu2025, ReHand e sexto dedo: alinhar só com trechos de tarefa, 4–8 Hz junto com 8–30 Hz, e 11 ou 12 eletrodos. Medida de 65,4 para 71,0.
- Na ReHand, trocar o alinhamento levou de 54,7% para 63,4%: as pausas eram boa parte do problema da Fase 10.
- Um envio intermediário (`b045e70`) saiu com 18 de 20 testes; corrigido no seguinte. Agora: 23 de 23 testes passaram.

## 2026-12-27 02:47 UTC | Fase 11 | integridade e congelamento
- Baixadas HS-Stroke (14 pessoas, 278 sessões) e mão afetada (20 pessoas, 40 sessões), conferidas por MD5. Bruto apagado.
- **Nenhuma cópia nas duas.** Rótulos embaralhados: 49,7%.
- Emenda 2: a amplitude da HS-Stroke varia mais de 100 vezes entre sessões da mesma pessoa. O teste principal fica igual; entrou um secundário com a escala do dia. **Nenhum acerto principal foi calculado.**

## 2026-12-27 02:49 UTC | Fase 11 | rodada única e conferência
- Congelamento `875c318` enviado antes. Teste principal: 53,64 x 55,63, −1,98 [−4,18; 0,21], p 0,0496 na direção contrária. **Não passa.**
- Conferência independente: 0 diferenças. Diagnóstico posterior: na mesma sessão, 68,0% na HS-Stroke e 67,9% no ReHand.
- Nota no resumo da Fase 10, que dizia não haver sinal no ReHand nem na mesma sessão.
- Sete bases de pacientes já usadas. Restam intocadas Jia2019, UET175 e PardoGarcia2026, todas sem uma condição de repouso rotulada. Não conheço outra de imaginar x repouso.

## 2026-12-28 23:17 UTC | Fase 12 | exploratória, plano e resultado
- Pedido do Breno: "Rodar a Fase 12". Plano `b1aba7c` enviado antes dos resultados; Emenda 1 também.
- Somar 40 exemplos do dia: +2,89 [1,51; 4,28] (Holm < 0,0001). Alinhar com a sessão inteira: +1,60 (0,005). Melhor opção possível: só 40 do dia, sem alinhar, 66,1%; com 80, 70,2%.
- Conferência independente: 0 diferenças em 32 pessoas.
- **Candidata para confirmar:** Stieger2021 (62 pessoas saudáveis, 7 a 11 sessões, 377 GB), nunca aberta. Imaginar as duas mãos x repouso em ordem misturada. A Fase 6 a descartou porque o "repouso" lá é um comando com retorno na tela; para esta pergunta, isso pesa menos.

## 2026-12-29 00:50 UTC | Fase 13 | protocolo e código, antes de baixar
- Pedido do Breno: "Rodar a Fase 13". Confirma, na Stieger2021 (62 pessoas saudáveis), a receita escolhida na Fase 12. Sessões 2, 4 e 7; tarefa cima (duas mãos) x baixo (repouso), ordem misturada.
- Testes sintéticos: 10 de 10. O critério dos rótulos embaralhados foi ajustado antes do envio, porque dava alarme falso em dados sintéticos bons.

## 2026-12-29 01:59 UTC | Fase 13 | encerrada pela regra de parada, sem pontuação
- Controle antes do alvo: 55,1% (p < 0,001). Causa principal: sorteio em pares, com 75,1% de trocas. Emenda 1 (`5da47d1`): conta equilibrada pela tentativa anterior, com o mesmo limite e sem segunda correção.
- Controle refeito: 51,6% (p 0,003). **Encerrada.** Nenhum acerto principal foi calculado. Conferido por código separado.
- Hipótese para o resto: tentativas curtas excluídas em proporção diferente por classe (33% e 18%).
- A Stieger2021 continua sem o resultado principal visto; os controles, sim.

## 2026-12-29 03:35 UTC | Fase 14 | protocolo e código, antes de baixar
- Pedido do Breno: "Rodar a Fase 14". Mesma pergunta da Fase 13, outro desenho, sessões 3, 5 e 6 da Stieger2021, nunca abertas.
- Pela sequência, sem EEG: blocos de 75 em pares, todos com uma tentativa de cada classe. Só a primeira do par é imprevisível (50,1% de trocas), e só ela será pontuada.
- Nenhuma tentativa excluída; janelas terminam antes de o cursor se mover. Se o controle antes do alvo falhar, a fase termina sem emenda.
- Testes sintéticos: 14 de 14.

## 2026-12-29 04:21 UTC | Fase 14 | integridade e congelamento
- 186 arquivos baixados e apagados depois de lidos. MD5 conferido; no `S57_Session_6.mat`, contra o código informado pelos autores, porque o Figshare não calculou o dele.
- **Antes do alvo: 50,1% (p 0,64). O controle passou.** Todos os pares completos, nenhuma cópia, rótulos embaralhados em 50,1%. Controle conferido por código separado.
- **Nenhum acerto principal foi calculado.**

## 2026-12-29 04:23 UTC | Fase 14 | rodada única e conferência
- Congelamento `6183878` enviado antes. T1 +1,54 [−0,03; 3,10], Holm 0,048; T2 +1,47 [0,62; 2,31], Holm 0,008. Passam, mas não chegam aos 2 pontos. Teto 67,2%.
- Conferência independente: 0 diferenças nas 62 pessoas.
- Origem do sinal em aberto: motores 65,0%, parte de trás 62,9%, testa 60,3%.

## 2026-12-29 04:29 UTC | Fase 15 | protocolo e código, antes de baixar
- Pedido do Breno: seguir e, ao terminar, registrar no Obsidian. Pergunta: o programa de cima/baixo lê a tarefa ou a posição do alvo?
- Treina em cima x baixo e testa na tarefa de quatro alvos da Stieger2021, nunca aberta. Pela sequência, sem EEG: quartetos com um alvo de cada; só o primeiro é imprevisível, e só ele será pontuado.
- Testes sintéticos: 13 de 13. Sinal da tarefa dá índice 0,54; sinal da posição, 0,00.

## 2026-12-29 04:55 UTC | Fase 15 | integridade e congelamento
- 186 arquivos baixados, conferidos por MD5 e apagados depois de lidos. Quartetos completos em 99,9%; a sessão 7 da pessoa 20 sai pela regra dos 95%.
- Antes do alvo: T1 −0,031 [−0,060; −0,001], Holm 0,14; T2 −0,036, Holm 0,15. **O controle passou pela regra fixada.** Ressalva escrita antes de pontuar: há uma leve tendência negativa em T1, contra a hipótese da tarefa. Conferido por código separado.
- **Nenhum resultado principal foi calculado.**

## 2026-12-29 04:57 UTC | Fase 15 | rodada única e conferência
- Congelamento `591bcf0` enviado antes. T1 +0,076 [0,040; 0,112], Holm 0,0004; T2 −0,030 [−0,090; 0,030], Holm 0,31. **Leitura fixada: inconclusivo.**
- Conferência independente: 0 diferenças. Leitura do arquivo bruto refeita em uma sessão da Fase 14 e uma da 15, com diferença relativa de até 3e-8. Na Fase 14, essa checagem não tinha sido feita na época.
- A base junta descansar e olhar para baixo; não serve para separar os dois.
