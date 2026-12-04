# SF-O12.6C — Estruturas de preço e referências estruturais causais

Entrega exclusivamente offline de 04/12/2026 para avaliação humana. Base conferida:
`742b1fa2d4c94e6f80c440f2b3795de679817c9f`, branch `sf-o12-offline`, limpa e sincronizada
após fetch; 671 testes registrados como aprovados, 201 hashes históricos íntegros e
catálogo preservado de 53 componentes públicos/30 auxiliares privados.

## Arquitetura e versões

Fachada canônica opt-in `indicator_library_v6`: sf-library-6, sf-expression-14, sf-types-7,
sf-buffer-demand-6, sf-library-snapshot-6 e sf-structural-1. Os sete kinds estruturais
ficam em catálogo separado de sf-indicators-7. Todos os contratos anteriores permanecem
acessíveis e congelados, sem migração automática. Perfis legacy/composition_offline mantidos.

O runtime estrutural estende o runtime booleano B, que estende o temporal A. Reutiliza
o mesmo avaliador AST, valores vetoriais, calendário, seleção de slots, contexto integrado,
orçamento de hashes, Missing e controles de trabalho/memória. Não há segunda linguagem,
segundo calendário ou novo avaliador de indicadores. Grafo, tipos, planejador e executor
versionados preservam as interfaces congeladas; não houve refatoração geral de execução.

## Operadores estruturais e matemática

| API conceitual / kind AST | Resultado |
|---|---|
| PivotHigh(X,L,R) / `pivot_high` | Evento booleano de confirmação de topo estrito |
| PivotLow(X,L,R) / `pivot_low` | Evento booleano de confirmação de fundo estrito |
| FractalHigh(X) / `fractal_high` | Mesmo cálculo de PivotHigh(X,2,2) |
| FractalLow(X) / `fractal_low` | Mesmo cálculo de PivotLow(X,2,2) |
| NthConfirmedPivot / `confirmed_pivot` | Valor original da n-ésima estrutura confirmada |
| Referência por origem / `pivot_at_origin` | Valor do candle indicado, somente se confirmado |
| Linha estrutural / `structural_line` | Valor ou inclinação entre dois pontos confirmados |

PivotHigh exige X central estritamente superior a todos os L valores anteriores e R
posteriores; PivotLow exige inferioridade estrita. L e R são positivos, independentes,
discretos e limitados. L=5/R=2 e L=3/R=7 são válidos. Empate à esquerda ou à direita,
platô e série constante impedem confirmação. Não existe epsilon oculto, escolha de ponta
do platô, variante proprietária ou ZigZag com revisão retroativa.

Pivôs/fractais retornam **evento booleano**, não valor numérico sentinela. Seus registros
confirmados ficam disponíveis no snapshot; `confirmed_pivot`/`pivot_at_origin` extraem
o valor com a dimensão original. Fractais preservam identidades públicas distintas, mas
a consulta canônica normaliza para pivô 2/2 e compartilha resultado, observações e prova.
Não se declara equivalência integral com fractais nativos/proprietários de plataformas.

Todo nó declara instrumento, timeframe, fórmula exata do catálogo, `sampling: closed_expected`
e `availability: strict_full_window`. Pivôs usam `arg` numérico, `left`, `right` e
`equality: strict`; fractais omitem left/right. Referências confirmadas recebem em `arg`
um descritor explícito de pivô/fractal. Não se confunde qualquer booleano com descritor.

## Origem, confirmação e disponibilidade

Na decisão, seleciona-se a última âncora fechada do timeframe declarado. O centro está R
observações esperadas antes da âncora; essa âncora é o candle de confirmação. A janela
L+R+1 inteira é avaliada causalmente, expressão por expressão, nos respectivos fins de slot.

Exemplo manual [1,2,5,3,2], L=R=2: origem no terceiro candle, confirmação no quinto.
O evento só pode ocorrer depois do fechamento do quinto. Antes disso, não se utiliza o
valor como topo confirmado. A origem não recebe sinal preenchido retroativamente.
O identificador do slot registra o candle; os campos origin/confirmation registram seu
instante de referência fechado. Disponibilidade da estrutura é o fechamento de confirmação.

