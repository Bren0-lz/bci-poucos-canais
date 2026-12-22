# Fase 5: o ganho da EEGNet se confirma em uma base nova?

**Pelo critério congelado, sim: confirma.** A EEGNet acertou 73,2% e o CSP+LDA, 59,2% (+14,0 pontos [+10,6; +17,3], p < 0,0001).

**Mas a auditoria mostra que esse ganho não deve ser lido como "decodifica melhor a imagética motora".** Nesta base, a rede se apoia sobretudo numa resposta curta, de 4 a 8 Hz, presa ao fim do vídeo que mostra a tarefa.
Com a janela 1 s mais tarde, ainda durante a imagética, a mesma rede cai para 54%, abaixo do CSP+LDA. Num uso real, sem o vídeo, essa resposta pode não existir.

As duas frases valem juntas: o teste foi declarado antes e deu positivo; a explicação veio depois e limita o que ele significa.

## Teste principal, único (medido aqui)

WBCIC-SHU, 7 canais, calibração nas 40 primeiras tentativas da sessão mais antiga, teste na mais recente, 50 pessoas.

| | Acerto [IC95] | Mediana | 70% ou mais | Até 58% |
|---|---|---|---|---|
| `eegnet` (média de 3 sementes) | 73,16 [69,4; 77,0] | 73,4 | 31 | 9 |
| `base` (CSP+LDA, `cumulativo`) | 59,20 [56,1; 62,3] | 56,0 | 7 | 31 |
| **Diferença** | **+13,96 [+10,61; +17,30]** | | | |

Wilcoxon p < 0,0001; 42 pessoas melhoram, 8 pioram. Critério fixado antes (diferença positiva e p < 0,05): **atendido**. As três sementes dão de 72,9% a 73,4%.

**Poder:** o desvio das diferenças foi de 11,8 pontos, o dobro do Lee2019. Com 50 pessoas, o menor ganho detectável com 80% de poder era de 4,8 pontos, e não os 2,3 previstos. O ganho medido passou disso.

## Auditoria (obrigatória porque o ganho passou de 8 pontos)

Feita **depois** do resultado. Não mudou nenhum número e não refez a rodada.

**Não achei vazamento nem erro de programa:**

| Verificação | Resultado |
|---|---|
| Previsões refeitas por código separado, uma tentativa por vez | base: 0 de 40.312 diferem; rede com zero tentativas: 0 de 61.068 |
| Rótulos embaralhados nesta base | de 49,1% a 50,0% |
| Pessoas do grupo de teste em treino ou validação | nenhuma, nas 18 redes |
| Recortes repetidos entre sessões | nenhum em 30.591 tentativas |
| Código congelado | 13 SHA-256 conferem; pontuado uma única vez |

O código separado não refaz o treino nem o ajuste com 40 tentativas.

**De onde vem o acerto** (diagnóstico; redes sem retreino, zero tentativas, última sessão):

| Sinal de teste | WBCIC-SHU | Lee2019 |
|---|---|---|
| 4–40 Hz (original) | 73,1 | 72,3 |
| 8–30 Hz, faixa clássica da imagética | **61,4** | 71,3 |
| 4–8 Hz | **68,9** | 50,5 |
| 30–40 Hz | 50,1 | 50,0 |

| Janela | WBCIC-SHU: `eegnet` / `base` | Lee2019: `eegnet` / `base` |
|---|---|---|
| Original | 73,1 / 59,1 | 72,1 / 69,4 |
| 1 s mais tarde | **54,1 / 56,7** | 70,1 / 67,7 |

A coluna de bandas do Lee2019 é da Fase 4b, com 8 canais; a de janelas, da Fase 5a, com 7.

- Na WBCIC-SHU, a média do sinal de 4–8 Hz difere entre as classes a partir de 1,5 s, quando o vídeo acaba e a imagética começa, e some por volta de 3 s. A janela de 2 a 4 s pega o fim dessa resposta. A forma é parecida entre as pessoas (positiva em 48 de 51).
- Ela tem a mesma polaridade nos dois lados da cabeça, o que não é o padrão típico de movimento horizontal dos olhos. Pode ser resposta visual aos vídeos, que são diferentes para cada mão, piscada, movimento vertical dos olhos ou preparo do movimento. **A causa não foi determinada:**
  os canais dos olhos existem na base, mas não foram extraídos.
- **Limite do diagnóstico:** as redes não foram retreinadas na janela tardia nem em 8–30 Hz. Uma rede treinada assim poderia acertar mais. Isso não foi testado.
- **No Lee2019** a rede mantém o acerto na janela tardia e não depende de 4–8 Hz. O ganho das Fases 4b e 5a não tem a mesma explicação.

## Adendo de 22/12/2026: com retreino, a leitura muda em parte

O diagnóstico acima usou redes sem retreino. Retreinadas com código separado (exploratório, 1 semente por grupo, 40 tentativas), as redes deram:

| Base e condição | `eegnet` − `base` [IC95] |
|---|---|
| WBCIC-SHU, janela original, 4–40 Hz (repete a rodada principal) | +13,8 [+10,4; +17,2] |
| WBCIC-SHU, janela original, 8–30 Hz | +8,6 [+6,0; +11,2] |
| WBCIC-SHU, 1 s mais tarde, 4–40 Hz | −0,5 [−1,9; +0,9] |
| WBCIC-SHU, 1 s mais tarde, 8–30 Hz | +0,1 [−1,3; +1,5] |
| Lee2019, janela original, 8–30 Hz | +2,6 [+1,0; +4,3] |

