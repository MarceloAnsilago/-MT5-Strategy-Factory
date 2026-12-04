# SF-O12.5F.2 — Especificação de indicadores causais

Data: 04/12/2026. Base aprovada `177a678d4aec576b33f17edaae2eae948d75d232`, branch sf-o12-offline. Estado inicial conferido: árvore limpa/sincronizada após fetch, 397 testes registrados, 201 históricos, registro 49 públicos/26 privados. F.1 aprovada offline. Escopo exclusivo F.2; F.3 não iniciada.

## Especificação fixada antes da implementação

Referências técnicas consultadas em 04/12/2026, URLs/revisões e hashes das respostas HTTP em `SF_O12_5F_2_REFERENCES.json`. Hash de página dinâmica é identificação da resposta consultada, não assinatura imutável da fórmula. Nenhum código externo é executado ou incorporado. São variantes Factory com identidades próprias; não há equivalência MetaTrader, TradingView ou Profit declarada.

### PARABOLIC_SAR — factory-sar-two-close-strict-clamp-1

Base conceitual: [MetaQuotes SAR](https://www.mql5.com/en/code/43), página revisada 15/09/2026. As convenções abaixo complementam a referência e definem integralmente esta variante. Entrada: OHLC positivo fechado. Parâmetros explícitos `initial`, `step`, `maximum`, todos scalar sem instrumento, estritamente positivos até 1; todos os valores do domínio de initial e step devem ser menores ou iguais a todo valor do domínio de maximum. Sem tolerância oculta.

Índices base zero. A observação 0 não publica saída. No índice 1, regime ascendente se close1 >= close0 (empate inicial ascendente), SAR=min(low0,low1) e EP=max(high0,high1). No regime descendente, SAR=max(high0,high1) e EP=min(low0,low1). AF=initial. Todas as quatro saídas são publicáveis com duas observações. Origem efetiva: primeira observação fechada da cobertura auditada; não é origem financeira e deve acompanhar a prova de prefixo.

Para cada t>=2, calcular candidato=SARanterior+AFanterior*(EPanterior−SARanterior). Se ascendente, limitar candidato ao menor dos lows t−1/t−2 e reverter somente se lowt<candidato limitado. Se descendente, limitar ao maior dos highs anteriores e reverter somente se hight>candidato limitado. Igualdade não reverte. Em reversão: SAR=EPanterior, EP=extremo atual do novo regime, AF=initial e inverter regime, sem atualizar novamente nessa barra. Sem reversão: SAR=candidato limitado; somente um high estritamente maior (up) ou low estritamente menor (down) muda EP e AF=min(maximum,AF+step). Empate no EP não incrementa AF. Atualização de EP ocorre depois do teste de reversão. Não há clamp adicional no SAR de reversão: a atribuição ao EP anterior faz parte da identidade.

Buffers: `main` e `ep` price, `af` scalar com dono instrumental e `up` boolean (true ascendente/false descendente). São saídas do mesmo estado obrigatório; pedir AF ou EP exige a recorrência completa. Não é posição, ordem ou trailing stop operacional.

### SUPERTREND — factory-supertrend-legacy-atr-down-seed-1

Referência de bandas/regime: [TradingView](https://www.tradingview.com/support/solutions/43000634738-supertrend/), sem revisão estável informada. Complementos Factory: ATR legado `atr-ohlc-1`, período explícito 2..500, mesma semente/precisão float/Wilder histórica sem alteração; multiplicador scalar explícito 0..100. Mediana pela álgebra dimensional low+(high−low)/2; bandas básicas mediana ± multiplier*ATR. Primeiro par válido no candle p−1, com upper/lower finais iguais às básicas, up=false e linha=upper. Antes disso, nenhuma saída com ATR é publicada.

Depois da semente, upper recebe basic_upper se esta for estritamente menor que upper anterior ou close anterior for estritamente maior que upper anterior; caso contrário mantém upper. Lower recebe basic_lower se esta for estritamente maior que lower anterior ou close anterior for estritamente menor que lower anterior; caso contrário mantém lower. Atualizar as duas bandas antes do regime. Se regime anterior descendente, subir somente quando close atual>upper final atual; se ascendente, descer somente quando close atual<lower final atual. Igualdade preserva regime. Linha=lower no regime up e upper no down. Usa-se o booleano explícito do regime, sem deduzir estado por igualdade entre linhas coincidentes quando multiplier=0.

`main`, `upper`, `lower`, `basic_upper`, `basic_lower`: price; `up`: boolean instrumental. Básicas independem do estado final e são encaminhadas separadamente. Quatro buffers finais compartilham uma única recorrência. Todos dependem da semente ATR desde o começo da série; histórico mínimo p não significa convergência. ATR/mediana são nós compartilháveis com solicitações explícitas.

### HILO_ACTIVATOR — factory-hilo-sierra-prior-sma-explicit-seed-1

Referência verificável: [Sierra Chart, Gann HiLo Activator](https://www.sierrachart.com/index.php?ID=447&page=doc/StudiesReference.php), revisão 24/01/2025, com atribuição ao artigo de Robert Krausz. Variante restrita a SMA, período compartilhado 2..500, `lag=1` obrigatório e `initial_up` boolean explícito. Não habilitar outros métodos apenas porque existem no registro. Médias high/low atuais são calculadas pelos kernels aprovados e ficam disponíveis em p observações. A recorrência usa as médias do candle anterior, a partir de p+1 observações.

Se close atual ultrapassa estritamente a média high anterior, regime up e linha=média low anterior. Se fica estritamente abaixo da média low anterior, regime down e linha=média high anterior. Na faixa inclusiva, manter tanto o regime como a linha anterior — não substituir pela média atual. Complemento de inicialização: na primeira observação processável, usar initial_up para o regime e sua média anterior oposta para a linha se não houver rompimento; se houver, a regra de rompimento prevalece. Se médias se cruzarem (entradas sintéticas incoerentes), recusar. Buffers `main` price, `up` boolean, `high_mean`/`low_mean` price são as médias atuais, não as referências defasadas da linha. Igualdade nas fronteiras mantém estado. Não afirma equivalência com Profit nem com toda implementação Krausz.

### ICHIMOKU_RAW — factory-ichimoku-unshifted-midpoints-1

[Documentação dos buffers MetaQuotes](https://www.mql5.com/en/docs/indicators/iichimoku) e [fórmulas oficiais](https://www.metatrader5.com/en/terminal/help/indicators/trend_indicators/ikh). Entradas explícitas high, low e close tipadas price no mesmo contexto; períodos `tenkan`, `kijun`, `span_b` explícitos 1..256, sem ordenação implícita entre eles. 9/26/52 é exemplo, nunca default.

Cada midpoint de janela é minLow+(maxHigh−minLow)/2, incluindo a observação fechada atual, offset=0. Span A é Tenkan+(Kijun−Tenkan)/2, sem exigir que Tenkan seja o menor. Buffers `tenkan`, `kijun`, `span_a`, `span_b`, `chikou_close` são price. Mínimos respectivos: pTenkan, pKijun, max(pTenkan,pKijun), pSpanB e 1; empates em extremos não mudam midpoint. Sem estado recorrente além das janelas finitas. Reutilizar reducers highest/lowest e midpoint de canal aprovados, com um midpoint de dois preços separado para Span A.

Os valores são conhecidos no fechamento do candle de cálculo e nunca recebem deslocamento visual. `chikou_close` é somente close naquele instante. Não é Ichimoku convencional completo; projeção/alinhamento de Senkou e Chikou, seletores temporais e acesso histórico deslocado permanecem na SF-O12.6. Campos de deslocamento não pertencem ao esquema e são recusados.

## Políticas comuns

Decimal de trabalho 128 dígitos, ROUND_HALF_EVEN; saídas numéricas 34 dígitos, finitas e magnitude até 1e30, sem epsilon em comparações. Kernels legados mantêm sua própria precisão, incluindo ATR float. Dados auditados são obrigatórios. Buffers booleanos usam sf-types-3 sem novo tipo de regime e não aceitam ordenação/arithmetic; comparações eq/ne e lógica continuam tipadas. Provas booleanas têm representação fechada true/false.

Estado interno local por avaliação/vetor, sem persistência global. Origem efetiva é a primeira observação válida da cobertura; alterar origem pode alterar SAR, Supertrend e HiLo. Continuidade entre sessões válidas, sem reset no calendário; lacuna real bloqueia fonte/cadeia, sem restart, zero fill ou backfill. Histórico mínimo não é certificação de convergência. A semente nunca lê dados futuros e reversões não reescrevem saídas anteriores.

## Arquitetura e adoção explícita

Extensão do mesmo mecanismo canônico, com a API e o fluxo da F.1: importar `strategy_factory.indicator_library_v2`, criar `request(document_v10, categories)`, compilar/consultar inventário/identidades e avaliar com opt_in=True. Não existe registro isolado contendo só os indicadores novos: sf-indicators-7 é a união fechada dos 49 públicos/26 privados anteriores com quatro públicos e quatro auxiliares autorizados. O inventário é sempre gerado desse registro.

Contratos novos: **sf-expression-10**, **sf-indicators-7**, **sf-library-2**, **sf-buffer-demand-2**, **sf-library-snapshot-2**, **sf-library-inventory-2**. Tipos continuam sf-types-3; calendário/datasets/fontes de volume permanecem intactos. A extensão é necessária para registrar fórmulas, receitas e provas de buffers booleanos sem alterar sf-library-1 ou os snapshots anteriores. Os módulos versionados novos seguem o compilador/plano/executor da F.1, delegam kernels e mantêm todas as validações/limites. Não há migração ou despacho automático de documentos antigos para versões novas. Ao adotar a nova versão, as identidades incluem as versões novas; as identidades antigas continuam produzidas pelos contratos antigos intactos.

SAR é um kernel público de estado; Supertrend expande ATR/mediana/básicas/estado; HiLo expande duas SMA, referências defasadas e estado; Ichimoku bruto expande reducers históricos, midpoints de canal e midpoint de dois preços. Auxiliares privados novos: SF_SUPERTREND_BASIC, SF_SUPERTREND_STATE, SF_HILO_STATE e SF_PRICE_MIDPOINT. Não são quatro indicadores públicos adicionais. Todos os nomes/fórmulas são fechados; documentos não podem fornecer callbacks/código/imports/eval.

O planejador conserva todos os ganhos da F.1 e calcula fechamento por buffer após admissão completa. Kernels recorrentes compartilham todo seu estado necessário, mesmo solicitando só regime/AF/EP. Trabalho e scratch contam todas as saídas internas. Básicas de Supertrend dispensam recorrência final; médias atuais de HiLo dispensam estado/defasagem; componentes Ichimoku têm ancestrais próprios. ATR, mediana, SMA e extremos equivalentes são reutilizados por identidade estrutural/contexto; fontes ou fórmulas diferentes não são fundidas. Não há cache global ou entre estratégias.

Categorias continuam limitadas aos campos/métodos/domínios autorizados na F.1 e à enumeração cartesiana até 16 atribuições. O método HiLo aceita apenas SMA: domínio contendo EMA/WMA/SMMA é recusado pela fórmula, mesmo se a categoria atual for SMA. Atribuições/domínios numéricos, tipos, histórico máximo, custo e todas as alternativas continuam validados/replanejados. Nenhuma nova categoria temporal, instrumental, de volume ou de regime é liberada.

Exemplo de adoção, com períodos/fatores explicitamente presentes no documento:

```python
from strategy_factory import indicator_library_v2 as library
from strategy_factory.library_plan_v2 import describe

envelope = library.request(document_v10)
graph = library.compile_graph(envelope)
bounds = describe(envelope, observations=600)
result = library.evaluate(envelope, dataset, decision, opt_in=True)
```

Exemplos completos e executáveis constam em `tests/recurrent_fixtures.py` e em `SF_O12_5F_2_COST.json` (scenario_documents). Demonstrados Close>SAR, Low−SAR, Close−Supertrend, abs(distância), EMA(SAR), SMA(Supertrend), Highest(SAR), Lowest(Supertrend), comparação linha/média e regimes booleanos, Tenkan/Kijun e spans brutos. São expressões de capacidade, sem estratégia financeira aprovada.

## Validação e medição

Oráculos separados em `tests/recurrent_fixtures.py`: transições racionais por Fraction para SAR, recorrência independente para Supertrend, janelas/transições HiLo e extremos Ichimoku. O oráculo integrado Supertrend reproduz a convenção ATR usando expressão float independente; tolerância numérica só na comparação de resultados, nunca nos testes de reversão. Fronteiras de igualdade e bandas coincidentes são testadas diretamente com bandas exatas. A recorrência SAR é comparada integralmente com frações em múltiplas reversões; também há vetores manuais de inicialização/clamp/AF e níveis altos com amplitude pequena.

Fixtures auditadas OHLC M1 agregadas causalmente a M5: tendências, quedas, consolidação, múltiplas reversões, igualdades, extremos, gaps previstos entre sessões, lacunas reais e histórico insuficiente. Testes verificam saídas e snapshots no mesmo instante em prefixo versus série com futuro válido alterado. Não há reversão retroativa. O ATR legado mantém sua limitação de precisão float em níveis elevados/amplitudes pequenas; não se certifica equivalência decimal ideal do ATR, convergência ou mercado real.

Medições pequenas reproduzíveis: três amostras por cenário, 600 observações M5/3.000 M1 sintéticas, fases de compilação, contexto causal e execução interna separadas. Construção com auditoria é reportada à parte. Hash público do envelope não está no tempo de execução interna. Memória modelada a 512 bytes/entrada, não RSS; passes são os contadores declarados de kernel, não cada laço interno. Recorrências novas executam uma passagem O(n) por vetor; reducers antigos permanecem sob seus custos e limites aprovados.

| Cenário medido | Passes | Recorrências novas | Células | Trabalho |
|---|---:|---:|---:|---:|
| SAR main | 1 | 1 | 1200 | 85202 |
| SAR conjunto (quatro buffers) | 1 | 1 | 3000 | 85214 |
| Supertrend main | 3 | 1 | 4200 | 124914 |
| Supertrend básica isolada | 2 | 0 | 3000 | 49178 |
| Supertrend conjunto (seis buffers) | 3 | 1 | 9000 | 127932 |
| Supertrend + ATR + mediana explícitos | 3 | 1 | 4200 | 124920 |
| HiLo main | 3 | 1 | 5400 | 109418 |
| HiLo + duas médias explícitas/conjunto | 3 | 1 | 7800 | 111230 |
| Ichimoku Tenkan | 1 | 0 | 3600 | 89610 |
| Ichimoku cinco componentes juntos | 4 | 0 | 10800 | 403923 |
| Ichimoku Tenkan + extremos explícitos | 1 | 0 | 3600 | 89616 |
| Médias e distâncias dinâmicas | 6 | 2 | 6000 | 218298 |

Pico modelado, provas, nós declarados/expandidos/planejados/executados, dependências compartilhadas e tempos locais constam no JSON. Igualdade numérica/booleana é verificada com oráculos e a reutilização com contadores de execução, não apenas número de indicadores públicos.

Diagnóstico adicional preservado integralmente: os cinco buffers Ichimoku **mais** um extremo explícito exigem 17 referências AST únicas, ultrapassando o teto 16 antes da deduplicação. O cenário não foi reduzido para passar, nem executado acima do teto. Separadamente, os cinco buffers juntos executam, e Tenkan com extremos explícitos demonstra compartilhamento. Esse diagnóstico não é aprovação funcional do cenário bloqueado. Limites de nós 32/arestas 64/kernels 16, composição oito, profundidade 16, AST 128, referências 16, grupos 32, buffers 64, entradas 100.000 e trabalho 2.000.000 não foram elevados.

## Preservação e preparação F.3

Ficam explicitamente para F.3: separar admissão/execução; avaliar poda/deduplicação antes de limites efetivos, mantendo tetos absolutos e interrupção por custo; retomar cenários E/H da F.1 e o diagnóstico de referências Ichimoku; proposta de proveniências múltiplas em booleanos; recuperação causal de janelas finitas; especialização de kernels; manutenção das versões congeladas e validação integrada. Nenhuma dessas mudanças foi implementada. As cópias versionadas do compilador/executor preservam a base, mas aumentam manutenção: qualquer futura extração de núcleo comum deve ser deliberada, com paridade e preservação de identidades.

Ichimoku completo/deslocado permanece adiado à SF-O12.6, juntamente com cruzamentos universais, Rising/Falling, Delta, ROC universal, sequências booleanas, toques, rompimentos, retestes, pivôs/fractais e seleção temporal discreta. Uso operacional das linhas como stops/trailing stops fica na SF-O12.9. Estado matemático por vetor não é memória de estratégia (SF-O12.7), posição financeira ou ordem. Nenhuma dessas capacidades foi antecipada.

Matriz Setup019 preservada integralmente no roadmap; a entrega não amplia sua cobertura temporal/operacional. Contratos, fontes/datasets/calendários, g1, templates MQL5, CAS e evidências anteriores permanecem congelados; os 397 testes anteriores entram na rodada consolidada. Zero subagentes, MT5 MCP, Rico, compilação/backtest/paralelismo nativo, GeraSet/Uni.mql5, merge ou branch protegida. Sem Renko/boxes, ordens, risco, motor criativo, interface ou MQL5 novo.

Reprodução: `python -m unittest discover -s tests -p test_recurrent_indicators.py`; consolidada `python tests/validate_recurrent.py`; medição `python tests/measure_recurrent.py`. Exportar inventário serializando `indicator_library_v2.registry()` e comparar à evidência versionada. A–AR são testes individualizados; AN é diagnóstico de limites, os demais comprovam os componentes/contratos no escopo descrito. Ichimoku bruto aprovado não equivale a Ichimoku completo implementado.


## Resultado final, arquivos e entrega

Rodada consolidada ?nica ap?s estabiliza??o: **457 testes distintos aprovados (397 anteriores + 60 novos)**, zero falhas, erros ou pulos, em **35,211 s**. Hist?ricos antes/depois: **201/201 intactos**. Os 44 casos A?AR s?o individualizados no JSON: 43 verifica??es funcionais no escopo delimitado e AN como diagn?stico de limites; o cen?rio adicional Ichimoku com 17 refer?ncias ? bloqueio documentado, n?o funcionalidade aprovada. Ichimoku completo/deslocado continua adiado. Nenhuma implementa??o/teste foi alterada ap?s essa rodada; apenas este resultado e o hash correspondente s?o registrados.

Invent?rio final: **53 p?blicos e 30 privados** na vers?o nova; o invent?rio congelado F.1 continua 49/26. Criados 15 arquivos: seis m?dulos (`indicator_library_v2.py`, `library_inventory_v2.py`, `library_plan_v2.py`, `library_executor_v2.py`, `recurrent_graph.py`, `research/recurrent_indicators.py`); quatro arquivos de teste/fixture/medi??o/valida??o (`recurrent_fixtures.py`, `test_recurrent_indicators.py`, `measure_recurrent.py`, `validate_recurrent.py`); cinco evid?ncias em docs (`SF_O12_5F_2_RECURRENT.md`, `SF_O12_5F_2_REFERENCES.json`, `SF_O12_5F_2_INVENTORY.json`, `SF_O12_5F_2_COST.json`, `SF_O12_5F_2_VALIDATION.json`). Modificados somente `.gitignore` e `docs/SF_SUCCESSOR_PLAN.md` entre arquivos preexistentes, de forma aditiva.

As contagens de recorr?ncias no JSON/tabela anterior se referem ?s m?quinas de estado **novas**; o custo e passes do ATR/EMA legados tamb?m s?o contabilizados, sem trat?-los como trabalho gratuito. O diagn?stico bloqueado cont?m cinco n?s declarados/15 expandidos: 17>16 refer?ncias, n?o excesso de n?s.

| Caso | Pico modelado (bytes) | Compila??o mediana (ms) | Contexto mediano (ms) | Avalia??o mediana (ms) |
|---|---:|---:|---:|---:|
| SAR_main | 4915200 | 6.087 | 92.427 | 9.255 |
| SAR_joint | 5836800 | 6.463 | 92.229 | 12.002 |
| Supertrend_main | 10017792 | 18.134 | 91.309 | 148.686 |
| Supertrend_basic_only | 8201216 | 18.105 | 92.026 | 141.866 |
| Supertrend_joint | 12475392 | 18.507 | 90.973 | 150.468 |
| Supertrend_ATR_median_shared | 10017792 | 24.531 | 91.377 | 146.646 |
| HiLo_main | 10724352 | 17.875 | 90.153 | 129.350 |
| HiLo_means_joint_shared | 11953152 | 29.433 | 91.380 | 135.963 |
| Ichimoku_tenkan | 9158656 | 23.601 | 90.266 | 147.713 |
| Ichimoku_joint | 13952000 | 24.423 | 92.395 | 548.329 |
| Ichimoku_extrema_shared | 9158656 | 24.431 | 90.964 | 147.703 |
| Means_dynamic_distances | 10939392 | 35.427 | 90.772 | 156.425 |

Tempos de amostras locais sint?ticas n?o constituem SLA, desempenho nativo ou capacidade de produ??o. A revis?o de whitespace, diff e hashes antecede commit espec?fico/push em sf-o12-offline; hash e sincroniza??o s?o informados na entrega final, sem refer?ncia circular no commit. N?o h? merge.

Recomenda??o para F.3: avaliar humanamente esta entrega e, somente com autoriza??o pr?pria, validar a biblioteca integrada, formular a separa??o admiss?o/execu??o com tetos absolutos e custo de valida??o, retomar E/H e o bloqueio de refer?ncias e priorizar propostas de proveni?ncia/recupera??o/especializa??o conforme evid?ncia. As variantes t?m sementes deliberadamente pr?prias e limita??es legadas de precis?o; n?o promover equival?ncia de plataforma ou recupera??o ap?s lacunas sem contratos/provas novos. **F.3 n?o iniciada.**
