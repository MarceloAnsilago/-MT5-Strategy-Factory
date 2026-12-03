# SF-O12.5D — Volatilidade, bandas e canais offline

Data: 03/12/2026. Base aprovada `46c4d79597b894cb7e44a44fe4e146bcf5f3e3a3`, branch `sf-o12-offline`. SF-O12.5C aprovada offline pelo responsável. Estado inicial conferido por fetch: Git limpo, HEAD igual ao remoto, 240 verificações anteriores registradas, 32 componentes públicos, dez kernels privados e 201 arquivos históricos protegidos com hashes brutos intactos. Conferidos também os nove hashes LF de fontes/evidências da C. Nenhuma divergência relevante encontrada.

Esta entrega encerra exclusivamente D para avaliação humana. Não implementa estratégias, ordens, estados operacionais ou gerenciamento. SF-O12.5E não iniciada.

## Arquitetura e arquivos

Contratos novos, explicitamente opt-in: **sf-expression-8**, **sf-indicators-5**, política **strict_volatility_snapshot** e provas **sf-volatility-snapshot-1**. Permanecem **sf-types-2** e **sf-calendar-1**, sem novos tipos, casts ou política temporal. Versões expression-1–7, indicators-1–4, types-1/2, calendário, g1, templates MQL5, CAS e evidências anteriores não foram modificados. Nenhuma migração automática.

Módulos criados:

- `strategy_factory/volatility_graph.py`: extensão isolada do compilador v7, com receitas expandidas e validação de entradas públicas múltiplas ordenadas para Donchian/Keltner.
- `strategy_factory/expressions_v8.py`: executor isolado do v7, com encaminhamento privado de buffers e provas específicas das suas dependências.
- `strategy_factory/research/volatility_indicators.py`: nove novos componentes públicos e oito auxiliares privados; registro final **41 públicos + 18 privados**, incluindo os dez auxiliares anteriores.

Outros criados: `tests/test_volatility_indicators.py`, `tests/measure_volatility.py`, `tests/validate_volatility.py`, `config/generator/volatility_v8_examples.json`, este relatório, `docs/SF_O12_5D_COST.json` e `docs/SF_O12_5D_VALIDATION.json`. Apenas `.gitignore` e `docs/SF_SUCCESSOR_PLAN.md` são alterados entre os arquivos existentes. Inclusões explícitas no Git; sem refatoração dos módulos aprovados.

Bollinger e seus derivados expõem os mesmos nós internos de média, STDDEV e bandas. Keltner expõe média e ATR. Donchian usa os reducers históricos existentes, com dois inputs numéricos de preço. O canal de regressão expõe OLS, soma dos quadrados dos resíduos, sua dispersão e as bandas. Volatilidade histórica expõe retornos e STDDEV. True Range reutiliza o buffer `tr` de SF_DIRECTION. Não há cache global/persistente, callback, eval ou código arbitrário; registro e métodos são fechados.

### Disponibilidade: encaminhamento por buffer

O novo nó **privado** `buffer_alias` contém somente um mapa de buffers para referências já existentes; não aceita expressão, atraso, seleção temporal ou estado. O compilador verifica contexto, tipo, identidade e dependência de cada saída. O executor copia o buffer de origem por slot; não executa um join matemático nem unifica as ausências das saídas. As cópias consomem nós, células e trabalho. Isso usa a infraestrutura de metadados Buffer já existente; não altera a política dos joins da C ou qualquer contrato anterior.

Bollinger/Keltner têm um núcleo de bandas cujas quatro saídas dependem de média e dispersão/ATR; adotam o histórico comum desses dois componentes. %B é outro nó dependente de fonte e bandas inferior/superior. Bandwidth é outro nó dependente de centro e largura. Uma divisão indefinida nesses derivados **não invalida o núcleo**. Em série constante, bandas e width=0 são válidos, %B é indefinido. No Bandwidth, width continua disponível quando o centro não é positivo; ratio/normalized ficam indefinidos. No canal de regressão constante, middle/upper/lower/width/slope são válidos e r2 é indefinido. Provas de encaminhamento listam somente o buffer ancestral correspondente.

