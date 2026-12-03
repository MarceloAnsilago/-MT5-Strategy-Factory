# SF-O12.5C — Osciladores, tendência e parâmetros independentes

Data: 03/12/2026. Entrega exclusivamente offline para avaliação humana. Base aprovada `a79c4eb27d454d8a2d71aaebf908c198d90e9b39`, branch `sf-o12-offline`. Estado inicial: árvore limpa, HEAD=origin após fetch, 21 componentes públicos, 200 testes registrados em B e 201 arquivos históricos com SHA-256 bruto conferido antes da implementação. Nenhuma divergência relevante encontrada. SF-O12.5D não iniciada.

## Arquitetura e contratos

Novos contratos explicitamente opt-in: **sf-expression-7**, **sf-indicators-4**, política `strict_oscillators_snapshot` e provas `sf-oscillator-snapshot-1`. Os tipos continuam **sf-types-2**, sem novos papéis ou conversões. Preservados sf-expression-1–6, sf-indicators-1–3, sf-types-1/2, sf-calendar-1, identidades g1, templates MQL5, CAS e evidências. Nenhuma migração automática ou alteração dos kernels legados.

`oscillator_graph.py` é uma extensão isolada do compilador v6 congelado. Reutiliza Buffer/Node/Graph, validadores, álgebra dimensional, calendário e expansão DEMA/TEMA/HMA existentes. A alteração necessária é restrita: kernels privados com entradas numéricas ordenadas, verificadas individualmente no mesmo instrumento/timeframe. Arestas do DAG são deduplicadas/ordenadas para análise; a ordem semântica das entradas permanece na especificação executável. Histórico é o máximo dos ancestrais mais o mínimo local menos um, também para todos os extremos dos domínios de parâmetros. A identidade inclui fórmula, receita pública, métodos, parâmetros, atribuições, contexto e dependências canônicas.

`research/oscillator_indicators.py` define 11 componentes públicos adicionais: dez famílias prioritárias e ADX_GENERIC. O registro possui **32 componentes públicos e dez kernels privados**, todos marcados; privados são recusados em documentos públicos, inclusive quando o nome do nó não usa SFINT_. Identidades determinísticas SFINT_ não são API. Não há função fornecida pelo usuário, callback, eval, importação dinâmica ou cache global/persistente.

`expressions_v7.py` preserva o planejamento causal v6 e acrescenta alinhamento de múltiplas entradas pelo slot. Snapshot registra `kernel_calls` (buffers) e `kernel_passes` (passes efetivos); os dois conceitos não são intercambiáveis. Um kernel direcional atende seus três buffers em um passe. Métodos legados ainda podem ter um passe por buffer, sem alteração.

Documentos têm os mesmos campos exatos da v6, com as novas versões/política. Cada indicador público recebe uma entrada explícita. Exemplos completos e referências racionais em [oscillators_v7_examples.json](../config/generator/oscillators_v7_examples.json), com receita sintética reproduzível em `tests/test_oscillator_indicators.py:dataset`. Não há novo caminho nativo ou geração MQL5.

## Métodos, domínios e sementes

Parâmetros obrigatórios, sem defaults silenciosos. Períodos são inteiros literais ou referências `{parameter: nome}` a parâmetros integer do contrato anterior; bool, float, string, domínios fora dos limites e combinações inválidas são recusados. Períodos novos 1–500; `directional` e `adx_period` 2–500. MACD/AWESOME exigem `max(fast_domain)<min(slow_domain)`, mesmo quando restrições externas pudessem excluir algumas combinações. Todos os campos desconhecidos são recusados.

Métodos fechados **SMA, EMA, WMA, SMMA**, escolhidos por literal na receita; nomes arbitrários não são aceitos. Parâmetros enum não são introduzidos no esquema de parâmetros globais. Os períodos podem variar independentemente. SMA é média simples da janela; EMA usa semente SMA(p) e alfa 2/(p+1); WMA usa pesos 1..p; SMMA usa semente SMA(p) e alfa 1/p. Reutilizam os kernels anteriores para p≥2. Somente na versão nova, p=1 é identidade para esses quatro métodos, permitindo Estocástico rápido sem suavização. Não muda o domínio de documentos v5/v6. Mínimo local das médias é p. Semente não implica convergência; convergência continua null.

