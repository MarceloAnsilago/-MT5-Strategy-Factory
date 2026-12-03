# SF-O12.4 — Séries históricas, calendário e sessões offline

Data: 03/12/2026. Base aprovada `0442bb5`, branch `sf-o12-offline`. Estado inicial verificado por fetch: Git limpo, HEAD igual ao remoto; 143 testes e 201 arquivos protegidos registrados na SF-O12.3. O roadmap existente está em `docs/SF_SUCCESSOR_PLAN.md`. SF-O12.3 foi aprovada apenas offline. Nenhuma etapa posterior foi iniciada.

## Arquitetura e versões

Implementados três módulos novos:

- `research/trading_calendar.py`: contrato `sf-calendar-1`, sessões/intervalos esperados, períodos de negociação e exceções tipadas.
- `research/calendar_series.py`: CalendarDataset sobre CausalDataset auditado existente; cobertura declarada, agregação causal, continuidade e caches locais.
- `expressions_v4.py`: `sf-expression-4` com política opt-in `strict_calendar_snapshot`, referências de períodos e reducers highest/lowest sobre AST numérica.

Reutilizados sem alteração: sf-expression-1/2/3, sf-types-1, sf-indicators-1, auditoria/loader de datasets, fórmulas dos indicadores, identidades g1, templates e preparação/compilação/execução. A v4 usa o validador/tipos v3 para operadores existentes e o intérprete numérico v1 para aritmética já tipada. Não converte documentos entre versões. Existem pins LF contra `0442bb5` e regressões das três versões anteriores.

Fontes de arquivo continuam passando por ApprovedDataset/hash e load_dataset, depois pelo CausalDataset existente. Arquivos admitidos pelo loader continuam sintéticos PETR4 M1/M5; isso não foi ampliado para fontes reais B3/Forex. O calendário aceita instrumento/mercado/provedor explícitos e pode representar convenções distintas por ativo/corretora, mas a fonte atualmente avaliada permanece PETR4. Não existe calendário financeiro real homologado, tabela de horários padrão para toda a B3 ou calendário Forex universal.

## Calendário sf-calendar-1

Campos exatos: version, id, revision, market, provider, instrument, timezone, valid_from, valid_to, week, holidays, exceptions. Week mapeia weekdays 0..6 para listas ordenadas de sessões; cada sessão tem id e segments. Segmento possui open/close HH:MM, open_day/close_day relativos ao rótulo de pregão (−1..1), e open_fold/close_fold (null/0/1). Datas de vigência são rótulos de pregão, início inclusivo e fim exclusivo. Intervalos UTC reais não podem se sobrepor; sessões não podem ter spans intercalados. Até oito sessões/dia e oito segmentos/sessão, 3.660 dias e 50.000 intervalos por calendário.

Exemplo sintético, sem homologação de horário real:

```json
{
  "id": "main",
  "segments": [
    {"open":"09:00","close":"09:30","open_day":0,"close_day":0,"open_fold":null,"close_fold":null},
    {"open":"10:00","close":"10:30","open_day":0,"close_day":0,"open_fold":null,"close_fold":null}
  ]
}
```

O intervalo 09:30–10:00 é pausa prevista dentro da mesma sessão, não candle perdido. Duas sessões distintas no mesmo dia têm IDs diferentes. Holidays fecham todos os segmentos daquele rótulo de pregão; exceptions substituem a programação semanal, representando sessões reduzidas/extraordinárias ou fechamento completo. Holiday e exception na mesma data são recusados. Sessões podem terminar no dia seguinte. Também é possível rotular como segunda-feira um pregão iniciado domingo: open_day=−1, close_day=0. O rótulo, não a data UTC de abertura, determina o agrupamento diário/semanal/mensal.

Timezone contém nome IANA e SHA-256 dos bytes TZif. Usa-se ZoneInfo.from_file sobre o pacote local tzdata, sem fallback silencioso ao fuso do SO. A implantação testada possui tzdata 2025.2. Os hashes dos bytes estão nas fixtures; outra versão que altere a zona exige atualização revisada do contrato. O calendário não certifica que essas regras continuem sendo a norma real de um mercado/corretora.

