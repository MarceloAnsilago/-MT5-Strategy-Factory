# SF-O12.7B — contrato de memória operacional

`sf-operational-memory-1`, implementação isolada em
`strategy_factory/operational_memory_v1.py`. Adoção: `Memory(opt_in=True)`.
Contratos matemáticos, `sf-strategy-events-1`, tipos sf-types-9, kernels,
evidências e calendários anteriores permanecem inalterados. O integral v8 é a
única referência admitida; nenhuma adaptação operacional experimental foi adicionada.

## Captura e fronteira atômica

`capture([Capture(Request, observations_tuple), ...])` recebe os mesmos pedidos
resolvíveis da A, nunca OHLC, evento ou valor operacional arbitrários. A memória
possui seu próprio ledger A privado, sem importar um ledger já consumido. Prepara
uma cópia do ledger, executa sua admissão/replay, verifica candles e observações e
publica ledger + registros + metadados somente depois de todas as verificações.
Falha por prova, dados, tipo ou capacidade abandona todo o lote, inclusive consumo,
compromissos históricos e watermarks preparados. Não há callbacks de publicação.

Atomicidade é exclusivamente em memória e numa única thread. Não há persistência,
controle concorrente nem garantia de consumo único após descarte/reinício.
O ledger A, preservado integralmente, continua disponível para uso independente.

Cada dataset é conferido contra seus índices OHLC e fonte, e seu calendário é
reconstruído do documento aprovado para evitar uso de cache/plano adulterado.
A admissão A verifica e reexecuta o evento. A captura usa o `IntegratedContext`
e sua agregação causal para resolver slots e obter OHLC; não aceita campos fornecidos
à parte pelo chamador. Calendário e fonte continuam sintéticos/auditados, sem
autenticação de mercado.

## Candle, origem e publicação operacional

`Signal` congela três `Candle` imutáveis: origem nativa, confirmação nativa e último
candle fechado do timeframe primário da decisão. Pivôs mantêm sua origem anterior
à confirmação; gates associam abertura ao slot que a contém. Não se utiliza candle
em formação. A âncora de um H1 continua H1 quando o consumidor é M5.

Cada candle guarda slot, instrumento/timeframe, abertura/fechamento, OHLC, amplitude,
corpo absoluto, pavios, direção up/down/flat, evento, regra, namespace, origem,
confirmação, disponibilidade e referência probatória. Amplitude = high−low;
corpo = abs(close−open); pavios = high−max(open,close) e min(open,close)−low.
Decimal usa precisão 34, consistente com o contrato matemático existente.

Disponibilidade do candle-fonte e publicação do registro são diferentes. O dado
do candle pode ser conhecido antes; o `Value.available_at` operacional só permite
leitura a partir da decisão que efetivamente publicou a memória. Uma observação
antiga registrada depois também não fica retroativamente disponível.

`EvidenceReference` vincula hash da avaliação sem telemetria, hash do prefixo causal
completo da fonte (reutiliza `history_digest` A), expressão, decisão, dataset/revisão,
calendário e proveniência. Sua identidade inclui versão B, avaliação e prefixo.
O compromisso adicional é necessário porque um gate temporal pode provar true sem
que o valor dependa do OHLC. Não se confunde prova do gate com prova do high capturado.

O chamador deve preservar o Request/envelope/dataset/avaliação originais para resolução.
`resolve(key, consumer, original_request)` verifica a identidade completa e reexecuta
a prova original, inclusive seu prefixo. Não altera o livro nem exige que uma fonte
antiga contenha candles futuros. Não implementa arquivo/CAS ou formato de restauração
paralelo. Referências, hashes e valores congelados são necessários, mas insuficientes
para restauração operacional definitiva, que permanece na D.

## Tipos, nomes e escopos

Tipos matemáticos reutilizados: price, distance, points, ticks, percent, scalar,
integer e boolean. Preservam instrumento, unidades, contextos e proveniência do
resultado v8. Não há conversão implícita de points/ticks para preço/distância.
Tipos operacionais não numéricos: instant, event_id, candle_ref e evidence_ref.
Referências/instantes não entram em aritmética financeira.

Registros nativos: SignalCandle, ConfirmationCandle, DecisionCandle, SignalTime,
EventIdentity, EvidenceReference, SignalPrice (close da origem), SignalOpen,
SignalHigh, SignalLow, SignalRange, SignalBody, SignalUpperWick e SignalLowerWick.
`Observation(name, Request)` pode acrescentar até oito resultados matemáticos
verificáveis, vinculados ao mesmo Consumer e escopo causal. O pedido de observação
é verificado e reexecutado com o trabalho restante; não recebe um Value arbitrário.
Seu instante não pode ultrapassar a decisão da captura.

EntryPrice/Time, InitialStop/Risk, PositionProfit, BarsInPosition e LastExitReason/Time
são reservadas e retornam explicitamente unavailable. Nenhuma pode ser preenchida
por uma observação renomeada. Valores financeiros não são inferidos de SignalPrice.

Endereço: `MemoryKey(event.namespace, event.identity, name)`. O namespace A já vincula
estratégia/versão, instância/versão, dataset/revisão/proveniência, calendário,
expressão e partição consumidora; instrumento e regra participam da identidade do
evento. O registro também guarda o Consumer completo. Leitura com outra estratégia,
instância ou regra é rejeitada. Identificações seguem teto A de 256 bytes; nomes têm
até 64 caracteres no formato de identificador matemático aprovado.

