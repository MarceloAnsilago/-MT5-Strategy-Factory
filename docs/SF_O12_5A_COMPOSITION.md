# SF-O12.5A — Composição extensível de indicadores e séries

Data: 03/12/2026. Base aprovada `ac1a789`, branch `sf-o12-offline`; Git inicialmente limpo e sincronizado após fetch. A validação anterior registrava 164 testes e 201 arquivos protegidos. SF-O12.4 aprovada apenas offline. Esta entrega encerra exclusivamente SF-O12.5A para avaliação; não inicia SF-O12.5B.

## Contratos e componentes novos

- `sf-expression-5`, em `expressions_v5.py`: leitura de buffers compostos, avaliação estrita, provas e orçamento.
- Compilador `composition_graph.py`: DAG validado, fontes, contexto, requisitos, identidades e planejamento de buffers.
- `sf-indicators-2`, em `research/composed_indicators.py`: registro fechado e versionado dos sete indicadores autorizados, com adaptadores de séries genéricas.

As versões sf-expression-1/2/3/4, sf-types-1, sf-calendar-1 e sf-indicators-1 não foram alteradas. Nenhum template, candidato g1, contrato de compilação/execução, CAS, evidência ou fixture anterior foi modificado. Não há migração automática. A avaliação reutiliza CalendarDataset/SeriesContext da SF-O12.4, a álgebra/validação v3/v4 e o intérprete aritmético v1. A infraestrutura não produz MQL5.

Metadados do registro incluem identidade, formula_version, parâmetros/domínios, quantidade/natureza das fontes, tipos admitidos, política de saída, buffers, contexto, mínimo, warmup, convergência, semente, dependências de implementação, política de ausência, custo, restrições e estados offline/nativo. `registry()` devolve cópia independente; não aceita callbacks nem módulos externos. Formula versions precisam coincidir exatamente. Não existe eval ou carregamento arbitrário de funções.

## Documento e fontes

O documento v5 contém campos exatos version, registry, types, calendar, evaluation, primary, parameters, constraints, nodes e expression. Registry=sf-indicators-2; types=sf-types-1; evaluation=strict_composed_snapshot. O calendário continua vinculado por versão/fingerprint. Primary continua intradiário. Exemplo completo:

```json
{
  "version":"sf-expression-5", "registry":"sf-indicators-2", "types":"sf-types-1",
  "evaluation":"strict_composed_snapshot",
  "calendar":{"version":"sf-calendar-1","identity":"<SHA256 do calendário aprovado>"},
  "primary":{"instrument":"PETR4","timeframe":"M5"},
  "parameters":{}, "constraints":[],
  "nodes":{
    "lows":{"kind":"numeric_source","instrument":"PETR4","timeframe":"M5",
      "expression":{"kind":"price_ref","instrument":"PETR4","timeframe":"M5","mode":"closed","shift":1,"series":"low"}},
    "ema20":{"kind":"indicator","instrument":"PETR4","timeframe":"M5","indicator":"EMA",
      "formula":"ema-numeric-1","parameters":{"period":20},"inputs":[{"node":"lows","buffer":"value"}]}
  },
  "expression":{"kind":"series_ref","node":"ema20","buffer":"main","shift":1}
}
```

No JSON executável, constraints é uma lista (usar `[]`, não `{}`); o fingerprint real do calendário encontra-se nos exemplos completos em `config/generator/composition_v5_examples.json`. Não há aceitação de placeholders de hash na API.

Três naturezas de nós:

- numeric_source: expressão numérica tipada e contexto explícito. Buffer value. Aceita OHLC individual, median/typical/weighted, range/body/pavios, aritmética, consultas históricas v4 e buffers de outros nós. A saída booleana é recusada. O contexto instrumental é conservado também para escalares.
- ohlc_source: OHLC real agregado pelo calendário, buffer estrutural ohlc; não é um número nem um tipo novo de sf-types-1. Somente kernels que exigem essa estrutura podem consumi-lo. Buffer.nature/Buffer.unit explicitam ohlc/OHLC<price>; o campo de tipo numérico é None apenas nesse caso estrutural conhecido.
- indicator: nome/formula version explícitos, período e um input node/buffer. Não há combinações codificadas por setup.