Não foi necessário um novo contrato temporal nem uma revisão arquitetural ampla de disponibilidade. A revisão geral de buffers e planejamento sob demanda permanece na O12.5F. O planejamento atual pode solicitar buffers ancestrais adicionais ao encaminhamento; essa alocação conservadora é contada e não mistura seus valores de indisponibilidade.

## Parâmetros, fontes e variantes

Documento conserva os campos exatos da v7, trocando versões/política. Input é `{node, buffer}`. Donchian recebe dois inputs ordenados, máximas e mínimas, ambos price no mesmo instrumento/timeframe. Keltner recebe fonte price e OHLC real. True Range recebe OHLC real. Demais indicadores novos recebem uma fonte numérica explícita; restrições abaixo se aplicam. Fontes são nós, não strings interpretadas como funções.

Todos os parâmetros são obrigatórios. Períodos/offsets/ddof são inteiros literais ou `{parameter: nome}` sobre parâmetros integer anteriores. Bool/float/string não viram índices. Multiplicadores aceitam decimais literais (incluindo float finito convertido por sua representação decimal) ou parâmetros scalar/integer. O valor e **todo o domínio** são validados. Não são aceitos percent, pontos, ticks ou tipos instrumentais como multiplicadores escalares.

| Parâmetro | Domínio desta extensão |
|---|---|
| period Bollinger/HV/OLS | 2–500 |
| period Donchian | 1–256, mantendo o limite dos reducers históricos |
| mean_period Keltner, period Envelopes | 1–500 |
| atr_period Keltner | 2–500, domínio legado do ATR |
| offset Donchian | 0–10000 candles esperados fechados |
| multiplier | decimal em [0,100], limite fechado conservador; zero gera bandas coincidentes |
| deviation Envelopes | decimal em [0,99], em pontos percentuais explícitos; aceita parâmetro percent ou scalar/integer |
| dispersion Bollinger | literal population ou sample |
| mean_method | literal SMA, EMA, WMA ou SMMA |
| residual_ddof | inteiro 0 ou 2; min(period_domain)>max(residual_ddof_domain) |
| return_method HV | literal simple ou log |
| ddof HV | inteiro 0 ou 1 |

Domínios inválidos são recusados mesmo se uma restrição global pudesse excluir atribuições ruins. Não há enums variáveis globais: métodos categóricos exploráveis pelo motor evolutivo continuam dependentes de contrato na O12.5F. Coeficientes não ampliam os limites de magnitude (1e30), nós ou trabalho anteriores.

Médias usam as sementes e métodos da C: SMA da janela; EMA com SMA inicial e alfa 2/(p+1); WMA com pesos 1..p; SMMA com SMA inicial e alfa 1/p; p=1 é identidade somente nos contratos novos já aprovados na C. Warmup é mínimo para semente, não convergência. Convergência permanece null.

## Fórmulas, buffers e histórico

Seja X a fonte cronológica; t é o último candle fechado. M é a média escolhida; p é período. Mínimos abaixo supõem fonte pronta desde a primeira observação; todos os ancestrais são somados pelo DAG como `mínimo ancestral + mínimo local − 1`. Requisitos são também calculados para os maiores domínios de períodos/offsets.

