# SF-O12.5E — Fontes de volume e composição causal

Data: 03/12/2026. Base aprovada `9203f7ec1c0e4310469121bf0111c02e981c789a`, branch `sf-o12-offline`. SF-O12.5D aprovada pelo responsável no âmbito offline. Estado inicial: árvore limpa e sincronizada após fetch, 286 verificações registradas, 41 componentes públicos e 18 auxiliares privados. Os 201 arquivos históricos e hashes de fontes/evidências anteriores são conferidos pela aceitação e antes/depois da rodada consolidada. Nenhuma divergência relevante encontrada.

Entrega exclusivamente offline para avaliação humana. Não há estratégia individual ou cobertura operacional integral de setup. SF-O12.5F não iniciada.

## Diagnóstico obrigatório das fontes

| Informação | Suporte anterior encontrado | Decisão nesta etapa |
|---|---|---|
| Tick volume | `history_audit.py` valida tick_volume inteiro não negativo, relata zeros e soma na agregação M1/M5. CSV/JSON pode conter o campo | Novo contrato explícito tick_count/ticks; não é quantidade negociada nem número de negócios |
| Real volume / quantidade negociada | Campo legado `volume` é auditado e agregado; o relatório usa o rótulo zero_real_volume, mas não comprova unidade, provedor ou disponibilidade | Natureza traded_quantity e unidade shares/contracts/lots somente mediante metadados explícitos; zero de campo legado não comprova suporte |
| Volume financeiro | Não há contrato suficiente de moeda, unidade de preço e convenção do instrumento | Unsupported neste contrato; produto price×quantity é grandeza formal, não valor financeiro observado |
| Número de negócios | Não há fonte causal preservada com essa semântica | Não suportado; trade_count não é tick_count |
| Agressão compradora/vendedora | Não há fonte comprovada | Não suportada; sem delta/CVD sintético ou inferência de agressão por indicadores |
| Disponibilidade histórica | CausalDataset.Bar e CalendarDataset usados pelo executor preservam **apenas OHLC**, descartando os campos de volume após auditoria | Sidecar opt-in sobre o dataset de preços auditado, com registros próprios por candle-base |
| Proveniência | Manifestos de datasets aprovados fornecem origem/hash, mas não qualificam automaticamente cada campo de volume | Novo manifesto por fonte e prova causal que incorpora seu histórico |

Nenhuma regra geral foi inferida sobre B3 ou Forex. A disponibilidade depende da fonte, instrumento, provedor, dataset, unidade e estado efetivamente declarados. As evidências são **fixtures sintéticas** PETR4; não certificam volume real de mercado. Não houve consulta nativa.

## Contratos, arquitetura e preservação

Contratos novos e opt-in: **sf-volume-source-1**, **sf-volume-dataset-1**, **sf-types-3**, **sf-expression-9**, **sf-indicators-6**, política **strict_volume_snapshot** e provas **sf-volume-snapshot-1**. Mantidos sf-expression-1–8, sf-indicators-1–5, sf-types-1/2, sf-calendar-1, datasets anteriores, g1, templates MQL5, CAS e evidências. Não há migração automática.

Criados cinco módulos:

- `research/volume_dataset.py`: manifesto, auditoria, loader com hash, sidecar imutável e contexto/provas de volume.
- `volume_types.py`: papéis dimensionais de volume e proveniência imutável por fonte.
- `volume_graph.py`: extensão isolada do DAG v8, novas fontes e propagação dimensional.
- `expressions_v9.py`: executor isolado, agregação causal, prefixos de volume, origem e grupos de sessão para acumulados específicos.
- `research/volume_indicators.py`: oito componentes públicos e oito kernels auxiliares novos.

Registro final: **49 componentes públicos e 26 auxiliares privados**. As funções matemáticas anteriores de médias, SUM/CUMSUM, dispersão e OLS continuam delegadas sem modificação. O novo código adapta sua tipagem, preservando a natureza/unidade do volume. O encaminhamento independente `buffer_alias` da D é reutilizado. Nenhum operador temporal genérico da O12.6 foi criado.

