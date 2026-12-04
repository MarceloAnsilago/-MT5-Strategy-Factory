# SF-O12.6E — Seleção temporal e alinhamento causal

Entrega exclusivamente offline para avaliação humana, em 04/12/2026. Base aprovada
`fe26305c5f3e55ab1ff112029816630c318e8ddb`, branch `sf-o12-offline`. A autorização
integral está em [SF_O12_6E_AUTHORIZATION.md](SF_O12_6E_AUTHORIZATION.md).

## Retomada e inventário antes da implementação

A conferência inicial encontrou zero alterações rastreadas e cinco arquivos novos:
`indicator_library_v8.py`, `library_plan_v8.py`, `library_executor_v8.py`,
`selection_graph.py` e `research/selection_contract.py`. Foram reaproveitados. O executor
ainda importava um runtime inexistente e passava 37 argumentos a um snapshot de 35 campos.
Não havia testes ou evidências da E. A base remota e local coincidiam. Os 898 testes da D
passaram em 92,146 segundos; os 201 arquivos históricos foram verificados antes e depois.

| Requisito | Classificação inicial | Reaproveitamento / extensão |
|---|---|---|
| Calendário IANA, DST, sessões, feriados, exceções e pausas | Já implementado | sf-calendar-1, regras TZif fixadas por hash |
| period_ref, FirstCandle, LastClosedCandle, D1/W1/MN1 | Já implementado | Mesmos contratos de cobertura e disponibilidade da v4 |
| Highest/Lowest, AtOffset e operadores A | Já implementado | Avaliação histórica da expressão inteira |
| Condicionais e períodos independentes | Disponível por composição | if_then_else estrito sobre buffers previamente declarados |
| Faixa de abertura | Disponível por composição | select_at(Highest/Lowest,n-ésimo), sem kernel OpeningRange |
| Seleção exata por horário e ordinal | Necessita novo operador | select_at |
| Horários não consecutivos, janelas e dias da semana | Necessita novo operador | time_gate; OR de gates para políticas diferentes |
| Tempos relativos à sessão | Necessita extensão | session_metric/session_gate; segundos e observações distintos |
| RVOL convencional | Já implementado | Preservado; não equivale a volume no mesmo horário |
| Volume relativo comparável entre sessões | Necessita novo operador | same_time_volume sobre fonte registrada existente |
| Ichimoku bruto | Já implementado | Cinco buffers e fórmula congelada |
| Nuvem alinhada / Chikou causal | Disponível por composição | AtOffset e comparações existentes; relatório resolvível |
| Eventos/estruturas filtrados por tempo | Disponível por composição | AND/OR, sequências B e interações D |
| Indicadores recursivos sobre seleções descontínuas | Adiado por limitação fundamentada | Exigiriam outra fórmula/contrato de atualização |
| Retenção geral para históricos longos | Adiado por limitação fundamentada | Preparação para F; nenhuma refatoração geral |

Inventário estruturado A–E: [SF_O12_6E_INVENTORY.json](SF_O12_6E_INVENTORY.json).
Nenhum indicador técnico novo: mantidos 53 públicos e 30 auxiliares privados.

## Arquitetura e contratos

Adoção explícita por `strategy_factory.indicator_library_v8.request(document,
profile='composition_offline')`, seguida de `evaluate(..., opt_in=True)`. Há também
perfil `legacy`, com suas cotas anteriores. Não há seleção automática de versão.
Extensões: **sf-library-8**, **sf-expression-16**, **sf-types-9**,
**sf-buffer-demand-8**, **sf-library-snapshot-8**, **sf-session-selection-1**.
sf-types-9 acrescenta somente `duration_seconds`; as dimensões da sf-types-8 permanecem.
Contagens carregam contexto e papel explícitos; segundos não se comparam implicitamente
a candles, scalar, preço, pontos ou distância financeira. Literais temporais usam
`type='duration_seconds'`. Horário, ordinal e sessão são campos fechados do seletor,
não novos números financeiros nem uma segunda linguagem de estratégias.

v7 e todos os contratos A–D permanecem intactos. O runtime da E estende o runtime D,
compartilhando contexto, hashes limitados, registros, caches locais e avaliação AST.
Os planos por sessão usam a partição nativa sf-calendar-1 e identidades idênticas às
do calendário, testadas contra `calendar.slots`. Não agrupam candles nem fazem resampling.
Uma especialização local resolve metadados de nível quando a expressão inclui seletores;
a geometria, conhecimento na abertura, congelamento e fórmulas D são delegados intactos.

Não há cache global. Sessões são localizadas por busca binária; planos pequenos por
sessão/timeframe e observações equivalentes são compartilhados. Indicadores são vetorizados
uma vez pelo executor existente, e cada seleção consulta o buffer histórico correspondente.