| Componente / fórmula versionada | Definição, fonte e buffers | Histórico |
|---|---|---|
| BOLLINGER / bollinger-mean-arithmetic-dispersion-1 | middle=M(X,p,mean_method). A=ΣX/p; SD=sqrt(Σ(X−A)²/(p−d)), d=0 population ou 1 sample. upper=middle+k SD; lower=middle−k SD; width=2k SD. Buffers middle/upper/lower/width | p |
| BOLLINGER_PERCENT_B / bollinger-position-100-1 | Mesmo núcleo Bollinger; main=100(X−lower)/(upper−lower). Scalar na escala 0–100, sem clamp, não é percentual financeiro. Fora das bandas pode ser <0 ou >100 | p |
| BOLLINGER_BANDWIDTH / bollinger-width-positive-center-1 | Mesmo núcleo; width=largura absoluta; ratio=width/middle; normalized=100 ratio. Width preserva dimensão de diferença; ratio scalar; normalized percent por contrato de escala explícita, não retorno financeiro | p |
| DONCHIAN / donchian-closed-offset-1 | upper=Highest(highSource,p,offset), lower=Lowest(lowSource,p,offset), width=upper−lower; middle=lower+width/2. Inputs price compatíveis, buffers middle/upper/lower/width | p+offset |
| KELTNER / keltner-legacy-atr-independent-1 | middle=M(source,mean_period,mean_method); A=ATR(OHLC,atr_period), variante atr-ohlc-1; upper/lower=middle±k A; width=2k A. Buffers middle/upper/lower/width | max(mean_period,atr_period), mais ancestrais de ambas as fontes |
| ENVELOPES / envelopes-positive-mean-percent-1 | middle=M(X,p,mean_method); spread=middle×deviation/100; upper=middle+spread, lower=middle−spread, width=2spread. Requer fonte price; percentuais não são desvios por ATR/SD | p |
| TRUE_RANGE / true-range-previous-close-required-1 | main=max(H−L,abs(H−Cprev),abs(L−Cprev)); fonte OHLC real, saída distance | 2 |
| REGRESSION_CHANNEL / ols-residual-channel-1 | OLS X versus j=0..p−1, middle=fitted na última posição da janela. SSE=Σresíduo²; RSD=sqrt(SSE/(p−residual_ddof)); upper/lower=middle±k RSD; width=2k RSD. Também slope e r2 | p |
| HISTORICAL_VOLATILITY / return-volatility-unannualized-1 | r_t=Xt/Xprev−1 (simple) ou ln(Xt/Xprev) (log); main=STDDEV(r,p,ddof), fonte price estritamente positiva, saída scalar não anualizada por observação | p+1 |

**Bollinger convencional:** SMA e dispersão population centrada na média aritmética. Com EMA/WMA/SMMA no centro, a dispersão **continua centrada na média aritmética**, usando o STDDEV aprovado. Variante sample usa p−1. Não são fórmulas equivalentes. Não foi criado novo kernel de média/variância/desvio padrão. Fórmulas de bandas são avaliadas em Decimal128 e publicadas em Decimal34; a largura é formada antes do arredondamento das saídas, podendo diferir nos últimos dígitos de subtrair duas bandas já arredondadas. Não se promete resolução ilimitada em níveis muito altos.

%B usa as bandas publicadas em suas dependências. Se upper=lower, retorna `Undefined(coincident_bands)`, sem preencher por zero. A configuração **7/1** é validada contra referência independente, inclusive fora de [0,100]; **5/1** também é validada. A escala razão 0–1 pode ser construída por divisão explícita por 100; não existe cast financeiro implícito.

Bandwidth requer centro **estritamente positivo** para ratio/normalized. Centro zero ou negativo produz `Undefined(nonpositive_bandwidth_center)` somente nessas saídas. Width permanece válida. Não há uso de abs(middle) escondido nem percentual de largura sem denominador.

Donchian offset=0 inclui t; offset=1 termina em t−1 e exclui o candle de referência; offset=o termina em t−o. Não são deslocamentos visuais nem busca em dados futuros. Fontes high/low devem representar níveis de preço coerentes; o núcleo recusa upper<lower. Podem ser séries price compostas compatíveis, não precisam ser extraídas do mesmo nó OHLC. A implementação não certifica que uma fonte arbitrária realmente corresponda a máximas/mínimas de mercado. Não foram criados sinais de rompimento.

Keltner usa a variante moderna média±ATR, com períodos independentes; padrão conceitual 20/10/1,5 e EMA é um exemplo, não default oculto. ATR legado usa float/Wilder, média dos primeiros p TR com primeira amplitude H−L, depois atualização `(TR−ATR)/p`. Domínio/precisão/semente do ATR são preservados. Não equivale às versões históricas baseadas em médias de amplitude.