series_ref tem apenas kind, node, buffer e shift. Instrumento/timeframe vêm da definição validada, não de campos adicionais ignorados. Shift é fechado e >=1, podendo referenciar parâmetro integer; shift 0 e campos de modo forming são recusados. Os operadores v4 existentes, incluindo Highest/Lowest, continuam utilizáveis sobre esse buffer.

## Registro efetivamente implementado

Todos usam período inteiro 2..500, literal ou parâmetro com domínio inteiro integralmente validado. Tipos de período/shift preservam as regras anteriores; bool/float/string não se tornam índices por coerção.

| Indicador/formula version | Fontes | Saída/buffers | Mínimo local |
|---|---|---|---|
| SMA / sma-numeric-1 | Uma série numérica tipada | main; preserva tipo, integer promove a scalar | p |
| EMA / ema-numeric-1 | Uma série numérica tipada | main; preserva tipo, integer promove a scalar | p |
| RSI / rsi-price-close-1 | Uma série price positiva | main, scalar | p+1 |
| ATR / atr-ohlc-1 | OHLC verdadeiro | main, distance | p |
| ADX / adx-ohlc-1 | OHLC verdadeiro | main, plus_di, minus_di; scalar | 2p para todos |
| DI_PLUS / di-plus-ohlc-1 | OHLC verdadeiro | main, scalar | p+1 |
| DI_MINUS / di-minus-ohlc-1 | OHLC verdadeiro | main, scalar | p+1 |

SMA/EMA aceitam price, distance, scalar, integer, percent, points e ticks, incluindo zero e valores assinados quando semanticamente válidos. Não aceitam booleano ou estrutura OHLC como número. Não convertem points/ticks em preço. Média de inteiros retorna scalar porque pode fracionar; média de preço permanece price, de amplitude/ATR permanece distance, de RSI permanece scalar. Volume não foi registrado.

SMA/EMA possuem adaptadores numéricos novos porque o validador histórico aceita apenas OHLC positivo, o que recusaria distância negativa, zero ou escalar. As equações e sementes seguem a referência: SMA por janela; EMA inicia por SMA(p), depois alpha=2/(p+1). São componentes genéricos, não fórmulas diferentes para cada combinação. A referência Close/SMA e a recorrência racional independente de EMA são testadas.

RSI reutiliza o kernel histórico, que lê somente Close: pontos de preço positivos são transportados em linhas O=H=L=C exclusivamente para satisfazer seu validador existente. Essas linhas não são uma fonte OHLC e jamais alimentam ATR/ADX/DI. RSI sobre distance/scalar/volume não é autorizado neste registro. ATR/ADX/DI recebem o OHLC real de ohlc_source e usam integralmente os kernels existentes.

ADX é um nó com múltiplos buffers, mas o kernel histórico devolve um buffer por chamada. Nesta etapa, cada buffer solicitado é calculado uma vez e cacheado: três buffers ADX implicam três passes legados, não um kernel fundido. Os aliases DI+/DI− mantêm seus próprios requisitos e identidades (p+1 versus 2p dos buffers ADX), sem deduplicar só por coincidência matemática. Essa limitação é explícita e cobrada no orçamento; não houve refatoração do registro antigo.

## DAG, validação e determinismo

Dependências são referências node/buffer explícitas nos inputs ou na expressão de numeric_source. O compilador extrai arestas, verifica nomes/buffers, ordena por DFS determinística com nomes ordenados, detecta ciclos antes do cálculo e valida todos os nós. Definições não alcançáveis pela raiz são recusadas para não introduzir campos/custos ignorados. Também se detecta ciclo de objeto na AST por profundidade/contagem limitada.

Indicadores e fontes possuem identidade estrutural e identidade de instância; cada buffer também possui ambas. A forma canônica substitui nomes das dependências por suas identidades, inclui fórmula/versionamento, fontes, parâmetros/domínios relevantes, buffer, instrumento/timeframe, calendário e política. Estrutura omite valores atribuídos aos parâmetros; instância os inclui. Os nomes de aliases não impedem compartilhar vetores idênticos. O documento inteiro ainda inclui seus nomes e distingue expression/structure/assignment como nas versões anteriores.