`pivot_at_origin` aceita `origin_offset` relativo à âncora fechada atual. Se offset<R,
retorna `structure_not_yet_confirmed`, com o candle de origem conhecido e sem inventar
confirmação futura. Se já houve tempo de confirmação, reavalia o pivô no instante correto:
um candidato recusado produz `origin_not_a_confirmed_structure`; dependências ausentes
continuam com seu motivo próprio. O operador não antecipa dados nem transforma candidato
em estrutura confirmada. Ele torna explícita a distinção pendência/recusa/indisponibilidade.

Depois de confirmar, a referência ao último topo/fundo pode persistir em candles seguintes,
mas o evento de confirmação não persiste automaticamente. Changed, BarsSince, CountTrue,
ConsecutiveTrue e CrossAbove/CrossBelow existentes continuam disponíveis para composição.

## Busca limitada e estruturas anteriores

`confirmed_pivot` usa `order` 1=mais recente, 2=anterior etc.; `max_lookback` é o maior
offset de **confirmação**, inclusivo. Busca 10 examina as confirmações em offsets 0..10;
também precisa das observações L/R e do warmup da expressão de origem. Busca zero examina
somente a confirmação na âncora. Nenhuma busca parte ilimitadamente do início do dataset.

A ordem é por confirmação decrescente, com uma origem possível por confirmação para um
descritor fixo. Portanto não há empate de confirmação dentro da mesma consulta. Consultas
high/low e descritores distintos permanecem separadas; não se cria desempate arbitrário
entre fontes diferentes nem se exige alternância entre topo e fundo.

A política inicial exige disponibilidade integral de todas as janelas candidatas da busca,
inclusive quando um evento recente já foi encontrado. A prova registra os eventos false/true
e as indisponibilidades relevantes. Não se pula um candidato ausente para encontrar outro.

| Situação | Resultado |
|---|---|
| Evento confirmado no candle atual | true disponível e registro confirmado |
| Janela completa sem pivô nesse centro | false disponível |
| Estrutura n-ésima encontrada | Valor original disponível e referência ao registro |
| Busca completa com estruturas insuficientes | unavailable, `no_confirmed_structure_in_window` |
| Origem indicada ainda sem R posteriores fechados | unavailable, `structure_not_yet_confirmed` |
| Origem indicada recusada após confirmação possível | unavailable, `origin_not_a_confirmed_structure` |
| Histórico insuficiente, lacuna ou expressão indisponível | unavailable com motivo propagado |
| Dimensão/documento inválido | InvalidDocument |
| Cota computacional excedida | EvaluationLimitError, sem resultado parcial disponível |

Não existem preços substitutos zero, −1 ou infinito. Missing nunca se converte em false.

## Composições reutilizadas

HigherHigh = último topo > topo anterior; LowerHigh usa <. HigherLow/LowerLow aplicam
a mesma comparação aos fundos. Igualdade resulta false nas comparações estritas; ausência
de estruturas suficientes resulta unavailable. A separação entre ocorrências usa order
parametrizável. São ASTs de comparação e referências, sem kernel adicional.

Demonstradas: HigherHigh AND HigherLow, LowerHigh AND LowerLow, HigherHigh AND LowerLow
e LowerHigh AND HigherLow. Não se impõe classificação universal de tendência nem se
declara oportunidade de negociação. Condições persistentes não viram eventos automaticamente.

Último fundo/topo **de preço** pode ser denominado referência matemática de suporte/resistência.
Isso não promete reação de mercado. Highest/Lowest, máxima/mínima da sessão anterior e
referências diárias reutilizam os operadores históricos/calendário aprovados. Níveis fixos,
históricos, dinâmicos e confirmados conservam suas diferentes definições e disponibilidades.
Não há agrupamento subjetivo, zonas, tolerâncias ou contagem de interações.

Retração/interpolação: Level(A,B,f)=A+f×(B−A), com f escalar explicitamente tipado.
Fatores 0,25/0,382/0,5/0,618/0,75 são possíveis, sem impor Fibonacci. Direção depende da
ordem A/B. Exemplos: 50%/75% da amplitude de candle, fundo/topo confirmados, amplitude
diária e referências históricas/sessão anterior. Valores fora de [0,1] são extensões
matemáticas explícitas, não frações silenciosamente limitadas ou alteradas.

Projeção: Base+Distance×Multiplier, com base em preço, distância de preço compatível e
multiplicador escalar. O sinal do multiplicador/distance define a direção. Demonstradas
amplitude de candle, distância entre estruturas e extensão acima/abaixo de referência.
Nenhuma conversão implícita de pontos/ticks/percentual; nenhum stop, target ou ordem operacional.
Esses dois mecanismos reutilizam aritmética, sem kernels redundantes.

