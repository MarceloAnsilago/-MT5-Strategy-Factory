# SF-O12.5F.1 — Consolidação arquitetural

Data: 04/12/2026. Base: `e9bedae`, branch `sf-o12-offline`, inicialmente limpa e sincronizada após fetch. Contagens conferidas no registro: 49 públicos e 26 privados; 348 testes anteriores registrados; 201 arquivos históricos protegidos. Escopo exclusivamente offline F.1. F.2 e F.3 não iniciadas.

## Superfície canônica e inventário

O consumidor novo importa `strategy_factory.indicator_library`: `request(document, categories)`, `registry()`, `compile_graph()`, `identities()` e `evaluate(..., opt_in=True)`. O envelope **sf-library-1** fixa **sf-buffer-demand-1** e contém um documento explícito **sf-expression-9/sf-indicators-6/sf-types-3**. O contrato de entrada subjacente continua visível e versionado, mas não é necessário importar a cadeia dos executores anteriores. Não há seleção automática de versão ou migração. Calendário sf-calendar-1 e contratos sf-volume-source-1/sf-volume-dataset-1 permanecem.

`SF_O12_5F_1_INVENTORY.json` é gerado por `library_inventory.inventory()` a partir de `volume_indicators.registry()` e dos registros anteriores para introdução. Possui 75 entradas, fórmulas, descritores executáveis completos, parâmetros/domínios conhecidos, fontes, buffers, sementes, políticas, limites, custo, situação nativa e referências de resolução. Campos dependentes da fonte/parâmetro apontam explicitamente para os validadores e o DAG: não se inventa tipo fixo para uma média polimórfica ou histórico fixo para uma composição. Fontes e operadores são descritos separadamente e não aumentam a contagem de indicadores. A verificação automática compara nomes, visibilidade, identidade da fórmula e o descritor inteiro, além de conferir a exportação serializada.

O registro permanece fechado. Acrescentar um componente no futuro exige fórmula/versão, normalização, tipos, expansão/kernels autorizados, orçamento e testes. O inventário acompanha o registro executável; não registra fórmulas adicionais nem funciona como linguagem de código. Documentos não fornecem funções, callbacks, imports ou eval. A receita interna atual prepara composição declarativa; uma DSL pública de receitas permanece adiada até definir validação, profundidade, tipagem e custo de todas as variantes.

## Diagnóstico da cadeia aprovada

| Camada | Responsabilidade e acoplamento |
|---|---|
| expression-1/2 | AST numérica, referências, snapshots; identidade g1 anterior preservada |
| expression-3/types-1 | booleanos, papéis dimensionais, domínios, avaliação estrita |
| expression-4/calendar-1 | sessões, calendário pinado, consultas históricas e provas |
| expression-5/indicators-2 | fontes explícitas, DAG, parâmetros, requisitos e execução vetorial |
| expression-6/indicators-3/types-2 | estatística, papéis derivados, médias compostas |
| expression-7/indicators-4 | osciladores e joins de disponibilidade comum |
| expression-8/indicators-5 | canais e encaminhamento independente, OLS residual |
| expression-9/indicators-6/types-3 | volume explícito, proveniência e sidecar auditado |
| indicators-1 | referências históricas de kernels e sementes, delegadas pelos adaptadores |

Há duplicação dos compiladores/executores versionados, despacho em cascata de normalize/output_types/minimum/cost/scratch/calculate, resolução de períodos em vários módulos e metadados parcialmente declarativos. As versões são funções delegadas e dicionários copiados, não uma hierarquia Python de classes de indicadores. A cadeia de imports/`old` constitui herança semântica frágil: mudar a base afetaria consumidores posteriores. Receitas têm limites antes de deduplicar; aliases são contabilizados na admissão e copiados na execução. Identidades antigas incluem receitas e impedem algumas equivalências transparentes. Metadados de registro usam níveis de detalhe distintos; tipos/históricos concretos são autoridade do compilador.