Duas declarações literalmente equivalentes de EMA sobre a mesma fonte compartilham um vetor, inclusive quando têm nomes diferentes. Não se prova equivalência algébrica: Close e Close+0 não são a mesma estrutura; literal 2 e parâmetro p=2 podem ter identidades diferentes por domínio/esquema. Identidade de cálculo não certifica igualdade de datasets, performance financeira ou equivalência MT5. Dados observados são vinculados nas provas pelo hash causal da fonte.

compile_graph expõe ordem, especificações normalizadas, dependências, buffers, mínimo corrente e máximo sobre domínios, warmup, seed, convergence=None, tipo/unidade e contexto. Metadados não são uma licença de execução nativa.

## Contexto e causalidade

Cada cadeia de composição exige o mesmo instrumento e timeframe em todas as arestas e referências de numeric_source. Não há alinhamento por posição entre arrays de contextos diferentes. As observações são identificadas por candles previstos no calendário e pelo instante UTC de fechamento. As fontes podem usar M1/M5/M15/H1/D1/W1/MN1/SESSION quando o calendário/dataset aprovado suporta esses períodos; fontes D1 são exercitadas nesta entrega, e as agregações existentes continuam cobertas por regressões.

A raiz pode comparar cadeias independentes M5/H1 ou buffers com referências multitimeframe v4, todas no mesmo instante de decisão. Isso preserva comparação multitimeframe sem liberar EMA_M5(RSI_H1) implicitamente. Tal composição é recusada; exigiria um contrato de reamostragem/atualização adicional. Indicadores em formação não foram implementados. numeric_source exige referências fechadas no próprio contexto, mesmo quando usadas em condição interna de uma seleção.

Cada vetor ocupa os mesmos slots esperados de seu timeframe; não remove slots indisponíveis nem desloca valores para tapar falhas. Outputs de kernels são associados à identidade do slot original. Dependências podem ser pré-calculadas até a decisão compartilhada, mas o output no índice de uma observação usa apenas o prefixo encerrado naquele ponto. As fórmulas existentes e os adaptadores novos são causais por prefixos; testes alteram dados posteriores a um output passado e verificam seu valor/hash.

BufferProof inclui fonte/identidade do buffer, slot, decisão de leitura, available_at, valor normalizado, mínimo/warmup, dependências e hash causal. available_at é o fechamento do slot de amostragem, após as dependências e o candle-âncora estarem disponíveis sob synthetic_nominal_close. Não representa latência real de feed. Não há fontes reais novas ou calendário financeiro homologado.

## Histórico, sementes e indisponibilidade

Requisitos são calculados por buffer/contexto ao longo da cadeia. Se a fonte precisa de r candles e o kernel local de k amostras, o composto precisa de r+k−1 candles. Exemplo EMA(EMA(Close,9),21): 9+21−1=29. RSI14 seguido de EMA9: 15+9−1=23. SMA20 de ATR14: 14+20−1=33. Shifts e offsets aumentam a necessidade; Highest/Lowest acrescentam a janela/offset à necessidade da série. Domínios parametrizáveis também produzem um mínimo conservador máximo para futuras atribuições.

Mínimo não é convergência. Warmup operacional continua igual ao mínimo documentado, seed é explícita e convergence fica null em toda a cadeia. Na raiz multitimeframe não se somam números de candles de contextos diferentes; cada dependência deve estar disponível em seu próprio contexto. Não há extrapolação ou declaração de equivalência nativa.

Ausências iniciais conhecidas de warmup não viram zero. Antes da primeira entrada válida, um kernel aguarda a dependência; depois acumula sua própria semente. Diagnósticos distinguem dependency_not_ready (fonte interna ainda não pronta), output_not_ready (fonte começou, kernel externo ainda incompleto) e falha real de coleta. O aquecimento inicial de vetores pré-calculados não torna indisponível uma raiz que já tem todas as entradas necessárias; snapshot.unavailable registra impedimentos da raiz.

Fechamento normal de sessão, pausa, feriado e fim de semana não reiniciam a recorrência. Candle esperado ausente bloqueia a cadeia a partir do ponto afetado, sem reset automático para usar dados seguintes. A política é conservadora inclusive para SMA; eventual recuperação por janela precisa de contrato separado. DataUnavailable tipada é propagada como unavailable; erros estruturais, numéricos, de orçamento e de programa permanecem separados. Não se interpretam mensagens textuais de exceção.

