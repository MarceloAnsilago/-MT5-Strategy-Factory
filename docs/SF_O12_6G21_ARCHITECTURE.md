# SF-O12.6G.2.1 — Arquitetura e contrato experimental

Contrato opt-in `sf-evidence-stream-1`, evolução localizada da G.2, base `e6524e4`.
Integral, G.1 e G.2 permanecem byte a byte como fontes de referência; não há migração
automática nem alteração do CAS. A autorização integral está em
[SF_O12_6G21_AUTHORIZATION.md](SF_O12_6G21_AUTHORIZATION.md).

## Interfaces e reutilização

`evidence_stream.evaluate(envelope, dataset, decision, directory=..., revision=...,
opt_in=True)` produz a avaliação e publica um arquivo de evidências próprio.
`verify(result)` reutiliza o verificador semântico e os vínculos causais da G.2.
`replay(result, dataset, revision=..., directory=...)` refaz o cálculo em uma nova
avaliação limitada, verifica ambos os resultados e reconcilia os seus componentes.
`Archive.resolve()` devolve o resultado com coleções probatórias sob demanda;
`resolve_record(index)` permite resolução localizada de um registro autenticado.

A implementação estende `evidence_segments_v1.Arena`, reutilizando o percurso JSON,
validação de entrada, tipos confiáveis, limites e orçamento de hash legado. Também
reutiliza `EvidenceRuntime` da G.2 e a análise de vida útil da G.1. A cópia isolada do
executor altera somente ciclo de vida, armazenamento e orçamento; os kernels e a
ordem matemática permanecem os aprovados. O terceiro módulo é uma fachada pequena.
Não há serviço, processo, dependência de pacote, banco, cache global ou infraestrutura
de estratégias paralela. Voltar à G.1/G.2/integral exige apenas escolher sua API anterior.

## Causas demonstradas e decisões

| Causa demonstrada na G.2 | Intervenção localizada |
|---|---|
| Arena conserva todas as linhas compactas em uma lista enquanto provas expandidas também vivem | Gravação progressiva e referências em mapas probatórios |
| SHA Merkle é calculado antes de consultar a deduplicação | Cache limitado de identificações por conteúdo imutável, anterior ao SHA |
| Índices Python possuem chave digest, inteiro e tabela, além de listas de digests/linhas | Índice fechado de ordinais e vetores compactos por blocos |
| Identidades SHA são armazenadas como 64 caracteres hexadecimais | Representação binária de 32 bytes, reconstrução textual exata |
| Datas e prefixos de slots se repetem | Concatenação exata de prefixo ISO e relógio compartilháveis |
| Dataclass é representada por wrapper, dicionário e esquema | Linha tipada com esquema explícito compartilhado e referências aos valores |
| Reconstrução integral e comparação repetida do mesmo conteúdo | Coleções preguiçosas e reconciliação por subraízes tipadas verificadas |
| Callbacks do runtime e a função AST recursiva conservam ciclos após o último uso | Quebra explícita desses vínculos ao terminar o executor |

O teste de ciclo de vida prova que a arena produtora deixa de existir após o retorno
sem exigir `gc.collect`. A ligação do spool ao produtor é fraca. Os tempos e picos
observados constam nas medições; hipóteses sobre otimizações futuras não são tratadas
como ganhos realizados. Memo AST e caches matemáticos continuam retidos: não houve
eviction genérica, pois podem atender leituras históricas e acesso aleatório.

## Registros e wire format

As tags semânticas anteriores de primitivos, listas, tuplas e dicionários são
reutilizadas. `X` representa exatamente uma string hexadecimal minúscula de 64
caracteres, em 32 bytes; não converte valores numéricos nem altera proveniência.
`P` concatena exatamente duas partes de uma string ISO, preservando cada caractere.
`R` contém rótulo da classe confiável, esquema ordenado dos campos e referências
para todos os valores. O esquema é conferido contra a definição congelada da classe.

Cada registro tem comprimento de quatro bytes, tag e payload. Referências usam
inteiros de comprimento variável; primitivas mantêm JSON canônico, exceto `X`.
Registros não atravessam segmentos. Uma referência aponta somente para um ordinal
anterior, e sua identidade usa o digest completo do filho, não o ordinal físico.
O domínio de hash e o escopo são próprios desta versão. A ordem de inserção não
define igualdade semântica; a identidade Merkle depende do conteúdo tipado completo.

O escopo continua vinculando envelope/atribuição, instrumento, timeframes, dataset
auditado/revisão, volume/proveniência, calendário, decisão e precisão. Fórmulas,
parâmetros, origem, warmup, disponibilidade e dependências permanecem nos registros
ou no grafo. Não se compartilha uma prova apenas porque seu valor é numericamente igual.
Hashes legados são reconstruídos pelo JSON exato em fragmentos, com bytes expandidos
e trabalho contabilizados. IDs nativos novos não são apresentados como IDs da G.2.

## Produção progressiva e publicação

O produtor conserva no máximo um bloco de segmento em formação. Ao fechar um
segmento, grava `.pending`, aplica flush/fsync, renomeia no mesmo diretório, relê
e verifica seu hash. Só então libera o bloco. Endereços de registros guardam
segmento, posição e comprimento em vetores numéricos compactos. Depois da confirmação,
payloads são lidos do arquivo quando necessários; continuam contados nos bytes
canônicos, no armazenamento e no trabalho acumulado.

