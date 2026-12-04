# SF-O12.6B — Sequências booleanas e persistência

Entrega offline de 04/12/2026 para avaliação humana. Base aprovada e conferida:
`ef7abceb6d69df3b2e22bdeb54eb81b562761dc6`, branch `sf-o12-offline`, limpa e
sincronizada após fetch; 585 testes distintos aprovados na evidência A, 201 hashes
históricos íntegros e catálogo inalterado de 53 componentes públicos/30 privados.

## Superfície versionada

`indicator_library_v5` é a extensão canônica opt-in, com perfil obrigatório `legacy`
ou `composition_offline`. Contratos: sf-library-5, sf-expression-13, sf-types-6,
sf-buffer-demand-5, sf-library-snapshot-5, sf-sequence-1 e sf-boolean-series-1.
sf-indicators-7 não recebe indicadores novos. Todas as versões anteriores permanecem
congeladas; não existe migração automática. A nova versão reutiliza kernels, calendários,
contexto integrado, planejador de buffers e runtime temporal da etapa A.

O grafo, os tipos e a fachada/executor têm módulos versionados novos para não mudar as
interfaces congeladas. `SequenceRuntime` estende `TemporalRuntime`: âncoras, slots,
seleção, avaliação AST, Missing, limites e orçamento de hashes são os mesmos mecanismos.
Não há segundo calendário, avaliador de indicadores ou infraestrutura de resampling.
Documentos aceitam somente JSON limitado; nenhum callback fornecido pelo usuário.

## Convenções e fórmulas

B[0] é a expressão inteira reavaliada no fim da âncora fechada atual. B[i] é a expressão
inteira no fim da i-ésima observação fechada esperada anterior. N é quantidade de
observações nos quatro operadores de janela; Rising/Falling continuam usando N transições
e N+1 observações. Não há forming, reset de sessão, seleção por relógio ou busca ilimitada.

| Operador / AST | Resultado |
|---|---|
| ConsecutiveTrue / `consecutive_true` | Todos B[0..N−1] verdadeiros |
| AllTrue / `all_true` | Exatamente a mesma semântica de ConsecutiveTrue |
| CountTrue / `count_true` | Soma dos B[0..N−1] verdadeiros, inteira |
| AnyTrue / `any_true` | Pelo menos um B[0..N−1] verdadeiro |
| BarsSince / `bars_since` | Menor i em [0,max_lookback] com B[i]=true |

ConsecutiveTrue não exige que B[N] seja false, nem detecta exclusivamente o início de
uma sequência. [false,true,true,true], em ordem cronológica, produz true para janela 3
e false para janela 4. CountTrue([true,false,true,true,false],5)=3; cinco candles
consecutivos true contam cinco observações, sem inferir cinco eventos distintos.
AnyTrue equivale a CountTrue>0 quando a janela está integralmente disponível.

BarsSince usa deslocamento máximo **inclusivo**: max_lookback=10 exige 11 observações,
offsets 0..10. Evento na âncora dá 0; no candle anterior, 1. Uma condição persistente
true mantém BarsSince=0; uma condição de cruzamento só é true no candle correspondente,
e a distância cresce após o evento. Não se transforma persistência em evento.

Todos os nós declaram `kind`, `formula`, `instrument`, `timeframe`,
`sampling: closed_expected`, `availability: strict_full_window` e `arg` booleano.
Janelas usam `period`; BarsSince usa `max_lookback`. Fórmulas exatas são fornecidas por
`sequence_registry()`. AllTrue e ConsecutiveTrue preservam AST/identidades públicas
distintas, mas normalizam para o mesmo agregado matemático no cache local; não há
kernel duplicado. CountTrue/AnyTrue/AllTrue reutilizam estatísticas de janelas equivalentes.

## Disponibilidade estrita e ausência de ocorrência

