# SF-O12.6F — Integração A–E e preparação operacional

Entrega offline de 04/12/2026 para avaliação humana. A autorização integral foi preservada
em [SF_O12_6F_AUTHORIZATION.md](SF_O12_6F_AUTHORIZATION.md), sem substituição por resumo.

## Estado inicial, escopo e inventário

Conferidos `C:\estrategia`, branch `sf-o12-offline`, commit
`3f662dce29cc92cbb91a62dea6e0c7853f57aee6`, Git limpo e remoto coincidente. A evidência
anterior registra 1.007 testes distintos; seus hashes foram conferidos antes do trabalho.
Os 201 históricos e o catálogo 53 públicos/30 privados estavam íntegros. A rodada extensa
da base não foi repetida na entrada; os mesmos testes são incluídos na consolidação final.

Foram consultados autorização, relatório, inventário, validação e custo da E; contratos
e evidências A–D, O12.4, O12.5F.2/F.3 e roadmap. A inspeção inclui fachada/plano/executor
v8, compilador/tipos, orçamento, contexto, kernels, calendários e cadeia de provas.
Nenhum runtime, fórmula, contrato, orçamento, dataset, CAS ou template foi alterado.

[SF_O12_6F_INVENTORY.json](SF_O12_6F_INVENTORY.json) é gerado dos registros executáveis,
catálogos e versões importadas. Inclui os 83 componentes, parâmetros, seeds, fórmulas,
tipos, fontes, dependências/limites e seus resolvers autoritativos; os 28 grafos compilados
em [SF_O12_6F_CASES.json](SF_O12_6F_CASES.json) fornecem tipos e histórico por buffer.
Composições admissíveis são decididas pelo compilador existente, não por um inventário
manual substituto. Toda homologação continua sintética/offline.

## Casos integrados 1–28

Cada caso usa a fachada canônica v8, expectativa independente da composição nova,
verificação de integridade e replay do dataset fixado. Casos 2, 4, 8 e 9 são somente
referências matemáticas. Resultados false completos são aprovações funcionais quando
correspondem ao oráculo; não se alteram fixtures para forçar sinais verdadeiros.

| Caso | Combination | Expected / actual |
|---|---|---|
| 1 | low versus moving mean and two previous ranges | True / True |
| 2 | structural distance versus prior range | True / True |
| 3 | two percent below previous five lows excluding current | False / False |
| 4 | 75 percent selected range projection | 3.75 / 3.75 |
| 5 | OBV above own EMA and positive slope | True / True |
| 6 | daily midpoint touch and two means | False / False |
| 7 | three consecutive composite truths | True / True |
| 8 | reference half percent above identified high | 127.635 / 127.635 |
| 9 | historical percentage distance | 18.4 / 18.400 |
| 10 | previous session high breakout | False / False |
| 11 | confirmed resistance retest | True / True |
| 12 | independent frozen support contacts | 1 / 1 |
| 13 | previously known Bollinger rejection | False / False |
| 14 | moving mean cross and ADX | False / False |
| 15 | independent ADX periods at nonconsecutive times | True / True |
| 16 | time-dependent range threshold | True / True |
| 17 | first-three opening range breakout | True / True |
| 18 | same-time relative volume and trend | True / True |
| 19 | causally aligned H1 Ichimoku in M5 | True / True |
| 20 | monthly reference in M5 | True / True |
| 21 | confirmed H1 structure and later M5 interaction | True / True |
| 22 | compound-indicator delta | 2 / 2 |
| 23 | rising/falling mathematical expression | False / False |
| 24 | endpoint slope distinct from OLS | 0.6 / 0.6 |
| 25 | bars since opening-range breakout | 1 / 1 |
| 26 | count of prior-known rejections | 0 / 0 |
| 27 | boolean multiple provenances | True / True |
| 28 | calendar volume structure and time selection | True / True |

Os oráculos usam OHLC manual, fórmulas elementares, confirmações estritas enumeradas e
relações conhecidas nas séries sintéticas. Exemplos: faixa inicial 129, fechamento
anterior 129 e atual 130; pivô H1 153 confirmado às 10:00 e contato M5 posterior;
SlopeEndpoints=3 versus OLS=2,4; volume comparável 48/24=2; referência mensal só após
cobertura de janeiro inteiro. Os resultados esperados não são derivados dos próprios
seletores/operadores novos. Valores de indicadores usam suas fórmulas congeladas.

O caso 5 declara a origem OBV no segundo candle: o signed-volume precisa de predecessor.
Declarar origem antes do primeiro predecessor disponível retorna Missing, corretamente.
O caso 9 usa `(preço_atual/preço_histórico - 1)*100`, respeitando a matriz dimensional;
distância/preço não é um cast implícito aprovado. No caso 27, quantidade real e ticks
produzem razões separadas, e só os booleanos são combinados: duas origens preservadas,
sem somar volumes incompatíveis. Nenhuma dessas decisões altera fórmulas ou contratos.