Provas de fonte e de buffer são gravadas ao serem produzidas, conservando chave e
ordem de inserção. Provas temporais já compactadas são referenciadas diretamente no
resultado, sem decodificar/reidentificar cada uma durante o empacotamento. Estruturas
e interações que necessitam acesso aleatório continuam usando a política conservadora
anterior; não foi generalizada a substituição de todos os mapas internos.

Antes de publicar, todos os segmentos são novamente conferidos e arquivos inesperados
ou pendentes são rejeitados. O manifesto é confirmado por último, por rename. Sem ele,
a avaliação é incompleta. Não se sobrescreve diretório existente, não se publica uma
continuação de avaliação bloqueada e não se altera um produtor já publicado. A
recuperação suportada reabre uma publicação confirmada com suas âncoras; transações
interrompidas exigem nova avaliação. Não se promete recuperação de hardware além das
operações locais usadas. Raiz/escopo protegem conteúdo; autenticidade exige âncora externa.

## Índices, buffers e contabilização

O índice usa 65.536 posições de quatro bytes e no máximo os mesmos 32.768 registros
da G.2. Guarda ordinais; compara os 32 bytes completos de identidade em colisões.
Não há uma chave digest Python e um inteiro Python retidos por registro. Digests e
endereços usam blocos de 256 entradas, evitando realocação de um grande vetor inteiro.

O modelo soma o tamanho observável das alocações compactas por `sys.getsizeof`,
reservas para caches, três buffers de 128 KiB e cabeçalhos/metadados. A unidade de
conversão continua 512 bytes estimados; o teto continua 100.000 entradas. Uma reserva
adicional antes de crescer um bloco protege a alocação seguinte. Os componentes
matemáticos do modelo anterior não foram descontados. Foi substituída a estrutura
física dos índices, com medidas observáveis, não apenas reduzido seu contador.

Cada cache é limitado fisicamente a 32 KiB e 256 entradas pequenas; chaves/payloads
grandes não são retidos nele. A reserva conjunta inclui folga para objetos Python.
O custo de disco permanece integralmente nos acumuladores. O empacotamento usa a base
real ainda viva na última verificação de capacidade, em vez de somar a arena inteira
ao pico de scratch de uma fase anterior que já terminou. Isso evita sobreposição fictícia.

| Limite cumulativo | Valor preservado |
|---|---:|
| Registro persistido / hash legado expandido | 128 KiB |
| Segmento / manifesto | 128 KiB |
| Representação canônica única, escopo e referências por avaliação | 1 MiB |
| Segmentos e manifesto somados por publicação | 1 MiB |
| Registros | 32.768 |
| Entradas modeladas, incluindo matemática, índices e temporários | 100.000 |
| Trabalho combinado de avaliação e evidências | 2.000.000 |
| Profundidade / tamanho de string | 32 / 8.192 caracteres |

O leitor acrescenta um limite conservador de 32 segmentos, sem elevar nenhum teto
anterior. Há controle cumulativo de identificação, probes do índice, canonicalização,
hash legado, I/O de produção/selagem e trabalho matemático. Resolução/verificação são
operações próprias, também limitadas; nenhum orçamento é reiniciado por segmento,
registro ou prova para continuar uma operação que excedeu sua cota.

## Resolução, verificação e replay

Uma abertura verifica progressivamente todos os segmentos e as referências, usando
índices compactos e um conjunto de identidades também compacto. O leitor não conserva
todos os segmentos nem todas as provas decodificadas. Coleções de snapshot são índices
numéricos preguiçosos; cada prova individual conserva suas tuplas reais para os
verificadores aprovados, inclusive janelas temporais maiores que 32 elementos.

Leituras localizadas autenticam o registro completo contra o digest já verificado.
No máximo quatro descritores de arquivo são reutilizados dentro da reconstrução de
um objeto; todos são fechados antes do retorno ou erro, inclusive no Windows. O limite
de trabalho é conferido também após a última folha. Memória temporária, profundidade,
índices e trabalho de verificação são limitados; falhas retornam erro explícito.

No replay, original e repetição passam pela verificação semântica completa. Depois,
subraízes dos 14 grupos probatórios, valor/tipo/status e vínculos essenciais são
comparadas dentro deste mesmo contrato/escopo. Isso compara conteúdo, tipos e ordem
sem decodificá-los uma segunda vez. Não compara hashes de formatos diferentes nem
substitui a verificação semântica por um hash isolado. Comparações com integral/G.1/G.2
continuam usando campos reconstruídos completos nos casos admissíveis.

## Fronteira com as próximas etapas

Não há indicador incremental, alteração de seed/recorrência, truncamento histórico,
cache global de estratégias ou estado operacional. A produção progressiva é de
evidências. G.3 poderá referenciar raízes tipadas em checkpoints, mas precisará provar
a equivalência matemática própria. G.4 deverá avaliar progressivamente admissão, dados,
calendários e margens de orçamento; nenhum resultado desta etapa autoriza seu início.
O caso Ichimoku/2.000 mantém margem estreita no modelo, portanto não é homologação geral.
