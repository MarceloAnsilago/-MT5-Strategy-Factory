# SF-O12.7D — contrato persistente experimental

Versão: `sf-operational-persistence-1`. Escopo: offline, opt-in explícito,
runtime matemático integral, armazenamento SQLite local. Implementação isolada em
`strategy_factory/operational_persistence_v1.py`; nenhum arquivo da base C alterado.

## Arquitetura e tecnologia

Foram examinados `consent_contract.py` e `batch_control.py`: o projeto já usa SQLite,
`synchronous=FULL` e transações explícitas. A D reutiliza essa tecnologia da biblioteca
padrão, sem novo servidor, scheduler, cache global ou infraestrutura de execução.
O banco operacional é próprio e não altera CAS nem checkpoints matemáticos.

Contratos vinculados: sf-strategy-events-1, sf-operational-memory-1,
sf-memory-math-1, sf-operational-transitions-1, sf-library-8 e sf-types-9.
O registro seguro de tipos de evidence_segments_v1 é reutilizado como lista fixa,
acrescida dos DTOs declarativos A/B/C; não constitui adaptador de runtime experimental.
Não há pickle, import dirigido por conteúdo ou execução de expressões Python.

São persistidos configuração/versões, consumidor e namespace, parâmetros tipados,
estado inicial, estado atual completo, records, signals, consumos, receipts, seen,
prefixos causais, watermarks e decisões originais tipadas. Cada commit vincula
sequência, request_id, identidade causal da solicitação, head anterior/posterior,
hash da decisão, hash do estado posterior, identidade da transição e cadeia de
integridade. Memórias invalidadas/expiradas e sinais anteriores não são apagados.
O snapshot inclui aliases e sua situação, origem/candle congelado e provas.

O head lógico usa o prefixo causal e o estado semântico. Uma extensão futura válida
da fonte não muda esse head. A cadeia física separada vincula o arquivo completo
da decisão e suas referências de fonte. Identidade de contrato/configuração,
estratégia, versão, instância, dataset, revisão, proveniência e calendário seguem
o namespace já definido em A/B/C. Mudar revisão/definição exige outro namespace.

## API e fronteira transacional

`Store(path, opt_in=True)` admite apenas cotas iguais ou inferiores às existentes.
`create(definition, consumer)` cria namespace inicial explicitamente; não sobrescreve.
`inspect(...)` entrega somente `StructuralView`, sempre semantically_verified=False,
sem estado operacional nem método de publicação. `restore(...)` só entrega Session
depois de replay semântico integral e verificação de todas as receipts.
Banco/namespace ausente não é substituído por estado inicial ou valores padrão.

`Session.publish(decision, request_id, expected_head=...)`:

1. Obtém `BEGIN IMMEDIATE`, verifica esquema, armazenamento e cadeia existente;
   exige que o head persistido corresponda à sessão previamente verificada.
2. Solicitação já confirmada com mesmo request_id e identidade causal é reconhecida
   como already_committed, com identidade anterior, sem novo consumo. Para esse
   reconhecimento, expected_head antigo é permitido; sessão interna obsoleta não é.
3. Para solicitação nova, expected_head deve corresponder ao head atual.
   Prepara a decisão C em cópia privada, com orçamento restante compartilhado.
4. Se aplicada, grava fontes, decisão, consumo/memória/estado/receipt no snapshot,
   cadeia e novo head na mesma transação SQLite. Nenhum efeito parcial é publicado.
5. Executa commit com journal DELETE e synchronous FULL; somente então troca o
   ponteiro único da sessão em memória e responde committed, durable=True.

False, duplicate nativo, no_transition, indisponibilidade, rejeição e bloqueio C
não criam commits. Os resultados não aplicados têm durable=False. Falhas da
camada persistente usam PersistenceError com status blocked/rejected/unavailable/
conflict/uncertain; não devem ser confundidas com aplicação confirmada.
Falha de confirmação/resposta após tentativa de commit invalida a sessão: exige
restore e repetição do mesmo request_id. Não se tenta adivinhar o resultado.
Já antes do commit, rollback mantém o head/sessão anterior; evidências novas não
ficam órfãs. Inicialização do esquema é uma transação separada, sem namespace ativo
até o commit de create; esquema incompleto nunca recebe reparo/default silencioso.

Modelo suportado: um escritor transacional por arquivo SQLite, portanto também
por namespace; `timeout=0`, concorrência incompatível resulta em conflict.
Namespace isola conteúdo, mas namespaces no mesmo arquivo compartilham a trava e
as cotas globais. Sessões são de uso sequencial por chamador; não há scheduler nem
API thread-safe de sessão. Outro processo que avance o head invalida a sessão antiga.

## Restauração e confiança

Abertura confere application_id, user_version, versão do contrato, modo de journal,
quatro tabelas e seus CREATE TABLE exatos, ausência de objetos adicionais/triggers,
limites físicos e quick_check. Leitura abre em rw para permitir recuperação de
hot journal SQLite após interrupção, sem criar banco ausente.

