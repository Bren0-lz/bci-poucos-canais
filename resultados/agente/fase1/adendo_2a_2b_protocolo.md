# Adendo às Fases 1 e 2: direção do efeito na 2a e na 2b

Escrito e enviado antes de calcular qualquer método novo nessas bases e **antes de conhecer os resultados da Fase 2 no Lee2019**.
O Breno liberou o acesso a `lampx.tugraz.at`, e a checagem que ficou pendente na Fase 1 passou a ser possível.

- **Papel:** exploratório. São 9 pessoas por base: **sem teste de significância**, sem rótulo e sem mudar as decisões das Fases 1 e 2.
  A 2a e a 2b já foram usadas neste projeto; não são bases intocadas.
- **Dados:** `carregar()` e `preparar()` do código original, com `--ordem=cron`. Calibração: primeira sessão. Teste: última. Montagens da própria base:
  22, 8 e 3 canais na 2a; 3 canais na 2b.
- **Condição para prosseguir:** `fixo` coincide com `transf` em `resultados/cron_2a_compacto.csv` e `cron_2b_compacto.csv`, pessoa a pessoa, com 20, 40, 80
  tentativas e calibração completa (diferença até 1e-9).
- **Fase 1:** `cumulativo` x `fixo` (40 tentativas) e `zero_cumulativo` x `zero_fixo`. As demais variantes da Fase 1 também são relatadas.
- **Fase 2:** as mesmas variantes do protocolo da Fase 2 contra `csp_lda`, com 40 e com zero tentativas. Não constava daquele protocolo.
- **Parâmetros:** os já declarados (`n0`, C = 1,0, RPA etc.), sem nenhum ajuste.
- **Relato:** média dos dois lados, diferença média, menor e maior diferença individual, quantas pessoas melhoram e pioram. "Mesma direção" quer dizer
  diferença média acima de zero; com 9 pessoas isso não confirma nem refuta o efeito.
