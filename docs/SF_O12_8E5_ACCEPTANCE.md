# E.5 — matriz dos 40 critérios originais

Textos preservados da autorização E. Cada critério tem teste individual e estado
no [resultado final executável](SF_O12_8E5_ACCEPTANCE.json): aprovado, parcial,
bloqueado ou não executado. Os 40 testes mínimos passaram no desenvolvimento;
a consolidação final é a evidência da entrega. Escopo sintético, pequeno e offline.

| ID | Critério original | Teste |
|---:|---|---|
| 1 | GTC sem expiração artificial. | `test_01_gtc` |
| 2 | Expiração por sessão. | `test_02_session` |
| 3 | Pausa intrassessão sem expiração indevida. | `test_03_break` |
| 4 | Sessão noturna. | `test_04_night` |
| 5 | Encerramento antecipado. | `test_05_early` |
| 6 | Expiração por timestamp. | `test_06_timestamp` |
| 7 | Fronteira temporal exata. | `test_07_boundary` |
| 8 | Validade de um candle. | `test_08_one_candle` |
| 9 | Validade de três candles. | `test_09_three_candles` |
| 10 | Validade de cinco candles. | `test_10_five_candles` |
| 11 | Validade em múltiplos timeframes. | `test_11_multitimeframe` |
| 12 | Lacuna de dados. | `test_12_gap` |
| 13 | Cancelamento antes da ativação. | `test_13_cancel_pending` |
| 14 | Cancelamento após ativação. | `test_14_cancel_activated` |
| 15 | Cancelamento de fase Limit. | `test_15_cancel_limit_phase` |
| 16 | Cancelamento após fill parcial. | `test_16_partial_cancel` |
| 17 | Fill entre solicitação e confirmação. | `test_17_fill_during_cancel` |
| 18 | Cancelamento rejeitado. | `test_18_cancel_rejected` |
| 19 | Cancelamento duplicado. | `test_19_duplicate` |
| 20 | Alteração válida de preço. | `test_20_price` |
| 21 | Alteração inválida de preço. | `test_21_price_invalid` |
| 22 | Alteração válida de quantidade. | `test_22_quantity` |
| 23 | Quantidade inferior ao executado. | `test_23_below_executed` |
| 24 | Revisão obsoleta. | `test_24_stale_revision` |
| 25 | Substituição válida. | `test_25_replacement` |
| 26 | Substituição rejeitada. | `test_26_replacement_rejected` |
| 27 | Cancelamento não confirmado. | `test_27_cancel_unconfirmed` |
| 28 | Corrida entre expiração e fill. | `test_28_expiry_fill` |
| 29 | Corrida entre cancelamento e ativação. | `test_29_cancel_activation` |
| 30 | Corrida entre alteração e fill. | `test_30_revision_fill` |
| 31 | Eventos simultâneos sem ordenação verificável. | `test_31_ambiguous` |
| 32 | Identidade divergente. | `test_32_identity` |
| 33 | Evidência adulterada. | `test_33_tampered_evidence` |
| 34 | Calendário incompatível. | `test_34_calendar` |
| 35 | Falha atômica de publicação. | `test_35_atomic_publication` |
| 36 | Duas ordens com validade independente. | `test_36_independent_validity` |
| 37 | Preservação dos cenários recuperados D.1. | `test_37_regressions` |
| 38 | Replay determinístico. | `test_38_replay` |
| 39 | Invariância de prefixo. | `test_39_prefix` |
| 40 | Bloqueio por capacidade sem publicação parcial. | `test_40_capacity` |

Oito testes adicionais verificam memória/máxima confirmada, indicador/distância,
invalidação/substituição causal, revisão após fill parcial, ativação versus alteração/
expiração, terminais/fatos tardios, substituição após fill e adulteração de revisão/
disponibilidade de calendário/perfil. A aprovação técnica dos testes não é aprovação
humana automática nem homologação para backtest prolongado.

[Contrato e delimitações](SF_O12_8E5_CONTRACT.md),
[relatório](SF_O12_8E5_REPORT.md), [validação](SF_O12_8E5_VALIDATION.json).