Fronteira local inexistente na transição DST é recusada; fronteira ambígua exige fold explícito. Não se desloca automaticamente 02:30 inexistente para outro horário. Todos os intervalos e dados são convertidos a UTC para comparar instantes. Identidade de sessão inclui calendário/revisão/rótulo/id; SHA-256 do calendário inteiro inclui instrumento, provedor, vigência, feriados, exceções e hash TZif. Não se compartilha identidade só porque dois ativos têm horários iguais.

## Períodos e timeframes

M1/M5/M15/H1 permanecem disponíveis. Na versão nova são candles ancorados em cada segmento de sessão, com duração máxima nominal e último candle truncado no encerramento do segmento, se necessário. Não atravessam pausas previstas. Isso é uma convenção sintética explícita da versão nova, não equivalência com o alinhamento de uma corretora. O comportamento em grade UTC das versões anteriores permanece intacto.

D1 agrupa sessões pelo rótulo de pregão; W1 pela semana ISO iniciada na segunda-feira desse rótulo; MN1 pelo mês desse rótulo. SESSION corresponde à sessão identificada individualmente. Nenhum deles é um número fixo de minutos. D1 pode atravessar meia-noite; DST altera a duração UTC. Uma sessão local 00:00–04:00 na fixture de Nova York tem três horas no avanço e cinco horas no retorno. Não são horas de negociação reais homologadas.

O período encerra no último segmento previsto, não no próximo timestamp coletado. Semana/mês precisam de cobertura completa do calendário para seus rótulos; grupo que encosta numa vigência parcial retorna calendar_unknown, sem presumir que o último dia conhecido encerrou a semana/mês. Períodos sem sessões previstas não produzem candles artificiais.

Modo closed: shift 1 é o último candle/período previsto e efetivamente encerrado até a decisão, shift 2 o anterior. Índices contam períodos negociáveis esperados, não registros disponíveis. Logo um candle perdido não é substituído pelo anterior. Após o encerramento diário, closed shift 1 pode ser o próprio pregão recém-encerrado; durante o pregão é o anterior. Essa semântica explícita difere de qualquer convenção de plataforma que mantenha o dia corrente em um índice 0 depois de fechado.

Modo forming exige shift 0: somente o período que já começou e ainda não encerrou. Sessão segue atual durante uma pausa interna. Em dia/semana/mês aberto, high/low/range/body são acumulados do prefixo observado, nunca extremos finais. Close final é recusado com final_value_unavailable enquanto o período estiver aberto. Para o último fechamento conhecido, usar select=last_closed_candle, não fingir que ele é o fechamento final da sessão.

## Dataset, cobertura e lacunas

CalendarDataset exige coverage_from/coverage_until explícitos (UTC, até inclusive a disponibilidade do último candle-fonte). A disponibilidade continua sendo a política sintética nominal-close exigida pelo CausalDataset, sem simular recepção real, revisões ou latência. Valores completos de um candle-fonte só ficam disponíveis no fechamento. Preços de abertura podem ser lidos depois de observado o primeiro candle-fonte/candle configurado; não se infere tick de abertura no instante zero.

Estados distintos:

| Situação | Tratamento |
|---|---|
| Mercado fora das sessões | market_closed; não cria barras nem reinicia indicadores |
| Feriado do rótulo de pregão | holiday |
| Pausa interna de sessão | planned_break |
| Candle previsto ausente dentro da cobertura declarada | expected_candle_missing |
| Observações anteriores/fora da cobertura de dados ou warmup insuficiente | insufficient_history |
| Intervalo intrabar ainda não reconstruível com a fonte | candle_forming |
| Calendário ausente, fora de vigência ou período sem cobertura suficiente | calendar_unknown |
| OHLC/timestamps inválidos ou dados durante fechamento conhecido | rejeição tipada na ingestão: DataInconsistent/validador auditado |