Kernels aritméticos novos usam Decimal128/ROUND_HALF_EVEN e publicam Decimal34. Médias legadas e expressões afins conservam a precisão legada; o contexto externo da API é fixado em Decimal34/HALF_EVEN sem alterar o contexto do chamador. Valores não finitos e magnitude acima de 1e30 continuam recusados; não há epsilon, clamp ou ampliação de limite.

## Fórmulas e buffers

Índices cronológicos; t é o candle fechado mais recente. `M(X,p,m)` é a média com método m. Mínimos abaixo supõem fonte pronta na observação 1; somar o histórico de todos os ancestrais. Buffers de um join público têm **disponibilidade conservadora comum**, aguardando todos os componentes da receita, inclusive linha de sinal. Não se publica antecipadamente a linha principal. Essa decisão é parte explícita da variante offline.

| Indicador / fórmula versionada | Parâmetros, fórmula e buffers | Histórico mínimo local da receita |
|---|---|---|
| MACD / macd-independent-means-1 | fast, slow, signal, fast_method, slow_method, signal_method. F=M(X,fast,fast_method), L=M(X,slow,slow_method); main=F−L; signal=M(main,signal,signal_method); histogram=main−signal | slow+signal−1 |
| STOCHASTIC / stochastic-position-smoothed-1 | period, k_smooth, d_period, k_method, d_method. H=max(high de p candles incluindo t), L=min(low); K0=100(C−L)/(H−L); main=M(K0,k_smooth,k_method), signal=M(main,d_period,d_method). `main` é %K, `signal` é %D. k_smooth=1: rápido; maior que 1: lento com os métodos declarados | period+k_smooth+d_period−2 |
| CCI / cci-typical-sma-mad-1 | period. TP=(H+L+C)/3, A=SMA(TP,p), MAD=Σabs(TPj−A)/p; main=(TPt−A)/(0,015 MAD). Constante exata; MAD não é desvio padrão. Exige OHLC real; fontes alternativas adiadas | p |
| MOMENTUM / momentum-explicit-mode-1 | period, mode, sign_policy. D=Xt−X(t−p), R=Xt/X(t−p), I=100R. mode difference/ratio/index100 seleciona main; buffers ratio e index100 também explícitos. Não é slope nem crescimento consecutivo | p+1 |
| ROC / roc-explicit-sign-policy-1 | period, sign_policy. main=100(Xt/X(t−p)−1), porcentagem explicitamente tipada | p+1 |
| WILLIAMS_R / williams-negative-position-1 | period. H/L como Estocástico; main=−100(H−C)/(H−L)=K0−100. Escala [−100,0] em OHLC válido, tipo scalar | p |
| TRIX / trix-triple-ema-roc-1 | period, sign_policy. E1=EMA(X,p), E2=EMA(E1,p), E3=EMA(E2,p); main=100(E3t/E3(t−1)−1). TRIX não é TEMA | 3p−1 |
| AWESOME / awesome-median-sma-1 | fast, slow. Fonte mediana=(H+L)/2; main=SMA(mediana,fast)−SMA(mediana,slow). Convencional quando 5/34; demais pares são variante parametrizada | slow |
| RVI / relative-vigor-symmetric4-1 | period. Pesos cronológicos (1,2,2,1)/6 sobre C−O dão N, sobre H−L dão D; main=SMA(N,p)/SMA(D,p); signal usa os mesmos pesos em quatro main. **Relative Vigor Index**, não Relative Volatility Index; escala razão sem multiplicação por 100 | p+6 |
| AROON / aroon-inclusive-p-plus-one-recent-tie-1 | period. Janela de p+1 candles, incluindo t; ageH/ageL em 0..p; up=100(p−ageH)/p, down=100(p−ageL)/p. Empate escolhe ocorrência mais recente. Sem operador temporal genérico | p+1 |
| ADX_GENERIC / adx-independent-means-1 | directional, adx_period, directional_method, adx_method. Fórmula abaixo; buffers main, plus_di e minus_di | directional+adx_period |