Decisão: não refatorar os módulos aprovados. A fachada concentra entrada, inventário e planejamento novos; um executor isolado deriva do v9 e delega seus kernels. Essa cópia controlada mantém isolamento, mas acrescenta manutenção: mudanças futuras exigem teste de paridade e não devem ser propagadas automaticamente a versões congeladas. Uma extração geral do executor comum é proposta futura, não implementada.

## Planejamento por buffer

Valida-se primeiro o documento completo pelo compilador aprovado, inclusive componentes não necessários para o buffer atual, todos os domínios e os limites originais. Depois calcula-se o fechamento de dependências dos buffers solicitados na AST raiz e nas fontes numéricas. Não se eleva a capacidade de admissão com a poda. As dependências do kernel comum são preservadas quando algum buffer ainda precisa delas.

| Família | Política nova e dependências |
|---|---|
| MACD | main encaminha a diferença das duas médias; signal depende de main e média de sinal; histogram conserva ambos |
| Estocástico/RVI | main encaminha K/RVI; signal mantém a suavização/ponderação necessária |
| ADX_GENERIC | DI encaminha SF_DI sem suavização ADX; ADX mantém tr/plus/minus suavizados, DX e média final |
| ADX/DI legados | kernels e sementes antigos, sem fusão ou mudança de fórmula |
| Bollinger/Keltner | middle encaminha média; bandas/largura mantêm dispersão/ATR; %B exige fonte e limites |
| Bandwidth | width encaminha largura absoluta; ratio/normalized mantêm centro e normalização |
| Regressão | slope/r2 não exigem bandas residuais; SF_OLS continua compartilhando trabalho interno e calculando saídas auxiliares |
| Force Index | raw não exige média; main conserva média e sua semente |
| VWAP | quociente exige produto e dois acumulados; não descarta origem/reset nem denominador |

Históricos por buffer são recalculados onde o encaminhamento prova independência. Máximos dos domínios antigos permanecem conservadores; todas as categorias são replanejadas. MACD 3/7/4 main passa de mínimo comum 10 para 7. A política nova tem identidade própria; não reinterpreta snapshots antigos. O executor preserva causa, contexto, prova de fonte e bloqueio estrito. Uma normalização indefinida não contamina largura absoluta solicitada isoladamente. Não há recuperação automática de um ramo que continua matematicamente necessário.

## Deduplicação

O plano usa identidades de buffers de entrada e remove a contribuição de encaminhamentos transparentes da identidade dos consumidores. Isso permite compartilhar uma EMA sobre Bollinger.middle com a mesma EMA sobre sua média explicitamente equivalente. Compartilha fontes, médias e acumulados estruturalmente idênticos com fórmula, parâmetros, contexto e proveniência iguais. Identidades de instância incluem atribuições numéricas. Equivalência estrutural não implica equivalência entre atribuições. Ordem de chaves não importa; períodos, fórmulas, contextos e fontes incompatíveis não são fundidos. Não há simplificação algébrica geral nem equivalência por nome. Aliases ainda podem ser cópias vetoriais medidas; reduzir passes não significa eliminar todas as cópias.

## Categorias fechadas

Categorias são alvos explícitos `(node, parameter)`, valor atual e domínio discreto sem repetição. Permitidos somente os métodos SMA/EMA/WMA/SMMA nos campos autorizados de suavização e population/sample em dispersão. O próprio validador da fórmula deve aceitar cada alternativa. Até quatro alvos e 16 atribuições cartesianas, rejeitando antes de enumerar um domínio maior. Não há algoritmo evolutivo.