DataUnavailable é uma exceção tipada com reason/context; somente ela vira resultado unavailable. Não há comparação de mensagens de ValueError. Erros estruturais usam InvalidDocument, erros de aritmética EvaluationError, orçamento EvaluationLimitError; TypeError/ValueError inesperados de provedor/programação propagam. Um teste lança até a antiga mensagem textual de disponibilidade como ValueError e confirma que ela não vira suspensão.

Não se preenchem candles. Linhas de uma fonte conhecida em feriado/fora de segmento, fora da cobertura declarada ou incompatíveis com a grade da sessão são inconsistentes. Fonte M5 não pode revelar M1 nem reconstruir um encerramento parcial menor que sua resolução. O diagnóstico de status informa a programação do instante e, em mercado aberto, detecta candle esperado ausente; isso não certifica integridade de todo o histórico, que continua sendo validado por cada consulta/indicador.

Histórico de indicador inclui candles previstos entre sessões, saltando apenas intervalos que o calendário declarou fechados. EMA/RSI/ADX/ATR não reiniciam na passagem normal de sessão, pausa, feriado ou fim de semana. Uma lacuna real dentro da cobertura bloqueia o indicador desde aquela posição, em vez de reiniciá-lo com os dados seguintes. O início do dataset pode exigir warmup; indicadores começam no primeiro período totalmente coberto, sem usar uma semana parcial desconhecida como semente. Minimum/warmup/convergência continuam definidos pelo registro existente; não se homologa convergência pela continuidade.

## Contrato sf-expression-4

Mantém primary intradiário, parameters e constraints tipados da v3. Campos novos: version=sf-expression-4, evaluation=strict_calendar_snapshot e calendar={version:sf-calendar-1,identity:SHA256}. Registry e types continuam sf-indicators-1/sf-types-1. Divergência de fingerprint do calendário fornecido é InvalidDocument; ausência explícita do calendário produz suspensão calendar_unknown. Não há calendário implícito.

price_ref e indicator_ref ganham contextos D1/W1/MN1/SESSION sob essa versão. Indicadores continuam somente closed, com nomes/buffers/períodos existentes. ATR retorna distance, demais tipos seguem a v3. As referências price_ref usam a resolução-fonte para seus acumulados.

period_ref possui campos exatos kind, instrument, timeframe, mode, shift, select, candle_timeframe e series. Timeframe é D1/W1/MN1/SESSION; select é aggregate, first_candle ou last_closed_candle; candle_timeframe explicita M1/M5/M15/H1. Series admite todos os campos de preços derivados existentes e count somente em aggregate. Exemplos equivalentes:

- High(D1,1): period_ref D1/closed/shift=1/aggregate/high.
- Low(W1,2): W1/closed/shift=2/aggregate/low.
- Open(MN1,0): MN1/forming/shift=0/aggregate/open.
- SessionHigh(0): SESSION/forming/shift=0/aggregate/high.
- FirstSessionCandle.High: SESSION/forming/shift=0/first_candle/high, candle_timeframe explícito.

Aggregate respeita a resolução candle_timeframe. Open exige só o primeiro candle conhecido, sem depender de lacunas posteriores irrelevantes à abertura. Outros acumulados OHLC exigem o prefixo completo de candles configurados; não fingem que o interior de um M5 é conhecido de seu OHLC final. Seleção M1 permite prefixo observado às 09:02; seleção M5 recusa o mesmo acumulado enquanto o primeiro M5 não encerrou. Count conta candles completos e verifica todos os esperados contados; não oculta lacunas. First/last selecionam o candle esperado correspondente, sem saltar um ausente. Range/body/pavios são distance; count é integer; OHLC/mediano/típico/ponderado são price. Proveniência instrumental e a matriz sf-types-1 permanecem.

## Highest/Lowest sobre séries numéricas

