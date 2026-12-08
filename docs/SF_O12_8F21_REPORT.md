# SF-O12.8F.2.1 — recursos regularizados e auditabilidade delimitada

08/12/2026, branch `sf-o12-offline`, base `37b1e3a`.
[Autorização integral](SF_O12_8F21_AUTHORIZATION.md) preservada e
[aprovação parcial F.2](SF_O12_8F2_PARTIAL_APPROVAL.md) registrada. Git inicial
limpo, remoto igual após fetch e fsck sem erros. Somente F.2.1 executada.

**Resultado delimitado:** o sucessor corrige read_only, troca efetivamente a
representação do índice, separa unidades de registros e livros e conclui replay
independente integral do prefixo de referência **66**. A operação **67 foi admitida**.
A curva admitiu 74; a retomada para 75 bloqueou pelo teto operacional original
de 64M, sem alterar o head. O prefixo 74 não foi auditado nesta curva. Não se
declara garantia universal, conclusão irrestrita da E.6/F.1/F.2 nem homologação
de backtests prolongados. Entregar para avaliação humana e não avançar à F.3.

## Contrato e implementação

Fachada nova `sf-regularized-checkpoint-1`, índice imutável e recursos
`sf-operational-audit-resources-2`, opt-in com BALANCED e EXPERIMENTAL explícitos.
[Contrato de recursos](SF_O12_8F21_RESOURCES.md),
[reservas de índices](SF_O12_8F21_INDEX_RESERVATIONS.md),
[livros independentes](SF_O12_8F21_BUDGETS.md),
[auditabilidade](SF_O12_8F21_AUDITABILITY.md),
[read_only](SF_O12_8F21_READ_ONLY.md), [fontes consultadas](SF_O12_8F21_CONSULTED.json).

Reutiliza codecs/chunks/manifestos E.6, Step/Core/certificação incremental F.1,
estrutura física F.2 e runtimes aprovados E.5/E.4/E.1/D.1/B. A única autoridade
financeira continua B. Não há máquina paralela, novos tipos de operação, CAS,
persistência transacional, cache global ou scheduler.

### Registros e coexistência

Histórico preservado: motor 188 + cinco reservas de 140 IDs (700) + nós/CP 138 =
1.026. A F.2.1 não muda essa conta antiga: publica unidades sucessoras separadas
para lógica acumulada e reservas simultâneas, ambas finitas em 1.024.

Candidato de índice compartilha blocos imutáveis da base, não copia dict completo.
Não há segundo mapa completo dos Steps nem plain/tupla integral para digest:
o SHA recebe linhas ordenadas por merge. Testes demonstram 100 linhas únicas
entre dez versões e identidade dos blocos compartilhados, além de equivalência
com encoder integral. Reservas: I+3D+2 linhas e 3K+2 slots de blocos/heap, mais
metadados, arquivos, motor e cursores. Não se reduz arbitrariamente cinco.

Na operação 67: 188 motor + 140 IDs + 138 nós/certificados = **466 lógicos**;
**709 residentes** reservados. A sombra histórica do índice é 700, enquanto a
representação nova reserva 166 linhas mais 203 slots de blocos. Arquivos antigos
continuam contados, com high-water e piso do motor que não caem ao auditar alvo
antigo. Bytes, entradas e referências permanecem independentes.

### read_only e isolamento

Guardas anteriores a efeitos cobrem escrita, criação, selagem, índice, publicação,
put, retomada, setters e reinicialização direta de Archive/Store/Session. Os testes
com spies não permitem atingir mkdir/open/rename/fsync nos mutadores; snapshots
byte a byte e head/contadores permanecem idênticos. Consultas são permitidas e
cobradas, sem publicar cache de índice ou arquivo.

Medidores têm finalidade e identidade ativa. Auditoria não pode gravar nó/CP
operacional; execução não pode financiar recibo/cursor. Contas e relógios não
podem ser reiniciados por setters. Falha de orçamento preserva head e cursor;
falha de preflight de auditoria também preserva alvo e relógio.

