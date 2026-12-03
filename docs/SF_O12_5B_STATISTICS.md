# SF-O12.5B — Médias móveis e estatística sobre séries causais

Data: 03/12/2026. Base aprovada `2e8f78b`, branch `sf-o12-offline`. Git inicialmente limpo, HEAD igual ao remoto após fetch. SF-O12.5A aprovada apenas offline; 182 testes anteriores e 201 arquivos protegidos. A presente etapa não inicia SF-O12.5C.

## Arquitetura e diagnóstico de tipos

Novos contratos opt-in: sf-expression-6, sf-indicators-3 e sf-types-2. A extensão de tipos é limitada a quantidades quadráticas, agregados de preço e taxas por observação; não é um mecanismo geral de unidades, moedas ou execução. Essa extensão é necessária para não chamar variância de preço nem soma de preços de nível negociável. As regras de preço absoluto/distância de sf-types-1 permanecem intactas, inclusive a recusa de price+price.

Módulos novos: statistical_types.py, statistical_graph.py, expressions_v6.py e research/statistical_indicators.py. Reutilizam os registros/kernels antigos, as estruturas Buffer/Node/Graph e limites do DAG aprovado, as fontes auditadas, calendário, SeriesContext e o intérprete numérico. O compilador e executor versionados estendem esses contratos para parâmetros estatísticos, tipos novos e expansão explícita de derivados; não alteram os arquivos dos compiladores/executores anteriores. V1–v5, sf-indicators-1/2, sf-types-1, sf-calendar-1, g1, templates, CAS e contratos de compilação/execução são pinados e preservados.

O documento tem o mesmo formato de DAG da v5, com version=sf-expression-6, registry=sf-indicators-3, types=sf-types-2 e evaluation=strict_statistics_snapshot. Campos e versões desconhecidos são recusados. Exemplo de indicador:

```json
{"kind":"indicator","instrument":"PETR4","timeframe":"M5",
 "indicator":"VAR","formula":"centered-variance-1",
 "parameters":{"period":20,"ddof":0},
 "inputs":[{"node":"closes","buffer":"value"}]}
```

Não há migração automática, estratégias individuais, fórmulas proprietárias ou geração MQL5. A fonte permanece a infraestrutura sintética PETR4 M1/M5 e calendários explícitos da SF-O12.4; não há homologação financeira ou calendário real novo.

## Fórmulas, parâmetros, sementes e variantes

Sejam X os valores ordenados do mais antigo ao recente, p o período e t o índice. Parâmetros são explícitos, sem defaults silenciosos. Períodos/fast/slow/ddof podem ser literais int ou referências a parâmetros integer; todo o domínio é validado. q pode ser literal decimal ou parâmetro scalar/integer em [0,1]. Bool, float e string não se tornam índices inteiros.

| Nome / formula version | Definição e semente | Mínimo local |
|---|---|---|
| WMA / wma-linear-1 | Σ(j×Xj)/Σj, j=1..p; peso maior no mais recente; denominador p(p+1)/2 | p |
| SMMA / smma-sma-seed-1 | Semente SMA(p); S_t=((p−1)S_{t−1}+X_t)/p | p |
| DEMA / dema-distance-factored-1 | E1=EMA(X,p), E2=EMA(E1,p); 2E1−E2 | 2p−1 |
| TEMA / tema-distance-factored-1 | E3=EMA(E2,p); 3E1−3E2+E3 | 3p−2 |
| HMA / hma-floor-periods-1 | WMA(2WMA(X,h)−WMA(X,p),r); h=max(1,floor(p/2)), r=max(1,floor(sqrt(p))) | p+r−1 |
| KAMA / kama-er-sma-1 | Eficiência, constante adaptativa e recorrência abaixo | p+1 |
| SUM / rolling-sum-1 | Soma dos p valores da janela | p |
| CUMSUM / origin-prefix-sum-1 | Soma de todos os valores desde o slot origin, inclusive | 1 local, mais cobertura completa da origem à decisão |
| VAR / centered-variance-1 | Σ(X−média)²/(p−ddof), centrada em duas passagens | p |
| STDDEV / centered-stddev-1 | Raiz quadrada da variância da mesma variante | p |
| LINEAR_REGRESSION / ols-window-x0-1 | OLS na janela com X independente 0..p−1 | p |
| SLOPE / ols-slope-per-bar-1 | Inclinação da mesma regressão, por observação | p |
| ZSCORE / centered-zscore-1 | (último valor−média)/desvio padrão da janela | p |
| QUANTILE / linear-type7-1 | Quantil linear Type 7, sem percent-rank | p |