```json
{
  "kind": "lowest", "instrument": "PETR4", "timeframe": "M5",
  "period": 5, "offset": {"parameter": "offset"},
  "series": {"kind":"price_ref","instrument":"PETR4","timeframe":"M5",
             "mode":"closed","shift":1,"series":"low"}
}
```

Period e offset aceitam inteiros literais ou parâmetros integer tipados, com todo o domínio validado. Offset 0 inclui o último candle **fechado previsto**, nunca o candle em formação. Offset 1 pula esse candle; offset 2 pula dois. São necessárias exatamente period observações válidas. Seleciona-se a janela em candles esperados pelo calendário; ausência de um deles suspende, mesmo se Series fosse uma constante.

Cada observação avalia Series no instante de encerramento daquele candle. Assim uma price_ref M5 closed shift 1 representa o candle da própria observação; uma EMA H1 nessa expressão só usa o H1 já encerrado naquele instante. Series pode ser indicador existente, expressão aritmética, seleção numérica ou consulta histórica aninhada permitida, não apenas OHLC. Booleano é recusado como série numérica. Resultado conserva tipo semântico e instrumento; highest de distância continua distance, lowest de RSI continua scalar. Não existe cast entre price e distance.

Os operadores não são condições de persistência e não implementam ConsecutiveTrue/CountTrue/BarsSince/AllTrue/AnyTrue, pivôs ou padrões. AND/OR/NOT/seleções seguem avaliação estrita de todos os operandos/ramos: qualquer Missing propagado suspende; não há short-circuit que aproveite true OR unknown. Erros numéricos/programáticos encontrados em outro ramo continuam sendo erros, não são transformados em ausência de dado. Na v4 a execução é recursiva com orçamento e dados tipados; não se promete a precedência global da v3 (que coletava todos os dados antes de qualquer aritmética) entre erro numérico e ausência em ramos diferentes. A v3 continua intacta com a precedência anterior.

## Causalidade, identidade e controle de custo

Limites anteriores mantidos: profundidade 16, 128 nós, 32 parâmetros, 64 valores/domínio, 32 restrições, 32 grupos lógicos, 16 referências/consultas estruturais e aridade lógica até oito. Limites novos offline: janela até 256, offset até 10000, até dois níveis de reducers e 4096 expansões máximas de nós/observações, calculadas com o maior valor de cada domínio antes da avaliação. O contrato do dataset permanece limitado a 100.000 linhas.

Orçamento máximo permanece 2.000.000 unidades de trabalho; o chamador só pode reduzi-lo. Há cobrança incremental antes das operações relevantes: prefixo-fonte/hash, planos de agregação, acessos de barras, passos-fonte, amostras de períodos, nós/observações e indicadores (SMA: n×(p+8); demais: n×8). Planos intradiários são produzidos somente até a decisão e limitados a 100.000 candles. Não se expande toda a vigência futura M1 para atender consulta pequena. Consultas que excedem o teto lançam EvaluationLimitError, sem resultado parcial silencioso. O orçamento é estimativa conservadora de trabalho, não garantia de tempo de CPU; validação/compilação do calendário têm limites próprios.

Agregações de barras são cacheadas por identidade de intervalo e corte causal; amostras de período por período/timeframe. Indicadores são calculados uma vez por nome/timeframe/período/buffer no prefixo da avaliação e seus outputs são consultados por identidade de candle esperado. As fórmulas existentes são causais por prefixos: o output de índice i não depende dos candles posteriores, mesmo quando um vetor compartilhado contém outros outputs. Testes mudam o candle de sinal posterior a observações históricas e confirmam que outputs/provas anteriores permanecem iguais. Não há recálculo integral do indicador a cada posição da janela.

Cache numérico inclui nó e instante de observação; todos os caches ficam restritos ao objeto de **uma** avaliação, com dataset, instrumento, versões, parâmetros, calendário e decisão já fixados. Não há cache persistente/global de valores entre decisões. Calendário cacheia apenas planos imutáveis sob timeframe/horizonte. Seus bytes TZif e regras entram no fingerprint, evitando contaminação entre calendários de corretoras diferentes.