Também validados Close versus topo/fundo confirmado, distância preço–nível, Delta de
referência, BarsSince/CountTrue de confirmação, ConsecutiveTrue estrutural, CrossAbove
existente sobre nível disponível e comparações com retração/linha. O cruzamento genérico
não constitui mecanismo específico de interação da etapa D.

## Linhas estruturais

`structural_line` recebe dois valores explicitamente referenciados a estruturas confirmadas
compatíveis, `axis: observations`, `target_offset` relativo à âncora fechada e `output`
value ou slope. Os pontos são ordenados pelo candle de origem. Coordenadas são ordinais
do calendário do mesmo instrumento/timeframe, não minutos decorridos nem ângulo visual.

Slope=(Yb−Ya)/(Ib−Ia); Value(I)=Ya+Slope×(I−Ia). Unidades originais são preservadas;
inclinação de preço usa price_per_bar e amostragem explícita. Pontos com eixo coincidente
são recusados estaticamente quando idênticos, ou ficam indisponíveis com
`coincident_structural_points` quando a coincidência depende dos dados. Contextos de
instrumento/timeframe/calendário incompatíveis não podem definir a mesma linha.

A linha só pode ser consultada após ambas as confirmações. offset zero avalia/projeta no
último candle fechado atual. Um target_offset passado permite interpolar ou extrapolar
um ponto histórico **como informação calculada agora**: não altera o instante da decisão
ou de disponibilidade nem preenche um sinal antigo. AtOffset aplicado à expressão inteira
reevalua causalmente sua disponibilidade naquela decisão passada, respeitando a cota de
profundidade. Na amostra manual, origens 9/11 com valores 20/22 dão slope=1 e valor 23 em
12; alvo 10 interpola 21, conhecido somente após a segunda confirmação.

Eixo por segundos/tempo decorrido e dimensões de inclinação de ordem superior não foram
implementados. Solicitações incompatíveis são recusadas; não há mistura implícita dos eixos.

## Tipagem, calendário e multitimeframe

sf-types-7 acrescenta metadados internos do descritor estrutural e de seu contexto, mantendo
todas as regras sf-types-6. Extrair valor não muda a dimensão nem apaga proveniências.
Pivôs aceitam High/Low/Close, médias, RSI, OBV, indicadores compostos e expressões numéricas
compatíveis. Pivô de RSI continua escalar; OBV continua volume assinado com sua origem.
Eles não viram nível financeiro de preço. Booleanos e contagens/offsets temporais são
recusados como magnitudes de pivô; projeções não tratam contagem como distância financeira.

Resultados estruturais não são automaticamente liberados como fontes numéricas de outros
indicadores. Consultas ficam na raiz e nas subexpressões temporais/booleanas autorizadas,
preservando as restrições anteriores. Todos os operandos e ramos necessários continuam estritos.

L/R e buscas contam observações esperadas do calendário. Não são intervalos fixos de relógio.
Feriados, finais de semana, pausas, overnight e DST não causam reset implícito; uma lacuna
real impede confirmação quando pertence à janela necessária. Não se recuperam cadeias
recursivas nem se truncam origens/warmups para caber nos limites.

Preço M5 versus topo H1 confirmado e preço M15 versus fundo D1 são consultas causais
explícitas. R=2 em H1 exige dois candles H1 posteriores fechados; nunca dois M5. Cada
valor/confirmação superior só aparece quando disponível, sem H1/D1 forming ou resampling
implícito. Os testes usam o avaliador de calendário anterior como oráculo de valores H1.

`temporal_requirements()` informa máximos de cada operador, mínimos por buffer e, quando
todos os contextos coincidem, o mínimo e máximo transitivo de observações da raiz. Por
exemplo X de um candle, L=2/R=2/busca=10 exige 15 observações; domínio de L até 5 exige
18. Para contextos mistos, esse escalar é None: não se somam contagens H1 e M5. Calendário
e provas selecionadas continuam a autoridade sobre cobertura e presença de estruturas.
Histórico suficiente não garante que existam n ocorrências de um pivô estrito.
Essas contagens são limites conservadores de dependências, sem promessa de minimalidade:
a referência por origem pode reservar a margem completa do descritor antes do deslocamento.
Mais histórico também não elimina a espera dos R candles posteriores à origem indicada.

## Provas, identidades e reutilização