True, false e unavailable têm representações diferentes. Todos os valores da janela
são necessários, inclusive em AnyTrue com um true conhecido e em AllTrue com um false
conhecido. Os ramos booleanos internos continuam estritos. Uma lacuna OHLC no slot
esperado torna a observação indisponível mesmo que uma expressão constante fosse true.
Nenhuma ausência é pulada, substituída ou convertida em false/zero.

BarsSince também exige disponibilidade integral da janela nesta variante conservadora.
Um evento true na âncora não permite ocultar uma ausência mais antiga dentro da janela.
Não se implementou busca antecipadamente encerrada no primeiro evento.

| Situação | Resposta |
|---|---|
| Janela integral disponível e ocorrência encontrada | Inteiro de offset disponível |
| Janela integral disponível sem ocorrência | unavailable, `no_occurrence_in_window` |
| Cobertura/observações anteriores insuficientes | unavailable, `insufficient_history` |
| Slot esperado com ausência real | unavailable com motivo da lacuna |
| Expressão/indicador necessário indisponível | unavailable com motivo propagado |
| Documento/tipo/domínio inválido | InvalidDocument na admissão |
| Trabalho/memória/canonicalização/cota excedida | EvaluationLimitError, sem resultado completo |

`no_occurrence_in_window` significa somente que não houve true na janela pesquisada.
Não afirma que nunca houve evento no dataset. O consumidor deve inspecionar status e
motivo, preservando a ausência; não pode usar 0, −1, infinito ou limite+1 como sentinela.
Como nas interfaces anteriores, valores numéricos da Evaluation usam Decimal; o tipo
semântico CountTrue/BarsSince é inteiro exato, e suas provas usam inteiros JSON.

## Série booleana causal e resolução das provas

Cada consulta materializa somente as observações requeridas. O snapshot novo contém:

* `boolean_graph`: documento normalizado completo, para resolver fontes, parâmetros,
  fórmulas e dependências do grafo; sua identidade integra as definições.
* `boolean_definitions`: expressão canônica com referências a identidades de buffers,
  instrumento, amostragem, calendário, identidade dos parâmetros, dependências e
  proveniências. Expressões e parâmetros não são substituídos apenas por hashes.
* `boolean_observations`: payload completo de cada observação única, com identidade,
  definição/expressão, parâmetros, instrumento, timeframe, calendário, slot esperado,
  ordinal do calendário, referência, disponibilidade, status, bool ou null, motivo,
  proveniência e prefixo causal da fonte.
* Provas agregadas: operador/variante, fórmula, janela, política, contexto, decisão,
  âncora, disponibilidade, resultado/motivo e referências ordenadas às observações.
  As provas temporais de A, de buffers e de fonte continuam presentes.

O identificador de cada registro é SHA-256 do payload canônico completo sem o próprio
identificador. `verify_bundle(snapshot)` resolve todas as referências, verifica hashes,
amarração ao grafo/parâmetros/calendário, ordem/contiguidade, tipos de disponibilidade e
recalcula os resultados agregados a partir das observações. Isso verifica integridade
e relação agregado–observações; não certifica a veracidade de um dataset externo.
`replay_bundle(snapshot,dataset)` resolve também as cadeias de fonte e fórmulas mediante
reavaliação com o dataset/calendário fixados e compara definições, observações e provas.
O pacote é autocontido quanto à definição e resolução das referências; o replay dos
preços exige fornecer o dataset original, assim como as evidências de fonte anteriores.

As provas usam referências compartilhadas a registros completos; não se descartam
observações necessárias nem se oferece um hash sem resolução. A disponibilidade
registrada é o instante fechado no qual a condição foi avaliada e ficou comprovada,
podendo ser conservadora em relação ao primeiro instante possível para um valor H1 repetido.
Slots insuficientes que não podem ser selecionados produzem prova agregada indisponível,
sem inventar observações ou valores para esses instantes.

## Tipagem e proveniência