WMA, SUM e QUANTILE aceitam p=1..500. SMMA/HMA/DEMA/TEMA/KAMA e estatísticas de dispersão/regressão aceitam p=2..500. SMA/EMA/RSI/ATR/ADX/DI anteriores continuam disponíveis no registro novo e seus kernels originais são delegados sem alteração.

KAMA exige period, fast e slow: fast=1..500, slow=2..500 e max(domínio fast)<min(domínio slow), mesmo que restrições globais pudessem excluir algumas combinações. A política conservadora evita atribuições incoerentes. ER_t=abs(X_t−X_{t−p}) / Σ abs(X_j−X_{j−1}) nos p deltas. Se a volatilidade acumulada for zero, ER=0 explicitamente. F=2/(fast+1), L=2/(slow+1), SC=(ER(F−L)+L)². Semente é SMA das primeiras p entradas; primeiro output ocorre na observação p+1, após aplicar K_t=K_{t−1}+SC_t(X_t−K_{t−1}). A semente não é publicada antecipadamente. ER fora de [0,1] ou volatilidade negativa são erros, sem clamp.

Variância populacional usa ddof=0 e amostral ddof=1; não há ddof implícito. O denominador permanece positivo nos domínios aceitos. Regressão usa j=0 no candle mais antigo e j=p−1 no mais recente, sem converter pelo tempo decorrido. sxx=Σ(j−j̄)², sxy=Σ(j−j̄)(Y−Ȳ), slope=sxy/sxx. Fitted=Ȳ+slope×(p−1−j̄), intercept=Ȳ−slope×j̄. R²=sxy²/(sxx×Σ(Y−Ȳ)²), quando a dispersão de Y é não nula. Buffers: fitted, slope, intercept e r2. Fitted e intercept são valores ajustados dentro da janela, não observações de mercado nem projeções futuras. Não há buffer de projeção.

Em série constante, slope=0 e fitted/intercept são a constante; r2 é indefinido. Z-Score com desvio zero também é indefinido. Ambos viram Missing(undefined_statistic, motivo explícito) no buffer, sem substituir por 0 ou 1. Outros buffers da regressão continuam disponíveis. Divisão por zero em aritmética genérica continua EvaluationError; não foi relaxada.

QUANTILE ordena p observações, h=(p−1)q, i=floor(h), f=h−i, Q=X_i+f(X_{min(i+1,p−1)}−X_i). q=0 e q=1 retornam mínimo/máximo; q=0,5 interpola a mediana. q é fração em [0,1], não percent em [0,100] nem posição percentual de um valor. Inclinação por unidade de tempo, percent-rank, correlação e normalizações adicionais não foram implementadas.

## Origem da soma acumulada

CUMSUM exige somente parameters.origin, um timestamp ISO com timezone, normalizado a UTC; não existe origem implícita ou reinício por pregão. Origin deve coincidir com abertura de candle esperado no contexto do nó. Essa compatibilidade é verificada quando a origem já pertence ao horizonte da avaliação; origem futura produz origin_not_reached, sem consultar dados futuros. Origem anterior à cobertura de dados produz insufficient_history; origem fora da grade conhecida é InvalidDocument.

O primeiro valor publicado é o valor da origem, nunca zero para preencher ausência. Zero é apenas o elemento neutro matemático anterior à origem. Uma entrada indisponível na origem não é pulada para começar depois; bloqueia a acumulação. Lacuna após a origem também bloqueia, sem reset automático. Uma ausência anterior à origem não afeta uma fonte de cotações independente que volte a ter dados, mas continua afetando um indicador recursivo ancestral que já esteja bloqueado. Isso é uma consulta pura a um intervalo explicitamente definido, sem memória operacional persistente.

O mínimo local 1 não significa que apenas um candle baste para um acumulado antigo: todos os candles desde a origem até a saída são exigidos. Warmup e requisitos ancestrais também precisam estar satisfeitos na origem. A identidade contém a origem normalizada.

## Tipos sf-types-2