## Causalidade, disponibilidade e composição

Testes específicos verificam o instante anterior/posterior à seleção e confirmação,
conhecimento do nível na abertura e origens de Ichimoku. Futuro OHLC válido mantém
valores e provas de estruturas/níveis anteriores; futuro de volume usa o **mesmo manifesto**
de cobertura e fonte, preservando os registros selecionados. Comparar manifestos de
datasets diferentes seria mudança de identidade, não teste de invariância de prefixo.

O gate nativo H1 emitido às 10:00 não é repetido às 10:05. Consultas históricas A/D
podem conservar o mesmo booleano conhecido entre decisões inferiores: uma sonda H1
confirmou `CrossAbove=True` às 10:00 e 10:05, com o mesmo par query/anchor; D conserva
o mesmo event_identity. Isso identifica **um evento**, não dois. O consumidor operacional
futuro precisa deduplicar essa identidade; não há contador de execução nesta etapa.
O diagnóstico é reproduzível por `higher_event_diagnostic()` no utilitário de medição.
Seleção M5 de indicador H1 usa
somente valores fechados então disponíveis. Pivô de origem anterior só pode ser usado
depois da confirmação; nível consultado no fechamento não retroage à abertura. Desenho
Ichimoku deslocado não libera preço futuro. Snapshots e replay conservam vínculos de
origem, confirmação, disponibilidade, calendário e dependências.

Warmup insuficiente, lacuna de preço, volume ausente, nenhuma estrutura, nenhum evento
BarsSince e denominador zero permanecem motivos explícitos de ausência. Erro dimensional
é InvalidDocument; limite computacional é EvaluationLimitError. Não são false. Janelas,
feriados, reduzidas, pausas, overnight e DST continuam cobertos pelos testes E preservados;
a F acrescenta combinações com médias, filtros e indisponibilidade. Ambos os ramos de
condicionais continuam estritos. A ausência de recuperação genérica após gap é registrada,
não corrigida por reinicialização silenciosa.

## Correção localizada de compatibilidade dos testes

O teste E `test_CJ_f_not_started` verificava a ausência de `SF_O12_6F_VALIDATION.json`
no diretório de trabalho. Isso deixa de representar a fronteira histórica da E depois
da autorização da F. Foi corrigido para verificar essa ausência **no commit aprovado da E**
via `git cat-file`. O ID, o critério histórico e as demais asserções foram mantidos.
Um teste novo prova que a existência de arquivos atuais não altera essa verificação;
outro compara ASTs e comprova que nenhum outro método do arquivo foi alterado.

Essa é a única correção em arquivo de teste anterior. O relatório/hash original da E
continua intacto e resolve a versão original por Git. O relatório F registra a exceção
de fonte esperada. Não se modifica a evidência anterior nem se remove um teste para
obter aprovação. Não foram identificados defeitos que exigissem correção no runtime.

## Escala e protótipos

Diagnóstico detalhado em [SF_O12_6F_SCALE_DIAGNOSTIC.md](SF_O12_6F_SCALE_DIAGNOSTIC.md),
medições em [SF_O12_6F_COST.json](SF_O12_6F_COST.json). Reproduzidos seletivamente dois
bloqueios F.3 em 5.000, A em 2.000 após 1.211 provas e Ichimoku em 2.000. Permanecem
bloqueios reais, sem ampliação de cotas. Doze perfis representativos em 600 e quatro
selecionados em 2.000 discriminam trabalho, buffers, provas, bytes, memória modelada e RSS.

Protótipos limitados de SMA/EMA, extremos, contagens e compartilhamento de payloads
ficam exclusivamente em tests, sem importação pelo runtime. Não implementam memória
de negociação. SMA e float têm contraexemplos divergentes; exatidão EMA nos vetores e
checkpoints testados não comprova equivalência universal. Execuções numéricas até
100.000 não incluem o custo canônico de dados/calendários/provas. Casos canônicos de
10.000+ não foram tentados porque o limite inferior de fontes já impede sua admissão.

Experimentos estruturais 1/10/32/100 candidatos e projeção estática de 1.000 separam
dependências declaradas/únicas, bytes resolvíveis, custo de identificação e economia
potencial. Não há cache global nem lote de estratégias executado. Alterar fórmula,
calendário, dataset, origem ou proveniência impede compartilhar a mesma chave.

## Setup019 e referências anteriores — complemento aditivo

A matriz formal do roadmap permanece byte a byte no prefixo original; esta tabela
consolida capacidades sem reescrevê-la e sem inventar regras ausentes dos vídeos.