Envelopes exige centro positivo para upper/lower/width; caso contrário essas saídas ficam `Undefined(nonpositive_envelope_center)` e middle continua disponível. Com centro positivo e deviation≤99, não há inversão das bandas e lower permanece positivo. Deviation=0 gera bandas coincidentes válidas. Pontos/ticks não são aceitos como afastamento percentual.

True Range não inventa fechamento anterior: primeira saída só no segundo candle. Reutiliza **SF_DIRECTION/tr** da C, incluindo sua validação OHLC, sem exigir que os DI estejam aquecidos. Entre sessões válidas, usa o último fechamento anterior e inclui gaps legítimos; uma lacuna de candle esperado suspende a cadeia, sem pular dados. **TR não é compartilhado com a semente do ATR legado**, cuja primeira observação usa H−L. Essa diferença é explícita; Keltner compartilha ATR somente com ATR de mesma variante/parâmetros/contexto.

### Regressão e resíduos

OLS aprovado continua autoridade para fitted, slope, intercept e r2. Dentro do auxiliar SF_OLS, o kernel OLS antigo é chamado uma vez para o vetor. O auxiliar acrescenta trabalho local de resíduos por janela, recalculando em Decimal128 a média e a covariância centradas para não usar slope/intercept já arredondados na soma dos resíduos. Esse trabalho adicional é declarado e cobrado; não é alegado que exista somente uma passagem aritmética por janela.

Se x̄=(p−1)/2, ȳ=ΣY/p, b=Σ(j−x̄)(Yj−ȳ)/Σ(j−x̄)², então resíduo_j=(Yj−ȳ)−b(j−x̄) e SSE=Σresíduo_j². Não se usa `variance(price)` como dispersão residual, nem `SSY−SXY²/SXX` sujeito a cancelamento. Divisor p quando residual_ddof=0; p−2 quando residual_ddof=2, com p>2 para a segunda variante. A soma dos quadrados recebe price_squared (ou papel quadrático compatível em fonte básica); sua raiz retorna distance para preço. Não há clamp de SSE negativo ou tolerância oculta.

A implementação v8 expande também LINEAR_REGRESSION e SLOPE para encaminhamentos do mesmo SF_OLS de período/fonte compatíveis. Preserva as fórmulas/valores públicos antigos; amplia somente o plano interno da versão nova. Assim canal, OLS explícito e SLOPE explícito compartilham o vetor OLS. Os módulos e identidades v6/v7 permanecem intactos. SSE é privado e não aparece como novo buffer público do registro anterior.

Em série linear de passo exatamente representável, SSE=0, bandas coincidem e r2=1. Em série constante, slope=0, fitted=constante, SSE=0 e r2 indefinido; isso não bloqueia as outras saídas. Em outras séries, fitted representa a última posição **dentro da janela**, sem projeção futura. Decisões passadas não são redesenhadas com uma regressão posterior.

### Retornos e volatilidade histórica

Não se confunde retorno simples, log, SD dos retornos ou volatilidade anualizada. As duas variantes simple/log exigem preço atual e anterior positivos, mesmo quando a divisão simples pudesse existir algebricamente com preço negativo. Não positivos/zero produzem `Undefined(nonpositive_return_source)`; fonte distance/scalar/agregado/quadrática/taxa é recusada na tipagem. Nenhuma divisão por zero, log de zero ou retorno econômico de série assinada é publicado.

STDDEV recebe p retornos prontos, portanto exige p+1 preços. Retorno simples usa razão em torno de zero; log usa ln em Decimal128, publicando retornos em Decimal34 antes do STDDEV herdado. SD final é scalar em unidades de retorno por observação; não é o tipo de inclinação scalar_per_bar. **Anualização não implementada**: nenhuma suposição de 252,365 ou candles fixos por sessão. Uma eventual anualização futura precisa de fator/convenção explícitos.

