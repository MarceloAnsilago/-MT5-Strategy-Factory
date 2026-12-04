# SF-O12.6F — Diagnóstico de escala

Diagnóstico offline de 04/12/2026, base `3f662dc`. Um diagnóstico concluído não significa
gargalo resolvido. Não se elevou qualquer cota nem se integrou um protótipo ao runtime.
Reprodução: `python tests/measure_factory_integration.py`. Dados completos em
[SF_O12_6F_COST.json](SF_O12_6F_COST.json).

## Reproduções seletivas e causas

**O12.5F.3, 5.000 observações.** As dez falhas históricas permanecem referenciadas no
JSON original; reproduzidos somente A e Ichimoku, uma execução por cenário. A tenta
135.058 entradas modeladas, com 35.000 células vetoriais planejadas e zero passes de
kernel concluídos. Ichimoku tenta 150.002 entradas, com 90.000 células planejadas,
antes de executar qualquer nó. Ambos excedem 100.000 entradas. Não se repetiu a bateria
dos dez cenários nem se atribuiu falha de memória a dados ou documentos inválidos.

**O12.6A, canonicalização em 2.000.** Reproduzida a consulta temporal que alimenta uma
SMA vetorial, usando a fachada congelada correspondente. Completam-se exatamente
1.211 provas; a consulta 1.212 ultrapassa 1 MiB. Há 1.047.916 bytes já canonicalizados,
35.111 entradas temporais, 74.781 entradas modeladas e 95.443 unidades de trabalho.
Portanto a primeira barreira é canonicalização, não o teto de memória ou trabalho.
Há zero passes de kernel concluídos: a prova é produzida durante a construção da fonte
histórica. Essa evidência afasta a hipótese de que bastaria otimizar o kernel SMA.

**O12.6E, Ichimoku M5 em 2.000.** Reproduzida a mesma composição, janelas 2/3/4 e
deslocamento 2. Primeiro bloqueio: tentativa de 101.966 entradas, trabalho 259.773,
zero provas temporais e zero passes de kernel concluídos. Uma segunda sonda limitada,
com o mesmo resultado, discrimina a soma exata:

| Componente na barreira | Entradas modeladas |
|---|---:|
| Vetores planejados, 14 buffers × 2.000 | 28.000 |
| Memo AST retido | 12.000 |
| Provas de fontes | 4.000 |
| Provas de buffers | 4.000 |
| Fingerprints AST | 6 |
| Tempos e hashes de M1 | 20.000 |
| Cache de barras | 2.000 |
| Slots e seus fechamentos | 4.002 |
| Reserva temporária do kernel seguinte | 27.958 |
| **Total tentado** | **101.966** |

O plano prunado tem quatro vetores concluídos antes de `SF_DONCHIAN` (middle). O valor
27.958 corresponde a 1.997 entradas elegíveis × 14 da fórmula de scratch congelada,
`n*(2*input_count + count(registry.buffers) + 6)`. Os quatro buffers declarados do
kernel são contabilizados mesmo quando só middle é solicitado. Há uma oportunidade
de investigar demanda/scratch mais precisos, mas não uma autorização para descontar
essa reserva sem demonstrar todas as alocações e segurança. A tentativa falha antes
da alocação do scratch; não mede RSS de 101.966 × 512 bytes.

## Medições atuais e observabilidade

Doze cenários canônicos em 600: onze disponíveis e uma ausência legítima de pivô na
fixture linear monotônica. A ausência não é false nem falha de capacidade. Em 2.000,
quatro casos selecionados: SMA, DEMA e condição complexa disponíveis; Ichimoku bloqueado.
Os 28 casos funcionais usam fixtures adequadas separadas, incluindo estruturas reais
sintéticas e períodos mensais completos: todos disponíveis e comparados com oráculos.

Exemplos de entradas em 600: SMA/EMA 14.429; DEMA 15.629; OBV 18.001;
Ichimoku 32.986; múltiplos buffers de Bollinger 21.517. Em 2.000: SMA 48.031,
DEMA 52.031 e condição complexa 50.015. São amostras, não limites universais.

O relatório separa construção/auditoria dos dados, admissão, planejamento, contexto,
avaliação incluindo provas, kernels, fontes, buffers, AST, seleção, canonicalização,
verificação e replay. Provas/consultas podem ser subintervalos inclusivos de avaliação;
não se somam tempos sobrepostos. Auditoria isolada repete parte da construção e também
não deve ser somada. Replay é medido nos 28 casos e não repetido em cada benchmark.

RSS é amostrado por `psutil` antes/depois da avaliação no processo Python; não é pico
do cenário, nem garante liberação imediata do heap. `tracemalloc` mede somente alocações
Python dos protótipos. Entradas modeladas × 512 são outra medida. Nenhuma das três
é apresentada como substituta das demais. Work conta o orçamento canônico, não FLOPs.

## Retenção necessária versus retenção atual

