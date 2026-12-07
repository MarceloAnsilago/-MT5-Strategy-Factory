# SF-O12.8B — arquitetura e contrato de ciclo de ordens

07/12/2026, America/Sao_Paulo. `sf-order-lifecycle-1` e
`sf-order-event-fixture-1`, implementação isolada em
`strategy_factory/order_lifecycle_v1.py`.
[Autorização integral](SF_O12_8B_AUTHORIZATION.md).

## Entrada, confiança e arquitetura

`Book(IntentSource, (Fixture,...), Policy, opt_in=True)` exige adoção explícita.
IntentSource contém Definition C, Consumer A, metadados e 1–8 pares das decisões
originais C com seus tuples de Spec A. O construtor reconstrói uma Book A a partir
do início, com as fontes resolvíveis, reexecutando integralmente eventos/memória/
transições/cálculos aprovados. Não admite Intent ou Receipt montado pelo chamador
como prova. A reconstrução e toda a retenção entram no orçamento B compartilhado.

Todos os Intent da fonte reconstruída ganham State registrado e local_order
determinístico. Intenção, quantidade original/normalizada, unidade, preços,
metadados, validade, Consumer e provas A são preservados integralmente. Os oito
tipos estruturais buy/sell market, stop, limit e stop_limit são admitidos; nenhum
é convertido em outro. Livro B tem identidade local por intenção e não é estado
da estratégia C nem posição efetiva. Não há netting/hedging.

Fixtures são declarações sintéticas explícitas. `fixture(name, provenance, rows)`
apenas sela os eventos fornecidos, sem produzir valores ou fills. O manifesto é
imutável, tem identidade canônica e fixa cada linha por conteúdo/evidência. A Book
fixa nomes/identidades na construção. Cada admissão exige igualdade integral com
uma linha desse manifesto, Consumer/instrumento/intenção/metadados compatíveis e
temporalidade válida. Recalcular hash de conteúdo divergente não o promove à fixture.

Isso verifica consistência e proveniência da declaração de teste, **não verdade de
mercado ou autenticação de corretora**. Origin é exclusivamente synthetic_fixture;
IDs de venue/fill começam com synthetic:. Não há adaptador de origem real nem
inferência a partir de OHLC, Bid/Ask, preço solicitado, ativação ou relógio.

## API e atomicidade

`apply(event, at=instante_explicito)` retorna Result com status, motivo, State,
Audit quando existente e custo. Resultados:

| Status | Publicação |
| --- | --- |
| applied | Estado, evento, auditoria, identidade, fills/contadores e raiz juntos |
| quarantined | Evento e diagnóstico admitidos; somente reconciliação/motivo mudam |
| duplicate | Evento idêntico reconhecido; nenhum novo head ou contador |
| duplicate_fill | Mesmo fill em outro envelope reconhecido; nenhum novo head |
| rejected | Integridade/vínculo/unidade/transição inválida; nenhum efeito |
| blocked | Capacidade insuficiente; nenhum efeito |

Preparação mantém old/new states, auditoria e cálculos privados. A reserva de todo
o novo material e verificação de invariantes precedem a troca única de `_Head`.
Uma quarentena é uma disposição completa e auditável: preserva execução,
quantidades, fills e cursores anteriores e marca reconciliation required/blocked.
Não é aplicação parcial de um fill. Erro de unidade/integridade/capacidade nunca
publica um evento, fill ou auditoria pela metade. Não existe API de lote que publique
metade dos itens: cada apply é uma transação local independente.

Book é sequencial, volátil e sem garantia após reinício. A cadeia em memória não
autentica origem ou impede reescrita coordenada. SQLite O12.7D permanece inalterado;
persistência de ordens/intenção/eventos pertence à futura F.

## Estados, inventário de eventos e transições

Quatro eixos evitam perder fatos simultâneos:

| Eixo | Valores |
| --- | --- |
| execution | registered, accepted, pending, activated, partial, filled, locally_rejected, rejected, cancelled, expired |
| submission | idle, proposed, processing, acknowledged, accepted, rejected, unknown |
| cancellation | none, proposed, processing, confirmed, rejected, unknown |
| reconciliation | clear, required, blocked |

Estado desconhecido é o eixo da solicitação e/ou reconciliação, preservando fatos
de execução já admitidos. Partial com cancellation processing e submission accepted
é um estado válido. Nenhum enum representa posição ou resultado financeiro.

Para as linhas abaixo são sempre exigidos metadados, referências, IDs, cronologia
e sequência válidos. Pré-condição ausente proíbe a transição, exceto quarentena
explícita para fato terminal, ambiguidade ou correção, conforme a política.

