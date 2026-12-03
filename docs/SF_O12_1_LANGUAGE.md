# SF-O12.1 — Linguagem estruturada offline

Data: 03/12/2026. Base: encerramento formal SF-O11 `aee00db`, branch `sf-o12-offline`.

## Auditoria e decisão

- `generator.py`: schema 1.0 fechado, versões de geração 1.0.0/1.1.0, normalização/canonical SHA-256, identidade `g1_` e constantes compiladas. Limites existentes: 32 candidatos, cinco regras por cláusula, 16 handles. Preservados.
- Entradas/saídas long/short em AND: cruzamento/tendência EMA/SMA, preço versus média, nível/cruzamento RSI, força/direção ADX; contradições e intervalos impossíveis já são rejeitados. Não há AST aritmética histórica.
- Templates `candidate_v1*.mq5.in`: barras fechadas shifts 1/2; avaliação em nova barra, buffers e warmup, guardas tester-only, sem otimização/live, posição única, sem flip na mesma barra. A versão 1.1 acrescenta telemetria. Nenhum template alterado.
- Risco: volume mínimo, SL/TP percentuais sobre entrada e arredondamento ao tick, spread/desvio em pontos, teto de entradas e holding; guardas de margem/stops. Sem stop aritmético/dinâmico ou ordens pendentes.
- `research/candidate_catalog.py`: catálogo determinístico, deduplicação e grid limitado sobre campos existentes; não constitui motor evolutivo. `research/indicator_reference.py` já oferece ATR offline; permanece disponível. O novo avaliador recebe valores de indicadores, não reimplementa seus cálculos.
- `prepare.py`/`validate_package.py` ligam spec, fonte, candidato e manifesto; recibos/capturas, produtor, CAS, worker e backends ligam compilação e backtest autenticados. A AST nova não entra nesses caminhos. Não se reconstrói nenhum deles.

## Contrato implementado

`strategy_factory/expressions.py` fornece `validate`, `requirements`, `fingerprint` e `evaluate(..., opt_in=True)`. O documento exato contém `version=sf-expression-1`, `evaluation=new_bar_closed`, `parameters`, `constraints`, `expression`. Campos extras são rejeitados; o gerador histórico recusa o documento novo. Este é o contrato executável de validação, não um schema JSON permissivo em paralelo.

Nós: `constant(value,unit)`, `parameter(name)`, `bar(field,shift)`, `indicator(name,period,shift)`, `convert(arg,to)`, operadores `abs(args[1])`, `add/sub/mul/div/min/max(args[2])`. Campos OHLC, range=high-low, body=abs(close-open). EMA/SMA retornam preço; RSI/ADX adimensional. Períodos 2..500 e shifts 1..10000. Identificadores alfanuméricos limitados; nenhum texto é convertido em código.

Unidades distintas: price, points, ticks, percent e scalar. Soma/subtração/mínimo/máximo exigem unidades idênticas; abs preserva unidade. Multiplicação exige ao menos um scalar; divisão por scalar preserva unidade, unidades iguais produzem scalar; demais combinações são recusadas. Conversões explícitas: points → price por point_size; ticks → price por tick_size; percent → scalar por /100 e scalar → percent por *100. Escalas instrumentais devem ser positivas e finitas quando usadas. Não há inferência de pip nem igualdade entre ponto e tick. Não se arredonda distância a tick nem se valida ordem executável nesta fase.

Múltiplos de amplitude são `mul(scalar,bar(range,shift))`, portanto distâncias em preço; distâncias de preço são diferenças de operandos price. A distância percentual demonstrada é absoluta e usa a média como denominador; a escolha do denominador é explícita na árvore, sem convenção oculta. Um stop não pode ser inferido apenas por sua unidade: positividade e compatibilidade da ordem serão obrigações do futuro consumidor.

## Semântica e segurança

Avaliação é uma função pura offline de um snapshot do único ativo/timeframe implícito. Shift 1 é o último candle fechado no instante de abertura da nova barra; shift 0, negativo e referência futura são recusados. O adaptador chamador deverá construir o snapshot sem dados futuros e comprovar alinhamento temporal; o avaliador não certifica proveniência/timestamps de valores fornecidos. Indicadores são valores previamente calculados para o shift solicitado, nunca calculados com séries futuras pelo avaliador.