Arquivos adicionais criados: `tests/test_volume_indicators.py`, `tests/measure_volume.py`, `tests/validate_volume.py`, fixture `tests/fixtures/research/volume_v1.json`, exemplos `config/generator/volume_v9_examples.json`, este relatório, custo e validação JSON. Alterados apenas `.gitignore` (inclusão explícita), `.gitattributes` (LF somente para a fixture nova) e roadmap aditivo entre os arquivos existentes. Não foram modificados os módulos, fixtures ou evidências aprovados anteriormente.

## Fonte de volume e estados de disponibilidade

Um nó público `volume_source` tem campos exatos kind, instrument, timeframe e source. Timeframe do nó é o contexto de agregação fechado; o manifesto identifica o timeframe-base M1/M5 e deve coincidir com a base do dataset de preços.

Manifesto `source`: version, id, instrument, timeframe, provider, nature, unit, origin, availability, coverage_from, coverage_until, dataset_id, revision, aggregation e support. Identidade inclui **todos** os campos normalizados. Textos de proveniência são limitados e timestamps exigem timezone, normalizado a UTC. Cobertura é explícita, início inclusivo/fim exclusivo. Método aggregation=sum; availability=synthetic_nominal_close_states. Support é supported/unsupported e não é deduzido de valores numéricos.

Naturezas suportadas: tick_count com unit=ticks e traded_quantity com unit=shares/contracts/lots. Financial_value/currency_units, trade_count/trades e aggression_buy/aggression_sell podem ser declaradas apenas como unsupported, sem observações. Não há conversão entre unidades, fontes ou naturezas. Os ticks de **contagem de eventos** são distintos do tipo legado ticks de distância de preço.

Package de volume tem version=sf-volume-dataset-1, classification=synthetic_only e sources contendo metadata/rows. Cada registro possui time, state e value. Time é abertura do candle-base, ordenado, único, alinhado, dentro da cobertura e associado a um candle OHLC auditado. Fontes são limitadas a oito; registros totais a 100.000; o loader lê no máximo 32 MiB e verifica SHA-256 antes da interpretação. Manifestos e registros são copiados para mapas somente leitura; nenhum volume é extraído automaticamente dos campos legados.

| Estado | Valor permitido | Resultado |
|---|---|---|
| observed | número finito ≥0; tick_count também inteiro | Zero é uma observação válida explícita |
| missing, ou registro ausente | null | volume_missing |
| pending | null | volume_not_yet_available |
| invalid | null | volume_invalid |
| support=unsupported | nenhuma linha observada | volume_not_supported |
| manifesto não encontrado/exatamente diferente | sem fallback | volume_source_mismatch |
| fora da cobertura declarada | sem preenchimento | volume_outside_coverage |

Valor bruto negativo, bool, NaN, infinito, tick fracionário, duplicata e linha órfã são recusados na auditoria. Invalid identifica um registro explicitamente inutilizável; não permite inserir número inválido na sequência de cálculo. Ausência de real quantity nunca vira tick volume.

A política atual é **sintética de publicação no fechamento nominal**, em conformidade com a infraestrutura aprovada. Observed fica disponível no fechamento do candle-base; pending não contém valor aproveitável e permanece pendente naquela revisão do dataset. Não se implementou publicação atrasada com backfill/reprocessamento, correção intrarrevisão ou timestamps de negócios. Essa futura integração requer contrato temporal/dados próprio. O estado pending não é preenchido por zero nem automaticamente recuperado em uma cadeia recursiva.

Fixture versionada: 400 registros M1 de tick_count e 400 de traded_quantity sobre os 80 candles M5 da receita de preços não monotônica da C. SHA-256 bruto LF **137d985a29bbbaf900c681afbf7b64f99c9af8fcd99003fed3e4ba8194a06acd**. A identidade lógica do dataset/revisão não é o hash do arquivo inteiro: a auditoria registra esse conteúdo, enquanto a prova de decisão usa somente prefixo causal, permitindo invariância diante de futuro válido. O loader com hash evita alteração silenciosa da fixture aprovada.

## Tipagem dimensional sf-types-3