## Tipos, precisão e disponibilidade

Bandas sobre price retornam price; largura retorna distance. Bollinger também aceita tipos numéricos básicos compatíveis (p.ex. scalar ou distance), preservando o papel das médias e da diferença; não aceita agregado/quadrático/taxa como centro de banda. Keltner, Donchian, Envelopes e retornos exigem os tipos de fonte especificados. Canal de regressão admite fontes básicas aceitas por OLS, com papéis de slope/r2/raiz coerentes. Nenhum instrumento é descartado; comparação entre cadeias independentes preserva o comportamento multitimeframe anterior, mas composição exige o mesmo instrumento/timeframe. Não se transforma largura em nível de preço, nem se convertem implicitamente ticks/pontos/preço.

Novos kernels trabalham em Decimal128/HALF_EVEN e publicam Decimal34; componentes legados conservam suas precisões, inclusive ATR float. Contexto da API fixado sem alterar o contexto do chamador. Valores não finitos ou magnitude acima de 1e30 são recusados, também nos resultados intermediários publicados. Não há epsilon, clamp, arredondamento financeiro, zero-fill, indicadores em formação ou convergência certificada.

Missing distingue histórico insuficiente, dependência não pronta, saída ainda não pronta, indefinição matemática, lacuna real e calendário desconhecido. Indefinição em uma cadeia recursiva não autoriza reinício automático. As provas usam somente prefixo disponível até a decisão. Valores futuros válidos não alteram o resultado ou o snapshot. Continuidade entre sessões e gaps legítimos foi verificada separadamente da suspensão por candle faltante.

## Custo, limites e reutilização

Mantidos: 32 nós expandidos, 64 arestas, 16 indicadores computacionais, oito níveis de composição, profundidade efetiva 16, 128 nós conjuntos AST/grafo, 16 referências, 32 grupos lógicos, 64 buffers solicitados únicos, 100.000 entradas modeladas de memória, 512 bytes/entrada e 2.000.000 unidades de trabalho redutíveis pelo chamador. Histórico mantém janela 256, deslocamento 10000, dois níveis e expansão conjunta 4096. Nenhum limite ampliado.

SF_OLS custa n(20p+48), incluindo a chamada ao OLS herdado e a análise residual adicional. Demais kernels privados novos custam n(64+8×inputs+8×buffers solicitados), além de cada dependência. Alias custa n×buffers encaminhados, suas células e provas. SMA/EMA/STDDEV/ATR/reducers mantêm os custos herdados. Scratch inclui staging, cópias, outputs internos e janelas; o auxiliar OLS reserva 14n+6p entradas. Estimativa não é RSS.

Donchian reaproveita os reducers genéricos O(np), p≤256. Um deque monotônico teria custo amortizado menor em séries materiais específicas, mas não é uma substituição transparente para AST histórica, offsets parametrizados, calendários e provas dos reducers congelados. Nesta etapa foram mantidos o algoritmo, seus tetos e cobrança, demonstrando compartilhamento com consulta de extremos explícita; uma especialização pode ser avaliada na consolidação F, sem alterar silenciosamente kernels anteriores.

Medições reproduzíveis: **`python tests/measure_volatility.py`**, 80 candles M5 sintéticos, três amostras por cenário, em [SF_O12_5D_COST.json](SF_O12_5D_COST.json).

| Cenário | Nós públicos/expandidos/executados | Células | Trabalho | Aliases reutilizados | Passes de núcleo |
|---|---|---:|---:|---:|---|
| Bollinger | 2/5/5 | 640 | 16.770 | 0 | 1 SMA, 1 STDDEV, 1 SF_BANDS |
| Bollinger+%B+Bandwidth | 4/13/7 | 800 | 30.555 | 6 | 1 SMA, 1 STDDEV, 1 SF_BANDS, 1 de cada normalização |
| Keltner+ATR+EMA explícitos | 5/8/6 | 720 | 9.800 | 2 | 1 ATR e 1 EMA |
| Canal+OLS+SLOPE explícitos | 4/9/7 | 1.120 | 30.936 | 2 | 1 SF_OLS, 1 dispersão residual, 1 bandas |
| TR+ADX_GENERIC | 3/10/9 | 1.040 | 27.336 | 1 | 1 SF_DIRECTION compartilhado |