| Componente | Dependência matemática mínima candidata | Auditoria e implementação atuais |
|---|---|---|
| OHLC e volume | Janela solicitada e predecessores; origens explícitas podem exigir todo prefixo | Dataset, tempos e hashes de todo prefixo; provas rastreáveis |
| SMA/SUM, Bollinger | Janela p; soma e, para variância, estatística numericamente compatível | Vetor completo; estatística centrada e arredondamento congelados |
| EMA/SMMA | Semente e estado anterior exato | Vetor de origem e saída completos; histórico para seleções arbitrárias |
| RSI/ATR/ADX | Predecessor, médias/estados e contadores de warmup | Cadeias vetoriais; métodos e sementes precisam sobreviver a checkpoints |
| MACD/DEMA/TEMA | Estados de cada estágio, dependências e atrasos | Intermediários e aliases retidos pelo plano/executor |
| Donchian/Ichimoku | Janelas de máximos/mínimos e atraso explícito | Extremos em fontes derivadas, vetores e scratch conservador |
| OBV/CUMSUM | Acumulador e predecessor desde origem declarada | Ausência na origem invalida continuidade; não iniciar arbitrariamente depois |
| VWAP | Somas compatíveis de preço-volume e volume; janela/origem/sessão | Reset explícito; estados e evidências de fonte devem permanecer resolvíveis |
| SAR/Supertrend/HiLo | Regime, extremos/AF ou ATR/bandas e antecedentes da fórmula | Estado matemático recorrente, sem ser estado de negociação |
| Sequências booleanas | Últimas N observações e agregados/última ocorrência | B já compartilha observações e janelas locais |
| Pivôs/fractais | L+R+1 para confirmação; catálogo de estruturas consultadas | Origem, confirmação e disponibilidade; busca limitada não pode perder candidatos |
| Interações | Predecessor, zona prévia, referências congeladas e janela de eventos | Geometria/provas completas D; memória de prova não é posição financeira |
| Seleções | Índice de sessão, slots esperados e valores históricos demandados | Planos locais E; seleção arbitrária impede descartar todo passado sem backing verificável |

Vetores mortos após o último consumidor, duplicação de metadados e reservas genéricas
são candidatos à revisão. “Desnecessário matematicamente” não significa “descartável
para auditoria”. Um armazenamento segmentado resolvível pode tirar dados da memória
quente sem apagar evidência, mas não foi implementado nem alterou CAS.

Janelas finitas poderiam recuperar disponibilidade depois de p observações íntegras,
conforme fórmula; o executor vetorial atual mantém bloqueio após lacuna. Highest/Lowest
locais já podem recuperar quando a própria janela está íntegra. EMA/SMMA, estados
SAR/Supertrend/HiLo e acumuladores de origem não admitem reinicialização silenciosa.
RSI/ATR/ADX precisam de política explícita para suas sementes/recorrências. Não foi
implementada recuperação genérica nem removido Missing para obter um resultado.

## Protótipos isolados e precisão

Somente `tests/offline_scale_prototypes.py`, sem importação pelo pacote canônico:
SMA por soma móvel, EMA por estado, extremos por deques, contagens booleanas e registros
imutáveis compartilhados. Eles não são outra infraestrutura de execução permanente.

SMA e EMA coincidem exatamente no vetor auditado de 600 valores, sob comparação Decimal
sem tolerância. Extremos e contagens coincidem com janelas calculadas independentemente.
Checkpoints EMA antes/depois do warmup preservam saída e continuidade no teste; reiniciar
sem checkpoint ou alterar o estado diverge. Gaps continuam bloqueantes nos protótipos.
O checkpoint numérico sozinho não comprova a origem do estado: precisa do prefixo fixado
e replay/validação de estado antes de futura adoção.

Contraexemplo SMA p=3: `[1e25,1e-20,-1e25,7]`. A soma integral aprovada em precisão 34
produz zero na primeira janela; a soma móvel em precisão 128 preserva 1e-20 e produz
3,333…e-21. Classificação **divergente**. Nem maior precisão implica equivalência ao
contrato congelado. O seed float do vetor comum difere em aproximadamente
7,39e-15 do Decimal aprovado; **divergente**, sem tolerância para ocultar a diferença.
Equivalência de todos os domínios de todos os kernels permanece **inconclusiva**.

Os quatro protótipos numéricos foram medidos efetivamente em 600, 2.000, 5.000,
10.000, 50.000 e 100.000 entradas, retendo apenas as janelas/estado dos cálculos.
Em 100.000, os picos Python rastreados ficaram entre cerca de 1,6 e 5 KiB. Isso exclui
dataset, calendário, provas históricas, política de disponibilidade e admissão canônica;
não demonstra que o runtime da Factory processe 100.000 candles nessa memória.

Para o canônico com base M1, N candles M5 implicam 5N linhas e pelo menos 10N entradas
só para tempos e hashes. Em 10.000 M5, isso já consome todo o teto de 100.000 antes
de slots/vetores/provas. Em 50.000/100.000, o limite inferior é 500.000/1.000.000 entradas.
São diagnósticos estáticos; não se tentaram essas execuções inviáveis nem se ampliaram cotas.

## Compartilhamento e evidências

Experimento estrutural com candidatos parcialmente repetidos, sem executá-los como lote:

| Candidatos | Dependências declaradas/únicas | Reutilização potencial |
|---|---|---:|
| 1 | 4/4 | 0% |
| 10 | 40/11 | 72,5% |
| 32 | 128/11 | 91,40625% |
| 100 | 400/11 | 97,25% |
| 1.000 — projeção estática | 4.000/11 | 99,725% |

As chaves incluem instrumento, timeframe, dataset, calendário/revisão/TZif, fórmula,
versão, parâmetros, proveniência, disponibilidade, origem e warmup. A compactação
experimental retém todos os payloads e referências; adulteração e referência não
resolvida são recusadas. Em um candidato, o overhead de referências **aumenta** bytes;
em 100, a serialização compartilhada economiza aproximadamente 76%. O custo de
identificação e os bytes exatos estão no JSON. Células de vetores hipoteticamente
evitadas são projeções estruturais, não memória/RSS poupada numa execução real.

Não há cache global, compartilhamento de estado operacional, mudança CAS ou alegação
de capacidade de 1.000 estratégias. A futura chave também precisará fixar política de
precisão/checkpoint e domínio integral; igualdade visual de nome não autoriza compartilhar.