| Entrada / operação | Saída |
|---|---|
| Médias/quantil de price | price |
| Médias/quantil de distance ou ATR | distance |
| Médias de scalar/RSI | scalar |
| Médias/quantil de integer | scalar |
| Soma de price ou price_sum | price_sum, agregado sem cast para nível negociável |
| Soma de distance/scalar/integer/percent/points/ticks | mesmo tipo |
| Variância de price/distance/price_sum | price_squared, unidade price² |
| Variância de scalar/integer | scalar_squared, papel quadrático, não scalar genérico |
| Variância de percent/points/ticks | percent_squared/points_squared/ticks_squared |
| Desvio de price/distance/price_sum | distance |
| Desvio de scalar/integer/percent/points/ticks | scalar/percent/points/ticks |
| Inclinação de price/distance/price_sum | price_per_bar, unidade price/observation |
| Inclinação dos demais tipos básicos | scalar_per_bar/percent_per_bar/points_per_bar/ticks_per_bar |
| R² e Z-Score | scalar adimensional, com proveniência instrumental |

price_sum compartilha dimensão física de preço, mas não pode ser comparado/adicionado a price. Variância não é price, distance ou scalar genérico. Taxa por observação não é preço nem taxa por segundo. Constantes/parâmetros desses papéis devem declarar explicitamente o tipo. Tipos instrumentais exigem instrumento; constantes adimensionais exigem null. Comparações/min/max e soma/subtração exigem papéis compatíveis; apenas integer/scalar têm a promoção anterior. Multiplicar/dividir por scalar/integer preserva papel; razão entre quantidades do mesmo papel retorna scalar. Não há conversão automática de quadrado, agregado ou taxa para preço, nem pontos/ticks para preço.

Médias e quantis preservam papéis estatísticos novos; variância/desvio/regressão/somas recebem tipos básicos ou price_sum, sem inventar quartas potências para variância de variância. OHLC continua estrutural, RSI preserva fonte price positiva, ATR/ADX/DI exigem OHLC real. Booleanos não são fontes aritméticas.

No futuro lowering MQL5 será necessário preservar esses papéis/unidades e validar seu uso, mesmo se a representação física for double. Não se deve gerar uma ordem com price_sum só porque seu número se parece com preço. Não houve geração MQL5 nesta etapa.

## DAG derivado, identidades e limites

DEMA/TEMA/HMA são expandidos antes de planejar execução. EMAs e WMAs internas são nós reais, contados nos tetos, nas células e no trabalho. As identidades canônicas de kernels equivalentes permitem que DEMA, TEMA e uma EMA explícita compartilhem E1/E2; a TEMA acrescenta apenas E3. WMA tem uma única implementação, inclusive nos três níveis da HMA.

Para não liberar price+price, o plano usa formas dimensionalmente coerentes: DEMA=E1+(E1−E2); TEMA=E1+2(E1−E2)+(E3−E2); entrada HMA=Wh+(Wh−Wp). Diferenças são distâncias assinadas; somá-las a um nível retorna preço. Essas formas são variantes explicitamente versionadas e podem diferir nos últimos dígitos de outra ordem de operações Decimal. Nenhuma regra pública de sf-types-1 foi alterada.

Os nomes SFINT_* são privados e determinísticos; definições, inputs ou referências do usuário não podem acessá-los. Períodos derivados da HMA usam expressões internas fechadas half_floor/isqrt_floor, não código arbitrário. O usuário não pode injetar essas expressões. A estrutura conserva a derivação e o esquema do parâmetro; a instância conserva atribuições resolvidas. A identidade do indicador público inclui sua receita/fórmula e dependências expandidas. Documento normalizado continua contendo os nós públicos, sem migração para uma AST interna persistida.

Requisitos são propagados por contexto em toda a cadeia: r+k−1. DEMA20 precisa de 39 observações, TEMA20 de 58, HMA21 de 24; Highest(HMA21,10) precisa de 33, não apenas dez. SMA(STDDEV(Close,20),10) requer 29; WMA(RSI14,9), 23; SMMA(ATR14,10), 23; ZScore(ATR14,20), 33. Mínimo/warmup não certificam convergência, que permanece null. A composição continua restrita ao mesmo instrumento/timeframe; comparações entre cadeias independentes de contextos diferentes usam timestamps como antes.