- **Continua valendo:** longe da pista, a rede não tem vantagem nesta base, nem retreinada.
- **Corrigido:** a vantagem não vem só de 4–8 Hz. Sem essa faixa ela cai de 14,0 para 8,6 pontos, mas não some. Onde este resumo diz que em 8–30 Hz a rede fica perto do CSP+LDA, isso só vale sem retreino.
- A causa segue indeterminada. Números em `wbcic/diagnostico_retreino.txt`.

## Secundários: só descritivos, nenhum confirma nada

IC95 sem correção.

| Comparação | Última sessão | Sessão do meio |
|---|---|---|
| `eegnet` − `base`, 40 tentativas | teste principal | +16,7 [+13,3; +20,1] |
| `eegnet` − `base`, zero tentativas | +14,0 [+10,5; +17,5] | +16,2 [+12,8; +19,7] |
| `eegnet_ens` − `base`, 40 tentativas | +14,3 [+10,9; +17,8] | +17,4 [+13,9; +21,0] |
| `eegnet_ens` − `base`, zero tentativas | +14,4 [+10,9; +17,9] | +16,8 [+13,3; +20,3] |
| **`cumulativo` − `fixo`** (CSP+LDA), 40 tentativas | +3,7 [+2,0; +5,3] | +2,1 [+0,7; +3,5] |
| **`cumulativo` − `fixo`** (CSP+LDA), zero tentativas | +3,1 [+1,7; +4,5] | +1,9 [+0,9; +3,0] |

- A atualização causal da Fase 1 ficou acima do alinhamento fixo nas quatro situações, na mesma direção do Lee2019, da 2a e da 2b. É descritivo, e o acerto continua baixo: 59,2% contra 55,5% no melhor caso.
- Diferença principal por pessoas: +12,3 [+7,5; +17,1] nas 25 cuja numeração das sessões coincide com a data e +15,6 [+10,7; +20,5] nas outras 25.
- A sessão do meio é do mesmo dia da calibração em 12, 16 e 51.
- As comparações com `eegnet` têm a mesma ressalva da resposta à pista.

## Dados perdidos

- 153 arquivos baixados, com tamanho e SHA-256 conferidos. As datas dos cabeçalhos confirmam a ordem das sessões, sem divergência.
- **Pessoa 35, primeira sessão:** inválida, com C3 e Cz parados em 120 de 200 tentativas. Pela regra fixada antes, ela sai das comparações com 40 tentativas. Por isso são 50 pessoas, e não 51.
- **Pessoa 3, última sessão:** 36 tentativas inválidas (C3 parado), fora dos dois lados; pontuada nas outras 164.
- Outras 9 tentativas já faltavam na base. Ninguém foi excluído por desempenho.

## O que não se pode concluir

- **Que a EEGNet decodifique melhor a imagética motora nesta base.** Em 8–30 Hz, sem retreino, ela fica perto do CSP+LDA.
- **Que 73% se repitam num uso real**, em que não há um vídeo diferente para cada mão antes do comando.
- Que o ganho do Lee2019 seja falso: lá os mesmos diagnósticos não apontam essa dependência. Mas ele continua sem uma confirmação limpa.
- Que o CSP+LDA seja inútil. Treinado só com dados da própria pessoa, dentro da mesma sessão, ele acerta 60,8% [57,3; 64,3]: a base parece difícil para esse método, com estes 7 canais e esta janela.
- Qual é a origem da resposta de 4–8 Hz.

## O que isso muda para o projeto

- `eegnet` cumpre a regra formal, mas **não recomendo adotá-la como nova base só com este resultado**. A decisão é do Breno.
- O próximo passo lógico seria um protocolo novo, declarado antes: janela longe da pista, faixa de 8–30 Hz nos dois métodos e controle com os canais dos olhos. A WBCIC-SHU **deixou de ser base intocada**; servirá para entender, não para confirmar.

## Base, licença e citação

WBCIC-SHU: Yang, B. et al. *A multi-day and high-quality EEG dataset for motor imagery brain-computer interface*. Scientific Data, 2025. doi:10.1038/s41597-025-04826-y. Obtida do espelho NEMAR `nm000348`, versão 1.0.6, doi:10.82901/nemar.nm000348.
Licença CC-BY-4.0 nos metadados do espelho (o README original menciona ODC-BY). Nenhum EEG, peso de rede, data ou hora de gravação foi publicado aqui.

## Como reproduzir

```bash
PY=<python com mne> PYT=<python com torch> bash experimentos/fase5_rodar.sh <METADADOS> <PASTA_DE_TRABALHO>      # cerca de 2h30
python experimentos/testes/auditoria_fase5.py <PASTA_DE_TRABALHO>
python experimentos/testes/diagnostico_teta_fase5.py <PASTA_DE_TRABALHO>/dados <DADOS_LEE_7>
python experimentos/testes/diagnostico_janela_fase5.py <PASTA_DE_TRABALHO>/dados <PASTA_DE_TRABALHO>/prev
```

Números completos em `wbcic/numeros.txt`; auditoria em `wbcic/auditoria.txt`.