ValueType acrescenta VolumeUnit(nature, unit, provenance), sendo provenance o hash do manifesto normalizado. Instrumento permanece explícito. A natureza acompanha inclusive resultados adimensionais e preços ponderados. Duas naturezas/unidades/proveniências distintas não podem ser somadas, comparadas ou compostas implicitamente. Preço comum pode ser comparado a VWAP de uma fonte explícita; duas VWAP de fontes incompatíveis não são implicitamente fundidas.

| Papel | Semântica |
|---|---|
| volume | Quantidade bruta não negativa; médias de pesos positivos preservam o papel |
| signed_volume | Quantidade assinada derivada, como incremento OBV e Money Flow Volume |
| volume_sum | Soma/acumulado não negativo |
| signed_volume_sum | Soma/acumulado assinado, OBV, A/D e Chaikin Oscillator |
| volume_squared | Variância/SSE de quantidades de volume, unidade volume² |
| volume_per_bar | Inclinação OLS por observação, incluindo OBV |
| price_volume / price_volume_sum | Produto preço×volume e soma desse produto; não é moeda homologada |
| distance_volume / distance_volume_sum | Produto distância×volume, assinado, e sua soma; Force Index |
| scalar com proveniência | RVOL, MFI, CMF, Z-Score, razão de quantidades compatíveis |
| price com proveniência | VWAP aproximada por candles |

SMA/EMA/WMA/SMMA preservam papel e natureza; SUM/CUMSUM promovem para o papel de soma; STDDEV(volume/signed_volume/acumulados) retorna magnitude volume; VAR retorna volume_squared; ZScore retorna scalar; SLOPE retorna volume_per_bar. OLS sobre volume conserva proveniência; fitted/intercept são assinados, pois um ajuste não garante valor positivo. Dispersão/inclinação de produtos preço×volume ou distância×volume não foi generalizada para novos papéis quadráticos nesta etapa.

Multiplicação/divisão de volume bruto por scalar retorna papel assinado conservador, pois o fator pode ser negativo. Produto price×volume é price_volume; distance×volume é distance_volume. Razão de somas price_volume_sum/volume_sum retorna price. Não há cast para moeda, conversão de lotes/contratos/ações ou cancelamento entre naturezas diferentes.

Constantes e parâmetros dimensionais novos precisam de campo volume com manifesto explícito e instrumento compatível; exemplo de zero para comparação de slope: type=volume_per_bar, instrument=PETR4, value=0 e volume=manifesto. Literais volume/volume_sum/volume_squared negativos são recusados; papéis assinados admitem negativos. Os parâmetros e constantes anteriores conservam seus campos e regras. Enums exploráveis não foram acrescentados.

## Agregação, calendário e provas

Agregação por soma dos registros-base de **todos** os intervalos esperados do candle-alvo, sem duplicação. Exige cobertura completa e OHLC correspondente completo. Não agrega fontes diferentes, não pula candles ausentes e não usa zero para preencher. Pausas programadas não criam registros artificiais. Um gap legítimo entre sessões não é falha de coleta; o estado recursivo continua, exceto o reinício de VWAP expressamente solicitado pela sessão.

Somente candles fechados, mesmo instrumento/timeframe na composição. Comparações de cadeias independentes de timeframes diferentes permanecem disponíveis. Source resolution menor do que a base é recusada pela infraestrutura existente. Cada leitura de volume-base, plano, kernel, prova e encaminhamento é contabilizado.

VolumeContext reutiliza SeriesContext e incorpora os estados/valores de cada fonte de volume usada ao prefixo de hash OHLC, somente até a decisão. Assim mudanças anteriores de volume alteram a prova mesmo se o resultado final coincidir. Manifestos usados aparecem em `snapshot.volume_sources`; fórmulas, política de proxy e dependências também integram as identidades canônicas. Fontes não usadas não contaminam o prefixo. Dados futuros válidos não alteram valor, trabalho, provas ou snapshot da decisão passada. A auditoria do dataset completo continua podendo rejeitar futuro inválido.

## Indicadores, fórmulas, sementes e histórico

Todo indicador público novo exige **volume_policy** literal: real_quantity para traded_quantity ou tick_proxy para tick_count. Política incompatível com a fonte é erro de documento. Não existe default que transforme ticks em real volume. A identidade, o tipo, a fórmula parametrizada e as provas identificam o proxy. Todos os cálculos são aproximados por candles; nenhum desses indicadores observa agressão.

