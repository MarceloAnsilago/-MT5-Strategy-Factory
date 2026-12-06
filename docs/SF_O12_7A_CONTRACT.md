# SF-O12.7A — contrato experimental de eventos

Contrato `sf-strategy-events-1`, implementação isolada em
`strategy_factory/event_consumption_v1.py`. Adoção explícita:
`Ledger(opt_in=True)`. Referência inicial: integral `sf-library-8`, com fixtures
pequenas. Os contratos matemáticos existentes permanecem congelados.

## Fronteira de confiança e arquitetura

`Request(envelope, dataset, evaluation, consumer, decision, mode)` exige o envelope
original v8, dataset causal resolvível e avaliação integral. Não aceita um booleano
de confiança, callback de verificação ou evento montado pelo chamador. O registro
não recebe `Event` diretamente. `Consumer` declara estratégia, versão, instância,
versão da instância, regra produtora, dataset, revisão, proveniência, versão do
calendário e partição consumidora opcional. Identificações textuais não vazias têm
até 256 bytes UTF-8. A revisão/proveniência declarada é responsabilidade do chamador;
o sistema verifica derivação no dataset fornecido, não autenticidade de mercado.

A admissão vincula decisão, instrumento, calendário e expressão ao envelope, verifica
o bundle A–E e reexecuta o envelope no dataset com o trabalho restante. Compara
status, valor, tipo e todos os campos do snapshot, exceto telemetria variável de
`selection_metrics`. Contadores matemáticos também são comparados. Hash isolado não
substitui o replay. Evidência ausente, adulterada, desvinculada ou incompatível não
produz consumo. `Missing` permanece indisponibilidade, nunca false.

O produtor inicial é a expressão raiz, com identidade canônica calculada pelo
`SelectionRuntime.definition` aprovado. Não se promove uma subexpressão verdadeira
de uma raiz falsa. Uma composição deve ser apresentada como produtor raiz próprio;
não há adaptador genérico que infira qual subcondição gerou o evento.

## Identidade imutável e consumo

`Event`, `Consumer`, `Attempt` e `Record` são dataclasses congeladas; eventos não
retêm dicionários mutáveis do envelope. A identidade estável é SHA-256 da tupla:

`contrato, estratégia, versão, instância, versão da instância, regra produtora,
expressão atribuída, tipo, instrumento, timeframe nativo, identidade nativa,
dataset, revisão, proveniência, versão e identidade do calendário`.

Não inclui horário da consulta consumidora, valor numérico ou contador de tentativa.
`event_identity` expõe essa função pura, sem conceder admissão. Expressões diferentes
são conservadoramente separadas, mesmo quando valores coincidem. Não se promete
equivalência entre grafos apenas semanticamente parecidos.

O evento registra query produtora canônica, `consumer_query` (query + decisão +
namespace declarado), âncora nativa, origem, confirmação, disponibilidade, decisão,
calendário, evidência e todos os vínculos de `Consumer`. A evidência é SHA-256 da
serialização canônica do resultado/snapshot sem telemetria. É resolvida pelo
`Request` original mantido pelo chamador; o ledger não armazena ou descarta provas
para ganhar capacidade. O chamador deve manter dataset/envelope/avaliação enquanto
necessitar de resolução. Não há arquivo probatório ou CAS paralelo novo.

Namespace efetivo de consumo: hash do namespace declarado (estratégia/versão,
instância/versão, dataset/revisão/proveniência, versão do calendário e partição)
mais identidade do calendário e expressão produtora. A regra produtora sempre
participa da identidade do acontecimento. Regras consumidoras compartilham o
consumo por padrão; `consumption_partition` não vazia prevê explicitamente consumo
independente do mesmo evento por outro consumidor. Não confundir os dois papéis.

Unicidade: `(namespace efetivo, identidade do evento)`. O primeiro consumo cria
`Record(event, namespace, consumed, ordinal, accepted)`. Repetição verificada
retorna `duplicate` com o ordinal anterior, inclusive depois de eventos posteriores.
Nova instância de `Ledger` começa vazia. Não há garantia de consumo único após reinício.

## Condições e acontecimentos

| Entrada/modo | Interpretação |
|---|---|
| Booleano disponível false | `no_event`, ausência legítima |
| Booleano true, `persistent` | `persistent`, não consome e não inventa borda |
| `changed` booleano, `rising_edge` | Só aceita prova explícita false → true |
| CrossAbove/CrossBelow, `native` | Evento pela query + âncora nativa confirmada |
| Pivô/fractal, busca ou origem confirmada | Reutiliza identidade do ponto, origem e confirmação distintas |
| Touch/Breakout/Rejection/Retest | Reutiliza `event_identity` original da interação |
| TimeGate/SessionGate | Evento somente na fronteira nativa, conforme contrato E |
| Contagem de episódios ou sequência persistente | Não promove contagem/true a evento; exige política explícita futura |
| Resultado indisponível | `unavailable`, sem ausência legítima nem consumo |
| Cota excedida | `blocked`, sem consumo parcial |
| Prova/vínculo/política inválida | `rejected`, sem consumo parcial |

Touch é contato geométrico nativo por candle, conforme D, sem reconstruir caminho
intrabar. Uma política de episódio pode ser especificada no futuro; não se transforma
cada candle verdadeiro de uma condição genérica em episódio ou entrada financeira.
Reentrada por condição persistente permanece possível, mas não implementada.
Conflitos de compra/venda não geram escolha de direção ou ordem.