## Leitura, retenção e estados

`read(key, consumer, decision)` retorna available, uninitialized, unavailable,
rejected ou blocked. Ausência não vira zero/False. False e zero verificados continuam
valores disponíveis. Consulta anterior à publicação ou pertencente a outro Consumer
é rejeitada. Não se substitui indisponível por valor atual.

Lifecycle representa uninitialized/available/unavailable/expired/invalidated.
Nesta B, registros efetivamente publicados são available; inexistência e variáveis
reservadas têm resultados distintos. Expiração/invalidação são reservadas à política
explícita futura, sem mecanismo automático de TTL ou mutação escondida.

Retenção integral e limitada à vida do livro. Não há sobrescrita, troca de sinal
"atual", descarte por pressão ou eviction de consumos. Livro cheio bloqueia o lote.
Descarte é do objeto inteiro; começar outro livro perde consumo e memória anteriores.
Duplicata revalida o evento e observações fornecidas, preserva registros/ordinais e
rejeita mudança do plano de observações. Novo evento ganha outro endereço, mesmo que
tenha os mesmos valores. Revisão incompatível no mesmo escopo rejeita; extensão
válida mantém identidades e registros anteriores, conforme A.

`OperationalState` é representação imutável versionada, com namespace, phase,
referências de sinais, motivo e identidade determinística. `state(consumer)` é
somente uma visão derivada waiting_signal/signal_recorded, sem transições de negócio.
awaiting_decision e blocked possuem invariantes de representação; awaiting_execution,
active e closed são reservados e não instanciáveis. Falha de captura não muda o
estado publicado para blocked. Checkpoint/snapshot matemático não é Consumer ou
OperationalState e não pode ser usado como tal.

## Interface matemática experimental

`evaluate(consumer, decision, expression, opt_in=True, version='sf-memory-math-1')`
aceita somente objetos fechados `Ref`, `Literal`, `Live`, `Op` e `Elapsed`.
Não altera a AST histórica nem aceita código, callbacks, dicts arbitrários ou eval.
Op é binário: add/sub/mul/div e gt/ge/lt/le/eq/ne; tipos são inferidos por sf-types-9.
Literal é parâmetro explícito do cálculo e não um dado de execução armazenável.
Live verifica/reexecuta um Request atual no escopo admitido. Ref consulta memória
publicada. Composições guardam referências às provas de todos os operandos.

Elapsed exige referência de candle e observação verificada na decisão consultada.
Conta candles esperados nativos fechados estritamente depois da disponibilidade
do evento até a decisão; verifica cada candle necessário, sem pular lacunas.
É integer com contexto instrumento/timeframe/calendário/count. Não é BarsInPosition.

Exemplos A–H são testados: high + distance; low − distance; range × 0.75; range × 2;
preço atual versus high/low; indicador atual versus valor histórico; contagem causal
de candles desde disponibilidade. São números/condições teóricos, sem ordens.

## Orçamento único combinado

Não se somam cotas independentes. A captura reduz os limites disponíveis do ledger A
pelos custos da memória existente e da verificação de metadados; depois incorpora o
custo A ao mesmo Budget para candles, observações, temporários e registros. Cada
observação soma cálculo fornecido, replay, reserva de admissão, canonicalização,
verificação, referências e contextos. Telemetria do chamador não concede crédito.
Leituras/consultas também começam contabilizando toda a memória/eventos/metadados
retidos. Nenhum parâmetro pode aumentar os limites, inclusive após construção.

Tetos preservados: 100.000 entradas modeladas, 2.000.000 unidades de trabalho por
operação, 1 MiB canônico/probatório combinado e 4.096 referências. A soma de eventos
consumidos e registros de memória é limitada a 256. Registro: 8 KiB; metadados Signal: 32 KiB.
Observações: até 8/captura; lote A: até 256 pedidos; matemática: até 32 nós/profundidade 8.

Modelo adicional: 64 entradas por registro/metadado de sinal/nó de consulta;
contextos e planos reservam fontes/slots e somam trabalho real do contexto; metadados
de calendário são cobrados antes da reconstrução. Bytes retidos, novos registros,
resultados, calendários e provas entram no teto conjunto. Soma de picos é conservadora;
não equivale a RSS. Reserva rejeitada pode exceder a cota nos diagnósticos de blocked,
sem significar trabalho/capacidade aceitos. Medição pequena em SF_O12_7B_COST.json.

## Interfaces futuras e limites

C: função pura de estado anterior + eventos admitidos + parâmetros poderá propor
substituição explícita, reentrada persistente, múltiplos sinais e simultaneidade.
A B não escolhe um sinal vencedor nem implementa essas políticas.
D: publicação/restauração persistente deverá vincular ledger, registros, estado,
prefixos e referências numa transação durável, com corrupção/interrupção/replay.
8: contratos futuros de ordens/execução poderão provar EntryPrice/Time.
9: contratos de risco poderão provar InitialRisk/Stop e resultados financeiros.
Não há implementação antecipada de nenhuma dessas etapas.

Persistem PETR4-only, integral-only operacional, limites de escala O12.6, origem de
mercado não autenticada, retenção externa da evidência e ausência de persistência,
concorrência, scheduler ou cache global. Rollback: não instanciar Memory; todos os
contratos e runtimes anteriores continuam acessíveis e byte-equivalentes na base.
