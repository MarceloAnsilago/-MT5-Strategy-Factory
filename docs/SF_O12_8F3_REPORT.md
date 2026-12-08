# SF-O12.8F.3 ? persist?ncia transacional e recupera??o operacional

08/12/2026, base `183d5c068ff377dae1c654bad5d4387acf1f7d7d`, branch `sf-o12-offline`.
[Autoriza??o integral](SF_O12_8F3_AUTHORIZATION.md) preservada byte a byte;
[aprova??o delimitada F.2.1](SF_O12_8F21_APPROVAL.md) registrada.
Git inicial limpo, remoto igual ap?s fetch. fsck sem corrup??o; objetos dangling
preexistentes foram preservados. Sem subagentes, merge, MT5/Rico ou execu??o nativa.

## Resultado e contrato

Sucessor `sf-transactional-checkpoint-1`, opt-in, publica conjunto operacional e resultado
numa transa??o SQLite DELETE/FULL. Reutiliza arquitetura, sem?ntica, codecs e guardas
F.2.1 e tecnologia da O12.7D. B permanece ?nica autoridade financeira.
[Contrato versionado](SF_O12_8F3_CONTRACT.md), [protocolo](SF_O12_8F3_PROTOCOL.md),
[recupera??o](SF_O12_8F3_RECOVERY.md), [?rf?os](SF_O12_8F3_ORPHANS.md),
[?ncoras](SF_O12_8F3_ANCHORS.md), [recursos](SF_O12_8F3_RESOURCES.md).

SQLite vincula estado/head/CP/certificado/ra?zes/IDs, livros separados/combinado,
cr?dito/high-water/refer?ncias, solicita??o/conte?do/estado anterior e resultado tipado.
Reserva dur?vel precede execu??o e a pr?pria recupera??o. Processo morto deixa consumo
reservado conservador de 4M; sucesso registra custo efetivo. N?o h? saldo novo por restart.
Trava Windows cobre o intervalo entre commits de reserva e publica??o, al?m do isolamento SQL.

As quedas usam subprocessos reais com os._exit(93), inclusive escrita parcial com flush,
ap?s seal, antes e ap?s commit, antes da resposta e durante recupera??o. S?o testes de
interrup??o de processo, n?o perda f?sica de energia. Repeti??o resolve resultado confirmado
sem resposta; opera??o anterior ao commit pode ser refeita sem adotar envelopes ?rf?os.
Caso Market com fills demonstra igualdade de fills/estados/pools ap?s resolu??o e restart.

## Evid?ncias e equival?ncia

[Valida??o final](SF_O12_8F3_VALIDATION.json) registra a consolida??o ?nica ap?s revis?o,
seus IDs, falhas/erros/skips e integridade. A aprova??o t?cnica desta entrega depende de
`passed=true` nesse arquivo; a decis?o humana continua necess?ria.
[Equival?ncia](SF_O12_8F3_EQUIVALENCE.json), [quedas](SF_O12_8F3_CRASHES.json),
[concorr?ncia](SF_O12_8F3_CONCURRENCY.json) e [integridade](SF_O12_8F3_INTEGRITY.json)
registram as asser??es efetivas, sem substituir evid?ncia por alega??o universal.

| Cen?rio preservado | Compara??o exigida |
|---|---|
| Duas IOC Market | Result completo, fills, pre?os, estados e liquidez |
| Duas Limit IOC | Result completo, estados, IDs e pools |
| Market/Buy Stop | Ativa??es, causalidade, prioridades e consumo |
| Cancelamento conjunto E.1 | Solicita??es, estados e efeitos |
| Rejei??o e nova solicita??o de duas Stop Limit | Identidades, causalidade e estados |
| Fill durante cancelamento | Fills, quantidades, cancelamento e liquidez |
| Revis?o de pre?o | Proposta, confirma??o, pre?os e prioridade |
| Revis?o de quantidade | Quantidades, identidades e estados |
| Expira??o por candles | Fronteira causal, estados e validade |
| Substitui??o | Ordem anterior, nova identidade e consumo |

Cada sequ?ncia reabre antes das opera??es, repete a ?ltima solicita??o ap?s rein?cio,
continua cursor independente ap?s restart e compara com replay integral aprovado E.5.
A compara??o exclui somente telemetria de custo do Result. A auditoria preserva seu livro;
retomada operacional ? debitada separadamente. Read_only e helpers mutadores s?o testados
com snapshots byte a byte e spies antes de efeitos de filesystem.

## Medi??es delimitadas

[Fixture f?sica retida](SF_O12_8F3_MEASUREMENTS.json): tr?s opera??es, revis?o de quantidade,
retomada, cursor retomado e auditoria integral com zero pend?ncias. Volume: **174.149 bytes**;
grafo Python alcan??vel: **32.314 bytes**; trabalho operacional: **1.476.580**;
auditoria: **1.026.350**; combinado: **2.502.930**. O arquivo registra tempos por publica??o,
retomada, custos por fase, configura??o FULL/DELETE e invent?rio f?sico SHA-256.

Publica??o inclui custos financeiros, fsync e commits. N?o houve benchmark FULL/OFF;
portanto n?o h? percentual causal de overhead nem promessa de velocidade. As dez sequ?ncias
e a matriz de crashes acrescentam medi??es pequenas; nenhuma curva extensa/128 foi repetida.
Mantidos 64M/520M/584M, 4M/chamada, registros 1.024/1.024, 200.000 entradas e 4 MiB.

## Limita??es e parecer de encerramento da F

Parecer favor?vel ao encerramento **delimitado da F experimental offline**, condicionado
? valida??o final e ? avalia??o humana. Isso n?o ? homologa??o operacional em corretora,
recupera??o universal, autentica??o externa ou execu??o financeira exatamente uma vez.
A F.2.1 permanece aprovada no escopo original; E.6/F.1/F.2 conservam hist?ricos parciais;
o prefixo 74 continua n?o auditado. Os 1.955 IDs anteriores, 201 hist?ricos e cat?logo
53/30 devem estar preservados na valida??o final.

[Invent?rio completo de limita??es](SF_O12_8F3_LIMITATIONS.md): retomada conserva o prazo
original de **120 s, inclusive desligamento**; reservas integrais podem bloquear cedo;
g?nese n?o publicada n?o ? adotada; leitura estrutural read_only n?o publica custos;
falhas externas sem acesso n?o podem debitar o banco; rollback coordenado exige ?ncora
independente; n?o houve perda f?sica de energia nem prova universal de auditabilidade.

[Prepara??o da G exclusivamente documental](SF_O12_8F3_PREPARATION_FOR_G.md).
G, H e O12.9 n?o iniciadas. Entregar commit/push e Git limpo, ent?o encerrar para avalia??o humana.