| Referência/requisito | Situação após F | Dependência restante |
|---|---|---|
| 019.1–019.2: períodos/métodos independentes | Implementados e disponíveis por composição | Homologação nativa |
| 019.3: ADX Factory versus Profit | Parcialmente atendido: fórmulas Factory fixadas | Esclarecimento da fórmula original e homologação; sem equivalência iADX automática |
| 019.4–019.5: horários não consecutivos/ordinais | Implementados em E e integrados em F | Homologação nativa |
| 019.6: horários relativos | Ferramentas matemáticas implementadas | O12.8 para autorização/execução de ordens por horário |
| 019.7: Delta | Implementado, inclusive indicador composto | Homologação nativa |
| 019.8: inclinação | OLS e SlopeEndpoints disponíveis e distintos | Selecionar a fórmula exigida pela referência original |
| 019.9–019.10: Rising/Falling e ROC | Implementados com domínios/limites explícitos | Homologação e esclarecer qualquer variante diferente |
| 019.11: parâmetros por horário | Composição estrita validada | Sem períodos recursivos dinâmicos implícitos |
| 019.12: valores condicionados ao estado | Não implementados | O12.7 |
| 019.13: stops/alvos condicionais | Referências matemáticas apenas | O12.9, precedida por estados/execução O12.7/O12.8 |
| Retestes, contatos, faixas, % e projeções das referências anteriores | Ferramentas/composições representativas validadas nos 28 casos | Regras operacionais, quantidades e fórmulas específicas ainda precisam de definição |
| Forming adicional, sinal persistente, posição e gestão | Não cobertos | Etapas próprias e homologação; setups completos não declarados |

Não foi criado EA exclusivo nem retirado o bloqueio formal de qualquer setup. A integração
futura O12.10 e as dependências operacionais do roadmap continuam válidas.

## Continuidade e limites de entrega

[SF_O12_6F_ARCHITECTURE_OPTIONS.md](SF_O12_6F_ARCHITECTURE_OPTIONS.md) compara integral,
retenção por demanda, estados incrementais, checkpoints/segmentos, compartilhamento
e híbrida, incluindo precisão, rastreabilidade, esforço relativo, migração e rollback.
**Recomendação obrigatória: opção 2, subetapa específica de escalabilidade antes de O12.7.**
Marcos e consequências das quatro opções de continuidade estão documentados. Não se
selecionou arquitetura somente por velocidade e nenhuma alternativa foi iniciada.

Preparação de O12.7 especifica interfaces de evento/snapshot/identidade, origem e
disponibilidade para futura memória de sinal/candle, entradas, referências congeladas,
posição, risco e contadores isolados por estratégia. Avaliação conceitual MQL5 classifica
tradução direta, helpers, buffers, estado, calendário/dados e itens ainda não demonstrados.
Nenhum estado operacional ou código MQL5 foi produzido.

Os critérios A–AR e todos os IDs de testes constam em
[SF_O12_6F_VALIDATION.json](SF_O12_6F_VALIDATION.json). Diagnósticos Q–AG não equivalem
à resolução dos gargalos. Publicação AQ é confirmada pelo recibo posterior ao commit/push
em `artifacts/SF_O12_6F_DELIVERY.json` e pela resposta final; o hash do próprio commit
não é inserido retroativamente no conteúdo desse commit.

## Reprodução, arquivos e preservação

Rodada consolidada final: **1.085 testes distintos aprovados**, sendo 1.007 anteriores
e 78 novos, em 95,736 segundos, sem falhas, erros ou testes ignorados. Os 28 casos
integrados foram funcionais aprovados; os critérios A–AR distinguem 12 aprovações
funcionais e 32 diagnósticos concluídos. Os 201 arquivos históricos ficaram íntegros
antes/depois. A sonda adicional de identidade H1 é diagnóstico executado e não foi
contada como novo teste unittest. Após a rodada, somente documentação e esse utilitário
de evidência foram complementados; fontes de runtime, protótipos e testes permaneceram.

Comandos: `python -m unittest discover -s tests -p test_factory_integration.py -q`,
`python tests/measure_factory_integration.py`, `python tests/validate_factory_integration.py`.
Uma rodada consolidada final inclui os 1.007 testes anteriores, com IDs preservados.
Testes direcionados são usados durante desenvolvimento; benchmarks históricos não
são repetidos indiscriminadamente. Os hashes de evidências/código são fixados no relatório.

Criados oito documentos/evidências F (os seis solicitados, inventário gerado e casos
integrados) e cinco arquivos de fixture/protótipos/testes/medição/validação. Modificados
somente `.gitignore` e roadmap, aditivamente, e o único método de teste histórico descrito.
Os 201 históricos, CAS/templates, GeraSet/Uni.mql5 e os demais arquivos da base permanecem.

Zero subagentes, MT5/Rico, compilação/backtest/paralelismo nativo, GUI, geração MQL5,
Renko, tick replay, migração, merge ou refatoração geral. Orçamentos e perfis preservados.
F encerra para avaliação humana. O12.7 e qualquer subetapa recomendada não foram iniciadas.