Todas as alternativas são compiladas sob limites anteriores e comparadas quanto a tipos de todos os buffers públicos e proveniência. Cada execução replaneja a atribuição atual. Estrutura inclui domínios, mas exclui valores atuais; expressão/atribuição os distinguem. Custos/históricos conservadores do domínio são reportados por `library_plan.describe`. Custo de kernel não inclui AST, auditoria, contexto ou provas; o orçamento de execução é autoridade. Domínios numéricos e suas relações continuam no contrato aprovado. Categorias de retorno simple/log, fonte aplicada, modo de reset, volume_policy, instrumento e timeframe ficam adiadas: não são expostas por este contrato.

## Disponibilidade e proveniência: diagnósticos

Janela finita poderia recuperar após sair uma observação defeituosa se cada slot futuro fosse novamente auditado e a janela inteira estivesse completa. Porém as fontes OHLC/volume bloqueiam o prefixo após lacuna; só mudar SMA seria insuficiente e potencialmente enganoso. Diagnóstico T demonstra indisponibilidade apesar de a janela final ser numericamente completa. Não há implementação de recuperação. Recursivos EMA/SMMA/ATR/ADX/OBV e acumulados por origem precisam de estado desde semente/origem; não reiniciam. Acumulados de sessão também permanecem sob o prefixo conservador atual; um reset de sessão não autoriza apagar lacuna de fonte. Indefinição matemática, histórico insuficiente, lacuna real, volume pendente e fonte não suportada mantêm seus motivos distintos. Sem backfill ou publicação tardia.

`sf-types-3.tag` recusa duas proveniências distintas, mesmo em resultados normalizados, preços ponderados e combinação booleana. Comparar preço comum com VWAP é **já permitido**: preço sem tag recebe a proveniência do outro operando; o booleano a preserva. Comparar VWAPs de fontes distintas ou indicadores normalizados de fontes distintas é recusado; duas condições independentes com fontes distintas também são conservadoramente recusadas por tag no and/or. Não há conversão shares/contracts/lots/ticks. Uma futura comparação explícita entre fontes e uma combinação booleana de proveniências múltiplas exigiriam contrato próprio com conjunto de origens e prova; não se removem tags ou relaxam unidades nesta entrega.

## Capacidade, perfis e desempenho

Os oito cenários completos estão em `tests/library_scenarios.py` e no JSON de custo. Fixture sintética: 600 M5, 3.000 M1, sessões de oito horas e sete sessões observadas, com fechamento parcial causal da última. EMA200 aquecida; D1 usa somente sessões fechadas. G usa cadeias independentes M5/M15/H1/D1 e comparação causal; não há resampling adicional implícito entre cadeias (a agregação da base M1 é a explícita já aprovada).

E/H atingem o limite de nós expandidos antes da deduplicação; isso é bloqueio de capacidade documentado, não caso funcional aprovado. Cenários permanecem íntegros. Não há perfil ampliado homologado, nem limites de produção elevados. O JSON apresenta os resultados observados e a separação de construção/auditoria/contexto/compilação/avaliação; memória é modelada a 512 bytes por entrada, nunca RSS. Passes reportados são contadores do kernel, não uma contagem de cada laço interno.

Mantidos 32 nós expandidos, 64 arestas, 16 kernels declarados, composição oito, profundidade 16, AST/grafo 128, 16 referências, 32 grupos, 64 buffers, 100.000 entradas e 2.000.000 unidades de trabalho. A admissão ocorre antes da poda e pode recusar um plano cuja execução deduplicada seria pequena. Uma proposta futura de perfis deve separar admissão/execução e requer decisão humana sobre teto absoluto, aborto por trabalho/memória e custo de validação; os dados atuais não justificam valores novos arbitrários.

Extremos/Donchian continuam O(np); janelas estatísticas e regressão mantêm scans centrados e estabilidade de 128 dígitos; SF_OLS calcula auxiliares não solicitados, direção/DI compartilham recorrência e trabalho interno. Não houve troca por deque, soma de quadrados instável ou especialização sem prova. As medições de passes/nós mostram ganho de planejamento, não provam que extremos sejam gargalo de produção. Propostas futuras: deque causal com offset idêntico, estatística incremental numericamente estável, kernels especializados após perfil, validação antecipada compartilhada e redução de cópias de aliases. Sem cache global ou entre estratégias.