## Convenções temporais e seletores

Todas as fórmulas exigem `instrument`, `timeframe` intradiário nativo,
`sampling='closed_expected'`, `availability='strict_full_window'` e identificador
de fórmula exato. Catálogo em `selection_registry()`, helpers JSON em
`tests/selection_fixtures.py`; documentos e snapshots completos em
[SF_O12_6E_EXAMPLES.json](SF_O12_6E_EXAMPLES.json).

`select_at` recebe `arg`, `session` e `selector`. Sessão 0 significa a sessão prevista
mais recente cuja abertura já ocorreu; 1..16 significam sessões previstas anteriores,
incluindo reduzidas. Feriados sem sessão não são contados. Essa referência continua
sendo a última sessão iniciada durante fechamento/feriado, até a próxima abertura.
Data operacional é `session.label`; pode diferir da data civil overnight.

Seletores explícitos:

- `{by:'open_time', time:'10:00', day_offset:0, fold:null}`: abertura civil exata na
  timezone IANA do calendário, referida à data operacional; `day_offset` -1..1.
  Fold 0/1 resolve ambiguidade; null exige horário unívoco. Nenhum horário mais próximo.
- `{by:'ordinal', ordinal:3, segment:0}`: indexação 1..4096; segmento 0 é a sessão
  inteira, segmentos 1..8 são explícitos. Pausas não contam. Lacunas não renumeram posições.
- `{by:'last_scheduled'}`: último candle previsto; indisponível antes do fechamento.
- `{by:'last_closed'}`: último candle previsto já fechado na sessão escolhida; não pula
  um candle esperado ausente para buscar outro com dados.

A decisão é UTC com timezone explícita. Abertura, fechamento, horário civil e
disponibilidade são registrados separadamente. A expressão inteira é reavaliada no
fechamento selecionado; uma EMA H1 dentro de seleção M5 usa só o H1 então fechado.
Não há substituição pelo valor atual. A observação selecionada precisa de OHLC auditado,
mesmo quando `arg` é constante. A disponibilidade do operando superior pode ser anterior
ao fechamento selecionado; a prova conserva o instante da seleção e as provas do buffer.

`time_gate` recebe `basis='native_closed_bar_open'`, listas `times`, `ordinals`,
`windows` e `weekdays`. Horários, ordinais e janelas unem-se por OR; weekdays filtra o
dia civil local da abertura por AND, segunda=0. Listas vazias não restringem. Janelas
usam início inclusivo/fim exclusivo; start>end significa overnight; start=end é recusado.
Não é uma condição continuamente verdadeira ao longo da duração: o evento é emitido
somente na decisão que coincide com o fechamento nativo. Às 10:05, um evento H1 já
emitido às 10:00 não é repetido. Sequências de eventos exigem o timeframe nativo.

`session_metric` mede no fechamento nativo: `elapsed_seconds`, `remaining_seconds`,
`trading_elapsed_seconds`, `trading_remaining_seconds`, `bars_since_open` e
`bars_until_close`. Tempo cronológico inclui pausas; tempo de negociação soma apenas
intervalos previstos. As barras são observações esperadas, não minutos. Tempo restante
é informação do calendário previsto, sem promessa do encerramento real em produção.

`session_gate` recebe `metric`, `start` e `end`: janela [start,end) sobre a métrica
na abertura do candle analisado, emitida apenas em seu fechamento. Múltiplas janelas
relativas podem ser compostas com OR. Não é autorização operacional para ordens.

## Composições e disponibilidade

Thresholds por horário reutilizam `if_then_else`. Médias de períodos diferentes são
nós distintos, escolhidos pela condição; não há período recursivo dinâmico. Ambos os
ramos continuam estritos: ausência no ramo não escolhido suspende o resultado.
Não se convertem pontos em preço sem metadados. ADX em horários não consecutivos são
duas seleções independentes; não alteram a definição de Rising/Falling/ConsecutiveTrue.

Referências diárias, semanais e mensais reutilizam period_ref com cobertura integral.
Os testes incluem máxima/mínima diária anterior, máxima semanal e mensal anterior.
Open semanal e close semanal anterior são as mesmas referências congeladas com `series`
correspondente. Nenhum OHLC final de período aberto é liberado. Calendário que começa
no meio do mês não comprova a máxima mensal completa: a fixture mensal cobre o mês inteiro.

Faixa dos três primeiros M5: selecionar Highest(high,3) e Lowest(low,3) no ordinal 3;
subtrair para obter amplitude. Para 30 minutos, usar seis M5; para primeiro M15, selecionar
range do ordinal 1 em M15. Antes do fechamento completo, indisponível. Touch de primeiro
candle, breakout e retest da faixa, rejeição de sessão anterior e episódios congelados
reutilizam D. O nível é consultado na abertura do candle analisado; seleção disponível só
no fechamento desse mesmo candle não se torna conhecida retroativamente.

