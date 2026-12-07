# SF-O12.8D.1 — matriz de aceitação e equivalência

Resultados efetivos: `SF_O12_8D1_VALIDATION.json`, custos, replay e equivalência
nos JSON próprios. Todos os testes anteriores permanecem intactos.

| Requisito | Teste novo / evidência |
| --- | --- |
| Duas IOC Market: 10 + 5, cancelamento 5, pool 15 | `test_market_ioc_manual_and_replay` |
| Duas Limit IOC: prioridade 100/99, preço 9, pool 15 | `test_two_limit_ioc_manual` |
| Market preenche; Stop ativa sem fill prematuro | `test_mixed_causality_and_shared_exhaustion` |
| Continuidade com pool novo elegível | `test_mixed_later_available_pool` |
| Latência após ativação | `test_activated_phase_latency` |
| Fonte adulterada | `test_source_tampering` |
| Manifesto, referência, envelope adulterados | `test_retained_manifest_tampering` |
| Raiz/prefixo/revisão/experimento/referência inexistente | `test_extension_rejections` |
| Extensão muda prefixo | `test_extension_cannot_change_old_event` |
| Identidade de evento com conteúdo divergente | `test_event_identity_with_divergent_content` |
| Evidência indisponível | `test_unavailable_evidence` |
| Falha integridade/capacidade na segunda ordem | `test_second_order_failure_atomic` |
| Bloqueio real por cota reduzida, sem head parcial | `test_actual_capacity_failure_atomic` |
| Retry não consome novamente / comando divergente | `test_idempotence_no_extra_liquidity`, `test_divergent_command_identity` |
| Prefixo futuro e prefixo adulterado | `test_future_prefix`, `test_changed_prefix` |
| Stop/Stop Limit/Limit IOC equivalentes à D histórica | `test_individual_equivalence` e `SF_O12_8D1_EQUIVALENCE.json` |
| C individual: eventos/estados/IDs exatamente iguais | `test_market_single_exact_event_identity` |
| Replay completo dos cinco cenários D e cenário C | `test_replay_all_pending`, teste Market e `SF_O12_8D1_REPLAY.json` |
| Resultado esperado adulterado | `test_replay_tampered_result` |
| Fonte reconstruída independente de endereço Python | `test_reconstructed_source_without_python_identity` |
| Falha na ativação da segunda ordem | `test_second_order_activation_failure_atomic` |
| Opt-in e proibição de ampliar cotas | `test_opt_in_and_quotas` |

Os testes usam valores manuais independentes para os cenários antes bloqueados.
Equivalência compara campos financeiros/causais exatos, políticas originais e
preços completos, mantendo mapeamento explícito das identidades técnicas novas.
Os bloqueios históricos 106.132/103.134/100.027 continuam registrados e seus
runtimes/testes originais não recebem a ponte nova automaticamente.
