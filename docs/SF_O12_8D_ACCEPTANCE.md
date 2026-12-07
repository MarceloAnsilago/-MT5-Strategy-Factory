# SF-O12.8D — matriz de aceitação

Oráculos manuais e fixtures pequenas; resultado final em SF_O12_8D_VALIDATION.json.

| Caso | Teste | Disposição |
| --- | --- | --- |
| A | `test_A_buy_stop_waiting` | Cobertura dirigida positiva/negativa; conferir validação final |
| B | `test_B_buy_stop_activated` | Cobertura dirigida positiva/negativa; conferir validação final |
| C | `test_C_sell_stop_waiting` | Cobertura dirigida positiva/negativa; conferir validação final |
| D | `test_D_sell_stop_activated` | Cobertura dirigida positiva/negativa; conferir validação final |
| E | `test_E_buy_limit` | Cobertura dirigida positiva/negativa; conferir validação final |
| F | `test_F_sell_limit` | Cobertura dirigida positiva/negativa; conferir validação final |
| G | `test_G_buy_limit_never_above` | Cobertura dirigida positiva/negativa; conferir validação final |
| H | `test_H_sell_limit_never_below` | Cobertura dirigida positiva/negativa; conferir validação final |
| I | `test_I_buy_stop_limit_activation` | Cobertura dirigida positiva/negativa; conferir validação final |
| J | `test_J_sell_stop_limit_activation` | Cobertura dirigida positiva/negativa; conferir validação final |
| K | `test_K_later_limit_phase_both_sides` | Cobertura dirigida positiva/negativa; conferir validação final |
| L | `test_L_buy_stop_gap_observed_execution` | Cobertura dirigida positiva/negativa; conferir validação final |
| M | `test_M_sell_stop_gap_observed_execution` | Cobertura dirigida positiva/negativa; conferir validação final |
| N | `test_N_buy_limit_gap_improvement` | Cobertura dirigida positiva/negativa; conferir validação final |
| O | `test_O_sell_limit_gap_improvement` | Cobertura dirigida positiva/negativa; conferir validação final |
| P | `test_P_stop_limit_gap_no_executable_limit` | Cobertura dirigida positiva/negativa; conferir validação final |
| Q | `test_Q_activation_never_fill_same_observation` | Cobertura dirigida positiva/negativa; conferir validação final |
| R | `test_R_pre_admission_quote_not_used` | Cobertura dirigida positiva/negativa; conferir validação final |
| S | `test_S_simultaneous_without_sequence` | Cobertura dirigida positiva/negativa; conferir validação final |
| T | `test_T_duplicate_observation` | Cobertura dirigida positiva/negativa; conferir validação final |
| U | `test_U_divergent_command_identity` | Cobertura dirigida positiva/negativa; conferir validação final |
| V | `test_V_missing_invalid_quote` | Cobertura dirigida positiva/negativa; conferir validação final |
| W | `test_W_last_not_substituted` | Cobertura dirigida positiva/negativa; conferir validação final |
| X | `test_X_known_zero_liquidity` | Cobertura dirigida positiva/negativa; conferir validação final |
| Y | `test_Y_unknown_liquidity` | Cobertura dirigida positiva/negativa; conferir validação final |
| Z | `test_Z_partial` | Cobertura dirigida positiva/negativa; conferir validação final |
| AA | `test_AA_fok_insufficient` | Cobertura dirigida positiva/negativa; conferir validação final |
| AB | `test_AB_ioc_remainder` | Cobertura dirigida positiva/negativa; conferir validação final |
| AC | `test_AC_shared_liquidity_capacity_atomic` | Bloqueio atômico demonstrado; concorrência funcional impedida pela cota |
| AD | `test_AD_ambiguous_priority` | Cobertura dirigida positiva/negativa; conferir validação final |
| AE | `test_AE_frozen_high` | Cobertura dirigida positiva/negativa; conferir validação final |
| AF | `test_AF_frozen_low` | Cobertura dirigida positiva/negativa; conferir validação final |
| AG | `test_AG_percentage` | Cobertura dirigida positiva/negativa; conferir validação final |
| AH | `test_AH_indicator_distance` | Cobertura dirigida positiva/negativa; conferir validação final |
| AI | `test_AI_metadata_incompatible` | Cobertura dirigida positiva/negativa; conferir validação final |
| AJ | `test_AJ_tampered_evidence` | Cobertura dirigida positiva/negativa; conferir validação final |
| AK | `test_AK_late_capacity_failure_atomic` | Cobertura dirigida positiva/negativa; conferir validação final |
| AL | `test_AL_combined_limits` | Cobertura dirigida positiva/negativa; conferir validação final |
| AM | `test_AM_replay` | Cobertura dirigida positiva/negativa; conferir validação final |
| AN | `test_AN_future_prefix_invariance` | Cobertura dirigida positiva/negativa; conferir validação final |
| AO | `test_AO_no_ohlc_trajectory` | Cobertura dirigida positiva/negativa; conferir validação final |
| AP | `test_AP_no_financial_execution` | Cobertura dirigida positiva/negativa; conferir validação final |
| AQ | `test_AQ_unsupported_validity` | Cobertura dirigida positiva/negativa; conferir validação final |
| AR | `test_AR_prior_causal_context_bound` | Cobertura dirigida positiva/negativa; conferir validação final |

Os demais testes cobrem mínimo reduzido por percentual, amplitude, estrutura
confirmada, retries antigos, contexto anterior, latência após ativação, isolamento,
admissão já negociável, relação Stop Limit, slippage fora do limite, liquidez
ausente na ativação, RETURN/opt-in, replay adulterado, integridade e contexto Decimal.

**Limitação:** AC não está aceito como concorrência concluída. O teste verifica
a falha integral sem efeitos parciais. Market/Stop misto também bloqueia na medição.
Isso impede conclusão integral da D e requer autorização da proposta de capacidade.
Não se transforma um teste de bloqueio aprovado em homologação da capacidade.