Medianas locais aproximadas: 42,7/76,7/48,7/69,2/39,6 ms; memória temporária estimada: 940.032/1.021.952/887.808/1.250.304/1.007.104 bytes. Snapshot diferencia buffers (`kernel_calls`) de passes efetivos (`kernel_passes`). Números pequenos de Python compile+evaluate, sem alegação nativa, de tempo real, SLA ou desempenho financeiro. Declarações duplicadas ainda consomem o teto de nós/indicadores, embora execução/células equivalentes sejam compartilhadas.

## Aceitação e reprodução

Referências independentes usam Fraction para médias, retornos simples, ATR/Wilder, OLS e resíduos; raízes usam Decimal em precisão alta. Log-retornos são confrontados com math.log e tolerância de 1e-14, independente do kernel Decimal. ATR legado float é confrontado com referência racional com tolerância de 1e-14. Outros confrontos usam tolerância relativa/absoluta 1e-27 ou mais estrita em resíduos pequenos. Nenhum valor esperado é obtido chamando o kernel novo. A comparação de OLS v8/v7 é regressão de compatibilidade adicional.

| Casos | Evidência independente |
|---|---|
| A–E | Bollinger20/2 convencional,5/1, multiplicadores0/0,5/1/1,5/2/2,5/3,125, fonte Low/scalar, quatro métodos e population/sample centrados aritmeticamente. |
| F–I | %B=0 e100 com extremos conhecidos,7/1 fora de [0,100], bandas coincidentes válidas e %B indefinido. |
| J–L | Width/ratio/normalized; centro0/negativo; uma média/desvio/núcleo para os três componentes. |
| M–O | Donchian incluindo referência, excluindo última máxima extrema e offset variável com pior domínio. |
| P–T | Keltner17/9 e20/10 com decimais, Envelopes WMA/2,5%, TR consecutivo e gap válido de pregão com TR=35. |
| U–X | Resíduos OLS racionais, divisores p/p−2, linha perfeita/constante, SD simple/log e fontes não positivas/tipos inválidos. |
| Y–AB | EMA(%B,9), SMA(width,20), Highest(upper,10), dimensões/instrumentos e histórico composto insuficiente. |
| AC–AF | Sessões válidas, candle faltante, futuro invariável e identidades estruturais/atribuições. |
| AG–AJ | Reuso OLS/ATR/EMA/direção/extremos, limites, estabilidade de resíduos em nível1e20 e preservação de contratos/201 arquivos. |

A–AJ são 36 testes identificáveis por prefixo. Os dez testes adicionais cobrem domínios completos, nomes privados, opt-in, versões, aridade, dependências específicas por buffer, prova de banda válida na presença de %B indefinido, equivalência OLS legado, sementes imediatamente antes/no mínimo, expressões genéricas, isolamento do registro, Envelopes inválidos, exemplos JSON e composição ATR/posição/larguras. Não há testes de Supertrend contados como aprovados.

Exemplos executáveis em [volatility_v8_examples.json](../config/generator/volatility_v8_examples.json), com a receita sintética aprovada da C. Rodada consolidada: **`python tests/validate_volatility.py`**, executando as mesmas 240 verificações anteriores e os 46 testes novos, sem executar suítes nativas. Evidências finais e hashes LF em [SF_O12_5D_VALIDATION.json](SF_O12_5D_VALIDATION.json). Testes dirigidos não aumentam a contagem distinta. A rodada extensa não deve ser repetida sem mudança/falha que a justifique.