MACD de price retorna **distance**, de scalar retorna scalar; não perde proveniência instrumental. AWESOME também retorna distance. MOMENTUM difference usa a dimensão da diferença (price→distance, demais tipos básicos preservados, integer→scalar); ratio/index100 são scalar. ROC/TRIX são percent por definição da fórmula. Estocástico, Williams, CCI, RVI, Aroon e ADX são scalar, mesmo quando exibidos em escala 0–100. Não há cast implícito para percent.

MOMENTUM/ROC aceitam séries numéricas básicas compostas, incluindo EMA(Close,20), WMA(Close,9), ATR(14), scalar assinado e percent, no mesmo contexto. Agregados, quadrados e taxas estatísticas não são fontes dessas razões nesta versão. MACD admite fontes básicas compatíveis; não faz mistura de instrumentos. Médias herdadas preservam seus contratos anteriores.

`sign_policy=positive` exige ambos os pontos da razão estritamente positivos; ponto não positivo gera `Undefined(nonpositive_ratio_source)`. `signed_algebraic` permite negativos e mudança de sinal, com interpretação **somente algébrica**, sem afirmar retorno econômico. Em ambas, denominador zero gera `Undefined(zero_denominator)`. A diferença absoluta (no sentido dimensional, não módulo) permanece válida em séries assinadas/zero; o campo sign_policy rege somente suas razões. Momentum index100 mede índice em torno de 100; ROC mede taxa percentual em torno de zero. Inclinação entre dois pontos seria D/p; inclinação por regressão já é SLOPE/OLS da B e não foi duplicada. Delta como operador de AST e Rising/Falling continuam na O12.6.

Amplitude H−L nula em Estocástico/Williams, MAD nulo no CCI e denominador RVI nulo são indefinições matemáticas, nunca preenchimento por zero. Propagam `Missing(undefined_statistic, motivo)` pelo executor; cadeias recursivas não reiniciam automaticamente. Não há variante flat=0 nesses osciladores.

### ADX independente e Setup 019

Para cada par de candles a partir do segundo: U=H_t−H_(t−1), V=L_(t−1)−L_t; +DM=U se U>V e U>0, caso contrário zero; −DM=V se V>U e V>0, caso contrário zero. Empate U=V zera os dois DM. TR=max(H−L,abs(H−Cprev),abs(L−Cprev)). Não há TR artificial no primeiro candle.

Suavizar TR,+DM,−DM separadamente com `directional` e `directional_method`. DI+=100 M(+DM)/M(TR), DI−=100 M(−DM)/M(TR); DX=100 abs(DI+−DI−)/(DI++DI−). **Variante neutral-zero explícita**: TR suavizado zero define ambos DI=0; soma DI zero define DX=0. São convenções da variante direcional, preservando neutralidade em OHLC constante, sem preencher dados faltantes. Os componentes direcionais devem ser não negativos. main=M(DX,adx_period,adx_method). Com SMMA/SMMA, sementes são SMA dos primeiros d deltas e SMA dos primeiros a DX; primeiro main na observação d+a, sem reinício em nova sessão válida.

Os quatro pares 9/9, 14/14, 14/9 e 9/14 foram confrontados com recorrências racionais independentes; WMA/EMA alternativos também foram exercitados. O legado ADX e seus DI continuam delegados ao kernel original e comparados com v6. O novo kernel compartilha TR/DM entre buffers, suas suavizações e cálculo DI/DX, sem passes direcionais repetidos. Arredondamentos intermediários podem impedir igualdade bit a bit com outra implementação.