O snapshot novo inclui o grafo completo, fontes estruturais canônicas com tipo/proveniência,
parâmetros e identidades; observações numéricas completas com ordinal/slot/referência,
disponibilidade, status, valor/motivo e prefixo causal; registros confirmados com fonte,
fórmula, L/R, observações esquerda/centro/direita, origem, confirmação e disponibilidade;
e provas de consultas, buscas e linhas com referências resolvíveis. Provas temporais,
booleanas, de buffers e de fonte anteriores continuam presentes.

SHA-256 identifica payloads canônicos completos, sem substituir seus conteúdos. O grafo
normalizado e os parâmetros ficam amarrados às provas; prefixos incluem as fontes de volume
quando utilizadas. `structural_runtime.verify_bundle` estende a verificação booleana B,
resolve referências, checa integridade/ordem/contiguidade e recalcula pivôs, seleção n-ésima
e linhas. `replay_bundle(snapshot,dataset)` reavalia com o dataset/calendário fixados e
compara os registros e provas. A integridade não certifica por si só a verdade de fonte
externa; replay exige o dataset original. Não se reescreveram contratos históricos.

As identidades públicas consideram fórmula, variante, fonte, valores/domínios de parâmetros,
contexto, igualdade, disponibilidade, janela, calendário e eixo/alvo da linha. Aliases
matemáticos explícitos compartilham somente no cache da avaliação corrente. Não se presume
equivalência algébrica geral. Fontes, buffers, observações sobrepostas, eventos e buscas
de ordens diferentes são compartilhados por identidade; não há cache global ou memória
operacional persistente. O mesmo topo usado por distância/comparação/projeção é calculado
uma vez por âncora, sem reconstruir o indicador por deslocamento.

## Limites e fundamento

| Cota nova/específica | Valor |
|---|---:|
| L e R independentes | 1..8 cada; no máximo 17 observações por pivô |
| Ordem da estrutura | 1..8 |
| Busca/offset de origem | 0..64; até 65 confirmações e extensão L/R |
| Referências/operadores estruturais declarados | 12, dentro do total temporal 16 |
| Profundidade combinada estrutural/temporal/booleana | 3 |
| Alvo relativo da linha | 0..255 |

L/R até 8 cobrem os assimétricos solicitados sem duplicar o limite de janela anterior.
Busca 64 com lados máximos pode precisar de 81 observações de uma fonte; buffers incluem
warmup adicional. As cotas são limites de admissão, não promessa de disponibilidade.

Todos os custos usam os orçamentos compartilhados: 4.096 registros combinados, 4.096
unidades de expansão conjunta, 1 MiB de canonicalização temporal, 128 KiB por valor,
2.000.000 de trabalho, 100.000 entradas modeladas de 512 bytes. Fontes/observações/estruturas
e tabelas de buscas entram na mesma cota de registros das consultas/provas e dos booleanos
de B; não recebem cotas independentes adicionais. Reservas de memória incluem registros,
referências, caches e temporários, além dos vetores/contextos anteriores. Construção de
provas, hashes e consultas recebem cobrança de trabalho. Domínios completos e expansão
multiplicativa são validados antes da execução; perfis estruturais/efetivos anteriores
permanecem sem aumentos. Memória modelada não é RSS nem garantia de produção.

## Medições e históricos longos

`python tests/measure_structures.py` gera `SF_O12_6C_COST.json`, uma amostra por cenário
em 600 e 2.000 observações. Validação, planejamento e contexto são fases separadas;
avaliação estrutural, fontes e provas possuem instrumentação. Métricas inclusive incluem
chamadas aninhadas e canonicalização: não se somam fases sobrepostas para deduzir o total.
Tempos locais são diagnósticos, e a verificação posterior do pacote não integra o tempo
da avaliação medido. Não se alega capacidade de produção.
O JSON separa contagens de provas de fonte, buffer, consultas temporais, observações
booleanas, observações estruturais e estruturas confirmadas; unique_proofs soma esses
registros das tabelas. Definições/metadados são informados separadamente pelo verificador.
Uma auditoria adicional completou essas contagens sem alterar as amostras de tempo;
todos os resultados, trabalhos e picos modelados dos 36 casos coincidiram com a medição.

Os 18 cenários completam nos dois tamanhos: 17 disponíveis e um com ausência confirmada
de estrutura D1 na janela integralmente disponível. Esse caso é unavailable por
`no_confirmed_structure_in_window`, sem bloqueio de capacidade ou substituição por false.