Períodos são inteiros de 1–500, literais ou referências a parâmetros integer. Fast é 1–500, Slow 2–500, exigindo max(fast_domain)<min(slow_domain). Métodos fechados SMA/EMA/WMA/SMMA e escolhas reference/mode/policy são literais, sem callbacks, eval, funções livres ou categorias evolutivas. Domínios completos, incluindo valores não atribuídos, são validados. Origens são timestamps explícitos com timezone, normalizados a UTC e alinhados à abertura de candle esperado. Campos desconhecidos são recusados.

Mínimos abaixo são locais mais requisitos dos ancestrais; uma origem antiga ou início de sessão exige cobertura de todo o intervalo correspondente. Warmup não implica convergência, que permanece null.

| Indicador / variante | Fórmula e buffers | Histórico/semântica |
|---|---|---|
| OBV / obv-origin-delta-sign-1 | Incremento d_t=V_t se C_t>Cprev, −V_t se C_t<Cprev, zero no empate. main=CUMSUM(d,origin) | Exige close anterior: mínimo estrutural2. Semente zero imediatamente antes da origem, não publicada; primeiro output na origem inclui d_t. Origem sem close anterior disponível permanece indisponível |
| VWAP / candle-vwap-explicit-reset-1 | main=SUM(P×V)/SUM(V); P é input price explícito, como Close/Typical/Weighted | mode=session/origin/rolling, com campos origin e period explicitamente null quando não aplicáveis. Saída price, denominador0 indefinido |
| RVOL / window-relative-volume-1 | main=V_t/M(V,p,method) | reference=including ou excluding; excluding usa média até o candle anterior por series_ref shift2. Mínimo p ou p+1. Escala razão1, não percentual. Mesmo horário de sessões anteriores adiado |
| MFI / typical-price-classified-flow-1 | TP=(H+L+C)/3; F=TP×V. Fluxo positivo se TP sobe, negativo se cai, empate ignora ambos; main=100 ΣF+/(ΣF++ΣF−) na janela p | Mínimo p+1. Só fluxo positivo→100; só negativo→0; ambos0→Undefined(no_classified_money_flow), sem neutralidade inventada |
| ACCUMULATION_DISTRIBUTION / ad-origin-range-undefined-1 | MFM=((C−L)−(H−C))/(H−L); MFV=MFM×V; main=CUMSUM(MFV,origin) | Mínimo local1 mais origem; zero antes da origem não publicado. H=L→Undefined(zero_money_flow_range), inclusive quando V=0 |
| CMF / chaikin-window-flow-ratio-1 | main=SUM(MFV,p)/SUM(V,p) | Mínimo p, escala razão; amplitude0 segue a mesma política MFV; denominador0 indefinido |
| FORCE_INDEX / force-distance-volume-smoothed-1 | raw=(C_t−Cprev)×V_t; main=M(raw,p,method) | raw mínimo2; main p+1. p=1 é a variante bruta sem suavização efetiva. Zero observado de volume produz Force0, mas ausência de fechamento anterior não vira zero |
| CHAIKIN_OSCILLATOR / chaikin-origin-ema-difference-1 | main=EMA(A/D,fast)−EMA(A/D,slow), mesma origem e MFV da A/D | Mínimo estrutural slow e cobertura desde a origem, fast<slow em todo o domínio; saída signed_volume_sum |

Todos expõem main; Force também raw, com histórico independente. Componentes internos, acumulados e médias são contabilizados como nós reais. Uma divisão indefinida em VWAP/RVOL/MFI/CMF não invalida os volumes/acumulados válidos que a alimentam. As razões podem ficar disponíveis em observações posteriores quando os denominadores conhecidos deixam de ser zero, sem preencher valores anteriores; uma **suavização descendente** que já recebeu Missing segue a política conservadora de bloqueio.

### Origens, continuidade e sessão