Resultado final observado: **286 testes distintos aprovados ? 240 anteriores + 46 novos ?, zero falhas, zero erros, zero pulos**, em aproximadamente 15,91 segundos. Todos os 36 casos A?AJ aprovados. Confer?ncia hist?rica antes/depois: **201/201 arquivos intactos**. Nenhuma implementa??o ou teste foi alterado ap?s essa rodada; apenas este registro do resultado e a normaliza??o de finais de linha do .gitignore foram feitos na revis?o.

## Capacidades levantadas e roadmap

Demonstrados: Bollinger(Close,5,1), %B(Close,7,1), EMA(%B,9), SMA(width,20), ATR14/SMA(ATR14,20), DonchianUpper20/offset1, Keltner20/10/1,5, Highest(BollingerUpper,10), distância Low−LowerBand, Close−DonchianUpper, posição relativa dentro de canal, comparação da largura atual com anterior e comparação de larguras Bollinger/Keltner. São componentes de expressões genéricas, sem função exclusiva de setup.

A matriz formal **Setup019 foi preservada integralmente**. Esta entrega não altera sua cobertura temporal/operacional nem afirma que uma estratégia esteja completa. %B7/1 e bandas5/1 são capacidades para os levantamentos existentes; ordens, estados, seleção temporal, cruzamentos e gerenciamento continuam nas etapas próprias.

**Supertrend avaliado e adiado à SF-O12.5F.** Fonte mediana, ATR e multiplicador já existem; a recorrência é tecnicamente possível em um kernel causal independente. Porém não há especificação adotada de bandas finais, regime/linha iniciais, tratamento de igualdade e ordem de atualização/reversão. As capacidades novas não resolvem essas ambiguidades; nenhuma convenção foi improvisada. F deverá fixar fonte, variante ATR, bandas básicas/finais, estado inicial, recorrência, igualdade, mínimo e disponibilidade de cada buffer antes de implementar e validar. Não foi registrado nem contado como aprovado. Estado interno de indicador futuro não será estado de posição financeira.

Registrar na O12.5F: disponibilidade independente e planejamento sob demanda; métodos categóricos; limites de estratégias compostas; SAR, HiLo, Supertrend e Ichimoku (dependente de contrato temporal); revisão de fórmulas/variantes e consolidação do registro. Permanecem os destinos temporais da O12.6 e a validação integrada O12.10. Nenhuma etapa posterior foi antecipada.

## Limitações, decisões e entrega

Fontes e calendários continuam sintéticos auditados da infraestrutura anterior, sem calendário financeiro novo, homologação financeira ou equivalência Profit/MQL5. OLS residual acrescenta trabalho centrado para estabilidade, e views acrescentam cópias contadas; não foi feita refatoração do OLS legado. Donchian mantém O(np) sob teto; composições grandes podem atingir limites antes de formar uma estratégia, tema para F. A precisão de dependências aprovadas e a disponibilidade comum do núcleo das bandas são parte do contrato; não se promete independência de middle em relação ao warmup do ATR/SD.

Zero subagentes, MCP MT5, Rico, compilação/backtest/paralelismo nativo, alteração GeraSet/Uni.mql5, branch protegida ou merge. Zero volume/OBV/VWAP/MFI, indicador em formação, cruzamento universal, Rising/Falling genérico, seleção temporal discreta, padrão gráfico, memória operacional, ordem, risco, motor criativo, GUI, MQL5 novo ou Renko/boxes.

Após validação, revisão de diff/whitespace e hashes: commit específico e push em sf-o12-offline, sem merge; hash do commit, sincronização remota e estado final do Git são informados no relatório da entrega para evitar referência circular no próprio commit.

**Recomendação para SF-O12.5E, sujeita à avaliação humana de D:** definir primeiro proveniência e semântica das fontes de volume (tick versus real), disponibilidade por instrumento/provedor e unidades dimensionais; só então especificar OBV/VWAP/MFI e variantes. Reutilizar médias, acumulados com origem e DAG, sem assumir que a fonte atual homologue volume real. Se forem necessários tipos novos, criar contrato opt-in próprio, preservando os atuais. Não iniciar automaticamente E.
