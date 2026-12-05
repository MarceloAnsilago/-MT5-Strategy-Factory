# SF-O12.6G.2 — Contrato experimental sf-evidence-segments-1

Base `1cfe86b`, branch `sf-o12-offline`, autorização de 05/12/2026. O integral v8
e a G.1 permanecem inalterados e independentes. A G.2 é exclusivamente opt-in,
offline e isolada do CAS. Não há dependência nova fora da biblioteca padrão Python.

## API, adoção e rollback

`evidence_v1.evaluate(envelope, dataset, decision, directory=..., revision=...,
opt_in=True)` executa a cópia experimental da ordem matemática G.1 com o orçamento
de evidências compartilhadas, produzindo um resultado com status, tipo, valor,
arquivo resolvível e métricas. O diretório deve ser novo e explicitamente escolhido.
Nenhum diretório existente é sobrescrito. Não há adoção automática nem cache global.

`archive_result(result, directory, scope_data=...)` organiza separadamente um
resultado já produzido pelo integral ou pela G.1. Essa modalidade isolada não
resolve um bloqueio que tenha ocorrido antes de o resultado existir. O caminho
integrado usa `EvidenceRuntime`, com orçamento e arena locais à avaliação.

`verify(evaluation)` resolve o arquivo, confere raiz confiável e escopo, reconcilia
documento normalizado e identidade da expressão com o envelope original e invoca
o verificador aprovado sobre o conteúdo reconstruído. `replay(...)` confere o
dataset/revisão/calendário/proveniência e recompõe pelo caminho experimental,
comparando os 14 grupos probatórios e o resultado tipado sem tolerâncias.
`Archive(path, expected_scope=..., expected_root=...)` permite reabrir uma entrega
confirmada. Sem âncoras externas, checksums dão consistência interna, não autenticidade.

Rollback: voltar às fachadas `indicator_library_v8.evaluate` ou
`retention_executor_v1.evaluate`. Os arquivos experimentais não são requisito dessas
fachadas, não mudam seus limites e não migram seus snapshots históricos.

## Registros, identidades e compartilhamento

A arena codifica valores com tags distintas para string, inteiro, booleano, float
de telemetria, Decimal, null, lista, tupla, esquema de dicionário, dicionário e
dataclass confiável. Decimal conserva sua representação textual e expoente. Float
aparece somente onde já existia em telemetria; não substitui fórmulas Decimal.
Tipos reconstruídos vêm de uma lista fixa de módulos/classes locais; não há pickle
ou importação de classe arbitrária indicada por arquivo.

Registros são bytes imutáveis. Cada identidade Merkle usa domínio de versão,
identidade de escopo, tag e conteúdo; registros compostos usam os hashes binários
dos filhos, independentemente dos índices locais de armazenamento. Dicionários
compartilham esquema de chaves ordenadas e guardam referências para seus valores.
Strings e subestruturas repetidas são armazenadas uma vez. Registros numericamente
iguais com fórmula, origem ou disponibilidade diferentes não viram a mesma prova.
Compartilhar a folha textual `100` não equivale a compartilhar sua prova completa.

O escopo inclui envelope original e identidades de estrutura/atribuição/expressão,
instrumento, timeframe base, hash auditado do dataset, revisão explícita, auditoria
de volume com revisão/proveniência, calendário/versionamento, decisão e precisão.
Fórmulas, parâmetros, timeframes das consultas, warmup, disponibilidade e dependências
permanecem nos payloads e no grafo. O namespace conservador inclui a expressão:
compartilhamento entre estratégias/candidatos não é implementado nesta etapa.

IDs novos da raiz e dos registros são próprios da G.2. Os payloads semânticos
reconstroem os tipos e hashes legados por completo; não se declara igualdade entre
um hash Merkle novo e o hash de JSON legado. A reconciliação é verificável por
reconstrução e comparação dos campos, incluindo identidades de eventos.

## Canonicalização e prova temporal durante a execução

`SharedBudget` substitui somente o orçamento da cópia experimental do runtime.
Um único dicionário de registros atende toda a avaliação e o empacotamento final.
Cada registro novo consome seus bytes canônicos reais, e cada raiz de consulta
consome também uma referência de quatro bytes. Não se abre uma cota por consulta,
segmento, indicador ou operador. O registro expandido continua limitado a 128 KiB.

Para reconciliar identidades legadas, o JSON ordenado é reconstruído em fragmentos
da DAG e passado ao SHA-256. São contabilizados separadamente todos os bytes de
hash legado, inclusive repetições, e todos os bytes de identificação Merkle,
incluindo domínio, escopo e hashes dos filhos. O limite de 1 MiB no novo contrato
incide sobre a representação canônica única e suas referências, em vez da soma de
JSONs expandidos redundantes. Essa mudança explícita de representação é a economia;
não se afirma que o volume expandido deixou de existir ou que o SHA-256 ficou gratuito.

