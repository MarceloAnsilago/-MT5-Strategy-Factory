# SF-O12.8A — relatório técnico para avaliação humana

Implementação experimental offline autorizada em 07/12/2026, America/Sao_Paulo,
sobre `6104ef7` (documental) e `2842c7c` (técnico), branch `sf-o12-offline`.
Pré-verificação: Git limpo, remoto origin GitHub na mesma revisão, `git fsck
--no-dangling` sem erro. [Autorização preservada byte a byte](SF_O12_8A_AUTHORIZATION.md).
Consultados encerramento O12.7, proposta A–H, preparação da D, contratos A/B/C/D,
roadmap e retomada. Nenhum subagente foi utilizado.

## Resultado e arquitetura

Novo módulo isolado compõe preparação privada C com cálculos B e admissão A,
publicando transição, consumo, memória e lote de intenções numa única troca de head.
Representação imutável versionada, oito tipos estruturais incluindo Stop Limit,
metadados explícitos e fixados por hash/revisão, unidades separadas, quatro políticas
de normalização, identidade determinística, idempotência volátil e temporalidade.
Não há efeito financeiro ou persistência definitiva de intenções.

[Contrato, arquitetura e inventário](SF_O12_8A_CONTRACT.md),
[matriz de aceitação e integração A–H](SF_O12_8A_ACCEPTANCE.md),
[preparação documental da B](SF_O12_8A_PREPARATION_FOR_B.md).

## Verificação

54 testes novos positivos e negativos, com oráculos independentes e fixtures
pequenas. Rodada direcionada final: 176 testes A/B/C/A-intenções aprovados,
sem falhas, erros ou skips; registro local `artifacts/SF_O12_8A_TARGETED.json`.
Única rodada consolidada executada por `python tests/validate_order_intents.py`;
resultado completo, IDs, integridade e hashes em [validação](SF_O12_8A_VALIDATION.json).
O relatório JSON é a fonte do resultado consolidado, sem ocultar falhas/skips.

Os 1.502 IDs anteriores são exigidos como subconjunto, sem editar testes históricos.
Auditoria compara todos os arquivos da base Git, permitindo somente acréscimos
delimitados ao roadmap/rastreador; código, contratos, runtimes, fórmulas e 201
históricos permanecem iguais. Catálogo exigido: 53 públicos/30 privados.
UTF-8 validado por decodificação estrita, ausência de BOM/replacement character
e hashes; a autorização é comparada integralmente com o anexo original.

## Medições combinadas

[Custos reproduzíveis](SF_O12_8A_COST.json), gerados por
`python tests/measure_order_intents.py`, sem benchmark de escala ou repetição de
medições históricas:

| Fixture | Trabalho | Entradas modeladas | Bytes canônicos/probatórios | Referências |
| --- | ---: | ---: | ---: | ---: |
| Mercado | 124.092 | 2.208 | 92.479 | 36 |
| Retry idempotente | 140.783 | 2.876 | 117.347 | 37 |
| Duas intenções independentes | 142.130 | 4.394 | 155.124 | 70 |
| Segunda transição e terceira intenção | 174.279 | 6.874 | 314.837 | 109 |

Sequência e replay somam cada um 316.409 unidades, com três intenções, dois eventos,
28 registros B e duas transições. [Reconstrução causal determinística](SF_O12_8A_REPLAY.json)
compara intenções, estado, registros e recibos completos. Pico tracemalloc medido
separadamente no JSON, sem equivalência com RSS ou com as entradas modeladas.
As cotas combinadas anteriores permanecem intactas; números são destas fixtures.

## Limitações e continuidade

Intenção não é ordem enviada, aceita, executada ou posição. Normalização estrutural
não prova aceite, margem, distância mínima, Bid/Ask ou suporte de tipo/validade.
Metadados e calendário das fixtures são sintéticos, sem autenticação da corretora.
Quantidade não é dimensionamento de risco. Session é referência declarada e candles
é validade pretendida; não se implementa expiração nem descoberta de suporte nativo.

Idempotência é em memória, numa Book sequencial. Descartar/reiniciar perde esse
índice; persistência A não é inferida da SQLite O12.7D. A integração usa a API interna
versionada `_prepare` da C congelada, que exigirá reavaliação se mudar em outra versão.
Não se fornece adaptador geral de runtimes experimentais, homologação multiativo,
escala, throughput ou garantia financeira exatamente uma vez. Continuam todas as
ressalvas O12.7 sobre PETR4, integral, replay, durabilidade, âncora externa e custos.

O12.8B–H e O12.9 não iniciadas. Sem CAS, GeraSet, Uni.mql5, MT5/Rico, MCP MT5,
compilação, backtest, envio, preenchimento simulado, posições, risco, merge,
scheduler ou cache global. Entrega técnica sujeita a avaliação humana; não declara
aprovação nem encerramento formal da A. Recibo local após commit/push:
`artifacts/SF_O12_8A_DELIVERY.json`. Próximo passo: avaliação humana desta A.