## Orçamentos e limites da garantia

Execução continua com 64M, auditoria/verificação com 520M e combinado com 584M.
Cada chamada mantém 4M. O teto de auditoria é derivado de 128 avanços mais gênese
e diagnóstico: 130×4M. Todo trabalho real e toda tentativa continuam debitados.
Crédito não é transferível e não financia efeitos operacionais.

Publicação exige crédito de auditoria disponível ≥(N+2)×4M, gravado no certificado.
No alvo 66 isso representa 272M. É um limite de crédito para chamadas bem sucedidas
sob o teto individual; **não prova viabilidade universal** de cada avanço ou proteção
irrevogável contra gastos posteriores. Corrupção, falhas, consultas extras,
limites individuais/estruturais e tempo podem impedir replay. O contrato explica
precisamente essa limitação, sem substituir semântica por hashes.

## Dez cenários obrigatórios

Cada cenário compara resultados completos sem custo com o runtime aprovado,
retoma antes das operações, conclui auditoria progressiva e compara estados/pools
com replay integral independente E.5. Conservam preços, quantidades, IDs,
causalidade, revisões, prioridades, ativações, fills, cancelamentos e liquidez.
Duplicatas finais são idempotentes. Oráculos manuais e invariantes B históricos
também permanecem na consolidação preservada.

| Cenário | ID | Avaliação delimitada |
|---|---|---|
| Duas IOC Market | two_market_IOC | Aprovado |
| Duas Limit IOC | two_limit_IOC | Aprovado |
| Market/Buy Stop | market_buy_stop | Aprovado |
| Cancelamento conjunto E.1 | E1_joint_cancel | Aprovado |
| Rejeição/nova solicitação de duas Stop Limit | E2_rejection_retry | Aprovado |
| Fill durante cancelamento | fill_during_cancel | Aprovado |
| Revisão de preço | price_revision | Aprovado |
| Revisão de quantidade | quantity_revision | Aprovado |
| Expiração por candles | candle_expiry | Aprovado |
| Substituição | replacement | Aprovado |

[Equivalência](SF_O12_8F21_EQUIVALENCE.json),
[integridade](SF_O12_8F21_INTEGRITY.json), [atomicidade](SF_O12_8F21_ATOMICITY.json),
[read_only](SF_O12_8F21_READ_ONLY.json), [auditabilidade](SF_O12_8F21_AUDITABILITY.json).
Negativos incluem segmentos/índices/cursor/recursos adulterados, origem divergente,
omissões/ordem/duplicação, redução de contadores, capacidade, semântica falsa,
escrita, selagem, índice e falha antes de publicar. Garantias são locais sequenciais.

## Curva única e auditoria de referência

Mesma sequência Stop histórica sem ativação; admissão conta como operação 1.
Retomada em cada operação. Não foram repetidos benchmarks antigos nem a curva nova.
[Dados completos](SF_O12_8F21_GROWTH.json) incluem composição, reservas, fases,
leitura/escrita, arquivo físico, RAM e tempos.

| Operação | Situação | Trabalho apply/retomada bloqueada | Lógicos | Residentes | Entradas | Bytes combinados |
|---|---|---:|---:|---:|---:|---:|
| 32 | Admitida | 598.653 | 256 | 394 | 62.791 | 1.212.046 |
| 35 | Admitida | 635.325 | 274 | 421 | 65.980 | 1.293.589 |
| 64 | Admitida | 996.511 | 448 | 682 | 96.794 | 2.081.838 |
| 66 | Admitida | 1.021.869 | 460 | 700 | 98.919 | 2.136.200 |
| 67 | Admitida | 1.034.569 | 466 | 709 | 99.981 | 2.163.381 |
| 74 | Admitida | 1.123.875 | 508 | 772 | 107.419 | 2.353.648 |
| 75 | Retomada bloqueada | 367.580 | 508 | 563 | 52.234 | 1.218.823 |
| 128 | Não executada | — | — | — | — | — |