| Evento | Pré-condição permitida | Efeito |
| --- | --- | --- |
| propose_send | registered + submission idle; IDs novos | submission proposed; fixa request/attempt |
| request_started | submission proposed | submission processing |
| ack | submission processing | acknowledged; não aceita nem executa |
| accepted | registered + processing/acknowledged | accepted, ID de venue sintético, quantidade aceita opcional |
| pending | accepted; tipo stop/limit/stop_limit | pending, sem execução |
| activated | pending; tipo stop/stop_limit | activated, sem fill |
| fill | accepted/pending/activated/partial; Stop exige activated/partial | Adiciona fill declarado; partial ou filled |
| intent_rejected | registered + idle; sem request/attempt | locally_rejected, motivo local |
| request_rejected | registered + proposed/processing/acknowledged | submission rejected; sem inferir recusa de ordem |
| order_rejected | accepted/pending/activated; executed zero | execution rejected; não pode apagar fills |
| propose_cancel | accepted/pending/activated/partial; cancel none/rejected | cancellation proposed, IDs próprios novos |
| cancel_started | cancellation proposed | cancellation processing |
| cancel_confirmed | cancel proposed/processing; quantidade comprovada igual ao restante | cancelled + confirmed; acumula cancelled |
| cancel_rejected | cancel proposed/processing | cancellation rejected, ordem/fills preservados |
| expired | accepted/pending/activated/partial; quantidade comprovada igual ao restante | expired; acumula expired |
| communication_failure | Solicitação existente e permitida | Solicitação unknown e reconciliação required |
| no_response | Solicitação existente e permitida | Mesmo tratamento de incerteza, sem inferir ausência de fill |
| unknown | Solicitação existente e permitida | Preserva fatos; bloqueia novas evoluções até contrato de reconciliação |
| correction | Alvo anterior da mesma intenção resolvível e motivo explícito | Quarentena, reconciliation blocked |

Para incerteza, request/attempt determinam explicitamente se é a solicitação de
envio ou de cancelamento. Não se promove falha de cancelamento a rejeição da ordem.
Não há retry automático. Novo propose_send após desconhecido não inicia tentativa.

Todas as transições não listadas são proibidas: por exemplo ack→fill sem aceite,
market→activated, Stop→fill sem ativação declarada, pedido de cancelamento→cancelled
sem confirmação, ou rejeição de ordem que apague execução parcial. Nova declaração
válida após filled/locally_rejected/rejected/cancelled/expired fica em quarentena.
Duplicatas já comprovadas continuam reconhecidas inclusive após terminal.

## Contrato de eventos e identidades

Event imutável contém event_id, intent, local_order, estratégia, instância,
instrumento, hash dos metadados, kind, occurred_at, available_at, sequence,
request/attempt, venue_order, fill_id, quantity/unit, price, reason, correction_of,
source, provenance, origin, evidence e version. Campos opcionais só são admitidos
nos papéis declarados: só fill contém fill_id/preço efetivo informado; accepted
pode informar quantidade; cancel_confirmed/expired exigem quantidade; rejeições,
incerteza e correção exigem motivo. Ack não estabelece venue_order nem preço.

Local order = SHA-256 de versão, marcador local-order e identidade da intenção.
Event identity é (source, event_id), nunca igualdade numérica. Evidência SHA-256
vincula versão de fixture e Event com evidence vazio. Fixture tem hash próprio.
Audit vincula evento integral, entrega, disposição, motivo, estados anterior/novo,
manifesto e raiz anterior. A nova raiz vincula anterior + identidade Audit.

Request e attempt são identidades distintas com prefixo local:. Envio e cancelamento
têm pares separados. Reutilização de qualquer par/ID já admitido na Book é rejeitada,
inclusive após cancelamentos rejeitados antigos. Venue order e fill ID sintéticos
têm prefixo synthetic:, namespace source e vínculos por intenção; não representam
identificadores efetivamente recebidos de corretora. Mesma venue order não pode ser
vinculada a duas intenções da mesma fonte. Consumer A integral fica na intenção,
portanto estratégia/instância/versões/revisões são vinculadas por seu hash.

## Ordenação, idempotência e desconhecido

Policy exige explicitamente contiguous_sequence, late quarantine, terminal
quarantine, corrections block e average_rounding half_even ou half_up.
Sequência é causal por local_order, iniciando em 1, sem lacunas; não é prioridade
financeira. Occurrence, availability e delivery normalizados em UTC não podem
recuar na mesma ordem. Não se exige precedência entre ordens independentes.
Ocorrência deve ser posterior/igual à emissão da intenção; ocorrência ≤
disponibilidade ≤ entrega explícita. Entrega antes da disponibilidade é rejeitada.

Sequence ausente, repetida com novo evento, lacuna ou recuo temporal preserva
execução e publica quarentena/reconciliação required. Eventos simultâneos podem
ser aplicados quando há sequência causal explícita suficiente. Sem sequência
suficiente não se usa ordenação lexical nem se escolhe trajetória favorável.
Não há ordenação automática, descarte de evento tardio ou preenchimento inventado.

Mesma Event identity e mesmo conteúdo retorna duplicate, sem novo head. Conteúdo
divergente é rejeitado, mesmo com hash recalculado. Fill identity é (source,fill_id):
mesma quantidade, unidade, preço, ocorrência, venue e intenção retorna duplicate_fill
se reapresentado em envelope distinto; divergência ou reutilização por outra ordem
é rejeitada. IDs diferentes permitem fills numericamente iguais. Quarentena também
é idempotente e mantém prova do fato tardio sem adicioná-lo ao acumulado.

