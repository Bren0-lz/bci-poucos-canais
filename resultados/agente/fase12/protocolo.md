# Fase 12: plano (calibrar no começo de cada dia)

O Breno pediu a fase em 28/12/2026. Plano enviado **antes** de qualquer resultado dela.

**Esta fase é exploratória.** Usa cinco bases já abertas nas Fases 8 a 11, e parte das respostas já é conhecida. Nenhum resultado aqui vale como confirmação.

## Perguntas

Na Fase 11, treinar e testar na mesma sessão deu 68% no ReHand e na HS-Stroke. Em outro dia, 55%. Mas a conta da mesma sessão usava trechos futuros.

1. **Quanto disso se recupera em um uso real**, com só os primeiros minutos do dia?
2. **Onde se perde o resto?** No alinhamento, por não conhecer a sessão inteira, ou no treino, por não ter tentativas vizinhas das testadas?

## Dados

Liu2025 (21 pessoas), ReHand (19), sexto dedo (21), HS-Stroke (14) e mão afetada (20): **95 pacientes**. Mesmas exclusões das fases anteriores. A primeira sessão de cada pessoa é a calibração antiga; as seguintes são os dias de uso.

Método do ponto de partida da Fase 11: 7 eletrodos, 8–30 Hz, CSP + LDA, janelas de 2 s, filtro só de ida.

## Opções comparadas, sempre nas mesmas tentativas de teste

| Nome | Treino | Alinhamento |
|---|---|---|
| **ontem** | outros pacientes + calibração antiga (peso 16) | só o passado |
| **hoje + ontem** | o mesmo, mais os primeiros exemplos do dia (peso 16) | só o passado |
| **só hoje** | só os primeiros exemplos do dia | só o passado |
| ontem, sessão inteira | como *ontem* | média da sessão toda, com o futuro |
| só hoje, sessão inteira | como *só hoje* | média da sessão toda, com o futuro |
| ontem, recentrado | como *ontem*, com o corte recentrado da Fase 11 | só o passado |
| teto, alinhamento real | a própria sessão em 5 blocos, com tentativas futuras | só o passado |
| teto | a própria sessão em 5 blocos, com tentativas futuras | média da sessão toda |

As três primeiras são possíveis em uso real, com rótulos na calibração. As de sessão inteira e os tetos **não são**; servem para achar onde se perde.

- **Calibração do dia: 40 exemplos**, metade repouso, de 6 a 9 minutos conforme a base. Também 20 e 80 (este só em ReHand, sexto dedo e HS-Stroke, as que têm sessões longas).
- **Teste:** do exemplo 41 em diante. Na comparação com 80, do 81 em diante, para todas as opções.
- Sessão com menos de 20 exemplos de teste sai.

## Comparações principais

Unidade: pessoa, média das sessões. Wilcoxon bilateral, Holm para duas.

1. **hoje + ontem (40) − ontem:** vale a pena calibrar todo dia?
2. **ontem, sessão inteira − ontem:** quanto se perde no alinhamento?

O resto é descritivo: demais opções, por base, com AUC. A AUC mostra se o programa ordena bem e só erra o corte.

**Leitura combinada antes:** se *hoje + ontem* não ganhar ao menos 2 pontos na média, não recomendo calibrar todo dia, mesmo com p < 0,05. A margem é escolha minha.

## Verificações

Testes sintéticos antes de rodar; rótulos embaralhados; conferência das duas comparações principais por código separado.

## Emenda 1, antes de qualquer resultado com dados reais

Os testes sintéticos mostraram que **"só hoje, sessão inteira" não usa o futuro.** Com uma referência única para o treino e o teste, o CSP + LDA dá as mesmas notas, seja qual for a referência. A opção equivale a **não alinhar**, e é possível em uso real. Passa a se chamar **"só hoje, sem alinhar"**. A conta é a mesma.

As comparações principais não mudam.