OBV/A/D e Chaikin exigem origem explícita; não dependem da quantidade arbitrária de histórico carregado. CUMSUM aprovado é reutilizado numericamente, com as regras dimensionais novas. Uma origem futura gera origin_not_reached, sem consulta ao futuro. Na v9, esse estado **antes de iniciar a cadeia** faz parte dos estados de aquecimento: permite que EMA(OBV) inicie quando a origem chegar. Não reinicia uma cadeia que já começou e falhou. v1–v8 permanecem inalteradas.

Lacunas reais, volume ausente/invalid/pending e dependência matematicamente indefinida após início suspendem sem reset automático, inclusive ao atravessar sessão. Essa política conservadora também pode manter uma janela móvel indisponível após um defeito anterior, em vez de tentar recuperação quando ele sair da janela. Reprocessamento/recuperação continua fora do escopo.

VWAP mode=origin reutiliza dois CUMSUM com a mesma origem. Mode=rolling reutiliza dois SUM com período explícito. Mode=session usa SF_SESSION_SUM incremental, com grupos fornecidos **pelo calendário existente**, não por relógio paralelo. Semente de cada soma zero antes da primeira observação da sessão; primeira razão só existe quando soma de volume é positiva. Não publica preço zero para denominador zero.

Session exige sessão completa desde seu início, mesmo com pausa programada ou passagem da meia-noite. Uma cobertura iniciada no meio da sessão não autoriza acumulação parcial; uma sessão posterior coberta desde o início pode ser válida quando a ausência anterior é apenas falta de cobertura pré-origem, sem falha real na fonte. Slot que atravessa múltiplas sessões e não cabe em uma sessão única gera session_context_unavailable; não se presume um reinício diário. Reinício explícito de sessão não recupera uma fonte bloqueada por lacuna real.

VWAP por candles **não equivale a VWAP por negócios individuais**. Close/Typical/Weighted são aproximações explícitas; price×volume não é fluxo financeiro efetivamente observado. Tick_proxy é aproximação por contagem de ticks, não substituto silencioso de quantidade real. OBV/MFI/A/D/CMF/Chaikin também não são agressão observada.

## DAG e reutilização

- OBV compartilha o incremento e o CUMSUM; SMA20, EMA9 e EMA50 usam a mesma série OBV.
- A/D, CMF e Chaikin compartilham SF_MONEY_FLOW; A/D/Chaikin compartilham o mesmo acumulado quando a origem coincide.
- VWAP compartilha o produto e os acumulados com expressões explícitas equivalentes. Numerador e denominador permanecem tipados e independentes.
- RVOL compartilha a média com a média explícita da mesma fonte/período/método.
- Force bruto e suavizado compartilham um SF_FORCE; métodos são os kernels anteriores. Encaminhamentos públicos semanticamente equivalentes nem sempre são eliminados na canonicalização; não se promete deduplicação através de qualquer view arbitrária.
- MFI expõe fluxos positivo/negativo em buffers e duas somas móveis. TP/produto/classificação são transformações locais O(n) no auxiliar; não há soma ou recorrência escondida. Não se afirma compartilhamento do produto classificado com qualquer VWAP de fonte de preço diferente.

Todas as identidades incluem fonte/natureza/unidade/provedor/origem/dataset/revisão, fórmula, parâmetros, fonte de preço, reset, calendário e contexto. Tipos conservam o vínculo com a fonte, inclusive após normalização. Cache somente local à avaliação; sem alteração do CAS.

## Limites, precisão e medições

Preservados 32 nós expandidos, 64 arestas, 16 indicadores computacionais, oito níveis de composição, profundidade efetiva16, 128 nós conjuntos AST/grafo, 16 referências, 32 grupos lógicos, 64 buffers solicitados únicos, 100.000 entradas modeladas de memória a512 bytes/entrada e2.000.000 unidades de trabalho, redutíveis pelo chamador. Histórico mantém janela256/offset10000, dois níveis e expansão4096. Declarações expandidas consomem tetos mesmo quando são aliases deduplicados. Revisão geral dos limites permanece na F.

Novos auxiliares custam n(80+16×buffers solicitados), além de fontes, produtos, janelas, médias, somas e provas. Soma/acumulação é incremental; session grouping é fornecido e cobrado por slot. Cada registro-base lido/agregado e incorporado ao hash é cobrado. Scratch reserva staging, outputs e grupos de sessão. Métodos e custos anteriores são preservados; encaminhamentos consomem células/trabalho. O armazenamento estático do dataset/auditoria não é RSS da avaliação.

