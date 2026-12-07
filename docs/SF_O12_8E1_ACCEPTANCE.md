# E.1 — matriz de aceitação

Os IDs abaixo pertencem a `test_operational_evidence.OperationalEvidenceTests`.
A consolidação em `SF_O12_8E1_VALIDATION.json` registra os resultados efetivos.

| Requisito | Evidência dirigida |
|---|---|
| Cenário histórico mantido | test_historical_block_unchanged |
| Recuperação, quantidades, zero fills/consumo, margem | test_cancel_recovery_manual |
| Reconstrução integral, fontes, eventos, raízes, segmentos | test_cancel_replay_full_material |
| Duas Limit IOC | test_two_limit_equivalence_and_replay |
| Market/Buy Stop | test_mixed_equivalence_and_replay |
| Duas Market IOC | test_market_equivalence_and_replay |
| Histórico resolvível, digest/ordinal/raiz/escopo inválidos | test_segment_resolution_and_tampering |
| Canonicalização exata e coeficientes | test_stream_exact_canonical_and_traffic |
| Opt-in e cotas não ampliáveis | test_opt_in_and_limits |
| Falha de integridade no manifesto candidato | test_atomic_injected_segment_failure |
| Falha na publicação candidata | test_atomic_publication_capacity |
| Resultado adulterado no replay | test_replay_tampered_expected |
| Invariância causal de segmentos de prefixo | test_causal_segment_prefix |
| Referência de outro experimento | test_foreign_source_reference_rejected |
| Auditoria histórica adulterada | test_retained_audit_alteration_rejected |
| Falha de bytes durante serialização | test_stream_capacity_blocks_during_traversal |
| Cota real insuficiente, head e provas anteriores preservados | test_actual_reduced_quota_preserves_old_head |

Curva progressiva e primeiro bloqueio: `SF_O12_8E1_GROWTH.json`. O replay usa
orçamento cumulativo; tamanhos posteriores ao primeiro bloqueio não são executados.
O crescimento usa monitoramento sem ativação de uma Stop admitida, com registros
operacionais causais e observações novas; não implementa funcionalidades da E.

Não se declara aceitação dos 40 critérios funcionais da E ou homologação geral
de escala. Aprovação da arquitetura e retomada funcional dependem de avaliação humana.
