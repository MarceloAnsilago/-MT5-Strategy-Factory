# SF-O12.6G.4 — homologação progressiva delimitada

Entrega experimental offline sobre `19e7314`, branch `sf-o12-offline`, em 05/12/2026.
A [autorização integral](SF_O12_6G4_AUTHORIZATION.md) foi preservada byte a byte.
Recomenda-se a aprovação técnica delimitada da G.4 e a avaliação da proposta de
encerramento da O12.6. O encerramento formal depende de aprovação humana.
O12.7 não foi iniciada.

## Resultado e alcance

Foram consolidados cinco runtimes, 138 células históricas com âncoras de arquivo/hash,
33 células G.3 novas e 24 amostras repetidas. As células históricas não foram medidas
novamente para preencher a matriz. A rodada de regressão final inclui os 1.328 IDs
anteriores e sete testes novos da instrumentação/qualificação; seu resultado efetivo
está na [validação](SF_O12_6G4_VALIDATION.json).

Nenhum runtime precisou de correção. Não foram alterados fórmulas, quotas, CAS,
históricos, GeraSet ou Uni.mql5. Entre arquivos existentes, somente gitignore e
roadmap receberam acréscimos. Não houve subagentes, MT5/Rico, compilação MQL5,
backtest, merge, scheduler, cache global ou paralelização.

A implementação G.3 continua incremental apenas nos componentes selecionados dentro
da avaliação. Não reutiliza automaticamente um grafo entre decisões. A classificação
de 83 componentes e dos seis estados autônomos continua a da G.3; o
[inventário consolidado](SF_O12_6G4_RUNTIMES.md) distingue estados integrados,
pointwise, receitas parciais e fallback integral.

## Matriz delimitada de capacidade

Cada célula significa avaliação, verificação e replay concluídos na fixture indicada,
ou bloqueio explícito. A tabela resume o caminho G.3; o JSON preserva também os braços
integral/G.1/G.2/G.2.1, com suas medições e limitações originais. Não significa que
todos os parâmetros, datasets ou expressões da mesma família foram homologados.

| Cenário | 600 | 2.000 | 5.000 |
|---|---|---|---|
| SMA | Concluído, G.3 histórica | Concluído, G.3 histórica | Concluído, sonda G.3 histórica |
| EMA | Concluído, G.3 histórica | Concluído, G.3 histórica | Concluído nesta G.4 |
| DEMA | Concluído, G.3 histórica | Concluído | Bloqueio observado: bytes canônicos |
| OBV → EMA | Concluído, G.3 histórica | Concluído | Bloqueio observado: bytes canônicos |
| ADX independente | Concluído | Concluído | Bloqueio observado: memória modelada |
| Bollinger, upper/lower | Concluído | Concluído | Bloqueio observado: memória modelada |
| Donchian | Concluído | Concluído | Bloqueio observado: memória do fluxo |
| Ichimoku, múltiplos buffers | Concluído | Concluído | Bloqueio observado: memória do fluxo |
| Delta → SMA | Concluído, G.3 histórica | Concluído, G.3 histórica | Bloqueio observado: registros cumulativos |
| Sequência booleana | Concluído | Concluído | Concluído |
| Estrutura histórica | Concluído | Concluído | Concluído |
| Interação com referência histórica | Concluído | Concluído | Concluído |
| EMA H1 consultada em M5 | Concluído | Concluído | Concluído |
| ATR legado, fallback integral | Concluído | Concluído | Bloqueio observado: memória modelada |

No total, as 14 famílias representativas possuem cenários concluídos em 600 e 2.000;
em 5.000, seis concluem e oito bloqueiam. Sequência/interação consultam janelas e
referências finitas em um dataset maior; não representam retenção operacional de
5.000 eventos nem prova temporal para cada candle. A estrutura usa a série oscilante
da fixture de capacidade; a ausência legítima de pivô na fixture linear histórica
continua registrada como `unavailable`, sem ser reclassificada.

SMA/EMA, DEMA, Delta→SMA e demais fixtures são as declaradas nos scripts e documentos
de origem. A fixture histórica OBV→EMA/600 da G.3 e a fixture de capacidade OBV→EMA
da G.4 têm histórias diferentes, explicitadas nas respectivas fontes. Resultados de
fixtures diferentes não são usados como uma comparação temporal entre runtimes.

