# SF-O12.8B — matriz de aceitação

Classe `LifecycleAcceptance`, arquivo `tests/test_order_lifecycle.py`.
Oráculos usam horários explícitos relativos à emissão causal conhecida, pedido 10,
fills declarados 4@10, 3@12, 3@14: acumulados 4/7/10, restantes 6/3/0 e PMP final
11.8. Não usam fonte de preço, mercado ou gerador automático de fills.

| Caso | Teste (prefixo test_) | Resultado exigido |
| --- | --- | --- |
| A | A_register_intention | Reconstrução A e estado registered |
| B | B_proposed_no_execution | proposed sem fill |
| C | C_ack_not_acceptance | acknowledged ainda registered |
| D | D_acceptance_no_fill | accepted; quantidade aceita pode permanecer None |
| E | E_pending | pending explícito |
| F | F_activation_not_fill | activated sem execução |
| G | G_first_partial | 4 executados, 6 restantes |
| H | H_second_partial | 7 executados, 3 restantes |
| I | I_total | 10 executados, zero restante |
| J | J_weighted_average | PMP manual 11.8 |
| K | K_overfill | Excesso rejeitado sem publicação |
| L | L_duplicate_fill | Mesmo fill não soma; mesmo evento é duplicate |
| M | M_event_identity_conflict | Mesmo ID divergente, até com hash recalculado, rejeitado |
| N | N_unlinked_event | Intenção não resolvível rejeitada |
| O | O_before_availability | Consulta anterior à disponibilidade rejeitada |
| P | P_out_of_order | Sem vínculo rejeita; lacuna causal admitida em quarentena |
| Q | Q_simultaneous_ambiguous | Simultaneidade sem sequência suficiente requer reconciliação |
| R | R_explicit_rejection | Recusa local/solicitação/ordem separadas |
| S | S_unknown_result | Comunicação/sem resposta/desconhecido preservam incerteza |
| T | T_cancel_request_not_confirmation | Cancelamento pedido sem confirmação |
| U | U_fill_during_cancellation | partial e cancellation processing coexistem |
| V | V_cancel_confirmed_remaining | 4 executados + 6 cancelados, zero restante |
| W | W_cancel_rejected | Recusa de cancelamento preserva ordem |
| X | X_reported_expiry | 4 executados + 6 expirados |
| Y | Y_late_fill_after_terminal | Fill tardio após cancelamento/expiração em quarentena |
| Z | Z_forbidden_transition | Market não ativa como Stop |
| AA | AA_units | Unidade divergente sem conversão |
| AB | AB_metadata | Hash/revisão divergente rejeitado |
| AC | AC_independent_orders | Duas intenções e dois acumulados separados |
| AD | AD_scope_isolation | Estratégia/instância divergentes rejeitadas |
| AE | AE_atomicity | Mesmo head/seal/fills após falha |
| AF | AF_combined_limits | Trabalho, entradas, bytes e registros bloqueiam |
| AG | AG_replay | Reconstrução e raiz idênticas; orçamento cumulativo |
| AH | AH_no_financial_execution | Declarações sintéticas; sem send/position/simulate |

Testes adicionais cobrem os oito tipos A, quantidade aceita menor que a solicitada,
excesso sobre aceita, fill ID conflitante, ocorrência tardia, simultaneidade ordenada,
incerteza de cancelamento, fill sem preço/ID, grade/zero, correção bloqueada, origem
real recusada, prova adulterada, replay divergente, duplicatas/rejeições no replay,
independência do contexto decimal ambiente, fonte A adulterada, opt-in/cotas,
imutabilidade, ausência de ativação declarada, contradição temporal, teto cumulativo
de replay, rejeição que não pode apagar parcial, falta de aceite, falta de pedido
de cancelamento, proibição de retry automático, duplicatas após terminal, motivo
ausente, corrida fill total/cancelamento, ordens independentes em outra sequência,
reutilização histórica de IDs, venue divergente e PMP fora da grade de tick.

Resultados individualizados e preservação dos 1.556 IDs prévios constam na
[validação consolidada](SF_O12_8B_VALIDATION.json). [Replay pequeno](SF_O12_8B_REPLAY.json)
inclui declarações, resultados de admissão e estados; [custos](SF_O12_8B_COST.json)
separam construção, eventos, acumulado e reconstrução.
