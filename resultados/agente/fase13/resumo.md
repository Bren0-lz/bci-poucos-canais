# Fase 13: a calibração no próprio dia se confirma em pessoas novas?

**Não sabemos. A fase parou antes de medir isso.** Um controle feito para detectar problemas reprovou duas vezes, e o protocolo mandava encerrar sem pontuar. **Nenhum acerto principal foi calculado.**

A receita da Fase 12 (calibrar com os primeiros minutos do dia) continua **exploratória, sem confirmação**.

## O que o controle mostrou

O controle treina e testa com os 2 s de sinal **antes de o alvo aparecer**. Como a pessoa ainda não sabe o que fazer, o acerto tem de ser 50%.

| | Acerto antes do alvo [IC95] | p | |
|---|---|---|---|
| Primeira verificação | 55,1% [53,6; 56,7] | < 0,001 | **para** |
| Com a conta corrigida (Emenda 1) | 51,6% [50,5; 52,7] | 0,003 | **para de novo** |

62 pessoas saudáveis da Stieger2021, sessões 4 e 7. Refeito por código separado, com os mesmos números.

## O que há na base

**1. A ordem não é um sorteio livre (medido aqui).** As classes trocam em **75,1%** das tentativas seguidas. Um sorteio livre daria cerca de 50%. Um sorteio em pares, com um "cima" e um "baixo" por par, daria exatamente 75%. Quem sabe a tentativa anterior acerta a próxima em 3 de cada 4 vezes.

O cérebro pode guardar um resto da tentativa anterior ou antecipar a seguinte. Corrigir a conta para isso derrubou o acerto de 55,1% para 51,6%: **a sequência explicava a maior parte.**

**2. Sobrou um pouco, e a causa provável é do nosso próprio desenho (hipótese).** Tiramos as tentativas em que o cursor durou menos de 1,5 s. Isso excluiu **33% das de repouso e 18% das de duas mãos**. O estado do cérebro antes do alvo pode influenciar quão rápido a tentativa acaba. Se for assim, a exclusão, por si só, cria uma diferença entre as classes antes do alvo. Não testei.

## Por que parar, se sobrou só 1,6 ponto

- A margem que chamamos de útil é de 2 pontos. Um viés de 1,6 é quase do mesmo tamanho.
- Eu havia escrito, antes de refazer o controle, que não haveria segunda correção. Ir corrigindo até o controle passar tiraria o valor dele.

## O que se aproveita

- **Para o projeto:** a receita não deve ser prometida. O que existe é o resultado exploratório da Fase 12, em 95 pacientes.
- **Para a auditoria das bases:** é um caso novo da armadilha da ordem. "Misturada" não quer dizer imprevisível. E a verificação antes da pista achou o problema em uma base muito usada.
- **A base ainda serve para a mesma pergunta.** O resultado principal não foi visto. Um desenho novo precisaria: manter **todas** as tentativas, com janelas que terminem antes de qualquer uma acabar; equilibrar pela anterior desde o começo; e passar no controle antes de pontuar.

## Verificações

| Item | Resultado |
|---|---|
| Controle refeito por código separado | 55,14% e 51,60%, iguais |
| Cópias | nenhuma em 186 sessões |
| Testes sintéticos | 13 de 13. No caso feito para o problema, a conta comum é enganada (64%) e a equilibrada não (49%) |
| Download | 186 arquivos, conferidos por MD5; relidos uma vez para obter a sequência completa |

Base: Stieger et al., 2021, [doi](https://doi.org/10.1038/s41597-021-00883-1). Nenhum EEG foi publicado aqui.

```bash
python experimentos/testes/teste_fase13.py <PASTA_NOVA> testes.txt
python experimentos/fase13_dados.py baixar <LISTA.json> <COVS>
python experimentos/fase13_dados.py ordem <LISTA.json> <COVS>
python experimentos/fase13_confirma.py integridade <COVS> <SAIDA>
python experimentos/testes/conferencia_controle_fase13.py <COVS>
```