Preservados 32 nós de grafo, 64 arestas, 16 indicadores, oito níveis de composição, profundidade efetiva 16, 128 nós totais, 16 referências, 32 grupos lógicos, parâmetros/domínios/restrições anteriores e orçamento de 2.000.000 unidades, redutível pelo chamador. Os nós gerados também consomem esses tetos. Teto explícito de 64 buffers solicitados distintos conserva o limite teórico anterior de fontes+saídas; quatro saídas de regressão não autorizam crescimento ilimitado. Janelas históricas mantêm limites 256/10000, dois níveis e expansão conjunta 4096.

Células/memória estimada continuam limitadas a 100.000 unidades modeladas e 512 bytes/unidade, com scratch, memo e provas; não há garantia de RSS. Nenhum cache persistente/global ou CAS novo. Valores são locais a uma avaliação com versões, dataset, calendário, parâmetros e decisão fixados.

## Precisão e custo

Kernels antigos mantêm sua precisão/semântica, incluindo ATR float e EMA Decimal34. Kernels novos trabalham em Decimal128 com ROUND_HALF_EVEN; estados recursivos novos são mantidos nessa precisão, emitindo Decimal34. As formas afins derivadas usam o intérprete Decimal34 já aprovado. Não se promete igualdade bit a bit com outra variante ou MT5.

Variância é centrada em duas passagens, evitando E[X²]−E[X]². Não se corrige variância negativa com clamp. R² usa a razão de covariâncias para evitar cancelamento do residual; seu output arredondado deve pertencer a [0,1], caso contrário falha. Entradas/resultados não finitos ou magnitude além de 1e30 são recusados; um resultado estatístico pode exceder o limite mesmo com entradas válidas e então gera EvaluationError. O limite não foi ampliado para acomodar quadrados. Raízes/divisões seguem a precisão declarada, sem epsilon escondido.

WMA usa somas S e W incrementais: W_novo=W_antigo−S_antigo+pX_novo; S_novo=S_antigo−X_removido+X_novo. SUM e CUMSUM são incrementais; SMMA/KAMA são recorrentes; volatilidade ER usa janela incremental de deltas. Variância/regressão usam janelas centradas O(p), preferindo estabilidade a uma atualização/downdate sujeita a cancelamento. Quantil ordena cada janela, O(p log p). Trabalho cobrado: novos incrementais n×24; variância/desvio/regressão/Z n×(8p+16); quantil n×(p(ceil(log2 p)+2)+8). Custos herdados permanecem. A expansão de derivados contabiliza cada EMA/WMA e cada operação afim separadamente.

Registro público: 21 nomes, sendo sete herdados e 14 novos componentes. OLS calcula seus buffers solicitados em um passe por janela. SLOPE usa a mesma implementação de OLS, com identidade própria. ADX mantém a limitação anterior de passes legados por buffer. Não há processamento paralelo.

## Exemplos e evidências A–AF

`config/generator/statistics_v6_examples.json` contém casos e referências independentes. Reutiliza fixtures aprovadas da SF-O12.4 e acrescenta uma receita sintética auditada com closes M5 [1,4,2,8,5,7] em três pregões. Referências de EMA/SMMA/HMA/DEMA/TEMA/KAMA usam Fraction, sem chamar os kernels testados. Valores altos são inteiros/Decimal exatos, sem passar por float e perder as pequenas variações antes do teste.

| Casos | Resultado independente |
|---|---|
| A/B | WMA3 não monotônica=6,5; WMA3(Low)=329/3 |
| C | SMMA3=431/81, com semente 7/3 |
| D/E | DEMA/TEMA confrontadas com recorrências racionais não monotônicas |
| F/G | HMA4 e HMA5 confrontadas com WMA racional; half=2, root=2 em ambos |
| H/I | KAMA crescente=1885/486; série constante=5, ER=0 |
| J/K | Variância pop=14/9, amostral=7/3; STD preço retorna distance |
| L/M | Soma móvel de três amplitudes=24 distance; prefixo de fechamentos=446 price_sum |
| N/O/P | Fitted=11, intercept=5, slope=2; inclinações positiva/negativa/zero; R² linear=1, constante indefinido |
| Q/R | Z populacional=1/sqrt(14); desvio zero → undefined_statistic |
| S/T/U | Quantil 0,25=4,25; WMA(RSI)=100 scalar; SMMA(ATR)=8 distance |
| V/W | Highest(HMA3,2)=367/3; DEMA+TEMA+EMA executam só três níveis EMA |
| X/Y/Z | Histórico insuficiente suspende; SMMA entre pregões=110,25; lacuna real bloqueia |
| AA | Prefixo e dados com futuro válido produzem mesmo resultado/snapshot |
| AB/AC/AD | Rejeições esperadas de parâmetros, unidades e complexidade expandida |
| AE | Variância com nível 10^20 e pequenas variações permanece 14/9, em kernel e DAG |
| AF | Pins e regressões dos contratos anteriores preservados |