Provas `TemporalProof` passam a uma representação compacta imutável na arena,
com índice de duas entradas modeladas por chave/referência, em lugar da reserva
original de todos os campos expandidos. Outros registros temporais/estruturais
mantêm a retenção conservadora anterior. `SequenceView` percorre as provas
compactas ao empacotar a tupla final, reconstruindo uma por vez. O conteúdo completo
permanece resolvível. A arena ainda está em RAM durante a avaliação; "compacta"
não significa gravação contínua em disco. A persistência segmentada ocorre no commit.

Memo AST, contexto, fontes, hashes de prefixo e vetores matematicamente necessários
continuam retidos conforme a G.1. Não há estado incremental de indicador nem poda
de recorrência. Isso explica limites restantes mesmo após reduzir provas repetidas.

## Segmentos e transação

Cada linha contém um registro completo `[tag,payload]`; uma linha nunca atravessa
segmentos. Referências locais apontam somente para registros anteriores e podem
atravessar segmentos. A DAG é verificada em ordem, rejeitando referência ausente,
futura ou circular e duplicação de registro imutável. A raiz Merkle e os hashes
dos segmentos vinculam o conteúdo, e o manifesto registra escopo, sequência,
primeiro índice, quantidade e bytes de cada segmento.

A gravação usa arquivos `.pending`, flush, fsync e rename no mesmo diretório.
O manifesto é confirmado por último. Sem `manifest.json`, a transação é incompleta
e não é promovida automaticamente. Arquivo inesperado ou pendente em uma entrega
confirmada também é rejeitado. A recuperação suportada reabre um conjunto já
confirmado com suas âncoras; uma interrupção anterior ao manifesto exige nova
avaliação em outro diretório. Não há promessa de retomada de uma escrita parcial,
nem de atomicidade de hardware além das operações locais usadas.

## Limites cumulativos e memória

| Recurso | Limite do contrato |
|---|---:|
| Registro expandido de hash / registro persistido | 128 KiB |
| Segmento / manifesto | 128 KiB |
| Canonicalização única com escopo e referências, por avaliação | 1 MiB |
| Soma real de segmentos e manifesto, por arquivo experimental | 1 MiB |
| Registros imutáveis | 32.768, além do limite de bytes |
| Memória modelada, incluindo arena e scratch | 100.000 entradas |
| Trabalho combinado de avaliação e evidências | 2.000.000 unidades |

A arena acrescenta dois proprietários de índice/registro por registro único,
seus bytes arredondados em unidades de 512 e reserva de três buffers de 128 KiB
para staging/serialização. No empacotamento, soma-se conservadoramente o pico
modelado do avaliador ao custo da arena. Isso pode bloquear casos que a G.1 admite;
nenhuma reserva foi reduzida para forçar aprovação. A resolução também limita
profundidade, trabalho e proprietários reconstruídos, descontando arena/segmentos
da cota de memória. Cópias de strings decodificadas não alteram os registros originais.

Trabalho de identificação e atualização de hashes é acumulado e somado ao trabalho
do avaliador, com verificações durante a execução e no empacotamento. Esse modelo
é conservador e pode contar parte do trabalho em ambos os componentes. Não é uma
contagem de instruções de CPU. Resolução, verificação e replay têm tempos próprios;
cada chamada de replay é uma nova avaliação completa, sem acumular sua cota com a
chamada anterior nem reutilizá-la para continuar uma avaliação bloqueada.

## Interfaces e limitações

G.3 poderá usar raízes tipadas, dependências causais e escopo como referências de
checkpoints. Terá de demonstrar sementes, ordem Decimal e replay de prefixo por
fórmula; o contraexemplo SMA anterior permanece válido. G.4 poderá medir admissão,
storage, reconstrução e retenção sob datasets/calendários fixos. Compartilhamento
futuro exigirá namespaces compatíveis e isolamento de estado operacional.

Esta G.2 não implementa gravação contínua de todas as estruturas, eviction de memo
AST, reconstrução preguiçosa geral de snapshots, armazenamento ilimitado ou
compartilhamento global. O manifesto e as provas não fornecem autenticidade sem
âncora externa. O tamanho de objeto Python observado é uma medida parcial do grafo
retido, e RSS amostrado não é pico. As medições e os bloqueios restantes são
descritos no relatório, sem transformar ausência de capacidade em equivalência.