## Contabilização e invariantes

State separa requested original A, authorized normalizada A (limite operacional,
não risco aprovado), accepted opcional, executed, cancelled, expired e remaining.
Accepted só é conhecido se o evento o informar: não se substitui None por quantidade
inventada. O teto contábil é accepted quando informado, senão authorized; sempre
positivo e ≤ authorized. Diferença entre pedido e accepted não vira cancelamento.

Invariantes executáveis: executed+cancelled+expired+remaining=teto; parcelas não
negativas; soma dos Fill.quantity=executed; filled exige executed=teto e remaining=0;
partial exige 0<executed<teto e remaining>0; cancelled/expired têm remaining=0;
preço médio existe somente com fills. Original/normalizada A nunca são alteradas.

Quantidades/preços dos eventos exigem Decimal finito limitado, sem float/bool,
unidades exatamente iguais às da intenção e metadados idênticos. Accepted precisa
estar na grade/limites de quantidade A. Esta versão de fixtures exige fills positivos
em múltiplos de step a partir de zero, sem exigir mínimo de ordem por fill; preço
individual deve estar na grade tick. Essa política estrutural não certifica
granularidade de fills reais; metadados com mínimo deslocado do passo podem limitar
sequências representáveis e não recebem conversão/reparo implícito. Quantidades
canceladas/expiradas comprovam exatamente remaining, sem inventar seu valor.

Fill retém identidade, event_id, quantidade/unidade, preço individual, ocorrência,
venue/source/evidência. Soma e produtos usam contexto decimal local de 160 dígitos;
PMP = soma(q×preço)/soma(q), contexto local de 34 dígitos, desempate explicitamente
escolhido na Policy. PMP não é arredondado para tick, preço de posição ou preço
solicitado A. Nenhum lucro, margem, exposição, comissão, slippage ou liquidez é
calculado. Eventos de fill são fatos declarados de teste, sem modelo de mercado.

## Orçamento, retenção e replay

Preservados tetos de 256 registros combinados, 100.000 entradas modeladas,
2.000.000 unidades de trabalho, 1.048.576 bytes canônicos/probatórios e 4.096
referências. Limitadores locais só reduzem cotas. Até 8 fixtures/128 linhas totais
e 8 lotes de origem; estes limites adicionais não concedem novo orçamento.

Na criação, A recebe somente os registros restantes após reserva de fixtures,
estados B e temporários, além do trabalho/entradas/bytes restantes; custo de cada
reconstrução é incorporado ao mesmo Budget. São retidos e cobrados metadados,
intenções, estado/memória/eventos/recibos/aliases C, fontes de fixture, estados B,
auditorias, fills, identidades e provas. Linhas declaradas e eventos/auditorias
admitidos são contabilizados separadamente no limite de registros, com mais dois
registros reservados para temporários de publicação B; temporários
old/new são reservados antes da publicação. Referências incluem as provas A/B/C,
intenções, fixtures, auditorias e fills, sem cota nova por item.

Modelo B adicional por material canônico: 256+ceil(bytes/16) unidades de trabalho,
64+ceil(bytes/512) entradas e bytes integrais. Invariantes cobram 32+16×fills de
trabalho e 8+8×fills entradas por estado; retenção reserva 64 entradas por registro.
Inclui varredura/serialização/hashes old/new e auditoria/normalização/identidades,
com soma conservadora de cópias. Não representa instruções CPU, bytes físicos ou
RSS; tracemalloc é separado. Reserva tentada bloqueada pode ultrapassar a cota
como diagnóstico, nunca como capacidade admitida. Custos A anteriores não foram
refeitos como benchmark: a nova fonte pequena é reconstruída por necessidade causal.

`replay(source, fixtures, policy, deliveries, expected=results, opt_in=True)`
reconstrói desde o início e preserva a ordem original das entregas, inclusive
duplicatas, rejeições e quarentenas. Exige os Result originais e compara estado,
auditoria e admissão completos, excluindo apenas custo (a cota restante encolhe).
Criação e todas as operações compartilham um teto cumulativo de 2.000.000 de
trabalho; não há orçamento renovado por evento. Bloqueio/divergência não promove
replay verificado nem estado externo.

Audits internos retêm eventos applied/quarantined. Chamador deve preservar Source,
datasets/envelopes/avaliações originais, Fixtures, Deliveries e Results inclusive
das operações sem publicação, para replay integral. Falha/duplicata não muta o
livro apenas para guardar log ilimitado. JSON de replay é diagnóstico, não formato
de restauração persistente. Não há confiança após reinício por causa de hashes.

## Limitações e rollback

Somente fixtures pequenas e declarações sintéticas, runtime integral e PETR4
como único ativo de admissão real. Multiativo e adaptador operacional geral de
runtimes experimentais continuam não homologados. Uma transição C por decisão
e todos os limites O12.7/A permanecem intactos. Sem transporte, simulador, gatilhos,
posição, netting/hedging, risco, persistência de ordens, relógios de expiração,
cancelamento programado, substituição, CAS, scheduler ou cache global.
Rollback: não instanciar Book B. Contratos e runtimes anteriores não são alterados.