Medição pequena em `docs/SF_O12_5B_COST.json`, N=3 por cenário, quatro observações M5: TEMA isolada expande dois nós públicos para cinco nós e executa três EMAs, 20 células/197 unidades de trabalho. DEMA+TEMA+EMA expande quatro nós públicos para nove declarações, mas apenas seis nós únicos são executados: três EMAs, 24 células/234 unidades, três aliases reutilizados. Os mocks observaram [3,3,3] chamadas em cada cenário. Estimativas temporárias: 36.864 e 51.200 bytes. Medianas locais cerca de 5,90 e 8,51 ms; são amostras pequenas de compile+evaluate, não SLA, desempenho nativo ou comparação financeira.

## Limitações e próxima etapa

Continuam a política conservadora de bloqueio após lacuna, as fontes sintéticas PETR4 M1/M5 e calendários pinados. Tipo2 é fechado; variância de variância, inclinação por segundo, correlação, percent-rank e normalizações adicionais não foram acrescentados. Indefinição matemática num buffer é explícita; alimentá-lo em uma cadeia recursiva não implica recuperação automática. Projeções futuras não são dados observados.

Recomendação para SF-O12.5C: especificar variantes e sementes dos osciladores/tendência antes de registrar fórmulas, aproveitar o DAG expandido, papéis dimensionais, buffers independentes e as provas causais. Avaliar custo compartilhado e domínios de componentes novos contra referências independentes. Não iniciar MACD, Estocástico, CCI, Momentum/ROC ou qualquer item de C por efeito deste roadmap.

Não houve novo indicador de canal, volume, risco, padrões, cruzamentos, persistência, ordens, motor criativo, GUI, MQL5, Renko/boxes ou migração automática. Zero compilação/backtest nativo, MCP MT5, instalação Rico, subagente ou paralelismo nativo. GeraSet/Uni.mql5, branches protegidas, evidências, CAS e limites nativos não foram alterados. Ressalvas conditional/partial/inconclusive e ausência de certificação financeira/nativa continuam. SF-O12.5C não iniciada; entrega aguarda avaliação humana.

## Resultado final da validação

**200 testes distintos aprovados** na rodada consolidada: 18 novos e as 182 verificações anteriores. Os 32 casos A–AF possuem 37 verificações JSON, complementadas por referências racionais, testes de estabilidade em kernel/DAG, composição, cadeia completa, unidades, limites e preservação. Na revisão posterior, os 18 testes afetados foram reexecutados para fixar o contexto Decimal da API e a representação científica canônica de variâncias muito pequenas; todos passaram, sem repetir as 182 regressões inalteradas. A referência reescalada próxima de zero também usa precisão alta, sem perder dígitos no próprio oráculo.

Os 201 arquivos históricos foram conferidos antes/depois da rodada e na revisão final, todos intactos. Pins de expressões v1–v5, tipos anteriores, registros, calendário, DAG, CAS, gerador e templates passaram. Contagens e hashes em [SF_O12_5B_VALIDATION.json](SF_O12_5B_VALIDATION.json); medição pequena de custo/reuso em [SF_O12_5B_COST.json](SF_O12_5B_COST.json). Reprodução dirigida: `python -m unittest discover -s tests -p test_statistical_indicators.py` na raiz do projeto.

Diff restrito a quatro módulos novos, teste/JSON/documentação novos, registro no .gitignore e roadmap aditivo. Whitespace verificado; commit/push em sf-o12-offline, sem merge. Zero execuções nativas; SF-O12.5C não iniciada. Entrega aguarda avaliação humana.