ConsecutiveTrue/AllTrue/AnyTrue retornam booleano. CountTrue retorna inteiro de contagem;
BarsSince retorna inteiro de deslocamento, quando disponível. sf-types-6 preserva as
regras sf-types-5 e acrescenta `observation_context=(instrumento,timeframe,calendário,papel)`
para distinguir count de offset e os contextos de amostragem. Contagens M5 e H1, ou count
e offset, não são intercambiáveis implicitamente. Constantes/parâmetros inteiros sem
contexto podem vincular-se à comparação. Constante escalar fracionária não representa
contagem; os exemplos especificam `type: integer` para limites de CountTrue.

Contagens conservam todas as proveniências transitivas e contextos do booleano, mas não
se tornam volume financeiro: seu campo de volume financeiro é None. Não há mistura de
volume real e ticks nas operações numéricas internas. Não se permite multiplicar preço
por uma contagem como conversão financeira implícita, converter contagem em percentual
ou apagar suas unidades pelo uso de fonte numérica. Aritmética compatível de inteiros
add/sub/min/max/abs mantém o contexto; transformações temporais de contagens ficam
limitadas a AtOffset e Changed. Taxas e demais regras dimensionais de A são preservadas.

Nenhum resultado de sequência, mesmo inteiro ou em ramo condicional, é liberado como
`numeric_source` para indicadores. Não se cria fonte booleana numérica nem vetor completo
de condições. As restrições multitimeframe das fontes numéricas temporais anteriores
também permanecem. Raízes e subexpressões de consulta podem compor as sequências normalmente.

## Composição, histórico e calendários

São aceitas comparações, indicadores, cruzamentos, Rising/Falling, Changed, AND/OR/NOT,
condições multitimeframe e múltiplas proveniências. Exemplos obrigatórios executados:

1. ConsecutiveTrue(ADX>25,5), ADX escalar no contrato vigente.
2. CountTrue(RSI<30,10)>=inteiro(3).
3. AllTrue(Close>EMA20 AND Close>EMA50,4).
4. AnyTrue(CrossAbove(EMA9,EMA21),5).
5. BarsSince(CrossBelow(Close,Supertrend),20).
6. ConsecutiveTrue(Rising(OBV,2),3).
7. ConsecutiveTrue(BollingerPercentB<20,3), %B escalar 0..100 no contrato vigente.

Também são validados CountTrue de ConsecutiveTrue, persistência de comparação de CountTrue,
AtOffset de CountTrue, sequências de condições compostas e alterações booleanas.
Domínios inteiros discretos completos são validados antes da poda, incluindo seus máximos
de histórico/expansão. Atribuições atuais, domínios e restrições conservam suas identidades.

Uma janela N acrescenta N−1 observações à dependência; BarsSince acrescenta max_lookback.
Os operadores aninhados somam dependências transitivas em um mesmo contexto e multiplicam
conservadoramente a expansão de consultas. `temporal_requirements()` informa caminhos
máximos por operador e mínimos de buffers por contexto; não soma contagens M5 e H1 em um
único escalar. A seleção efetiva do calendário continua a autoridade para cobertura MTF.

ConsecutiveTrue(Close_M5>EMA20_H1,5) usa cinco âncoras M5 e somente a EMA H1 fechada em cada
instante. O valor H1 se repete entre fechamentos e atualiza no fechamento H1; a operação
em cinco âncoras H1 é outra consulta e outra unidade temporal. Não existe resampling
implícito nem uso do fechamento futuro H1. Prefixos futuros válidos não mudam as provas
anteriores. As fixtures verificam sessões, fim de semana, feriado, pausa, overnight e DST.
Sequências atravessam sessões conforme o calendário, sem reset diário implícito.

## Planejamento, reutilização e execução incremental

Toda a admissão é validada antes da poda. O planejador une buffers equivalentes e executa
cada kernel numérico uma vez por identidade; indicadores não são reconstruídos a cada
deslocamento. O cache de condições identifica expressão canônica, valores/domínios,
contexto, calendário e grafo. Nenhum compartilhamento atravessa avaliações independentes.

