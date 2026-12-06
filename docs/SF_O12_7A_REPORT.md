# SF-O12.7A — identidade e consumo único de eventos

Entrega experimental offline de 06/12/2026, America/Sao_Paulo, sobre `e026a1e`,
branch `sf-o12-offline`, base técnica `bc1837a`. Autorização integral preservada
byte a byte em [SF_O12_7A_AUTHORIZATION.md](SF_O12_7A_AUTHORIZATION.md).

Foram conferidos workspace limpo, branch, remoto coincidente e `git fsck --full`.
O fsck encontrou somente objetos dangling, sem corrupção apontada. A implementação
é aditiva: nenhum arquivo da base aprovada foi modificado. Os hashes de todos os
arquivos anteriores são conferidos no validador, incluindo contratos, runtimes,
fórmulas, 201 históricos, CAS, GeraSet, Uni.mql5 e evidências históricas.

## Resultado técnico

Contrato opt-in `sf-strategy-events-1`: representação imutável, identidade nativa
separada de query consumidora, admissão por verificação/replay integral, compromisso
de prefixo e consumo idempotente em memória. Lotes são atômicos em caso de falha;
ordem e tratamento de eventos antigos são explícitos. Não há estado de negociação.
Arquitetura, API, políticas e modelo de custos estão no
[contrato](SF_O12_7A_CONTRACT.md).

O diagnóstico F é reproduzido com H1 confirmado às 10:00 e consultas M5 às 10:00 e
10:05 de 06/01/2026: primeiro consumo aceito, segunda consulta duplicada, mesma
identidade nativa e apenas um registro. `consumer_query` e referência à avaliação
distinguem consultas. Dois cruzamentos nativos com os mesmos valores são distintos.
Pivô/fractal mantém confirmação posterior à origem. Breakout e retest mantêm seus
acontecimentos próprios; gates preservam emissão somente na fronteira nativa.

## Matriz de aceitação e validação

Os métodos `test_A_...` a `test_T_...` em `tests/test_event_consumption.py`
correspondem diretamente aos critérios A–T da autorização. U–AH ampliam negativos,
transição explícita, CrossBelow, simultaneidade de direções, Touch/Rejection,
fractal, revisões, quotas reduzidas, consulta tardia de duplicata e telemetria adulterada.

| Grupo | Evidência |
|---|---|
| A–F | H1/M5, dois cruzamentos, persistência, regras/estratégias/instâncias/partições, instrumento |
| G–L | Confirmação, disponibilidade, prova ausente/adulterada, indisponibilidade, idempotência, atomicidade |
| M–R | Ordem, extensão/revisão, pivô causal, breakout/retest, gates temporais |
| S–T | Memória/trabalho e replay determinístico |
| U–AH | Casos adicionais positivos/negativos e invariantes de fronteira |

Ressalva do critério F: separação entre instrumentos é testada na função pura de
identidade e pela rejeição de vínculo incompatível. O auditor herdado limita datasets
a PETR4; consumo real de um segundo ativo não foi homologado. Essa parte é uma
limitação explícita, não aprovação artificial de admissão multiativo.

Oráculos dos testes usam vetores pequenos conhecidos, horários manuais e resultados
esperados independentes da função de identidade/ledger. Os testes não recalculam a
identidade esperada copiando o hash de implementação; verificam igualdade/invariância
e separação sob mudanças controladas. Negativos verificam ausência de registros.

Rodada direcionada: `python -m unittest discover -s tests -p test_event_consumption.py -q`.
Custos pequenos: `python tests/measure_event_consumption.py`.
Rodada consolidada final: `python tests/validate_event_consumption.py`.
Resultado efetivo, IDs distintos, matriz e UTF-8 estrito:
[SF_O12_7A_VALIDATION.json](SF_O12_7A_VALIDATION.json).
O log completo fica em `artifacts/SF_O12_7A_FINAL_TESTS.log`.

