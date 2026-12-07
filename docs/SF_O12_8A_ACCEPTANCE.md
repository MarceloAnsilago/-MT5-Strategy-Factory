# SF-O12.8A — matriz de aceitação

Testes em `tests/test_order_intents.py`, classe `IntentAcceptance`. Oráculos usam
OHLC fixo independente (high=13, low=10.5, close=11), álgebra decimal explícita,
EMA(2) com seed aritmético e relações de identidade verificadas fora do construtor.
Não se usa normalização da implementação para calcular valores esperados.

| Caso autorizado | Teste (prefixo test_) | Evidência |
| --- | --- | --- |
| A | A_buy_market | Compra a mercado tipada, transição vinculada |
| B | B_sell_market | Venda a mercado |
| C | C_buy_stop | Máxima congelada 13 |
| D | D_sell_stop | Mínima congelada 10.5 |
| E | E_buy_limit | Preço-limite tipado |
| F | F_sell_limit | Preço-limite tipado |
| G | G_unsupported_type | Tipo desconhecido rejeitado |
| H | H_deterministic_identity | Identidade reproduzida e hash independente |
| I | I_idempotent | Retry revalidado, mesmo head |
| J | J_divergent_key_content | Colisão de chave rejeitada |
| K | K_equal_values_independent | Mesmo preço/quantidade, duas chaves, uma transição |
| L | L_scope_isolation | Estratégia, instância e revisão isoladas |
| M | M_invalid_quantities | Zero, negativo, NaN, infinito, limites |
| N | N_incompatible_units | Sem conversão lote/contrato/ação |
| O | O_point_not_tick | 3 pontos=.03; 3 ticks=.15; autorização obrigatória |
| P | P_price_normalization | Floor/ceil/nearest, empate, diferença e metadados |
| Q | Q_quantity_normalization | Grade com origem no mínimo; sem ultrapassar máximo |
| R | R_missing_policy | Duas políticas explícitas obrigatórias |
| S | S_missing_tampered_metadata | Ausência/hash divergente; sem publicação |
| T | T_revision | Revisão incompatível |
| U | U_frozen_signal | Preço vem do candle capturado; imutabilidade |
| V | V_typed_math_above_and_below | High×1.005=13.065; low×.995=10.4475 |
| W | W_duplicate_event_later_query | Mesmo H1 em M5 posterior sem nova intenção |
| X | X_missing_causal_evidence | Avaliação sem snapshot rejeitada |
| Y | Y_before_source_available | Emissão anterior à fonte rejeitada |
| Z | Z_validity | Prazo passado, campos extras, calendário/candles inválidos |
| AA | AA_atomic_failure | Segundo item inválido não publica primeiro nem transição |
| AB | AB_combined_limits | Registros, trabalho, entradas e bytes bloqueiam |
| AC | AC_replay | Reconstrução independente igual, incluindo estado e memória |
| AD | AD_no_financial_effect | Preço efetivo None, future_effects vazio |

Testes adicionais cobrem Stop Limit nos dois lados, preços incompatíveis, preço de
referência sem execução, quatro validades, opt-in, metadados futuros/adulterados,
precisão ambiente, quatro unidades distintas, chave duplicada e retroativa, grade,
limites de número/lote, alias ausente, observação adulterada, Consumer divergente,
variável financeira indisponível, retenção e colisão entre transições posteriores.

Integração causal solicitada A–H: A é mercado; B/C são máximas/mínimas congeladas;
D/E são os dois exemplos percentuais de V; F é `indicator_and_distance_limit`
(EMA verificável menos distance .5); G é `historical_observation_sell_limit`
(nível observado no passado); H é K. Todos passam pela admissão real A/B/C integral,
sem mock de autorização, sem eventos montados ou observações inventadas.

[Validação consolidada](SF_O12_8A_VALIDATION.json) lista IDs e resultado individual
dos novos casos. [Replay](SF_O12_8A_REPLAY.json) retém três intenções, dois eventos,
duas transições e suas referências, sem prometer formato persistente.