**Profit ADX 9/9 permanece sem equivalência demonstrada.** O nome/período apresentado no Setup 019 não especifica fórmula, sementes ou política de zeros. Não se declara equivalência com Profit, iADX MQL5, iADXWilder MQL5 nem resultados nativos. Uma equivalência futura exige especificação confiável ou vetor de referência verificável, além do contrato offline.

## Dependências, identidade e custo

MACD expande duas médias, uma diferença tipada, a média de sinal e join. TRIX expande as três EMA e ROC; seus níveis têm a mesma identidade executável das EMA explícitas e das dependências DEMA/TEMA. AWESOME expande mediana OHLC e duas SMA. Estocástico e Williams compartilham `SF_POSITION` para H/L e posição quando fonte/período/contexto coincidem. Os reducers históricos existentes fornecem valores numéricos, sem extrair OHLC nem idade de extremos; não são forçados para essa função. Aroon conserva sua busca local explícita para preservar idade e desempate.

RVI expõe ponderação N/D em dois buffers, duas SMA, razão e sinal ponderado. ADX expõe TR/+DM/−DM, três médias direcionais, DI/DX e média do ADX. Kernels de join somente alinham/expõem buffers e calculam diferenças pequenas. CCI declara e cobra duas passagens de janela (média e MAD). Não há recorrência de suavização escondida em um indicador monolítico.

Limites preservados: 32 nós expandidos, 64 arestas, 16 indicadores, oito níveis de indicadores, profundidade efetiva 16, 128 nós conjuntos AST/grafo, 16 referências, 32 grupos lógicos, 64 buffers solicitados únicos, 100.000 unidades modeladas de memória, 512 bytes/unidade e 2.000.000 unidades de trabalho (redutíveis pelo chamador). Limites de histórico 256/10000, dois níveis e expansão conjunta 4096 permanecem. Aliases equivalentes economizam execução/memória, mas declarações expandidas continuam consumindo o teto de nós/indicadores. Nenhum limite aumentado.

Custo novo: SF_POSITION/AROON n(6p+24); CCI n(12p+24); demais kernels novos n(48+8×entradas+8×buffers solicitados), além do custo de **cada** dependência. Custos herdados são preservados. Scratch inclui staging de entradas múltiplas, cópias numéricas, todos os buffers intermediários calculados e janela. Estimativa não é medição de RSS. Dados/fontes, provas, expressões e memória temporária continuam cobrados pelo executor.

Medição reproduzível: `python tests/measure_oscillators.py`, três amostras por cenário, 80 observações M5 sintéticas, resultados em [SF_O12_5C_COST.json](SF_O12_5C_COST.json).

| Cenário | Nós públicos → expandidos → executados | Células | Trabalho | Reuso | Passes relevantes |
|---|---|---:|---:|---:|---|
| TRIX | 2 → 5 → 5 | 400 | 8.130 | 0 | 3 EMA |
| TRIX+DEMA+TEMA+EMA | 5 → 13 → 7 | 560 | 9.742 | 6 | 3 EMA |
| MACD+EMA explícita | 3 → 7 → 6 | 480 | 9.208 | 1 | 2 EMA, 1 SMA, 1 join |
| ADX 9/9, três buffers | 2 → 8 → 8 | 1.120 | 28.267 | 0 | 1 direção, 4 SMMA, 1 DI/DX, 1 join |

Medianas locais de compile+evaluate aproximadamente 25,7/69,0/35,6/28,6 ms, respectivamente. Memória temporária estimada 579.584/1.285.120/930.304/1.048.064 bytes. Amostras pequenas de Python, sem alegação de desempenho nativo, SLA ou ganho de trading.

## Histórico e causalidade

Somente candles fechados, dados auditados e calendário explícito. Histórico mínimo é propagado por toda a cadeia e pelo pior domínio de parâmetros; cadeia EMA20→ROC5 exige 25 candles. Warmup é disponibilidade de sementes, não convergência. A indisponibilidade distingue histórico insuficiente, dependência não pronta, output não pronto, indefinição matemática, lacuna real e calendário desconhecido. Lacuna esperada ausente suspende; fim de sessão/pausa previstos não reiniciam indicadores. Valores futuros válidos não alteram resultado, provas ou snapshot de decisões passadas. Sem indicador em formação, projeção ou deslocamento gráfico.