Inspeção estrutural verifica configuração/genesis/namespace, contiguidade/contagem,
unicidade, heads, hashes, referências, ausência de fontes órfãs e snapshot atual.
Não afirma que esses dados representam uma decisão matemática válida.

Restauração reconstrói datasets, tipos e definições a partir das fontes arquivadas,
reexecuta cada decisão usando A/B/C integral e compara a identidade da transição e
o hash do snapshot **em cada commit**. Revalida as receipts e compara o snapshot
final completo, incluindo consumo, memória, aliases, seen, prefixos e watermarks.
Somente esse resultado promove Session. Não se hidrata snapshot não verificado
diretamente em runtime. Falta de prova ou capacidade bloqueia a promoção.

Hash não autentica origem. Um adversário com controle do banco pode reescrever
um histórico inteiro semanticamente válido ou repor uma cópia antiga válida.
`expected_head` externo em inspect/restore detecta divergência/rollback contra
âncora conhecida; não há âncora remota, assinatura ou proteção física de disco.

## Evidências: retenção e resolução

Decisões completas, inclusive observações e candidatos perdedores, ficam em
op_commits. op_sources mantém fontes imutáveis por hash e namespace, referidas
pelo codec; não existe dependência de arquivo externo temporário após commit.
Mesmo datasource pode ser deduplicado entre candidatos. Não há truncamento,
expurgo ou coleta de lixo automática. Perder/adulterar uma fonte impede restauração.

A fonte arquivada inclui todos os registros normalizados originalmente auditados
pelo CausalDataset (OHLC, volumes/spread admitidos), auditoria original completa,
source_manifest, calendário completo, cobertura e fontes/linhas de volume quando
presentes. A reconstrução reaudita as linhas, conferindo igualdade. Preserva-se
a auditoria anterior como material do arquivo, sem falsificar a nova auditoria
como se fosse o payload bruto original. Não se promete reconstruir campos do
broker que nunca chegaram ao CausalDataset, nem autenticar o feed/API original.
selection_metrics é telemetria não semântica e normalizada para {}; os campos
matemáticos, snapshots e provas necessários ao runtime integral são preservados.

## Capacidade e custos

Sem ampliar limites A/B/C: 2.000.000 unidades de trabalho, 100.000 entradas modeladas,
256 records e 1.048.576 bytes canônicos como máximos por operação completa.
No orçamento D, o pico canônico soma armazenamento lógico global retido, buffers,
material temporário e pico probatório C. Trabalho inclui abertura/integridade,
codificação/reconstrução, preparação e verificação semântica; orçamento restante
é passado a C. Contagem de entradas do codec/parser é conservadora e cumulativa.
Cache SQLite de 1 MiB é representado conservadoramente por 2.048 entradas.
Não se equiparam essas métricas a RSS Python ou a bytes totais do sistema operacional.

Adicionalmente: até 16 namespaces/arquivo, 128 commits e 256 fontes/namespace,
4.096 linhas/referências e 4 MiB físicos por banco, com page_count conferido antes
de publicar. Este teto físico inclui páginas/índices/espaço livre; não amplia o
teto lógico canônico de 1 MiB. O rollback journal temporário requer espaço físico
adicional. Arquivos/buffers internos do SQLite e filesystem não são modelados
byte a byte. Não se garante recuperação diante de disco cheio, hardware defeituoso
ou filesystem que desobedeça flush; erros não autorizam usar estado não verificado.

Não há replay semântico do histórico inteiro por nova publicação: há varredura de
integridade limitada e avaliação integral da nova decisão. Restore exige replay
integral cumulativo mais verificação de receipts, sem orçamento novo por commit.
Uma sessão longa pode deixar de caber no orçamento de restauração; isso deve
bloquear restore, não conceder confiança parcial. Não há compactação/checkpoint
semântico incremental nesta etapa. Aumento de escala exige autorização futura.
processed_bytes mede tráfego cumulativo de canonicalização/leitura, distinto do
pico retido; os dois valores são expostos, sem ocultar repetição.

## Limites de garantia

Testes de subprocesso encerram processos sem cleanup antes/depois do commit e
durante abertura/restauração, e verificam recuperação SQLite real. Demonstram
interrupção de processo local; não simulam corte físico de energia/controlador.
A confirmação durável depende do contrato SQLite/OS/filesystem local.
A garantia de idempotência cobre apenas os registros operacionais deste contrato,
com mesmo banco íntegro/namespace e evidências retidas. Não existe execução
financeira exatamente uma vez. Consumo A/B/C isolado continua em memória.

Uma transição por decisão permanece fixa. PETR4 é a admissão real restrita;
multiativo não homologado, sem adaptador operacional geral dos runtimes experimentais,
sem autenticação de origem e com as limitações O12.6/G4 preservadas.
Não há ordens, posições, stops/targets/trailing efetivos, MT5/Rico ou backtest.