| Caso | 600: ms / entradas / bytes canônicos | 2.000: ms / entradas / bytes canônicos |
|---|---|---|
| Pivô isolado | 135 / 9.804 / 5.788 | 418 / 32.204 / 5.822 |
| Terceira estrutura | 137 / 11.086 / 37.541 | 424 / 33.486 / 37.694 |
| HigherHigh AND HigherLow | 180 / 14.484 / 82.257 | 537 / 41.084 / 82.556 |
| Preço versus linha | 164 / 12.988 / 44.300 | 528 / 39.588 / 44.454 |
| Nível compartilhado | 205 / 14.716 / 39.497 | 622 / 45.516 / 39.653 |
| Persistência estrutural | 177 / 15.650 / 113.995 | 535 / 42.250 / 114.327 |
| Pivô de DEMA | 224 / 16.452 / 38.725 | 722 / 52.059 / 38.886 |
| Pivô de OBV | 377 / 18.003 / 38.750 | 1.203 / 60.003 / 38.909 |

Uma busca de 21 confirmações usa 23 observações únicas com L=R=1; diferentes ordens
compartilham os mesmos eventos. A composição de tendência usa 46 observações, 16
estruturas confirmadas e 46 consultas efetivas na fixture, em vez de duplicar o cálculo
por consumidor. Custos permanecem limitados pela janela, enquanto os vetores numéricos
anteriores continuam crescendo com o histórico.

**Pendência de escala de prioridade alta:** a referência F.3 (0/10 disponíveis em 5.000)
permanece preservada, sem repetir essa rodada. O caso de A foi reproduzido em 600/2.000:
34.203 entradas em 600; em 2.000, limite de 1 MiB após 1.211 provas, com 74.781 entradas
modeladas. C não resolveu retenção geral. Compartilhar evidências estruturais limitadas
evita duplicação local, mas não homologa vários anos. Streaming/retenção seletiva e revisão
geral de provas continuam pendentes; não houve truncamento recursivo, descarte de evidência
necessária, aumento automático de orçamento ou refatoração ampla.

## Validação e encerramento

Testes direcionados: `python -m unittest discover -s tests -p test_structures.py -q`.
Rodada consolidada: `python tests/validate_structures.py`. Exemplos e requisitos estão em
`SF_O12_6C_EXAMPLES.json`; classificação individual A–BT, contagens e hashes constam da
validação. Expectativas usam vetores manuais, uma referência simples independente para
eventos/n-ésima ocorrência, e avaliadores congelados para indicadores e calendário.
Subtests não são contados como testes distintos. Diagnósticos/adiamentos não são anunciados
como funcionalidades aprovadas.
Rodada consolidada aprovada: **777 testes distintos**, sendo 671 anteriores e 106 novos,
sem falhas, erros ou testes ignorados, em 82,564 segundos. Os 72 casos A–BT resultaram
em 62 aprovações funcionais e dez diagnósticos concluídos. Os 201 hashes históricos foram
conferidos antes e depois; contratos/evidências e catálogo 53/30 permaneceram intactos.

Matriz Setup019 e seu bloqueio formal preservados; roadmap recebe somente complemento
aditivo de capacidades realmente demonstradas. Não se inventaram regras faltantes de
estratégias nem se declara setup completo: ordens, forming, horários, estados e gerenciamento
permanecem pendentes. Nenhum EA exclusivo ou uso financeiro operacional foi criado.

Para D, níveis estruturais deverão ser consumidos distinguindo o que já era conhecido
antes do candle do que confirmou em seu fechamento. Touch/Breakout/Rejection/Retest/
TouchCount precisam de tolerância dimensional, direção, referência fixa/dinâmica,
identidade do ponto/nível, política para mudança de nível e contagem de interações distintas.
Distância matemática já é composição; ela não define por si uma interação ou zona.
Nada desses operadores foi implementado nesta autorização.

Fora do escopo: ZigZag revisável, padrões subjetivos, agrupamento de níveis, interações
específicas, seleção por horário, Ichimoku deslocado, forming, memória operacional, ordens,
stops/risco, motor criativo, AG, UI, geração MQL5 e Renko/boxes. Zero subagentes, MCP MT5,
Rico, compilação/backtest/paralelismo nativo, alteração GeraSet/Uni.mql5, CAS/templates,
migração automática ou merge. C encerra para avaliação humana; D não foi iniciada.