## Indicadores adicionais avaliados e adiados

Nenhum dos quatro adicionais foi registrado ou contado como aprovado.

| Componente | Diagnóstico e encaminhamento |
|---|---|
| Parabolic SAR | Recorrência é tecnicamente possível, mas faltam variante de semente, escolha inicial da direção, ordem de clamp pelos candles anteriores, comparação de igualdade e ordem de reversão/atualização de extremos. Requer especificação separada, vetores de reversão e contrato explícito para aceleração inicial/incremento/máximo. Avaliar em O12.5F; reversão do indicador não é ordem. |
| HiLo Activator | Nome não determina método das médias high/low, regra de alternância em igualdade e inicialização. Faltam especificação/vetores verificáveis. O12.5F deve fixar variante independente e não alegar equivalência proprietária. |
| Supertrend | ATR e mediana já estão disponíveis, mas precisam ser fixados variante ATR, multiplicador, bandas finais, estado inicial, igualdade e regra de reversão. Não improvisados nesta etapa; especificar na consolidação O12.5F após dependências de volatilidade O12.5D. Sem memória operacional ou gerenciamento financeiro. |
| Ichimoku | Cálculo, instante de disponibilidade e deslocamentos Senkou/Chikou precisam de contrato temporal explícito. A gramática atual não possui apresentação deslocada. Encaminhar contrato à O12.6 e eventual consolidação O12.5F; nunca ler futuro para reproduzir deslocamento visual. |

## Setup 019 — cobertura real e destinos

| Requisito | Cobertura nesta entrega / destino |
|---|---|
| 019.1 | Implementado em O12.5C: MACD, Estocástico, ADX_GENERIC com períodos independentes. |
| 019.2 | Implementado em O12.5C: períodos independentes e métodos fechados por estágio; RVI/CCI/AO permanecem nas suavizações especificadas. |
| 019.3 | Implementada variante Factory independente; investigação 9/9 feita, equivalência Profit pendente. |
| 019.4 | Seleção de horários não consecutivos: O12.6, não implementada. |
| 019.5 | Seleção ordinal de candles da sessão: O12.6, não implementada. Seletores agregados anteriores não cobrem integralmente esse requisito. |
| 019.6 | Horários relativos à abertura/encerramento: O12.6/O12.8; calendário existente fornece fronteiras, não o operador solicitado. |
| 019.7 | Delta genérico de expressões: O12.6. MOMENTUM difference é indicador específico; não foi criado operador temporal de AST. |
| 019.8 | B já fornece SLOPE/OLS sobre séries numéricas compostas e tipo por observação. Inclinação entre dois pontos/operadores temporais adicionais: verificar e complementar na O12.6 sem duplicar OLS. |
| 019.9 | Rising/Falling consecutivos: O12.6, não implementados. |
| 019.10 | ROC sobre séries básicas compostas coberto em C; operadores temporais generalizados e eventuais papéis ainda recusados ficam para O12.6. |
| 019.11 | Condicional if_then_else numérico já existia; seleção/valores por horários e integração temporal ainda O12.6. Não contar a condição genérica como cobertura temporal completa. |
| 019.12 | Condicional por estado operacional: O12.7, não implementado. |
| 019.13 | Stops/alvos condicionais: O12.9, não implementados. |

Validação integrada obrigatória na **SF-O12.10**. Nenhum EA exclusivo ou estratégia individual do Setup 019 foi criado.

## Aceitação, regressões e reprodução

A–AF correspondem individualmente aos métodos `test_A_...` até `test_AF_...` em `tests/test_oscillator_indicators.py`. Referências independentes usam Fraction e fórmulas explícitas, séries positivas não monotônicas, assinadas, constantes, pequenas e de nível alto. Não chamam os kernels novos para obter os valores esperados. Composição de ROC(ATR) também conserva o kernel ATR aprovado como dependência; a razão é verificada separadamente.

