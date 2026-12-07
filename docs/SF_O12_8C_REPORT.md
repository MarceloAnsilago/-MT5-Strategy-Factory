# SF-O12.8C — relatório técnico para avaliação humana

07/12/2026, America/Sao_Paulo. Base aprovada `16a2743`, branch `sf-o12-offline`,
diretório `C:\estrategia`. [Autorização integral](SF_O12_8C_AUTHORIZATION.md)
preservada byte a byte. Git inicialmente limpo, remoto na mesma revisão e
`git fsck --no-dangling` sem erro. Coleta inicial confirmou os 1.626 IDs anteriores,
201 históricos e catálogo 53/30, sem repetir testes/medições históricas nessa conferência.

Consultados contrato A, relatório/contrato/preparação/custos/replay B, proposta
A–H, encerramento O12.7 e roadmap. [Aprovação técnica B](SF_O12_8B_APPROVAL.md)
registrada formalmente; A/B seguem aprovadas apenas experimentalmente offline.

## Entrega e decisões

Novo módulo isolado `market_simulation_v1.py`: modelo causal opt-in de Buy/Sell
Market com cotações sintéticas verificáveis, Ask/Bid por lado, slippage obrigatório,
liquidez declarada compartilhada e FOK/IOC. RETURN e OHLC adiados explicitamente.
Nenhum envio real, simulador financeiro completo ou substituição do Strategy Tester.

[Arquitetura e contratos completos](SF_O12_8C_CONTRACT.md),
[matriz de aceitação](SF_O12_8C_ACCEPTANCE.md),
[preparação documental da D](SF_O12_8C_PREPARATION_FOR_D.md).
O contrato distingue intenção, Request, observação, política, pools/consumos,
resultado, eventos, estado B e provas. Origem pública do produtor é
market_model_simulation; a projeção explícita B preserva seu formato histórico
synthetic_fixture sem alegar que a fixture manual B é um modelo ou dado real.
Não há novo enum/máquina de estados financeiros nem escrita direta de estado executado.

O instante as_of deve coincidir com a entrega da primeira cotação elegível.
Não há execução retroativa nem salto para preço posterior melhor. Mesma timestamp
exige ordem declarada verificável; mercado/continuidade/cotação/liquidez ausentes
ficam indisponíveis. Dados observados/autenticados não são admitidos pelo modelo
inicial; completude, capacidade e sequências são premissas sintéticas explícitas.

## Testes e integridade

70 novos testes positivos/negativos com oráculos manuais. A única consolidação
completa executou **1.696 testes**, todos aprovados, zero falhas/erros/skips.
Ela terminou antes da tentativa de interrupção anunciada durante a revisão.
Após essa execução, a revisão identificou que a identidade da execução precisava
vincular também o consumo/contexto causal anterior. O ajuste localizado e o
contraexemplo reforçado foram validados em **316 testes direcionados**, incluindo
todos os 70 da C, novamente sem falhas/erros/skips. A suíte completa não foi repetida.

Assim, o resultado consolidado antecede esse último endurecimento; a versão final
tem validação direcionada posterior, sem alegar uma segunda consolidação. Logs e
hashes anteriores/posteriores ficam preservados em
`artifacts/SF_O12_8C_CONSOLIDATION_BEFORE_IDENTITY_FIX.json` e registros direcionados.
[Validação final, IDs e distinção de evidências](SF_O12_8C_VALIDATION.json).
`python tests/validate_market_simulation.py --finalize-targeted` apenas coleta IDs
e reaudita integridade/UTF-8/resultados; não executa novamente a suíte.

Auditoria exige todos os 1.626 IDs anteriores, 201 históricos e catálogo 53/30.
Compara todos os arquivos da base, permitindo somente acréscimos ao roadmap e
rastreador. Contratos, fórmulas, runtimes, testes e CAS anteriores permanecem.
UTF-8 validado estritamente, sem BOM/caractere de substituição; autorização
comparada integralmente com o anexo. Não foram usados subagentes.

## Medições e replay

`python tests/measure_market_simulation.py` produz
[custos](SF_O12_8C_COST.json) e [replay](SF_O12_8C_REPLAY.json), sem benchmark de escala.

| Operação pequena | Trabalho | Entradas | Bytes canônicos/probatórios |
| --- | ---: | ---: | ---: |
| Criação com fonte de duas intenções | 143.770 | 4.310 | 183.834 |
| Primeiro FOK: 10 preenchidos | 245.080 | 40.658 | 553.294 |
| Segundo FOK, mesmo pool esgotado: rejeitado | 244.864 | 40.600 | 820.762 |
| Retry idempotente | 24.178 | 8.828 | 358.148 |
| IOC: 4 preenchidos, 6 cancelados, slippage de um tick | 262.969 | 53.813 | 561.276 |

Criação + dois Requests FOK + retry: **657.892** unidades; replay integral:
**657.892**, mesmo estado, IDs e pool com consumo total 10. Caso IOC independente:
replay **392.681**, preço manual Ask 10.10 + tick .05 = **10.15**, 4 executados e
6 cancelados. Custos financeiros permanecem None; spread não é cobrado novamente.
Pico tracemalloc separado no JSON, sem equivalência a RSS.

Limitação efetivamente observada: lote de duas IOC, pedidos 10+10 e liquidez 15,
bloqueou em **106.132 entradas tentadas**, sem trocar head nem publicar fill,
estado ou consumo. Não se oculta esse limite pequeno nem se infere capacidade de
escala; cotas não foram ampliadas e não houve refatoração geral de desempenho.

## Limitações e continuidade

Modelo sintético não homologa corretora, liquidez, fila, slippage, custos ou MT5.
Somente PETR4/integral admitidos operacionalmente; multiativo e adaptador geral
dos runtimes experimentais continuam não homologados. Uma transição operacional
por decisão continua vigente. Books B por execução retêm fontes duplicadas e seus
custos; sequências maiores podem bloquear. Cotações futuras amplas também consomem
capacidade de validação, mesmo sem participar da seleção passada.

Estado, identidade, resultado e consumo são locais, voláteis e sequenciais, sem
garantia após reinício ou exatamente uma vez financeiro. Cada Model é um experimento
independente; não há ledger global de liquidez entre Models/estratégias distintas.
Replay depende de fontes/pedidos/observações/resultados originais preservados;
JSON diagnóstico não é persistência definitiva. Unavailable/rejected/blocked não
publicam eventos financeiros e não são tentativas de retry financeiro automático.

Sem gatilhos de pendentes, posições, netting/hedging, risco, stops/targets/trailing,
lucro/patrimônio, persistência de ordens, alteração de GeraSet/Uni.mql5, MT5/Rico,
MCP MT5, compilação, backtest nativo, merge, scheduler ou cache global.
D–H e O12.9 não iniciadas. C aguarda avaliação humana, sem declarar aprovação
ou encerramento formal. Recibo local após commit/push/Git limpo:
`artifacts/SF_O12_8C_DELIVERY.json`. Não iniciar automaticamente a D.