Depois de 74, execução consumira 63.632.460. A retomada seguinte recebeu 367.540,
tentou 367.580 e registrou o primeiro excesso de **40 unidades**, sem avaliar
o comando 75 ou escrever seu Step. Head 74 preservado. Não se usou saldo de auditoria
para continuar. Registros, entradas e bytes tinham folga; o primeiro gargalo
remanescente foi trabalho operacional cumulativo, com muita leitura/verificação
e materialização repetida. Revalidação A permanece intencionalmente completa.

Com o checkpoint 66 emitido no mesmo experimento como alvo, o auditor concluiu
gênese e 66 avanços: **verified=true, pending=0**. Máximo por avanço confirmado:
1.018.521, inferior a 4M. Trabalho de auditoria/verificação: **40.699.129**,
incluindo diagnóstico; subconjunto de replay: 40.695.549. Execução permaneceu
**64.000.040**, e combinado foi **104.699.169**, sob o teto sucessor de 584M.
Nenhum contador foi reiniciado. Isso não completa retroativamente a F.2 antiga.

Arquivo final 1.065.653 bytes; grafo Python da sessão final 102.497 bytes.
Na operação 66, antes de auditar, media 88.618 bytes. São medidas de grafo alcançável,
não RSS. Tempo total observado cerca de 124,25 s: curva operacional cerca de
85,04 s e auditoria cerca de 39,21 s, cada sequência sob seu relógio de 120 s.
Não se declara ganho de velocidade ou O(delta); o apply 35 aumentou de 509.384 na
F.2 para 635.325 pelas verificações/contabilização adicionais.

## Critérios e parecer

| Critério autorizado | Parecer |
|---|---|
| Correção efetiva read_only no sucessor | Demonstrada, inclusive helpers e reinicialização |
| Recursos coerentes/versionados | Implementados com unidades e limites independentes |
| Orçamentos separados verificáveis | Demonstrados; nenhum efeito operacional pelo auditor |
| Redução fundamentada dos registros | Demonstrada por representação e coexistência; 67 recuperada |
| Auditoria integral do alvo 66 | Concluída no novo experimento |
| Equivalência funcional | Demonstrada nos dez cenários |
| Integridade e atomicidade | Demonstradas nos casos testados, sem durabilidade |
| Preservação histórica | Conferida pela consolidação e comparação congelada |
| Garantia universal de auditabilidade | Não demonstrada; limites explicitados |
| Auditoria integral do prefixo 74 | Não executada nesta curva |
| 128 operações | Não executadas, após primeiro limite |

Parecer favorável à **regularização e auditabilidade delimitadas da F.2.1 para
avaliação humana**. E.6/F.1/F.2 históricas continuam parcialmente aprovadas, com
resultados intactos. Não se declara conclusão geral de toda a arquitetura.

Limitações remanescentes: trabalho repetitivo de fonte/prefixos, montagem transitória
do motor legado, limite operacional 64M, crédito de auditoria condicional,
autoridade/contadores voláteis, ausência de transação durável, proteção externa
contra rollback, concorrência e recuperação de solicitações incertas. F.3 permanece
[somente preparada documentalmente](SF_O12_8F21_PREPARATION_FOR_F3.md).

Validação final única após revisão: [resultado efetivo](SF_O12_8F21_VALIDATION.json),
1.955 testes previstos, preservando os 1.927 IDs anteriores, 201 históricos,
catálogo 53/30 e runtimes aprovados. UTF-8 estrito, autorização byte a byte,
arquivos físicos e hashes conferidos; roadmap/tracker somente por apêndice.
Commit, push e Git limpo encerram para avaliação humana, sem próxima etapa automática.