Avaliação lógica é estrita como v4: ramos não selecionados também precisam de dados e são avaliados. Não há curto-circuito que transforme true OR unknown em sucesso. Erro numérico encontrado durante a construção de uma fonte não é substituído por ausência nem por zero.

## Limites e cache

Teto de trabalho de 2.000.000 mantido; o chamador só pode reduzi-lo. Mantidos: 128 nós conjuntos (incluem definições e árvores de fontes/raiz), profundidade efetiva 16, 16 referências/consultas, 32 grupos lógicos, 32 parâmetros, 64 valores/domínio e 32 restrições. Consultas históricas preservam janela 256, offset 10000, dois níveis e expansão conjunta até 4096, considerando valores máximos dos domínios.

Limites adicionais: 32 nós de grafo, 64 arestas, 16 indicadores e até oito indicadores encadeados. A profundidade efetiva inclui as fontes/AST, não somente o indicador externo. Esses são limites offline adicionais, sem aumento de limites nativos.

Planeja-se a quantidade de vetores/buffers solicitados após deduplicação antes de alocá-los. Teto de 100.000 células; também se limita a 100.000 unidades estimadas para vetores, memo, provas e scratch de kernel (modelo de três vezes a entrada). Cada unidade é estimada em 512 bytes: máximo modelado 51.200.000 bytes, cerca de 48,8 MiB. Isso não mede RSS nem inclui todo o Python, dataset, compilação do grafo ou caches herdados; os componentes herdados mantêm seus limites próprios. Não é uma garantia de RAM/tempo real.

SMA é cobrada conservadoramente por n×(p+8); outros kernels por n×8 por buffer solicitado. Nós de fonte, agregações e aritmética também usam o orçamento de SeriesContext. Uma dependência é calculada uma vez por identidade de instância na avaliação; buffers pedidos por aliases são unidos antes do cálculo. Kernels não são recalculados a cada condição ou posição de Highest/Lowest.

Todos os caches de valores são locais a uma avaliação, com dataset, calendário, versões, parâmetros e decisão fixados. A memo numérica inclui nó e instante de observação. Não existe cache persistente/global de indicadores; CAS não foi modificado. Somente o calendário continua usando seu cache limitado de planos imutáveis, conforme sf-calendar-1.

## Exemplos A–X e medições

JSON executável: `config/generator/composition_v5_examples.json`, com hashes históricos e referências às fixtures aprovadas SF-O12.4, sem editá-las. Fixture curta: dois pregões com closes M5 104,109,114,119; lows 98,103,108,113; highs 106,111,116,121; range=8. Decisão padrão: 06/01/2026 09:10 UTC. Esperados calculados independentemente:

| Caso | Resultado |
|---|---|
| A | SMA2(Close)=(114+119)/2=116,5, igual à referência antiga |
| B | EMA2(Low): semente 100,5, depois 105,5 e 110,5 price |
| C | SMA3(High)=(111+116+121)/3=116 price |
| D | SMA2(Range)=8 distance |
| E | RSI2 pronto em 100; EMA2 sobre dois outputs RSI=100 scalar |
| F | ATR2=8; SMA2(ATR2)=8 distance |
| G | EMA2 interna 106,5/111,5/116,5; EMA externa inicia 109 e chega a 114 price |
| H | Duas condições usam a mesma EMA; true, um kernel |
| I | ADX=100, DI+=62,5, DI−=0; buffers ADX e aliases DI explícitos |
| J | Buffer inexistente → InvalidDocument |
| K | ATR com fonte numérica → InvalidDocument |
| L | Ciclo → InvalidDocument antes dos dados |
| M | Encadeamento acima do limite → InvalidDocument |
| N | RSI14 interno ainda sem histórico para EMA9 → dependency_not_ready |
| O | EMA2 cruza pregões: 106,5→111,5, sem reset |
| P | Lacuna real bloqueia cadeia → expected_candle_missing |
| Q | Fonte com futuro válido versus prefixo → mesmo resultado e snapshot |
| R | Ordem de chaves não altera identidades; aliases têm IDs iguais |
| S | p=2 retorna 116,5; p=3 retorna 114; estrutura igual, atribuição/instância diferentes |
| T | Mistura instrumental → InvalidDocument |
| U | Highest de dois outputs EMA(EMA) →114 |
| V | Composição M5/H1 recusada; comparação entre cadeias independentes preservada |
| W | Pins/regressões dos contratos antigos preservados |
| X | Duas declarações idênticas: dois nós efetivos, um EMA, oito células, um alias reutilizado |