Em 10.000, 50.000 e 100.000 M5 densos sobre base M1 há bloqueio estático, sem execução:
os limites inferiores usados são 100.001, 500.001 e 1.000.001 entradas. Eles não
incluem a maior parte do grafo, scratch, calendário e provas. Não se alegou capacidade
para outros layouts de dados. Ver [diagnóstico e requisitos futuros](SF_O12_6G4_BOTTLENECKS.md).

## Equivalência, integridade e oráculos

A [matriz de equivalência](SF_O12_6G4_EQUIVALENCE.json) referencia as quatro matrizes
experimentais dos 28 casos integrados. Esses casos e suas verificações/replays são
preservados na rodada consolidada, junto à cobertura anterior de causalidade,
disponibilidade, proveniência, precisão, seed/warmup, identidade de eventos, lacunas,
checkpoints incompatíveis/adulterados e integridade/publicação das evidências.

As 20 células novas concluídas em 600/2.000 foram comparadas com resultados integrais
reais: igualdade de status, tipo financeiro, tipo Python, valor lexical e dos 14 campos
probatórios. As células históricas restantes mantêm seus vínculos e limites originais.
Não se fez uma afirmação universal de equivalência a partir dessas fixtures.

Em EMA/5.000, a avaliação G.3 verificou/reproduziu o bundle e o último valor foi
comparado com o vetor do kernel congelado calculado independentemente. Não se afirma
que o runtime integral completo tenha concluído EMA/5.000. Para sequência, estrutura,
interação e multitimeframe/5.000, o integral concluiu verificação/replay e forneceu
oráculo de status, valor lexical e tipo financeiro para o resultado G.3 já salvo.
Essas quatro comparações de raiz não são igualdade nova dos 14 campos em 5.000.
A SMA/5.000 histórica tem seu próprio oráculo de todas as saídas matemáticas.

Falha de capacidade não é equivalência nem resultado disponível. Os oito bloqueios
de 5.000 registram fase, motivo e estado parcial; não houve truncamento, continuação
após falha, ampliação de cotas ou descarte de provas para tornar o cenário aprovável.

## Repetições e custos

Foram três repetições sequenciais por combinação de SMA/600 ou DEMA/600,
G.2.1 ou G.3, com ou sem tracemalloc: oito grupos, 24 amostras. O mesmo dataset
foi construído antes das medições; admissão e construção ficam fora dos tempos de
avaliação. Verificação e replay não são rastreados por tracemalloc em nenhum grupo.
Cada braço usa novo diretório temporário e nova operação; a ordem não foi aleatorizada.
O processo é o mesmo, com coleta de lixo antes de cada amostra. Cache/heap do sistema
e variação ambiental não foram controlados como em um estudo estatístico.

| Avaliação em 600 | G.2.1, mediana sem tracing | G.3, mediana sem tracing | G.2.1, mediana com tracing | G.3, mediana com tracing |
|---|---:|---:|---:|---:|
| SMA | 0,242 s | 0,269 s | 2,187 s | 2,454 s |
| DEMA | 0,486 s | 0,556 s | 4,259 s | 4,793 s |

Na SMA sem tracing, avaliação G.2.1 variou 0,239–0,246 s e G.3 0,262–0,270 s;
DEMA variou 0,483–0,494 s e 0,541–0,559 s. Medianas de verificação/replay sem tracing:
SMA G.2.1 0,196/0,624 s e G.3 0,230/0,728 s; DEMA G.2.1 0,598/1,671 s e
G.3 0,675/1,907 s. Mínimos, máximos, medianas e desvio amostral estão no JSON.
Três amostras identificam variabilidade básica, não justificam significância ou
promessa de desempenho. Não se misturam amostras instrumentadas e não instrumentadas.

Scratch SMA/DEMA cai de 4.228 para 78. Pico modelado SMA cai 16.316→12.460;
DEMA sobe 16.582→17.215. Os primeiros picos Python instrumentados SMA foram
1.601.116→1.587.859 bytes; DEMA 2.345.497→2.461.181 bytes. Isso demonstra que
scratch menor não garante pico Python/modelado menor nem avaliação mais rápida.
As amostras contêm RSS antes/depois; são amostras, não pico RSS. Bytes de objetos,
entradas modeladas e bytes persistidos são quantidades diferentes.