Identidades expression/structure/assignment seguem a distinção da v3; o fingerprint do calendário integra a estrutura. Alterar domínio, consulta, timeframe, política ou calendário altera a estrutura; alterar atribuição muda assignment/expression. As provas `sf-calendar-snapshot-1` contêm decisões de cada leitura, período, observed_until, valor e hash que vincula calendário, valor e cadeia canônica do prefixo-fonte até a observação. Decimais numericamente iguais (1010/1010.0) usam representação canônica. Não incluem preços de futuro nos hashes passados, nem o coverage_until futuro no seed da cadeia. Isso não autentica a origem da fonte.

Propriedade de prefixos: adicionar dados futuros válidos ou alterar preços somente depois da decisão não muda valores, disponibilidade, provas ou custo daquela avaliação. Calendário e cobertura inicial devem ser os mesmos; alterar calendário é mudar contrato. Corrupção de arquivo futuro ainda é rejeitada na auditoria global, não ignorada. Alterar passado ou adicionar histórico mais antigo pode mudar sementes recursivas. Não há paralelismo.

## Exemplos A–V e referências independentes

Calendários JSON: `config/generator/calendar_v1_examples.json`. Consultas, esperados, origens e hashes CSV: `config/generator/expressions_v4_examples.json`. Fontes novas em tests/fixtures/research/calendar_*_m1.csv. Nenhuma fixture anterior foi editada.

Fixture principal: dias úteis sintéticos desde 01/01/2026, com 01/01 fechado; sessões 09:00–09:30 e 10:00–10:30 sob a mesma identidade. Em 16/01, somente 09:00–09:15. Não são horários/feriados B3 homologados. Para dia d contado desde 01/01 e minuto de pregão k=0..59, O=C=1000+10d+k, H=C+2, L=C−2. Decisão padrão 02/02/2026 10:25 UTC. M5 de sinal: C=1374; mínimos dos cinco fechados anteriores ao sinal têm menor valor 1343. Últimos cinco fechados incluindo sinal têm amplitude 8 e SMAs2 crescentes até 1371,5. Esses valores foram calculados separadamente do avaliador.

| Caso | Referência/controle | Esperado offline |
|---|---|---|
| A | Highest high de 20 M5 fechados | 1376 price |
| B | Lowest low de cinco M5, offset parametrizável=2 | 1338 price |
| C | C do sinal < 0,98×Lowest low de cinco candles anteriores (offset=1) | 1374<1316,14 → false; fixture de sinal em 1200 → true |
| D | High/Low D1 anterior | 1351 / 1288 |
| E | High W1 anterior | 1351 |
| F | C M5 > Open MN1 atual (1320) | true |
| G | High do primeiro M5 da sessão | 1326 |
| H | High/Low acumulados da sessão | 1376 / 1318 |
| I | Maior amplitude dos últimos cinco | 8 distance |
| J | Maior SMA2 em cinco observações | 1371,5 price |
| K | Fechamento, pausa e candle ausente | market_closed / planned_break / expected_candle_missing |
| L | Feriado e sessão reduzida | holiday; reduzida encerrada 09:15; high=1166 |
| M | Sessão 22:00–02:00 | quatro horas; close=339, rótulo do dia de abertura |
| N | DST 00:00–04:00 Nova York | três/cinco horas UTC; ambiguidades exigem fold |
| O | Janela maior que o histórico | insufficient_history |
| P | Offset negativo e close final de D1 aberto | InvalidDocument / final_value_unavailable |
| Q | Prefixo versus fonte com futuro válido | mesmo resultado/snapshot |
| R | Trabalho acima do teto | EvaluationLimitError |
| S | EMA2 entre sessões e lacuna real | 111,5 sem reset; lacuna bloqueia, não reinicia |
| T | Calendário ausente | calendar_unknown |
| U | Open atual − Close do pregão anterior | 1 distance assinada |
| V | Close final da sessão ainda aberta | final_value_unavailable |