Teste adicional usa recorrência racional independente para EMA9 seguida de EMA21 sobre série maior; testa valores assinados/zero, tipos integer/percent, fontes derivadas/históricas, buffers legados, D1, limites e erros de programa.

Medição pequena em `docs/SF_O12_5A_REUSE.json`: três execuções por cenário H/X, quatro observações M5 e duas condições. Um mock de observação do kernel confirmou [1,1,1] chamadas EMA em ambos. H tem dois nós declarados/efetivos; X tem três declarados e dois efetivos. Ambos usaram oito células, 103 unidades de trabalho e pico temporário modelado de 28 unidades (14.336 bytes). Medianas locais de compile+evaluate aproximadamente 4,48 ms e 3,42 ms, excluindo carga CSV. São amostras pequenas, sem conclusão de superioridade estatística, throughput nativo ou SLA.

## Limitações e dependências da SF-O12.5B

Somente os sete indicadores autorizados estão registrados. As fórmulas RSI/ATR/ADX/DI são as referências antigas adaptadas; SMA/EMA genéricas possuem versões explícitas. Não há validação MQL5 nativa, fontes de volume, calendários reais novos ou proteção contra processo hostil que modifique internamente objetos Python. Dados/fusos permanecem sintéticos e pinados. A composição multitimeframe é recusada; comparações por timestamp continuam. ADX não tem kernel multi-buffer fundido nesta etapa.

A SF-O12.5B deverá especificar variantes matemáticas, sementes, domínio e tipos antes de registrar novas médias/estatísticas, reutilizar o DAG e provar requisitos de cadeia/custo contra referências independentes. Mudanças em fórmulas/sementes ou expansão do catálogo devem ser versionadas; não reinterpretar sf-indicators-1/2 ou documentos existentes. Nenhum WMA, SMMA, HMA, DEMA, TEMA, KAMA, MACD, Bollinger, OBV ou outro candidato novo foi implementado.

A subdivisão SF-O12.5A–F e o inventário candidato estão no roadmap. Inclusão nessa lista não homologa fórmulas nem autoriza sua implementação. Permanecem as pesquisas abertas e todas as ressalvas anteriores: comparabilidade conditional, reconciliação partial/inconclusive, sem certificação financeira, histórico/custos, convergência ou equivalência integral/nativa.

Zero compilações/backtests nativos, MCP MT5, uso da instalação Rico, alteração de GeraSet/Uni.mql5, subagentes ou paralelismo nativo. Sem novas ordens, risco operacional, motor criativo, GUI, MQL5, Renko/boxes ou funcionalidades B–F. Entrega para avaliação humana; SF-O12.5B não iniciada.

## Resultado final da validação

Rodada consolidada: **182 testes aprovados**, sendo 18 novos de composição e 164 regressões pertinentes. Os 24 casos A–X possuem 25 verificações JSON, complementadas por testes de identidades, séries genéricas, cadeia EMA9/EMA21 com referência racional, buffers, warmup, fontes D1 e limites. Os diagnósticos de dependência ainda não pronta e semente externa ainda incompleta foram exercitados separadamente. Nenhuma inicialização indisponível foi substituída por zero.

Os 201 arquivos históricos protegidos foram conferidos antes/depois da rodada e permaneceram idênticos. Passaram os pins de contratos v1–v4, tipos, calendário, indicadores, fórmulas, gerador, templates, CAS e integração de compilação. Contagens e hashes dos novos arquivos em [SF_O12_5A_VALIDATION.json](SF_O12_5A_VALIDATION.json); evidência pequena de reuso em [SF_O12_5A_REUSE.json](SF_O12_5A_REUSE.json). A reprodução dos testes novos usa `python -m unittest discover -s tests -p test_indicator_composition.py` a partir da raiz do projeto.

Diff revisado, restrito a três módulos novos, teste/JSON/documentação novos, registro de arquivos no .gitignore e roadmap aditivo. Verificação de whitespace aprovada. Entrega publicada em sf-o12-offline sem merge; SF-O12.5B não iniciada.
