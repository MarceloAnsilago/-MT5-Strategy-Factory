# SF-O12.8B — relatório técnico para avaliação humana

07/12/2026, America/Sao_Paulo. Base aprovada `37d4cc8`, branch `sf-o12-offline`,
diretório `C:\estrategia`. [Autorização integral](SF_O12_8B_AUTHORIZATION.md)
preservada byte a byte. Git inicialmente limpo, remoto origin na mesma revisão,
`git fsck --no-dangling` sem erro. Coleta inicial sem execução confirmou os 1.556
IDs anteriores, 201 históricos e catálogo 53/30. Consultadas todas as referências
obrigatórias, incluindo contratos operacionais O12.7 e roadmap vigente.

[Aprovação técnica formal da A](SF_O12_8A_APPROVAL.md) registrada sem modificar os
relatórios históricos. B entregue experimentalmente offline, aguardando avaliação
humana; não declara sua própria aprovação ou encerramento formal da O12.8.

## Implementação e limites

Novo módulo isolado `order_lifecycle_v1.py`, opt-in. Reconstrói intenções pela A
original e admite somente eventos explicitamente declarados em manifesto sintético
fixado. Publicação atômica em memória de estado, auditoria, evento e contadores.
Quatro eixos representam execução, solicitação, cancelamento e reconciliação;
19 tipos de eventos distinguem ack, aceite, parcial, terminal, rejeição e desconhecido.

[Arquitetura, inventário e matriz de transições](SF_O12_8B_CONTRACT.md),
[aceitação](SF_O12_8B_ACCEPTANCE.md), [preparação documental C](SF_O12_8B_PREPARATION_FOR_C.md).
Fills individuais preservam IDs e preços informados. Quantidade aceita opcional,
acumulado/remaining/cancelled/expired e PMP são verificáveis, sem posição ou lucro.
Ids/vínculos, conservação de quantidade e disponibilidade são validados.
Ordem causal ambígua, evento tardio ou fato novo após terminal fica em quarentena;
nenhuma quantidade é inferida. Correção explícita fica bloqueada para contrato futuro.

## Testes e integridade

70 testes novos positivos/negativos, com valores/horários manuais e oráculos
independentes. Desenvolvimento usa testes direcionados; única rodada consolidada
final por `python tests/validate_order_lifecycle.py`. [Validação](SF_O12_8B_VALIDATION.json)
é a fonte dos resultados, 1.556 IDs anteriores, casos individuais e hashes.
Registros direcionados locais: `artifacts/SF_O12_8B_TARGETED.json` e log correspondente.

Auditoria compara todos os arquivos da base Git; únicas alterações anteriores
admitidas são acréscimos ao roadmap/rastreador. Preserva fórmulas, contratos,
runtimes, testes e 201 históricos, catálogo 53 públicos/30 privados. Autorização
comparada integralmente com o anexo; UTF-8 decodificado estritamente, sem BOM nem
caractere de substituição. Limites anteriores não foram ampliados.

## Medições pequenas e replay

`python tests/measure_order_lifecycle.py` produz [custos](SF_O12_8B_COST.json) e
[replay](SF_O12_8B_REPLAY.json), com duas intenções/ordens independentes e 15 eventos
declarados, incluindo dois fills parciais, cancelamento, fill tardio e desconhecido.
Oráculo da primeira ordem: 4@10 + 3@12 = 7 executados, 3 cancelados, zero restante,
PMP=76/7 em precisão decimal 34. Segunda ordem não recebe execução inferida.

| Medição | Trabalho |
| --- | ---: |
| Construção, incluindo reconstrução causal A | 146.612 |
| Maior operação individual | 21.201 |
| Soma dos 15 eventos | 281.614 |
| Construção + sequência | 428.226 |
| Replay completo da mesma sequência | 428.226 |

Cada operação ficou nas cotas de trabalho, entradas, bytes e referências, com
registro detalhado no JSON. Retidos 2 estados, 15 auditorias e 2 fills, além da
fonte causal A e fixture. Pico tracemalloc separado, sem equivalência a RSS.
Não houve benchmark de escala nem repetição de medições históricas.

## Diagnóstico e continuidade

Declaração sintética não é evento autenticado de corretora nem resultado de modelo
de mercado. Metadados permanecem sintéticos, PETR4/integral continuam a referência
restrita e multiativo/adaptador geral não estão homologados. Validação de preço e
granularidade de fill é estrutural para estas fixtures, sem alegar suporte real.
Não há gatilho de Stop, liquidez, spread, custo, slippage, execução financeira real,
simulador, posição, netting/hedging ou gerenciamento de risco.

Idempotência/atomicidade são voláteis e sequenciais. Reconciliação é estado de
incerteza, sem algoritmo de resolução; correções aguardam contrato próprio.
Replay precisa das fontes, entregas e resultados originais; custos crescem com
auditorias e podem bloquear sequências maiores. Não há checkpoint, restauração
persistente, garantia após reinício ou exatamente uma vez financeiro.

Sem subagentes, CAS, GeraSet/Uni.mql5, MT5/Rico/MCP MT5, compilação, backtest,
merge, scheduler ou cache global. C–H e O12.9 não iniciadas. Após commit/push e
Git limpo, registrar recibo local `artifacts/SF_O12_8B_DELIVERY.json` e encerrar
para avaliação humana; não iniciar automaticamente a C.