| Casos | Evidência |
|---|---|
| A/B/C/D | MACD 3/7/4 e três buffers, EMA explícita compartilhada, WMA/SMMA/EMA alternativos. |
| E/F/G | Estocástico 5/3/4 e rápido, amplitude nula indisponível, CCI com MAD racional. |
| H/I/J/K | Momentum em três modos e WMA composto; ROC preço/EMA20/ATR14; zero indefinido em kernel e DAG. |
| L/M/N/O | Williams14, TRIX7 racional, três níveis EMA compartilhados com DEMA/TEMA/EMA, AO5/34. |
| P/Q | RVI10 principal/sinal ponderados; Aroon com p+1, extremos conhecidos e empate recente. |
| R/S/T | ADX 9/9,14/14,14/9,9/14 e métodos alternativos; ADX/DI legados preservados. |
| U/V/W | Métodos desconhecidos, parâmetros/domínios incompatíveis e mistura de instrumentos/papéis recusados. |
| X/Y/Z/AA | Histórico composto insuficiente, continuidade de sessão, lacuna suspensa, futuro invariável. |
| AB/AC/AD | Identidades e atribuições determinísticas, reuso real/passagem única, limites de grafo/profundidade/trabalho/memória. |
| AE/AF | Constantes, sinais e alta precisão; hashes dos contratos anteriores e 201 arquivos históricos. |

Testes adicionais exercitam sementes na observação anterior/exata, todos os quatro métodos de Estocástico, contrato opt-in, versões, nomes privados, isolamento do registro, denominadores direcionais neutros, magnitudes e exemplos JSON. Funcionalidades adiadas não entram na contagem de aprovação.

Rodada consolidada reproduzível: **`python tests/validate_oscillators.py`**. Executa os 40 testes novos e as mesmas 14 suítes anteriores (200 testes distintos), verificando hashes históricos antes/depois e gerando [SF_O12_5C_VALIDATION.json](SF_O12_5C_VALIDATION.json). Resultados finais devem ser consultados nesse arquivo; testes direcionados durante desenvolvimento não aumentam a contagem distinta. Custos são medidos separadamente uma vez, em três amostras por cenário.

## Arquivos, limites e decisões de entrega

Criados: três módulos versionados, teste de aceitação, utilitários de medição/validação, exemplos JSON e os três documentos desta etapa (este relatório, custo e validação). Modificados apenas `.gitignore` para inclusão explícita e roadmap com registro aditivo. Os módulos anteriores não foram editados. Revisão de diff/whitespace e hashes antecede commit/push específico na sf-o12-offline; sem merge ou alteração de branch protegida. Commit e confirmação de sincronização são informados na entrega final para evitar referência circular no próprio commit.

Zero uso de subagentes, MCP MT5, instalação Rico, compilação/backtest/paralelismo nativo, GeraSet/Uni.mql5, ordens ou memória operacional. Não há homologação financeira, calendário real novo ou equivalência entre plataformas. O executor mantém fontes sintéticas aprovadas e limites anteriores. A disponibilidade comum dos joins pode exigir mais histórico para um buffer principal do que sua fórmula isolada; consumidores devem usar os metadados do DAG.

Recomendação para **SF-O12.5D**, sujeita a avaliação humana de C: reutilizar ATR, STDDEV, médias, extremos e álgebra tipada; especificar separadamente fórmulas de bandas/canais, multiplicadores e unidades, buffers, sementes, zeros e custos expandidos. Avaliar Supertrend somente após fixar a recorrência e a variante de ATR. Não presumir equivalência proprietária nem reutilizar deslocamentos gráficos como dados disponíveis. Nenhuma implementação de D, volume, cruzamentos universais, persistência, Renko/boxes, motor criativo, GUI ou geração MQL5 foi iniciada.
