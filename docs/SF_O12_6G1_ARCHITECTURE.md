# SF-O12.6G.1 ? Arquitetura experimental sf-retention-1

Autoriza??o de 05/12/2026 preservada integralmente em SF_O12_6G1_AUTHORIZATION.md.
Base: `7a54245`, branch `sf-o12-offline`. Implementa??o offline, opt-in expl?cito.

## Contrato e ado??o

Usar `strategy_factory.retention_executor_v1.evaluate(envelope, dataset, decision,
opt_in=True)`. O envelope, compilador, tipos, kernels, f?rmulas e perfis s?o os da
biblioteca v8. A fachada `indicator_library_v8.evaluate` permanece integral e inalterada;
retornar a essa fachada ? o rollback. N?o h? sele??o autom?tica do experimental.

O resultado reutiliza as classes Evaluation, Snapshot e BufferProof da v8: o formato
matem?tico/probat?rio n?o mudou. A pol?tica de execu??o ? explicitamente identificada
em `snapshot.selection_metrics.retention_contract = sf-retention-1`. Campos de custo
n?o representam identidades matem?ticas novas. `vector_cells` passa a significar c?lulas
vetoriais retidas ao fim nessa pol?tica; `peak_vector_cells` distingue o pico. N?o se
comparam snapshots inteiros como se seus custos fossem id?nticos. PROOF_FIELDS enumera
os 14 campos cuja igualdade exata ? exigida. Identidades de f?rmula, express?o, evento,
origem e evid?ncia mant?m o contrato anterior porque seus payloads s?o iguais.

## Grafo e vida ?til

`retention_plan.lifecycle(graph)` devolve por identidade can?nica a lista de consumidores
(nome do consumidor, buffer de entrada) e o ?ndice do ?ltimo consumidor. Depend?ncias
ausentes, buffers ausentes e arestas que n?o precedem seu consumidor s?o rejeitadas.
Identidades iguais unem os consumidores e usam a ?ltima posi??o de cria??o/reutiliza??o.
Aliases com identidade de n? distinta conservam seus pr?prios dicion?rios de slots;
n?o h? deduplica??o nova nem compartilhamento global.

O compilador aprovado j? calcula fechamento por buffer e poda sa?das n?o demandadas.
A G.1 acrescenta liveness conservadora por propriet?rio de vetores: todos os buffers de
um n? s?o liberados juntos. Isso pode reter um irm?o por mais tempo, nunca liber?-lo
antes do seu consumidor. O executor reserva as c?lulas da uni?o de buffers por identidade
imediatamente antes da aloca??o, aplica o teto e s? ent?o executa o n?. Antes do pr?ximo
n?, remove propriet?rios cujo ?ltimo consumidor terminou. Refer?ncias locais a result,
sources, sequence, indices, leading, computed, out e values s?o limpas no fim do n? para
que a remo??o do registro n?o deixe essas estruturas vivas por acidente.

Toda refer?ncia series_ref da express?o raiz e de express?es de fontes ? conservadoramente
fixada at? o fim. Isso inclui refer?ncias sob operadores temporais, seletores, estruturas,
intera??es e outros filhos percorridos pelo compilador aprovado. N?o se estima apenas o
shift atual: consultas futuras durante a avalia??o podem alcan?ar slots anteriores.
Hist?rico completo desses propriet?rios permanece acess?vel. Intermedi?rios sem leitores
hist?ricos podem ser reconstru?dos a partir de grafo, dataset e kernels congelados.

## Matem?tica e auditoria

A implementa??o isolada deriva do executor v8; ordem topol?gica, sele??o de slots,
sequ?ncia cronol?gica, constru??o das entradas, ordem Decimal, contextos de precis?o,
seeds, warmup, tratamento de gaps e chamada dos kernels permanecem iguais. Nenhum kernel
foi editado. A pol?tica n?o calcula apenas uma janela nem trunca recorr?ncias.

Mem?ria matem?tica: vetores vivos para entradas dos kernels e para leitores hist?ricos,
sequ?ncias/?ndices/sa?das tempor?rios. Mem?ria de auditoria: dataset integral, calend?rios,
hashes de prefixo, provas de fontes/buffers, registros temporais/estruturais/de sele??o,
grafo e proveni?ncia. Memo AST e caches do contexto permanecem conservadoramente retidos.
O memo tamb?m pode conservar valores j? vistos; n?o se alega remover toda duplica??o.
As provas n?o s?o descartadas, compactadas ou transferidas para armazenamento permanente.

