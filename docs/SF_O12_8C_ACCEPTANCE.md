# SF-O12.8C — matriz de aceitação

`tests/test_market_simulation.py`, classe MarketAcceptance. Oráculos manuais:
Bid=10, Ask=10.10, tick=.05, point=.01; spread=.10=2 ticks=10 pontos; dois ticks
adversos dão Buy=10.20 e Sell=9.90. Pedido 10/IOC com capacidade 4 resulta em
4 executados + 6 cancelados; FOK com capacidade 9 rejeita sem consumir.

| Caso | Teste (prefixo test_) | Evidência |
| --- | --- | --- |
| A | A_buy_ask | Compra em 10.10 |
| B | B_sell_bid | Venda em 10 |
| C | C_nonzero_spread | .10 / 10 pontos / 2 ticks, sem dupla cobrança |
| D | D_explicit_slippage | Dois ticks adversos em ambos os lados |
| E | E_missing_policy | Política ausente rejeitada |
| F | F_invalid_quote | Cruzada, negativa e fora de tick |
| G | G_stale | Disponibilidade atrasada além da idade permitida |
| H | H_before_intention | Cotação anterior não é elegível |
| I | I_not_yet_available | Cotação futura indisponível |
| J | J_next_eligible | Primeira após a elegibilidade |
| K | K_simultaneous_unordered | Timestamp igual sem sequência bloqueado |
| L | L_latency | Elegibilidade acrescida de 500 ms |
| M | M_price_gap | Gap preservado, sem fill no preço do sinal |
| N | N_closed_market | Fechado permanece indisponível |
| O | O_required_side_missing | Bid/Ask exigido ausente |
| P | P_last_not_bid_ask | Last não substitui cotação |
| Q | Q_full | 10 executados, consumo 10 |
| R | R_partial | 4 executados + 6 cancelados, fases B completas |
| S | S_insufficient_liquidity | Sem liquidez ilimitada |
| T | T_zero_liquidity | Zero distinto de ausente; IOC cancela todo pedido |
| U | U_unavailable_liquidity | None não é zero |
| V | V_fok_rejection | FOK insuficiente sem consumo |
| W | W_ioc_remainder | IOC preenche 3 e cancela 7 |
| X | X_competing_orders | Prioridade explícita; volume usado uma vez |
| Y | Y_unresolved_priority | Empate/ausência bloqueia |
| Z | Z_idempotence | Retry não troca head nem soma fill |
| AA | AA_divergent_identity | Mesma key/política divergente rejeitada |
| AB | AB_incompatible_units_instrument | Instrumento/unidade/provedor/metadados |
| AC | AC_no_implicit_price_normalization | Off-grid rejeitado, sem arredondamento |
| AD | AD_tampered_evidence | Prova adulterada rejeitada |
| AE | AE_atomic_failure | Sem efeitos diante de capacidade insuficiente |
| AF | AF_combined_limits | Trabalho/entradas/bytes/registros |
| AG | AG_replay | A/modelo/B reconstruídos, estados e pools iguais |
| AH | AH_future_prefix_extension | Extensão futura mantém IDs/resultado do prefixo |
| AI | AI_lifecycle_integration | Estados/auditorias B e proveniência C explícita |
| AJ | AJ_no_ohlc_trajectory | Sem campos OHLC/modelo de trajetória |
| AK | AK_no_invented_costs | Custos None, sem equity/profit |
| AL | AL_pending_rejected | Stop/Limit/Stop Limit rejeitados |

Outros casos cobrem RETURN reservada; simultaneidade com sequência válida ou
ambígua; ordem causal em vez de melhor preço; entrega elegível perdida; falha de
continuidade; cotações atrasadas/fora de ordem; liquidez negativa/off-grid/sem ID;
lado oposto ausente com spread desconhecido; revisão/origem incompatíveis;
preço futuro; replay divergente/idempotente/limitado; contexto decimal ambiente;
intenção repetida em novo Request; opt-in/cotas; números não finitos; IDs repetidos;
reutilização do mesmo pool entre solicitações e em novas observações; alteração do
conteúdo de pool/prefixo; sequência entre Requests simultâneos inclusive aliases
UTC; falha durante preparação privada B; lote IOC bloqueado sem efeitos; slippage
inválido; mercado/continuidade desconhecidos; cobertura insuficiente; pedido antes
da intenção; instância não vinculada; ausência de transporte e persistência.

O caso liquidity_across_requests também compara Models com a mesma solicitação e
cotação, mas históricos de consumo distintos: resultado, contexto e IDs de execução/
evento precisam diferir. Esse endurecimento final recebeu nova rodada direcionada,
sem repetir a consolidação completa; distinção registrada na validação e relatório.

70 novos IDs e resultados individualizados na [validação](SF_O12_8C_VALIDATION.json),
preservando os 1.626 anteriores. [Replay](SF_O12_8C_REPLAY.json) e
[custos](SF_O12_8C_COST.json) são evidências diagnósticas reproduzíveis.