Na fixture curta S/U, closes M5 104 e 109 iniciam EMA2 em 106,5; primeiro close da sessão seguinte é 114, então EMA=106,5+(2/3)×(114−106,5)=111,5. Gap de abertura: 110−109=1. Remover um M1 do primeiro pregão bloqueia o histórico seguinte; o fechamento previsto normal não bloqueia. Os casos não autorizam operações financeiras.

## Limitações e dependências SF-O12.5

Somente calendários e fontes sintéticos foram homologados offline. Calendários reais exigirão fontes confiáveis, cobertura temporal, convenção de pregão, revisão do TZif, versionamento de mudanças e validação por ativo/corretora. A ingestão atual não suporta fonte real Forex, ticks reais ou disponibilidade intrabar arbitrária. A convenção intradiária é ancorada em segmentos e pode divergir de plataformas. Para dados M5, encerramentos menores/incompatíveis com o candle-fonte são recusados. Sessões com spans intercalados e fronteiras DST inexistentes são recusadas em vez de adivinhadas.

A política de lacuna é conservadora: um indicador não recupera automaticamente depois de uma falha real; nova política de segmentos/semente exigirá contrato específico. Aberturas, primeiros/últimos candles e contagens são consultas distintas de um OHLC final completo. Não há calendários reais, indicadores novos, encadeamento de indicadores, indicadores formando, cruzamentos universais, persistência lógica, memória, padrões, execução, gerenciamento, motor criativo, MQL5 da nova AST ou GUI.

Recomendação fundamentada para SF-O12.5: usar a infraestrutura de séries causais e os limites/provas aqui definidos como entrada tipada de um registro extensível/composto, especificando fontes, buffers, sementes, domínios e requisitos sem inventar fórmulas. Antes de adicionar composição, definir identidade da fonte de cada indicador e verificar se caches e orçamento continuam válidos para dependências em grafo. Não foi implementado encadeamento ou funcionalidade da etapa seguinte.

Roadmap SF-O14 atualizado apenas como planejamento: biblioteca tradicional parametrizável, geração criativa, híbrida, mutações/evolução e entrada por linguagem natural; estratégias tradicionais como referências futuras de homologação. Pesquisas complementares, inclusive Stormer, permanecem abertas; a varredura integral do manual não foi declarada concluída.

Todas as ressalvas históricas continuam: comparabilidade conditional, reconciliação partial/inconclusive, sem certificação financeira/de custos/histórico ou equivalência MQL5/nativa. Não houve compilação/backtest nativo, acesso à instalação Rico, alteração de GeraSet/Uni.mql5, MCP MT5, subagente, paralelismo nativo ou merge. SF-O12.5 não foi iniciada. Entrega aguarda avaliação humana.

## Resultado final de validação

164 testes distintos aprovados: 21 novos de calendário/séries e 143 regressões pertinentes. As fixtures incluem 32 verificações dos casos A–V. A rodada final consolidada passou após limitar o cache de planos; a revisão do diagnóstico de feriado em pregão iniciado no dia civil anterior foi seguida de nova execução somente dos 21 testes afetados, sem repetir as 143 regressões inalteradas. Fonte de dados e snapshots também foram confrontados por prefixos, mudança de preços futuros, continuidade EMA entre pregões e falha real de coleta.

Os 201 arquivos históricos protegidos foram conferidos antes/depois das rodadas e na revisão final, todos intactos. Pins LF de v1/v2/v3, tipos, indicadores, adaptador original, gerador e templates passaram. Relatório com contagens, motivos das verificações adicionais e hashes: [SF_O12_4_VALIDATION.json](SF_O12_4_VALIDATION.json). Diff restrito a módulos/fixtures/documentação novos, registro explícito desses arquivos e roadmap aditivo. Zero execução nativa; entrega SF-O12.4 encerrada para avaliação humana, SF-O12.5 não iniciada.