Resultado efetivo: **1.369 testes distintos, 1.367 aprovados e duas falhas**;
os **34 testes novos passaram**. A suíte integral não está verde, e a entrega não
declara os 1.335 anteriores atualmente aprovados. As duas falhas são
`SelectionAcceptance.test_CF_frozen_contracts` e
`EvidenceDiagnostics.test_no_native_runtime_changes`: suas listas históricas de
arquivos permitidos não incluem a atualização documental de
`docs/research/RESEARCH_STATUS.md` realizada no fechamento `e026a1e`.

Ambas foram reproduzidas com os próprios testes em worktree isolada e limpa de
`e026a1e`, sem esta implementação. Não são falhas matemáticas novas nem foram
ignoradas ou convertidas em sucesso. Todos os 600 arquivos rastreados da base atual
continuam idênticos. O diagnóstico e os hashes dos logs estão em
[SF_O12_7A_BASELINE_DIAGNOSTIC.json](SF_O12_7A_BASELINE_DIAGNOSTIC.json).
Os testes históricos permanecem intactos; adequar suas fronteiras documentais sem
enfraquecer integridade requer tratamento explícito posterior. A avaliação humana
deve considerar essa pendência e a limitação multiativo antes de aprovar a subetapa.

Uma tentativa de consolidação foi interrompida antes de concluir para corrigir a
contabilização de telemetria fornecida pelo chamador. O custo canônico das duas
provas é derivado do replay; metadado adulterado não pode conceder crédito de cota.
O teste AH cobre esse caso. A consolidação final abrange a implementação corrigida.
Após a execução, apenas relatório/diagnóstico e metadados de validação foram
atualizados; a auditoria final de arquivos/UTF-8 foi repetida sem nova suíte.

## Capacidade e limitações

[SF_O12_7A_COST.json](SF_O12_7A_COST.json) registra custos combinados e pico Python
de fixtures pequenas, bloqueios com cotas reduzidas, diagnóstico H1/M5 e uma amostra
de compatibilidade por runtime experimental. Não houve benchmark de escala repetido.
Tempos com tracing são observações únicas, não promessa de velocidade.

O integral é a única entrada inicial suportada. Uma amostra de cruzamento manteve
valor nas alternativas G e provas nativas verificadas nas segmentadas; ingestão
experimental permanece recusada até existir adaptador que contabilize seus custos.
Não se reabriu otimização da O12.6. Restrições de 5.000+ e demais ressalvas anteriores
continuam válidas. O modelo combinado é deliberadamente conservador e reduz a
capacidade admissível; não é uma medição exata de RSS/CPU.

Sem consumo único após reinício, persistência, concorrência, reentrada financeira ou
eventos arbitrários derivados de composições. Evidência resolvível depende da retenção
externa do pedido original. Revisões/proveniência declaradas não autenticam mercado.
Essas limitações devem orientar a avaliação humana da entrega.

## Interfaces futuras, sem implementação antecipada

O12.7B poderá receber `Record.event` e seu vínculo resolvível, identidade nativa,
origem/confirmação/disponibilidade e ordinal para especificar memória do candle de
sinal e seus estados. OHLC congelado e estados operacionais não são implementados
aqui. Checkpoint matemático continua memória de cálculo, sem significado de posição.

O12.7C deverá especificar transição pura de estado anterior + evento admitido +
parâmetros, usando ordem e idempotência explícitas, sem deduzir direção financeira
do desempate lexical deste contrato. Não existe tal máquina nesta entrega.

O12.7D deverá persistir atomicamente estado e consumo, versões, watermarks,
compromissos e vínculos probatórios, com restauração/replay e interrupções testadas.
O ledger atual não oferece exportação/restauração operacional nem garantia pós-reinício.

Zero subagentes, MT5/Rico, MCP de MT5, compilação MQL5, backtest, merge, ordens,
posições, stops, targets, cache global ou scheduler. O12.7B/C/D, O12.8 e posteriores
não foram iniciadas. Encerrar após commit/push e confirmação de Git limpo, para
avaliação humana desta subetapa.