Na primeira amostra sem tracing, armazenamento SMA aumenta de 75.666 para 108.963
bytes e DEMA de 187.031 para 268.913 bytes. Variações de poucos bytes entre amostras
podem decorrer da telemetria temporal serializada; não se exige identidade física
dos bundles para inferir equivalência semântica. Estado, checkpoint, feeds, scratch,
vetores, contagens probatórias, trabalho e bytes cumulativos são medidos separadamente.

EMA/5.000 G.3 teve pico modelado 90.330, armazenamento 837.363 bytes e trabalho
combinado de avaliação/evidência 451.501 unidades, com verificação e replay completos.
É uma observação não instrumentada, não uma medição repetida de capacidade universal.
As sondas matemáticas isoladas anteriores não foram repetidas nem usadas para prometer
capacidade do runtime completo. Não há ganho geral de velocidade atribuído à G.3.

## Validação e controle da coleta

Comandos: `python -m unittest discover -s tests -p test_scale_homologation.py -q`,
`python tests/measure_scale_homologation.py --resume` e
`python tests/validate_scale_homologation.py`. A coleta salva cada célula/amostra;
retomadas não reexecutam as já concluídas. Oráculos de raiz posteriores usam os valores
G.3 salvos, sem repetir esse braço. A correção de proveniência da fixture OBV e a
normalização JSON de tuplas/listas nos tipos financeiros foram locais à instrumentação.
Não ocultaram divergência matemática ou defeito de runtime.

O validador confere todos os arquivos rastreados da base, permitindo somente os dois
acréscimos documentais, os 201 hashes históricos, catálogo 53/30, IDs únicos anteriores,
âncoras das matrizes e UTF-8 estrito sem BOM/substituições. O log consolidado fica em
`artifacts/SF_O12_6G4_FINAL_TESTS.log`. O recibo local posterior registra commit/push,
igualdade com o remoto e Git limpo, sem inserir o hash do próprio commit em si mesmo.

## Critérios A–I e proposta de encerramento da O12.6

| Critério | Evidência delimitada |
|---|---|
| A — 28 casos integrados | Matrizes preservadas e testes integrados na rodada consolidada |
| B — Incrementais homologados | Ordem/Decimal/seeds e contraexemplo F preservados; testes G.3 e novas comparações exatas nos tamanhos admissíveis |
| C — Integridade e replay | Toda nova célula qualificada conclui ambos; regressão dos contratos probatórios/checkpoints |
| D — Fallback seguro | ATR legado explícito, sem mudança de precisão; cadeias mistas e bloqueio de capacidade contabilizados |
| E — Históricos representativos | 14 famílias em 600/2.000 e seis cenários em 5.000, restritos às fixtures descritas |
| F — Limites classificados | Oito bloqueios observados em 5.000; bloqueios estáticos separados em tamanhos maiores |
| G — Contratos preservados | Arquivos da base congelados, históricos 201, catálogo 53/30 e todos os 1.328 IDs anteriores no validador |
| H — Desenvolvimento offline futuro | Entradas auditadas e casos pequenos disponíveis; memória operacional, identidade/consumo de eventos e orçamento adicional ainda exigem especificação/autorização |
| I — Roadmap | Gargalos e requisitos para grandes históricos, múltiplas estratégias, compartilhamento, reutilização e paralelismo documentados |

Propõe-se encerrar tecnicamente a O12.6 no alcance experimental demonstrado, mantendo
integral como referência/rollback e as opções experimentais explícitas. Aprovar não
significa liberar todos os indicadores em 10.000/100.000, produção, corretora ou estado
operacional. Não é necessário resolver toda alta escala para testar offline a O12.7,
mas seus fixtures devem caber nas cotas completas e não podem usar resultados bloqueados.

A [preparação O12.7](SF_O12_6G4_O12_7_PREPARATION.md) descreve memória e identidade
de eventos multitimeframe, candle de sinal, transições determinísticas, persistência
e restauração, separados dos estados matemáticos. Não implementa essas funções.
Aguardar avaliação humana da G.4, decisão formal de encerramento da O12.6 e nova
autorização antes de iniciar O12.7. Não há redesenho estrutural pendente necessário
para esta entrega; necessidades de produção ficam no roadmap, com escopo futuro próprio.