Agregação e novos kernels usam Decimal128/HALF_EVEN, publicando Decimal34; médias/somas/estatísticas e aritmética reutilizadas mantêm as precisões aprovadas. O contexto da API é fixado sem alterar o do chamador. Entradas/resultados não finitos, magnitude acima de1e30 e limites anteriores de transporte decimal são recusados. Não há epsilon, clamp ou conversão para float no volume novo. VAR pode ultrapassar o teto de magnitude mesmo quando a fonte é válida; não se aumenta o teto para acomodar quadrados.

Medição reproduzível: **`python tests/measure_volume.py`**, três amostras de compile+evaluate por cenário, 80 candles M5/400 observações M1 por fonte usada. Auditoria/construção do dataset ficam fora do tempo medido. Resultados em [SF_O12_5E_COST.json](SF_O12_5E_COST.json).

| Cenário | Nós públicos/expandidos/executados | Células | Trabalho | Reuso | Passes relevantes |
|---|---|---:|---:|---:|---|
| OBV | 3/5/5 |400|11.978|0|1 incremento,1 CUMSUM |
| OBV+EMA9+EMA50+SMA20 |6/8/8|640|15.700|0|Mesmo incremento/acumulado;2 EMA,1 SMA |
| A/D+CMF+Chaikin |5/16/13|1.040|23.787|3|1 MFV,1 CUMSUM,2 SUM,2 EMA |
| VWAP+produto/acumulados explícitos |6/10/7|560|14.411|3|2 CUMSUM totais,1 razão |
| RVOL+média explícita |3/5/4|320|10.184|1|1 SMA total |

Medianas locais aproximadas60,4/73,6/102,8/82,0/60,6 ms; memória temporária estimada696.320/819.200/942.080/983.040/491.520 bytes. Amostras pequenas de Python; não são desempenho nativo, garantia de tempo real, RSS ou resultado financeiro. Snapshot diferencia buffers de passes efetivos de kernel.

## Aceitação A–AS e reprodução

Referências independentes usam Fraction para recorrências, médias, somas, produtos, OLS e razões; raízes são calculadas em Decimal de alta precisão. Oráculos não chamam os kernels novos. Séries não monotônicas, empates, zero observado, estados ausentes, volumes grandes/pequenos e derivados assinados são exercitados. Causalidade é comparada com prefixo50 versus dataset80 mantendo o mesmo manifesto lógico. Os hashes históricos/contratos são confrontados com as evidências anteriores.

| Casos | Evidências |
|---|---|
| A–H | Tick e quantidade real explícitos; sem fallback; zero/missing/pending/invalid; negativo recusado; soma M1→M5/M15; agregação incompleta; proveniência/unidade |
| I–K | SMA/EMA/WMA/SMMA, SUM/VAR/STDDEV/ZScore com natureza preservada |
| L–Q | OBV não monotônico/empate/origem; OBV>EMA50, SLOPE/zero dimensional, Highest10 e delta por referências existentes |
| R–V | VWAP por sessão/reset/origem; denominador0; identidade e referência distintas do proxy por ticks |
| W–Z | RVOL incluindo/excluindo referência e denominador0; MFI racional, só fluxo positivo/negativo, ambos0 e empate |
| AA–AG | A/D e amplitude0; CMF; Force bruto e quatro suavizações; Chaikin com períodos independentes; compartilhamento MFV/A/D |
| AH–AN | Tipos assinados/produtos; mistura tick/real/unidades recusada; histórico insuficiente; continuidade; sessão noturna; lacuna suspensa; futuro invariável |
| AO–AS | Identidades/atribuições, reuso de média, limites, estabilidade com escalas1e20/1e−20, preservação de contratos e201 arquivos |

