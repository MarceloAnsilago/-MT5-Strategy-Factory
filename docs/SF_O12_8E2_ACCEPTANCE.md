# E.2 — matriz integral dos 40 critérios originais

Gate obrigatório atingido durante cancelamento rejeitado seguido de nova
solicitação/confirmacão de duas Stop Limit ativadas. Desenvolvimento interrompido;
esta matriz não declara atendimento integral da E. Testes novos em
`test_order_controls.OrderControlTests`; regressões aprovadas ficam preservadas.

| Nº | Critério original | Estado efetivo nesta entrega |
|---:|---|---|
| 1 | GTC sem expiração artificial | Parcial: admissão GTC histórica explícita preservada; sem política E nova |
| 2 | Expiração por sessão | Pendente |
| 3 | Pausa intrassessão | Pendente |
| 4 | Sessão noturna | Pendente |
| 5 | Encerramento antecipado | Pendente |
| 6 | Expiração por timestamp | Pendente; declaração B expired não satisfaz |
| 7 | Fronteira temporal exata | Pendente de política de validade |
| 8 | Um candle | Pendente |
| 9 | Três candles | Pendente |
| 10 | Cinco candles | Pendente |
| 11 | Múltiplos timeframes | Pendente |
| 12 | Lacuna de dados | Pendente de produtor de validade |
| 13 | Cancelar antes de ativar | Exercitado: test_cancel_before_activation_and_terminal_duplicate |
| 14 | Cancelar após ativar | Exercitado: test_simple_two_activated_limit_phase_cancellation |
| 15 | Cancelar fase Limit | Exercitado: mesmo teste, duas Stop Limit ativadas |
| 16 | Cancelar após fill parcial | Pendente no produtor E.2; B histórica preservada |
| 17 | Fill entre pedido e confirmação | Exercitado com fill total: test_fill_between_request_and_confirmation_preserved; parcial pendente |
| 18 | Cancelamento rejeitado | Exercitado no prefixo; confirmação de nova solicitação bloqueada por capacidade |
| 19 | Cancelamento duplicado | Exercitado: test_duplicate_and_divergent_identity e terminal duplicate |
| 20 | Alteração válida de preço | Pendente |
| 21 | Alteração inválida de preço | Pendente |
| 22 | Alteração válida de quantidade | Pendente |
| 23 | Quantidade abaixo do executado | Pendente de alteração E |
| 24 | Revisão obsoleta | Parcial: test_stale_state_guard; revisão de ordem não implementada |
| 25 | Substituição válida | Pendente |
| 26 | Substituição rejeitada | Pendente |
| 27 | Cancelamento não confirmado | Exercitado: solicitação/início não encerram execução; unknown requer reconciliação |
| 28 | Expiração versus fill | Pendente |
| 29 | Cancelamento versus ativação | Parcial: ordenação controle/observação; matriz completa de corridas pendente |
| 30 | Alteração versus fill | Pendente |
| 31 | Simultaneidade sem ordenação | Exercitado: test_simultaneous_without_order |
| 32 | Identidade divergente | Exercitado: test_duplicate_and_divergent_identity |
| 33 | Evidência adulterada | Parcial: divergência do comando rejeitada; segmentos E.1 preservados; demais produtores pendentes |
| 34 | Calendário incompatível | Pendente de política E |
| 35 | Falha atômica | Exercitado: test_atomic_candidate_segment_failure e gate real |
| 36 | Validades independentes | Pendente; duas ordens canceladas não demonstram políticas independentes |
| 37 | Cenários D.1 preservados | Regressão, equivalência aprovada e consolidação final |
| 38 | Replay determinístico | Parcial: cancelamento simples e prefixo admitido; reconstrução determinística do bloqueio |
| 39 | Invariância de prefixo | Exercitada para comandos parciais: test_prefix_segments_resolve_after_control |
| 40 | Capacidade sem publicação parcial | Exercitado: test_rejected_cancel_retry_capacity_atomic |

Adicionais: 14 testes novos, incluindo opt-in/cotas herdados, guardas estrangeiras,
provas limitadas, unknown e preservação de fills. Não se implementaram setups A–H,
preços por indicador/distância ou políticas de validade para contornar o bloqueio.