## Ordenação, simultaneidade e causalidade

Dentro de um lote, eventos são ordenados por disponibilidade, confirmação, origem,
instrumento, timeframe lexical, regra, tipo, identidade e namespace. Timeframe lexical
é desempate mecânico, não prioridade financeira. Para o mesmo evento em consultas
distintas do mesmo lote, decisão e evidência escolhem deterministicamente a primeira
representação; o consumo continua único. Origem ≤ confirmação ≤ disponibilidade ≤
decisão; timestamps são normalizados em UTC.

Um lote recebido fora de ordem é ordenado antes de consumir. Depois de um consumo,
evento novo anterior ao watermark do mesmo namespace é rejeitado. Duplicatas antigas
continuam reconhecidas; outro namespace tem watermark independente. O ordinal é a
ordem de commit da instância do ledger, não uma previsão da ordem de todos os eventos
futuros. Não se reordena silenciosamente o passado. Replay da mesma sequência de
lotes produz os mesmos resultados/ordinais, sem timestamps de relógio na identidade.

## Revisão de histórico

Cada escopo dataset/revisão/proveniência/calendário/instrumento mantém compromisso
do prefixo observado, incluindo OHLC, fonte aprovada quando houver e dados/metadados
de volume. Toda nova consulta revalida o prefixo anterior. Acrescentar futuro sem
alterar prefixo é válido e não muda a identidade de um evento anterior inalterado.
Consultar um evento antigo não recua o compromisso. Alterar candles anteriores,
remover prefixo ou trocar origem dentro do mesmo escopo rejeita o lote.

Revisão de dataset, proveniência, calendário e versão de estratégia/instância são
isoladas em novos namespaces. Alteração da expressão também isola o namespace.
Nenhuma invalida consumos antigos. Uma mudança de metadata de volume que altera a
identidade da expressão é conservadoramente uma nova expressão; não se declara
equivalência automática de manifests ampliados. O compromisso de prefixo exclui
apenas `coverage_until` do manifest de volume; cobertura inicial continua vinculada.

## Transação e orçamento combinado

`consume` recebe lista/tupla com 1–256 pedidos. Cópias locais preparam os compromissos
e registros; somente o sucesso de todo o lote publica estado. Rejeição,
indisponibilidade ou bloqueio devolve um resultado causal único do lote e abandona
todas as alterações. False/persistência verificadas são resultados legítimos sem
registro e podem publicar somente o compromisso histórico. Não se guardam tentativas
malsucedidas ilimitadamente; `last_cost` contém apenas a última operação.

Tetos: 256 registros e 256 compromissos históricos por ledger; 256 eventos/pedidos
por lote; 256 bytes por identificação textual; 4.096 referências combinadas;
100.000 entradas modeladas; 2.000.000 unidades de trabalho; 1 MiB de bytes probatórios
e canônicos combinados. Parâmetros locais só podem reduzir limites. Nenhuma cota
matemática ou probatória aprovada foi ampliada.

O modelo soma trabalho matemático fornecido e de replay, reserva de 65.536 unidades
por envelope para admissão/verificação/compilação, 8 unidades por byte do envelope,
4 por byte do resultado inicial, hashing de prefixos, definição de query e ordenação.
Memória soma picos dos dois cálculos, bytes serializados em células de 512 bytes,
64 entradas por evento/registro e 8 por compromisso. Soma de picos é conservadora,
não medição de RSS. Bytes acumulam quatro envelopes canônicos, as duas avaliações,
canonicalização temporal de ambas e o novo evento. Referências acumulam tabelas
probatórias das duas avaliações, eventos e registros anteriores. Os limites internos
de cada runtime continuam ativos. Custo de coleção/objetos Python não equivale a
entradas modeladas; tracemalloc é medido separadamente.

Reserva que excede limite é registrada como tentativa em `last_cost`, antes do trabalho
protegido; esse número pode superar a cota em um resultado `blocked`. Nunca significa
trabalho/capacidade aceitos. O modelo não mede instruções de CPU nem prova desempenho
de produção. Fixtures grandes não foram homologadas. O chamador continua responsável
por orçamento de construção externa do dataset e por manter suas evidências resolvíveis.

## Compatibilidade e limites

G.1/G.2/G.2.1/G.3 continuam preservadas e opt-in. Uma fixture pequena compara valor
e, nas evidências segmentadas, provas nativas verificadas. As avaliações experimentais
são recusadas pelo consumidor inicial: custos/esquemas distintos exigem futuro
adaptador explicitamente versionado. Não se remove telemetria ou converte tipos para
fingir que uma avaliação experimental é integral.

O auditor de origem congelado aceita PETR4. Separação de instrumento é demonstrada
na função de identidade, e incompatibilidade é rejeitada na admissão. Admissão real
de VALE3/outros ativos permanece não homologada. Não contornar o auditor com fixture
renomeada, mock de autorização ou mudança de contrato histórico.

Rollback: deixar de instanciar o ledger; todos os caminhos matemáticos anteriores
continuam idênticos. A API é experimental, síncrona e de uma única thread. Sem
persistência, restauração, controle concorrente ou atomicidade entre processos.