Para janelas equivalentes de uma condição, preservam-se uma única lista de observações
e as estatísticas true/missing/último true. AllTrue, AnyTrue e CountTrue reutilizam essas
estatísticas. Em âncoras adjacentes de uma mesma janela, retiram-se os indicadores do
elemento que sai e acrescentam-se os do elemento que entra. O último true é atualizado
ou removido quando sai do limite. Missing tem contador próprio, distinto de false.
Para âncoras não adjacentes ou primeiras consultas, usa-se a referência direta limitada.

O resultado incremental é comparado com fatiamento independente de vetores manuais e
aleatórios determinísticos, incluindo indisponibilidade. Não há estado entre avaliações
nem memória operacional/eventos persistentes. A enumeração das referências da prova ainda
custa O(N); a condição compartilhada não é recalculada e as estatísticas adjacentes são O(1).
Não se promete eliminar o custo de construir/verificar as evidências de cada janela.

## Cotas e fundamento

| Cota | Valor / fundamento |
|---|---|
| Operadores de sequência | 12, dentro do total temporal 16 anterior |
| Profundidade combinada sequência/temporal | 3, sem aumentar A |
| Janela de observações | 1..64, alinhada à sequência limitada de A |
| BarsSince | offset máximo inclusivo 1..255; no máximo 256 observações |
| Expansão conjunta | 4.096, incluindo multiplicação aninhada |
| Registros únicos combinados | 4.096: consultas temporais + observações booleanas + estatísticas de janelas |
| Canonicalização temporal compartilhada | 1 MiB; 128 KiB por valor |
| Trabalho | 2.000.000 unidades |
| Memória modelada | 100.000 entradas de 512 bytes |

As cotas combinadas são conservadoras: estatísticas e observações também consomem o teto
de registros, em vez de receber cada uma mais 4.096 entradas. Janelas/offsets nulos,
negativos, booleanos ou fracionários são recusados. Reservas de memória precedem alocações
e incluem definições, observações, índices, janelas, provas e caches, além dos vetores e
contextos anteriores. Hashes de registros/provas, sua construção e agregações recebem
cobrança de trabalho. Limites estruturais/efetivos dos perfis anteriores permanecem
inalterados; detalhes das cotas anteriores continuam documentados na etapa A.

## Medições e pendência de escala

`python tests/measure_sequences.py` produz `SF_O12_6B_COST.json`, uma amostra por cenário
e tamanho, sem elevar cotas. Validação, planejamento e construção do contexto são fases
separadas. Avaliação booleana, agregação, provas e canonicalização recebem instrumentação
própria; métricas com nome inclusive se sobrepõem, sobretudo em composição aninhada, e
não devem ser somadas para deduzir o tempo total. Tempo é diagnóstico local, e entradas
modeladas não são RSS. Nenhuma capacidade de produção é declarada.

Os 16 cenários de B completam em 600 e 2.000 observações. Em cada tamanho, 15 retornam
resultado disponível; BarsSince de CrossBelow(Close,Supertrend) retorna corretamente
`no_occurrence_in_window`, com janela disponível. Isso não é bloqueio de capacidade.
As consultas e os resultados desse caso não foram alterados para forçar um evento.

| Caso | 600: ms / entradas / bytes canônicos | 2.000: ms / entradas / bytes canônicos |
|---|---|---|
| CountTrue isolado,20 | 134 / 10.218 / 20.680 | 438 / 32.618 / 20.760 |
| AllTrue+AnyTrue,20 | 134 / 10.260 / 24.257 | 434 / 32.660 / 24.337 |
| Três janelas 5/20/64 | 151 / 11.526 / 66.495 | 439 / 33.926 / 66.751 |
| CountTrue de comparação de CountTrue | 143 / 13.179 / 113.774 | 461 / 35.579 / 114.110 |
| M5 versus EMA20 H1 | 109 / 7.779 / 7.511 | 330 / 25.391 / 7.533 |
| Múltiplas proveniências | 545 / 17.342 / 32.188 | 1.750 / 57.942 / 32.266 |
| Sobreposição aninhada 40×20 | 140 / 14.658 / 165.927 | 444 / 37.058 / 166.323 |

