# SF-O12.8D.1 — contrato incremental experimental

07/12/2026, America/Sao_Paulo. Base `5f1b334`. Versão nova
`sf-pending-incremental-1`, em `strategy_factory/pending_orders_incremental_v1.py`.
`Model(source, opt_in=True)` atende D; `MarketModel(source, opt_in=True)` atende
a seleção/política/produtor C. Sem opt-in, nenhum caminho anterior é alterado.

A fonte original é reconstruída pela A uma vez por experimento. Uma Reference
vincula experimento determinístico, conteúdo da fonte e revisão. O proprietário
retém a fonte original, a Book A verificada e seu material causal completo;
cada Bridge resolve essa fonte no proprietário, sem manter outra Book A.
O namespace inclui definição, Consumer, metadados e batches originais; não há
compartilhamento entre experimentos ou cache global. Igualdade de hash ou `is`
isoladamente não concede desconto: conteúdo completo integra o selo do proprietário.

Cada Extension fixa referência, raiz anterior, digest do prefixo e delta de eventos.
O índice Fixture cumulativo permite à admissão B resolver cada evento por conteúdo.
As extensões anteriores permanecem retidas. A verificação recompõe os prefixos,
confere as provas de eventos, referências, raízes e ligação de cada Audit ao
manifesto correspondente. Não aceita mudança de produtor, prefixo ou revisão.
O contrato limita as fontes/observações/eventos pelos validadores históricos.

Bridge herda `Book.apply`, `_admit`, `_fields`, `_links`, `_evolve` e `_invariants`
da B v1. Somente retenção, integridade e envelope de admissão são versionados.
Não existe outra tabela de transições financeiras. Na extensão, copia-se o
invólucro privado e preserva-se o head B imutável anterior; aplicam-se apenas
os eventos novos. O head global D/C só muda após reservar/verificar o candidato
completo. Um erro durante qualquer ordem descarta todo o candidato do lote.

As políticas financeiras e causais são as mesmas C/D: Bid/Ask sintéticos,
prioridades explícitas, FOK/IOC, pools identificados, limites de preço e latência.
Stop e Stop Limit nunca preenchem na observação da ativação. IOC cancela apenas
o remanescente da tentativa; não implementa validade/cancelamento geral da E.

As raízes técnicas de manifesto/auditoria mudam para vincular as extensões.
Na C individual, eventos, fills e estados preservam as identidades originais.
Na D, o contexto seguinte inclui a nova raiz; IDs de resultado, ativação,
eventos e fills dependentes desse contexto podem mudar. A matriz JSON relaciona
IDs antigos/novos por intenção, comando e posição causal, exigindo igualdade
exata de preço, quantidade, unidade, sequência, instantes e estados financeiros.
Identidade da intenção e ordem local B é preservada. Não se declara igualdade
de hashes de envelopes diferentes nem se usa tolerância numérica.

## Orçamento e limites

Mantidos 256 registros, 2.000.000 de trabalho, 100.000 entradas modeladas,
1.048.576 bytes canônicos/probatórios e 4.096 referências. Sem redução dos
coeficientes `_charge` B/C: 256 + ceil(bytes/16) de trabalho,
64 + ceil(bytes/512) entradas e bytes completos por material serializado;
64 entradas por registro retido, além das invariantes B.

O proprietário cobra fonte original e material A uma vez por Budget, com reserva
separada do maior buffer de verificação sequencial. Cada verificação cobra todo
o trabalho e entradas pelos coeficientes originais; apenas o buffer liberado é
reutilizado como scratch. A fonte original usa conteúdo canônico de barras,
índices, calendário e snapshots sem telemetria, nunca o endereço Python do dataset.
O selo inclui tanto a fonte original quanto o material A efetivamente retido.
O proprietário também cobra heads velho/novo, resultados,
ordens, pools, referências, índices, fixtures cumulativas, deltas e auditorias.
Bridge cobra referência e material próprio em cada transição; não recobra uma
Book A inexistente. O índice cumulativo e os deltas conservam referências aos
mesmos eventos, com sua retenção e custo de referências explicitamente cobrados.
Manifestos de entrada/reconstruídos e verificação entram no mesmo Budget da
operação; trabalho B é debitado do restante, sem reinício por ordem.
Scratch sequencial usa a regra C existente de máximo de bytes/referências,
mantendo separadamente o material do proprietário e os candidatos.

O replay recria A, referências, extensões e transições B; soma criação e todas
as operações sob o teto cumulativo de trabalho. Custos são excluídos apenas da
comparação de resultados porque o orçamento restante diminui no replay.
Tracemalloc mede pico Python separadamente; não equivale a RSS ou entradas.

Este desenho reutiliza o princípio de retenção/resolução local da O12.6G e
O12.7D, sem modificar seus runtimes, DAG/CAS, coeficientes ou persistência.
Continua havendo índice cumulativo, serialização/verificação integral e material
probatório repetido nos envelopes. Não é solução geral de escala.