## Requisitos para F.2: apenas preparação

| Indicador | Referência candidata, variantes e parâmetros | Semente, recorrência, igualdade e bloqueios | Buffers, histórico, dependências e causalidade |
|---|---|---|---|
| Parabolic SAR | Referência candidata [MetaQuotes CodeBase](https://www.mql5.com/en/code/43), a fixar por revisão/hash na F.2; step/max, variante Wilder/MetaQuotes explicitamente distinta | Fixar regime inicial, EP, AF inicial/incremento/teto, clamp por extremos anteriores, ordem reversão/atualização e empate. Recorrência SAR anterior + AF vezes distância a EP; detalhes iniciais ainda bloqueiam homologação | sar em price; regime booleano ou enum próprio; EP/AF auxiliares. Mínimo depende da semente adotada, não afirmar período genérico. OHLC fechado + estado causal desde origem; sem shift visual |
| HiLo Activator | Referência primária ainda não adotada; candidato Gann/Krausz de médias high/low, períodos e método explícitos; não presumir fórmula Profit | Fixar comparação do close com média anterior versus atual, modo inicial, carry em igualdade, reversão e janela; não inventar proprietário. Bloqueio: referência verificável/variante aprovada | linha ativa price e regime; médias high/low auxiliares. Mínimo p ou p+1 somente após escolher defasagem. OHLC fechado e eventual regime recorrente; sem deslocamento |
| Supertrend | Candidata [especificação TradingView](https://www.tradingview.com/support/solutions/43000634738-supertrend/); mediana e bandas ATR multiplicadas. Fixar variante ATR e versão própria | Referência mantém bandas anteriores conforme close anterior; direção inicial descendente até ATR; reversões usam desigualdades estritas, preservando regime na igualdade. Ainda fixar primeira banda válida e compatibilidade da semente ATR aprovada | linha, bandas finais price e direção; ATR/mediana, memória desde semente. Mínimo e primeira linha dependem dessa escolha; nenhuma implementação/homologação automática |
| Ichimoku | [Contrato MetaQuotes](https://www.mql5.com/en/docs/indicators/iichimoku): períodos tenkan/kijun/spanB e cinco buffers; janelas de extremos fechados, convenção 9/26/52 apenas candidata | Sem recorrência de direção; primeiro extremo exige janela completa. Empates não alteram midpoint. Fixar offset/inclusão e índices. Bloqueio temporal para apresentação/alinhamento deslocado | Tenkan/Kijun midpoint de high/low; SpanA média dos dois, SpanB midpoint da janela maior; close bruto para Chikou. Históricos individuais pTenkan, pKijun, max dos dois, pSpanB e 1, antes de deslocamentos. Dados disponíveis no cálculo t; plot não é observação futura conhecida. Encaminhar alinhamento à SF-O12.6 |

As fontes externas acima são referências candidatas consultadas em 04/12/2026, não homologação de plataforma nem autorização de F.2. Referência HiLo continua pendente. Nenhum dos quatro indicadores foi registrado.

## Preparação SF-O12.6 e Setup019

Cruzamentos universais, delta, Rising/Falling, ROC universal, ConsecutiveTrue/CountTrue/BarsSince/AllTrue/AnyTrue, toques, rompimentos, retestes, pivôs/fractais e seletores de horário/candles da sessão exigem contratos próprios. A infraestrutura oferece buffers tipados, requisitos de histórico, identidade, contexto e fronteiras de sessão; falta definir confirmação atrasada de pivôs, timestamp da informação, contagem de gaps, precisão em igualdade, domínios de seleção e custo de janelas booleanas. Não reutilizar `shift` visual como conhecimento futuro. Matriz Setup019 permanece byte a byte no trecho formal do roadmap; nenhuma cobertura operacional foi ampliada.

## Validação e entrega

Casos A–AJ são registrados individualmente na validação JSON: T é diagnóstico de recuperação, Z/AC são cenários bloqueados por limite, AD/AE são diagnósticos de limites/contagem e AJ é preparação documentada. Esses resultados não são implementações funcionais dos itens adiados. Testes adicionais cobrem K sem D, DI sem ADX, centro sem SD/ATR, R² sem bandas residuais, Force bruto sem média, compartilhamento através de encaminhamento e categorias adversariais. Rodada consolidada executa as mesmas 348 verificações anteriores e os testes novos, conferindo 201 hashes antes/depois. Evidências anteriores permanecem inalteradas.

Arquivos novos: fachada, inventário, plano, executor isolado; testes de aceitação, fixtures geradas em código, medição e validação; relatório e JSONs de inventário/custo/validação. Alterados somente `.gitignore` e roadmap entre arquivos anteriores. Revisão de diff e whitespace antecede commit específico e push à sf-o12-offline, sem merge; resultado final informa hash/sincronização para evitar referência circular. Zero subagentes, Rico, MCP MT5, compilação/backtest/paralelismo nativo, alteração GeraSet/Uni.mql5, CAS, ordens, risco, GUI, motor criativo ou MQL5.

Recomendação: submeter F.1 à avaliação humana antes de F.2. Após aprovação/autorização própria, fixar referências/variantes, sementes, igualdades e identidades dos quatro pendentes. Resolver a referência HiLo e manter Ichimoku temporal encaminhado. F.3 permanece separada, não iniciada.


## Resultados medidos e revis?o final

| Cen?rio | N?s declarados/expandidos | Passes anterior/novo | C?lulas anterior/novo | Trabalho anterior/novo | Resultado |
|---|---:|---:|---:|---:|---|
| A ? tend?ncia simples | 7/7 | 5/5 | 4200/4200 | 37217/37217 | dispon?vel |
| B ? tend?ncia/volatilidade | 8/14 | 8/8 | 10800/7200 | 287964/260076 | dispon?vel |
| C ? tend?ncia/volume | 10/16 | 9/9 | 9600/9600 | 338620/338620 | dispon?vel |
| D ? compress?o | 7/16 | 8/7 | 10800/6600 | 363181/283565 | dispon?vel |
| E ? fluxo estimado | 10/33 | ? | ? | ? | bloqueado: 33>32 n?s; tamb?m 21>16 kernels |
| F ? composi??o avan?ada | 7/8 | 3/3 | 7200/6000 | 321346/321346 | dispon?vel |
| G ? multitimeframe | 8/8 | 4/4 | 1712/1712 | 26884/26884 | dispon?vel |
| H ? reutiliza??o intensa | 18/39 | ? | ? | ? | bloqueado: 39>32 n?s; tamb?m 27>16 kernels |

E possui 42 arestas e H 54, abaixo de 64: arestas n?o s?o o primeiro gargalo. Os n?s efetivamente executados/compartilhados e aliases est?o separados no JSON. Para E/H n?o h? n?meros de execu??o: o diagn?stico de expans?o n?o ? autoriza??o para executar acima do teto. N?o foram avaliados limites posteriores ao bloqueio como se tivessem passado.

| Buffer individual | Passes anterior/novo | C?lulas anterior/novo | Pico modelado em bytes anterior/novo |
|---|---:|---:|---:|
| MACD main | 4/2 | 3600/3000 | 7320064/4315136 |
| Estoc?stico K | 4/2 | 3000/2400 | 4563968/3696640 |
| ADX_GENERIC DI | 7/5 | 7200/5400 | 7622144/6700544 |
| Bollinger middle | 3/1 | 4800/1800 | 7329792/3700736 |
| Keltner middle | 3/1 | 5400/1800 | 7543808/3727360 |
| Regress?o r2 | 3/1 | 6600/1800 | 8315904/5858304 |
| Force raw | 2/1 | 3000/2400 | 5222400/4915200 |

Tr?s amostras por cen?rio e microcaso; tempo local de compila??o, contexto e avalia??o est? no JSON. A medi??o usa os executores internos compilados para separar fases; hashing p?blico do envelope n?o entra na fase de execu??o. Constru??o da fixture, auditoria OHLC, constru??o de fonte com auditoria, montagem do calend?rio e constru??o/auditoria do sidecar s?o reportadas separadamente, com sobreposi??o expl?cita. N?o somar fases sobrepostas. Igualdade de resultados/tipos entre executores foi verificada quando ambos estavam dispon?veis.

Primeira rodada consolidada: 396 verifica??es aprovadas (348 anteriores + 48 novas), 201/201 hashes hist?ricos antes/depois. A revis?o posterior identificou subestima??o est?tica quando kernels equivalentes pedem buffers distintos: o executor j? unia os pedidos, mas o estimador precisava fazer a mesma uni?o para work/scratch. Corre??o restrita ao estimador e teste adversarial integrado novo; 49 testes direcionados aprovados. Uma segunda rodada consolidada foi justificada por essa corre??o, com resultado final em `SF_O12_5F_1_VALIDATION.json`; a contagem distinta esperada ? 397, sem somar reexecu??es. Planos est?ticos foram atualizados, mantendo as amostras de execu??o inalteradas porque o executor/kernels n?o mudaram.

A aceita??o A?AJ distingue 30 casos funcionais, T/AD/AE como diagn?sticos, Z/AC como bloqueios de capacidade e AJ como prepara??o documentada. Um teste de rejei??o do limite passar n?o aprova o cen?rio financeiro nem implementa um perfil maior. Recupera??o e compara??es entre fontes diferentes continuam adiadas. Nenhum caso adiado ? contado como funcionalidade nova aprovada.


Resultado da rodada final ap?s a corre??o: **397 testes distintos aprovados**, sendo **348 anteriores + 49 novos**, zero falhas/erros/pulos, em **28,248 s**. Integridade hist?rica antes/depois: **201/201**. N?o houve altera??o de implementa??o ou testes ap?s essa rodada; somente registro deste resultado e atualiza??o do hash do relat?rio na evid?ncia final.

Reprodu??o: `python -m unittest discover -s tests -p test_indicator_library.py` para a su?te dirigida; `python tests/validate_library.py` para a consolidada; `python tests/measure_library.py` para tr?s amostras sint?ticas por caso (tempos locais variam). Exporta??o do invent?rio: serializar `indicator_library.registry()` em JSON e comparar ? evid?ncia versionada. `library_plan.describe(envelope, observations)` fornece diagn?stico est?tico sem executar uma estrat?gia.

```python
from strategy_factory import indicator_library as library
from strategy_factory.library_plan import describe

envelope = library.request(document_v9)  # ado??o expl?cita
plan = library.compile_graph(envelope)
bounds = describe(envelope, observations=600)
result = library.evaluate(envelope, dataset, decision, opt_in=True)
```

Arquivos criados: `strategy_factory/indicator_library.py`, `strategy_factory/library_inventory.py`, `strategy_factory/library_plan.py`, `strategy_factory/library_executor.py`, `tests/test_indicator_library.py`, `tests/library_scenarios.py`, `tests/measure_library.py`, `tests/validate_library.py`, `docs/SF_O12_5F_1_ARCHITECTURE.md`, `docs/SF_O12_5F_1_INVENTORY.json`, `docs/SF_O12_5F_1_COST.json`, `docs/SF_O12_5F_1_VALIDATION.json`. Arquivos modificados: `.gitignore` e `docs/SF_SUCCESSOR_PLAN.md`, ambos aditivamente.