Gates podem filtrar pivôs confirmados, cruzamentos e condições estruturais na raiz;
sequências B podem contar condições com gates no timeframe nativo. Seletores não alimentam
fontes numéricas vetoriais/indicadores recursivos e não selecionam extrações estruturais
com identidade histórica própria. Para isso, usar confirmação C e filtro temporal
explícito. Sem hipótese de trajetória intrabar.

## Volume relativo por posição comparável

`same_time_volume(arg, sessions, match, eligible)` exige `arg` como buffer `value` de
fonte de volume registrada, shift 1. `match` é `open_time` ou `ordinal`; essas variantes
têm identidades diferentes. Política única `all_previous_scheduled_sessions_strict`:
usar exatamente 1..16 sessões previstas anteriores, sem pular reduzidas ou lacunas.

Fórmula: volume do candle nativo fechado / média dos volumes comparáveis anteriores.
O atual é excluído da média. Horário compara abertura local, deslocamento da data
operacional e fold do candle atual; ordinal compara posição na sessão inteira.
Sessão anterior sem horário/ordinal correspondente resulta em
`comparable_observation_not_scheduled`; zero na média resulta em
`zero_comparable_volume_denominator`. Histórico insuficiente é motivo próprio.
Cada observação do denominador é resolvível na prova, com sessão e fonte.

Fontes sf-volume-source-1/sf-volume-dataset-1 permanecem: tick_count/ticks ou
traded_quantity com unidade explícita. Proveniência é preservada no resultado escalar.
Fontes incompatíveis não podem ser combinadas; não se inventa volume financeiro/agressão.
O bloqueio estrito já existente após lacuna em vetor de fonte continua válido; não foi
introduzida recuperação genérica entre sessões para contornar ausência anterior.

## Ichimoku causal, sem nova fórmula

Preservada `factory-ichimoku-unshifted-midpoints-1`: Tenkan, Kijun, span_a e span_b
brutos e chikou_close. Para deslocamento D inteiro 0..4096, a nuvem alinhada à âncora
é `AtOffset(span_a,D)` / `AtOffset(span_b,D)`, usando observações esperadas pelo calendário.
Todo domínio parametrizado é validado; nenhum default 26 implícito e nenhum índice negativo.

Os testes usam janelas 2/3/4 independentes e preços lineares auditados: na última
observação da fixture, span_a bruto=146,75 e span_b bruto=146; alinhados D=2,
span_a=144,75 e span_b=144, espessura=0,75. Não são oráculos dos próprios seletores.
São demonstrados preço acima/abaixo da nuvem, Tenkan>Kijun, CrossAbove, espessura,
filtro H1 em M5 e interação com borda conhecida na abertura.

`ichimoku_alignment_report(snapshot)` resolve nó/buffer, candle de cálculo/origem,
âncora gráfica, D, disponibilidade, decisão e prova correspondente. Projeção de bruto
conhecido em t para posição gráfica t+D é metadado; não fornece preço futuro. Chikou
bruto continua sendo close atual disponível em t, mesmo quando desenhado em t-D.
A comparação causal é close atual versus AtOffset(preço,D), nunca close futuro em
decisão histórica. Não se declara equivalência integral MT5/TradingView/Profit.

## Provas, replay e complexidade

Snapshots preservam provas A–D e acrescentam registros resolvíveis `selection_proofs`
e `selection_graph`. Observações registram expressão canônica, dependências dos buffers,
calendário, timezone/TZif, sessão/data operacional/segmentos, ordinal, slot, abertura UTC
e local, fechamento, disponibilidade, prefixo da fonte, status, valor e motivo.
Queries registram seletor solicitado completo, expressão original, decisão e observações
selecionadas; volume inclui todo denominador. Não se trocam evidências por hashes isolados.

`selection_runtime.verify_bundle` valida integridade, vínculos, resolução de dependências,
disponibilidade e fórmulas locais; `replay_bundle(snapshot,dataset)` reexecuta slots,
expressões, calendário e todas as provas A–E com o dataset fornecido. Verificação estática
não certifica que o dataset externo esteja correto; replay é necessário para isso.