`requirements` calcula quantidade conservadora de barras fechadas: maior shift de OHLC ou shift+período (ADX: shift+2*período). Isso é piso offline de disponibilidade, sem alegar convergência da semente EMA ou igualdade com warmup nativo. `closed_bars` insuficiente, buffer ausente, None, OHLC inconsistente, não finitos e divisão por zero geram ValueError; não há substituição silenciosa, ordem ou retry. O consumidor deve suspender avaliação diante do erro.

Máximo de 16 níveis e 128 nós, 32 parâmetros, 64 valores por domínio, 32 restrições. Literais até 80 caracteres e magnitude 1e30; aritmética Decimal com precisão 34, resultados finitos/limitados a cada operação. Entrada deve ser JSON desserializado; validação de AST cíclica atinge limite de profundidade. O transporte futuro deverá limitar bytes antes de desserializar. Não há eval, execução arbitrária ou interpolação MQL5.

SHA-256 do documento validado com JSON ordenado e decimais normalizados: ordem de chaves e 100/100.0 são equivalentes; ordem de operandos/árvore é preservada, sem equivalência algébrica presumida. Parâmetros, domínios e restrições integram a identidade nova, que não substitui fingerprints históricos. Alterar valor ou estrutura muda o fingerprint. Não há inserção automática no catálogo g1.

## Exemplos reproduzíveis

JSON completo em `config/generator/expressions_v1_examples.json`; testes em `tests/test_expressions.py`. Snapshot: EMA20=100, EMA5=102, OHLC anterior 103/110/100/105, point_size=0.01, tick_size=0.25, 30 barras fechadas.

| Expressão | Resultado independente | Unidade |
|---|---:|---|
| EMA20 − 100 pontos | 100 − 100×0.01 = 99 | preço |
| EMA20 − 2×amplitude anterior | 100 − 2×(110−100) = 80 | preço |
| Stop 1×amplitude anterior | 1×10 = 10 | preço/distância |
| Alvo 3×amplitude anterior | 3×10 = 30 | preço/distância |
| Diferença absoluta entre médias | abs(100−102) = 2 | preço |
| Distância percentual preço/média | abs(105−100)/100×100 = 5 | porcentagem |

Valores são fixtures sintéticas, não resultados financeiros e não evidência de equivalência MQL5 nativa.

## Preparação de geração e extensão futura

Estrutura é a árvore com referências nominais; parâmetros fixos têm value e domain vazio; variáveis têm value escolhido dentro de domínio discreto explícito. Restrições `lt/le` entre parâmetros da mesma unidade são verificadas para a atribuição atual. Não se percorrem combinações nem se garante satisfatibilidade de todo o domínio. Revalidar cada atribuição futura é obrigatório. Parâmetros de período/shift e domínios contínuos ainda não são suportados. Nenhum motor evolutivo foi implementado.

Uma versão futura poderá definir referências tipadas `(instrument, timeframe, series, buffer, shift)`, registro versionado de indicadores com unidades/warmup, AST booleana e ações tipadas para entrada, ordem pendente e gerenciamento dinâmico. Não usar campos extras ignorados para habilitá-los: requer versão/capacidade explícita e validação completa. Cada ativo precisa de escala própria e alinhamento temporal; não somar preços de ativos diferentes sem regra cambial explícita. A v1 é propositalmente de contexto único.

Proposta SF-O12.2, não iniciada: revisar contrato e identidade de estratégia que referencia esta AST, definir bindings de risco/condições e isolamento de contextos, adaptador offline para snapshots do dataset existente, testar causalidade por prefixos e só então projetar lowering MQL5 validado. Qualquer homologação nativa exigirá autorização específica, limites existentes e comparação controlada; não há equivalência nativa declarada.

Permanecem todas as ressalvas de SF_O11_CLOSURE.md e relatórios históricos. Zero compilações/backtests reais nesta entrega, sem MCPs, subagentes, paralelismo ou GUI. Rico, GeraSet, Uni.mql5, limites nativos e evidências históricas preservados.

## Validação da entrega

91 testes offline distintos aprovados: oito de AST (incluem seis exemplos e casos adversariais), 19 gerador, sete preparação, 13 validação de pacote, quatro catálogo, 14 telemetria, um rastreador, 16 adaptador CAS e nove readmissão. Nenhum entrypoint nativo invocado. Os 201 hashes históricos da âncora SF-O11 foram conferidos sem alterações. Git diff --check aprovado.