Janelas aninhadas de 40 âncoras produzem 39 atualizações incrementais. O caso 40×20
retém 99 observações booleanas únicas e 41 agregados, sem copiar 800 avaliações completas.
AllTrue+AnyTrue compartilham as mesmas 20 observações; múltiplas janelas compartilham 64.

A comparação histórica solicitada foi reproduzida somente em 600 e 2.000. A série Delta
alimentando SMA continua em 34.203 entradas/600 provas com 600, contra 16.216 entradas
da referência equivalente sem temporal em A. Com 2.000, continua bloqueada em 1 MiB,
após 1.211 provas efetivas e 74.781 entradas modeladas. Essa execução conserva as provas
temporais da infraestrutura A; a nova representação booleana não reescreve esse contrato.

**Prioridade alta antes de homologação em escala:** retenção seletiva/streaming e revisão
geral de provas continuam pendentes. O compartilhamento local de B limita duplicação de
observações sobrepostas, mas não resolve a retenção geral de séries temporais longas.
Não houve truncamento de estados recursivos, aumento de orçamento ou descarte de evidências.
A referência F.3 de 10/10 disponíveis em 600, 8/10 em 2.000 e 0/10 em 5.000 permanece
preservada; não foi repetida uma rodada de 5.000 nem inferida capacidade para vários anos.

## Validação, Setup019 e preparação de C

Comandos direcionado e consolidado: `python -m unittest discover -s tests -p test_sequences.py -q`
e `python tests/validate_sequences.py`. `SF_O12_6B_EXAMPLES.json` contém catálogo,
documentos executáveis e requisitos de histórico. Os valores esperados usam vetores
manuais, agregação direta independente e a fachada congelada A como oráculo das condições.
Subtests não contam como testes distintos. A–BA recebem classificação individual no
JSON de validação; diagnósticos e preparação de C não são funcionalidades implementadas.
Rodada consolidada aprovada: **671 testes distintos**, sendo 585 anteriores e 86 novos,
sem falhas, erros ou testes ignorados, em 79,838 segundos. Os 53 casos A–BA resultaram
em 43 aprovações funcionais e dez diagnósticos concluídos. Os 201 hashes históricos foram
conferidos antes e depois; contratos/evidências anteriores e catálogo 53/30 permaneceram
intactos. A revisão do Git exige somente adições nos dois arquivos existentes permitidos.

O roadmap recebe apenas complemento aditivo de cobertura: %B persistente, ADX crescente,
condições compostas persistentes, cruzamentos recentes e contagem de observações/eventos
explicitamente definidos pelo consumidor. A matriz Setup019 e seu bloqueio formal são
preservados integralmente. Horários, estado operacional, ordens, forming, stops/targets,
risco e equivalência ADX Profit continuam pendentes. Nenhum setup completo ou EA exclusivo.

Para C, sequências poderão confirmar persistência de condições de máximas/mínimas locais,
pivôs, fractais e tendências, mas a estrutura deverá distinguir candle de origem, candle
de confirmação e instante de disponibilidade. Antes da confirmação, não pode expor uma
estrutura futura como conhecida. Eventos estruturais deverão ter condições explícitas;
BarsSince de persistência não substitui BarsSince de confirmação. São requisitos de
projeto, sem implementação de estruturas, pivôs ou fractais nesta autorização.

Também ficam fora: níveis, toques, rompimentos/retestes, seletores por horário, deslocamentos
Ichimoku, memória operacional, ordens/stops/risco, motor criativo, AG, UI, MQL5 novo e
Renko/boxes. Zero subagentes, MCP MT5, Rico, compilação/backtest/paralelismo nativo,
alteração GeraSet/Uni.mql5, CAS/templates, migração automática ou merge. B encerra para
avaliação humana. Recomenda-se C somente após autorização própria, com disponibilidade
de confirmação e cotas explícitas; C não foi iniciada.