Cotas compartilhadas preservadas: 2.000.000 de trabalho; 100.000 entradas modeladas,
512 bytes estimados/entrada; 4.096 registros temporais combinados; expansão conjunta
4.096; 1 MiB de canonicalização temporal; 128 KiB por valor canonicalizado. Modelagem
não equivale a RSS. Planos, chaves, registros e temporários entram no mesmo orçamento.
Até 16 operadores totais, profundidade histórica 3 (interações mantêm seu limite 2),
16 membros civis por gate e 16 sessões anteriores. Plano por sessão limitado a 4.096
observações: protege alocação/ordinais sem criar orçamento independente. Os limites
estruturais e de perfis anteriores continuam no plano v8; não se elevaram cotas.

## Medições e aceitação

Reprodução: `python -m unittest discover -s tests -p test_selections.py -q`,
`python tests/measure_selections.py` e, após estabilização,
`python tests/validate_selections.py`. A validação consolidada registra contagem de testes
distintos, IDs, 88 classificações A–CJ, regressões e hashes antes/depois. Subtests não
são contabilizados como testes novos. Arquitetura/diagnósticos não são anunciados como
funcionalidades de estratégia implementadas.

Custos completos em [SF_O12_6E_COST.json](SF_O12_6E_COST.json): 12 cenários em 600 e
2.000 observações, sessões sintéticas de 24 M5. Em 600, todos disponíveis. Em 2.000,
8 disponíveis, 3 indisponíveis previstas e 1 bloqueio de memória no Ichimoku. A última
sessão da fixture de 2.000 só chegou a 09:40: pedidos de 10:00 e ordinal 13 ainda não
estão fechados. Mantiveram-se as mesmas consultas e os critérios de disponibilidade.
Planejamento, admissão e execução têm tempos separados; métricas discriminam AST,
vetores/fontes, seleção e provas/canonicalização. Quantidades e motivos são autoritativos;
tempos locais oscilam, sem alegação de capacidade de produção.

O bloqueio Ichimoku em 2.000 é registrado com suas entradas necessárias. F.3 continua
com dez cenários bloqueados em 5.000; A continua atingindo 1 MiB após 1.211 provas.
Esses diagnósticos congelados não foram repetidos. B/C/D e E compartilham evidências
locais; não resolvem retenção geral nem autorizam truncar estados ou descartar provas.

## Resultado final e arquivos da entrega

Rodada consolidada: **1.007 testes distintos aprovados**, incluindo 898 anteriores e
109 novos, sem falhas, erros ou testes ignorados, em 94,517 segundos. Os 88 casos A–CJ
recebem classificação individual no JSON: 80 funcionais aprovados e oito diagnósticos
concluídos. CC–CE validam limites/adversários; CF–CJ comprovam preservação e a fronteira
da F. Os 201 arquivos históricos foram conferidos antes/depois e permaneceram íntegros.

Arquivos criados: sete módulos (`indicator_library_v8`, `selection_graph`,
`selection_types`, `library_plan_v8`, `library_executor_v8`, `research/selection_contract`,
`research/selection_runtime`), quatro arquivos de fixtures/testes/medição/validação e
seis documentos/evidências SF_O12_6E (autorização, contrato, inventário, custos, exemplos
e validação). Somente `.gitignore` e `docs/SF_SUCCESSOR_PLAN.md` recebem complementos
nos arquivos que já pertenciam à base. Os cinco módulos encontrados na retomada foram
aproveitados; nenhum trabalho anterior válido foi descartado.

## Setup019, decisões e preparação para F

O complemento aditivo no roadmap cobre seleções não consecutivas, ordinais, horários
relativos, thresholds por horário e escolha estrita entre ADX/médias de períodos
independentes. Delta, SlopeEndpoints, Rising/Falling e ROC continuam sendo as ferramentas
A, com fórmulas, contextos e limites próprios. Não se alterou o bloco formal Setup019,
não se inventaram regras do vídeo e não se declarou equivalência ADX Profit/MQL5.
Forming adicional, memória operacional, ordens, stops/targets e risco continuam impedindo
declaração de setup completo; nenhum EA exclusivo foi criado.

Decisões: compor faixas e Ichimoku; adicionar seletores como consumidores; manter
avaliação estrita; separar segundos de observações; comparar todas as sessões anteriores
previstas; limitar planos locais. Limitações: tipos de período de formação preservados,
eventos discretos nativos, sem kernels recursivos descontínuos ou identidade estrutural
selecionada historicamente, sem retenção geral ou homologação de plataforma.

Recomenda-se avaliação humana da E e autorização separada da F. A preparação documental
lista inventário A–E, contratos, dependências, proveniências e restrições; a F deverá
avaliar retenção de vetores e estados recursivos, provas/canonicalização, compartilhamento,
demanda efetiva e históricos longos. Nenhuma implementação ou validação própria da F foi
iniciada. Zero subagentes, MT5/Rico, compilação/backtest/paralelismo nativo, GUI, MQL5 novo,
GeraSet/Uni.mql5, CAS/templates, merge ou migração automática.