`retention_executor_v1.replay_bundle(snapshot, dataset)` exige a marca sf-retention-1,
verifica o bundle com o verificador aprovado e recomp?e a avalia??o pelo experimental,
comparando os 14 campos probat?rios completos. Para casos admiss?veis no integral, tamb?m
se exige o replay integral aprovado. O dataset completo fornecido ? a resolu??o verific?vel;
um hash isolado n?o substitui o conte?do. Snapshot incompleto ou adulterado n?o passa.
O caso Ichimoku/2.000 usa replay experimental: o integral n?o admite essa execu??o sob a
cota original, portanto n?o h? alega??o de compara??o integral ponta a ponta nesse tamanho.

## Contabiliza??o e scratch

O modelo mant?m a unidade conservadora aprovada (512 bytes estimados por entrada),
teto 100.000, trabalho 2.000.000, canonicaliza??o 1 MiB e demais cotas. Soma c?lulas
vivas, memo, provas, fingerprints, contexto, cache temporal e scratch. Acrescenta tamb?m
metadados de liveness: 8 entradas por propriet?rio, 2 por consumidor, pins, conjuntos de
conclu?dos/liberados e 5 entradas por evento de libera??o. Esses fatores s?o reservas
conservadoras por estrutura, n?o medi??o de bytes do heap. Nenhuma economia de metadados
ou provas foi usada para for?ar a admiss?o. A reserva do contexto acompanha c?lulas vivas.

`temporary_peak_entries` ? o m?ximo modelado observado nas verifica??es de capacidade,
incluindo a reserva do kernel seguinte. `peak_vector_cells` mede s? vetores; eventos
registram posi??o, propriet?rio e c?lulas liberadas. `retained_buffers`, `released_nodes`,
`released_cells` e `pinned_nodes` discriminam reten??o. Um n? pode conter mais de um buffer;
contagem de n?s liberados n?o deve ser chamada de contagem de buffers.

A f?rmula congelada de SF_DONCHIAN reserva `n*(2*input_count+registry_buffers+6)`.
Em 2.000, a primeira barreira F tinha n=1.997 e reserva 27.958. O kernel aloca sa?das
solicitadas, dados normalizados e valores intermedi?rios, calculando tamb?m sa?das irm?s
por linha. H? conservadorismo, mas esta G.1 n?o prova uma f?rmula menor para todos os
kernels: conserva a reserva inteira. Um kernel posterior chega a 27.986; pico de scratch
n?o deve ser confundido com a primeira reserva de 27.958. O desbloqueio decorre da redu??o
de vetores vivos, sem desconto no scratch.

## Interfaces futuras, sem implementa??o

G.2 poder? consumir identidades de propriet?rio/buffer, arestas de consumidores, pins e
fronteiras de ?ltima leitura, substituindo reten??o fria por resolver de payloads completos.
Ter? de versionar formatos novos, vincular refer?ncias ao dataset/calend?rio e demonstrar
integridade/replay de prefixos; o bloqueio A ap?s 1.211 provas/1 MiB continua registrado.
N?o h? segmentos, CAS novo, interning persistente ou cache global nesta G.1.

G.3 precisar? de estados/checkpoints por f?rmula, ordem Decimal, seed, dom?nio e gaps;
liveness n?o autoriza assumir equival?ncia incremental. O contraexemplo SMA permanece.
G.4 dever? fixar datasets, calend?rio, limites e crit?rios por tamanho, separando falha
de capacidade de aus?ncia leg?tima. Identidades completas poder?o permitir compartilhamento
futuro entre estrat?gias; esta G.1 mant?m execu??o e reten??o locais ? avalia??o.

## Limita??es expl?citas

N?o h? libera??o por slot nem individual por buffer dentro do mesmo n?, remo??o de provas,
redu??o de scratch, processamento incremental, segmenta??o ou estado operacional.
A c?pia experimental do executor evita alterar contratos hist?ricos, mas exige manuten??o
cuidadosa e compara??o com o integral em qualquer evolu??o. RSS pode n?o cair imediatamente
quando objetos Python s?o liberados. O modelo de entradas n?o ? medi??o exata de bytes.
