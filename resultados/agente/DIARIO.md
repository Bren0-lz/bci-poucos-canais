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
