# Fase 8: proposta de teste em pacientes depois do AVC

**Proposta para decisão do Breno.** Nada foi executado: nenhum EEG baixado, nenhum acerto calculado. Foram lidos os três artigos originais e os metadados do espelho NEMAR. Os limites numéricos são **sugestões**.

**Ideia central:** o método das Fases 1 a 6 foi feito com pessoas jovens e saudáveis. Ele funciona em pacientes? E quanto do acerto publicado com pacientes resiste a uma avaliação rigorosa?

## 1. Por que reabilitação

- **Imaginar o movimento é o próprio exercício.** Não existe um substituto simples, como o rastreador de olhos era para o controle de aparelhos.
- **O início é conhecido.** O sistema convida, e a pessoa tenta. Os 21,5 falsos por minuto da [Fase 6](../fase6/resumo.md) pesam menos.
- **O que o sistema precisa saber é se a pessoa está imaginando ou não**, para dar retorno na hora certa. Por isso, o teste principal é **imaginar x repouso**.

**O que a literatura diz** (terceiros, via PubMed): em 72 ensaios com 2.906 pacientes, terapias com BCI melhoraram a função do braço, com certeza de baixa a moderada e muita variação entre estudos ([Xu et al., 2026](https://doi.org/10.2196/92940)). Uma melhora clínica **não** é medida aqui.

## 2. As bases, e o que descobri lendo os originais

| | **Liu2025** (`nm000270`) | **Liu2024** (`nm000158`) | **HEFMI-ICH** (`nm000347`) |
|---|---|---|---|
| Pessoas | 27, de 1 a 12 meses após o AVC | 50 declaradas, até 30 dias após o AVC | 20 com hemorragia e 17 saudáveis |
| Tarefa | imaginar andar x repouso | mão esquerda x direita | mão esquerda x direita |
| Por pessoa | 80 tentativas (2 pessoas com 100) | 40 | de 30 a 90 |
| **Ordem** | **sorteada**, 10 e 10 por gravação | **sempre alternada**, igual para todos | **sempre alternada**, igual para todos |
| Tamanho | 6,2 GB | 0,7 GB | 2,8 GB |
| Papel | **teste principal** | segundo teste | descritivo |

**Problemas encontrados, que mudam o desenho:**

1. **Liu2024 pode ter 47 pacientes, e não 50.** O espelho avisa que os sujeitos 5, 15 e 49 parecem cópias dos sujeitos 4, 11 e 47. Os autores foram consultados e, até a versão lida, não havia resposta. Sem tirá-los, a mesma pessoa ficaria no treino e no teste.
2. **Nenhuma das três testa outro dia para a mão.** No HEFMI-ICH, as "sessões" são gravações seguidas, do mesmo dia. No Liu2025, o espelho só traz a primeira avaliação; as de depois do tratamento existem no depósito original, que não foi verificado.
3. **No HEFMI-ICH, faltavam rótulos no EEG**, e os autores os completaram com um modelo da sequência. Versões antigas do espelho também misturavam pessoas; a 1.0.5 corrigiu.
4. **O que aparece na tela difere entre as classes.** No Liu2024, é o vídeo de cada mão, durante toda a imagética. No Liu2025, um número com círculo laranja na imagética e um círculo preto no repouso. É a mesma armadilha da [Fase 5](../fase5/resumo.md).
5. **As avaliações publicadas são dentro da mesma sessão.** No Liu2025, cada tentativa foi cortada em duas metades, e as metades foram sorteadas entre treino e teste. O artigo não diz que as mantém juntas. Se não manteve, há vazamento.

**Acertos publicados:** Liu2025, 78,9% na primeira avaliação; Liu2024, 55,6% com CSP+LDA e 72,2% com janela e faixa escolhidas por otimização. No HEFMI-ICH, o artigo mostra só gráficos.

**Sobre a ordem alternada.** Um decodificador que olha uma tentativa por vez não enxerga a ordem. O risco é outro: o paciente **já sabe** qual lado vem depois, e o sinal da tentativa anterior, sempre do lado oposto, pode sobrar na atual. Nessas duas bases, não dá para separar isso da imagética por completo.

## 3. Perguntas e testes

| | Pergunta | Base | Teste |
|---|---|---|---|
| **T1** | O método distingue imaginar de repouso em pacientes? | Liu2025, 27 | acerto contra 50% |
| **T2** | O sinal vem da área motora, e não da tela ou dos olhos? | Liu2025, 27 | canais motores contra canais visuais e dos olhos |
| **T3** | Distingue esquerda de direita sem calibrar? | Liu2024, 47 | acerto contra 50% |

Unidade: pessoa. Wilcoxon bilateral, com correção de Holm para os três. Uma rodada, com código congelado.

**Como ler o conjunto:**

| Resultado | Conclusão |
|---|---|
| T1 e T2 passam | o método detecta imagética em pacientes; vale planejar um estudo próprio |
| T1 passa, T2 não | há sinal, mas ele pode vir da tela ou dos olhos; **não** chamar de imagética |
| T1 não passa | o método não se transfere para pacientes, e esse também é um resultado publicável |

T3 não decide sozinho: por causa do vídeo e da ordem, um resultado positivo não prova imagética.

**Não proponho uma meta de acerto.** Não encontrei um valor mínimo aceito para que o retorno ajude na reabilitação. O relatório traz a média, o intervalo e quantas pessoas superam o acaso: em 60 tentativas, pelo menos 37 acertos.

## 4. Método, sem ajustar nada nos pacientes

- **O mesmo decodificador da Fase 6:** filtro causal de 8–30 Hz, alinhamento atualizado durante o uso, CSP+LDA e janelas de 2 s que começam 1, 2 e 3 s depois do início da tarefa. No Liu2024, que tem 4 s de tarefa, só 1 e 2 s.
- **Canais:** FC3, FC4, C3, Cz, C4, CP3 e CP4. Falta o CPz nas duas bases principais. São os mesmos 7 da Fase 5. No HEFMI-ICH, os mais próximos: FC5, FC6, C3, Cz, C4, CP5 e CP6.
- **Treino:** todos os outros pacientes. No Liu2025, mais as 20 primeiras tentativas da pessoa, cerca de 4 minutos, e teste nas demais. No Liu2024, sem calibrar, porque há só 40 tentativas.
- **Como imaginar x repouso é a tarefa do detector da Fase 6**, nenhum parâmetro novo é preciso.

## 5. Controles

| Controle | O que revela |
|---|---|
| Só O1, Oz, O2, PO3, POz e PO4, mais os canais dos olhos (Liu2025) | se a tela ou os olhos bastam. É o T2 |
| Janela **antes** da pista | no Liu2025 tem de dar 50%. Nas bases alternadas, acima de 50% indica antecipação ou resto da tentativa anterior |
| Acerto conforme o início da janela | se depende do começo da tarefa |
| Só 4–8 Hz | se vem de resposta visual lenta |
| Rótulos embaralhados e sinal sintético | se o programa vaza informação |
| Comparar todas as pessoas entre si, nas três bases | se há outras cópias |

**Parar antes de pontuar se:** no Liu2025, a janela antes da pista se afastar de 50%; ou aparecerem outras cópias que os metadados não explicam.

## 6. A auditoria: quanto a avaliação infla o acerto?

Secundário, descritivo. No Liu2025, com o **mesmo** classificador e só dados da própria pessoa, comparar:

1. metades de tentativa sorteadas entre treino e teste;
2. metades da mesma tentativa sempre juntas, em sorteio;
3. treino só com o passado, em ordem de gravação.

A diferença entre 1 e 3 é a inflação causada pela forma de avaliar. Que esse tipo de problema existe em EEG já é conhecido: em outro tipo de tarefa, resultados celebrados desapareceram quando a ordem dos estímulos foi sorteada ([Li et al., 2020](https://doi.org/10.1109/TPAMI.2020.2973153)). Ainda **não verifiquei** se alguém já mediu isso nestas bases de AVC: a busca no PubMed não achou, mas não é uma revisão completa.

**Outros secundários, em lista fechada:** alinhamento fixo x atualizado; treinar com saudáveis do Lee2019 em vez de pacientes, ou com os dois (Liu2024); saudáveis x pacientes no HEFMI-ICH, treinando na primeira gravação e testando nas seguintes; resultado do Liu2024 com e sem as três possíveis cópias.

**Não será feito:** relacionar acerto com gravidade ou local da lesão. Com 20 a 27 pessoas e muitas variáveis, qualquer achado seria frágil.

## 7. Limites

- **Potência:** com 27 pessoas, detecta-se um efeito de cerca de 0,56 desvio-padrão ou mais; com 47, de 0,42 (80% de poder, antes da correção).
- **Não testa outro dia**, que é o ponto forte da Fase 1.
- Liu2025 é perna, não braço, e o repouso é uma tarefa pedida, não espontânea.
- Os pacientes conseguiam cooperar. Os mais graves não estão nas bases.
- **Nada aqui mostra benefício clínico.**

## 8. Licença, custo e decisões

**Licença:** Liu2024 é CC-BY-4.0. Liu2025 é CC-BY-NC-ND-4.0 no espelho: permite analisar e citar, mas não uso comercial nem redistribuir versões modificadas. No HEFMI-ICH há **divergência**: o artigo diz CC-BY e o espelho, CC-BY-NC-ND. Trato como a mais restritiva. Nenhum EEG nem peso treinado será publicado.

**Ética:** são dados públicos e anônimos. Confirme com o orientador se a instituição exige algum registro.

**Custo:** 9,7 GB de download e CPU, sem serviço pago. Porte parecido com o da Fase 6.

**O Breno precisa decidir:**
1. Rodar a Fase 8 com este desenho?
2. O foco em **imaginar x repouso** faz sentido para a sua pesquisa, mesmo sendo com a perna?
3. Avisar os autores se a verificação achar outros problemas nas bases? Eu só relataria aqui; o contato seria seu.

## Fontes

- Liu et al., *Scientific Data*, 2025: [imagética de marcha em 27 pacientes](https://doi.org/10.1038/s41597-025-04618-4). Lido na íntegra, pelo PubMed.
- Liu et al., *Scientific Data*, 2024: [50 pacientes com AVC agudo](https://doi.org/10.1038/s41597-023-02787-8). Lido na íntegra, pelo PubMed.
- Shi et al., *Scientific Data*, 2025: [HEFMI-ICH](https://doi.org/10.1038/s41597-025-06100-7). Lido na íntegra, pelo PubMed.
- Avisos sobre cópias e mistura de pessoas: `README.md` de `nm000158` (v1.0.6) e `nm000347` (v1.0.5), no NEMAR.
- Xu et al., 2026, e Li et al., 2020: só os resumos, pelo PubMed.