São45 casos obrigatórios, individualmente identificados por `test_A_...` até `test_AS_...`, mais17 testes adicionais: fixture/hash/opt-in, suporte não disponível, duplicatas/não finitos, OBV/SMA20/EMA9, disponibilidade independente de Force, VWAP rolling/Typical, prefixo de sessão/alinhamento, domínios completos, provas ancestrais válidas, registro/privados, hash de histórico de volume, Force zero/fechamento anterior, ZScore/multitimeframe, pausa programada, literais dimensionais/escala assinada, provedor/linhas órfãs e exemplos JSON.

Exemplos executáveis em [volume_v9_examples.json](../config/generator/volume_v9_examples.json), referenciando a fixture por hash. Rodada consolidada: **`python tests/validate_volume.py`**, somente as mesmas286 regressões anteriores e62 testes novos; gera [SF_O12_5E_VALIDATION.json](SF_O12_5E_VALIDATION.json), com A–AS, contagens, resultados e hashes LF. Testes dirigidos não aumentam a contagem distinta. Não repetir rodada extensa sem alteração ou falha que a justifique. Funcionalidades adiadas não são contadas como aprovadas.

Resultado final observado: **348 testes distintos aprovados (286 anteriores +62 novos), zero falhas, zero erros e zero pulos**, em aproximadamente24,11 segundos. Todos os45 casos A–AS passaram. Integridade antes/depois: **201/201 arquivos históricos intactos**. Após essa rodada, não houve alteração de implementação/testes; somente registro do resultado, revisão de hashes e ajuste da inclusão Git da fixture nova.

## Capacidades, adiamentos e próxima etapa

Demonstrados OBV>EMA50, OBV>SMA20, EMA9(OBV), Highest10(OBV), OBV atual−anterior, SLOPE10(OBV), comparação com zero dimensional e entre médias; RVOL de janela; VWAP session/origin/rolling e proxy explícito; MFI/A/D/CMF/Force/Chaikin. São capacidades para os setups levantados, não estratégias completas. A matriz formal Setup019 é preservada integralmente.

Pendências: RVOL de horário equivalente na O12.6; volume em formação na etapa temporal correspondente; homologação de fontes reais na etapa nativa apropriada; equivalência MQL5 na O12.11; agressão condicionada a fonte específica e contrato próprio. Sem agressão sintética, footprint, book, Times & Trades ou Volume Profile de distribuição intrabar não observada. Publicação atrasada/correções exigem contrato adicional; não estão homologadas pelo estado pending desta fixture.

Preservadas na F: SAR, HiLo, Supertrend, Ichimoku com contrato temporal, disponibilidade independente, planejamento sob demanda, categorias evolutivas, limites de estratégias compostas e consolidação do registro. Nenhuma dessas funcionalidades foi antecipada nesta entrega. Não há bloqueio dimensional para Chaikin nesta extensão: o acumulado assinado e suas EMA possuem o mesmo papel/natureza, e sua diferença permanece assinada.

Limitações e riscos: sem certificação de disponibilidade real por mercado; unidades dependem do manifesto sintético declarado; política conservadora de bloqueio pode exigir revisão futura; os limites podem impedir composições grandes; produtos não são moeda homologada; não existe publicação tardia/backfill nesta versão. Estado interno de um acumulado por sessão não é estado de posição financeira. Sem migração, cache global/persistente ou revisão dos kernels aprovados.

Zero subagentes, MT5 MCP, Rico, compilação/backtest/paralelismo nativo, GeraSet/Uni.mql5, merge ou alteração de branch protegida. Zero ordens, risco, memória operacional, cruzamentos universais, Rising/Falling, seleção temporal discreta, padrões gráficos, motor criativo, GUI, MQL5 novo ou Renko/boxes.

Após validação: revisar diff/whitespace/hashes, criar commit específico e push em sf-o12-offline. Hash do commit, confirmação remota e Git final são informados na entrega para evitar referência circular no próprio commit.

**Recomendação para SF-O12.5F, sujeita à avaliação humana de E:** consolidar o inventário e contratos de fontes/tipos/fórmulas; revisar propagação e planejamento de buffers antes de cogitar elevar limites; avaliar categorias evolutivas por contrato fechado; fixar especificações e vetores de SAR/HiLo/Supertrend/Ichimoku antes da implementação. Separar claramente a consolidação offline da homologação nativa das fontes de volume e da equivalência MQL5. Não iniciar F automaticamente.
