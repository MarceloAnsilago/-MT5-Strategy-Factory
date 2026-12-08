# sf-operational-archive-1 — contrato experimental E.6

Versões `sf-operational-archive-1` e `sf-operational-index-1`, implementadas em
`strategy_factory/operational_archive_v1.py`. Opt-in explícito, diretório novo,
perfil E.4 explícito e ambiente sintético sequencial. B/E.5/E.4 continuam como
únicas autoridades do cálculo e das transições financeiras. Runtimes antigos,
CAS, perfis, fontes e testes históricos ficam intactos.

## Arquitetura e interfaces

`Session(source, directory, profile=..., opt_in=True, market=False)` admite a fonte
pelos runtimes aprovados e grava uma gênese física verificada. Perfil balanceado
permite comandos E.5; referência histórica conserva o vocabulário anterior E.4.
`apply`, `admit`, `evaluate`, `control` e `operate` usam o mesmo protocolo de arquivo.

Entre operações, a sessão conserva somente referências/âncora, admissão original,
contadores, última telemetria e Current (estados B atuais, pools, ordens e projeções
de intenção). Não conserva o motor A/B, o head histórico, as Tapes ou os resultados
antigos. Fills integrantes do estado B atual ainda podem estar quentes. O produtor
chamador pode manter seus próprios dados; não se afirma liberar objetos de terceiros.

Antes da próxima operação, recompõe-se o motor integralmente da fonte e comandos
arquivados, verificando os resultados de cada prefixo. Só então aplica o comando
novo em candidato privado. Esse modo reduz residência entre chamadas e mantém o
pico materializado histórico durante a chamada; **não** é checkpoint ou validação
O(delta). Toda reconstrução necessária à operação é debitada ao experimento original.
A nova instância transitória preserva a admissão/identidade; não recebe orçamento
novo para continuar um experimento bloqueado.

`index`, `lookup`, `proposals` e `revisions` leem evidências frias sob custo auditável.
`audit` recompõe e verifica integralmente o prefixo da sessão. `Archive.open` é
somente leitura. `audit_archive(directory, anchor, profile=..., opt_in=True)` permite
auditoria integral depois de descartar a Session, com âncora explicitamente confiada;
retorna resultado de auditoria, não sessão operacional nem permissão de continuidade.

## Payloads, fontes e selagem

Reutiliza-se o Codec limitado da O12.7D e seu registro seguro de tipos, acrescido
somente das dataclasses declaradas dos contratos A–E.6. Não há pickle, execução de
código de payload ou importação dirigida pelo arquivo. Profundidade 48, inteiros
256 bits, strings 8.192, fontes/JSON e demais restrições do codec são preservadas.
O12.6G fornece o princípio de segmentos imutáveis, escopo, resolução e selo final;
não se adotam automaticamente seu orçamento ou runtime matemático alternativo.

A gênese contém IntentSource original, decisões, avaliações e fontes verificadas.
Fontes Dataset são empacotadas pelo mecanismo O12.7D, reconstruídas e reconciliadas
contra o conteúdo semântico original antes de liberar o motor. Uma fonte compartilhada
fica uma vez na gênese com referência íntegra; igualdade de hash não concede desconto
a fontes distintas ou provas operacionais. Operações não podem acrescentar fontes novas.

Cada payload seguinte contém comando, Tape completa admitida, resultado financeiro
completo sem custo de telemetria, propostas/revisões novas e ordens. Toda evidência
B/E.1 é reconstruível a partir desses materiais, incluindo eventos, auditorias,
raízes, ativações, fills e pools; não se hidrata diretamente um estado financeiro
salvo. Não há truncamento de história ou descarte dos pedidos antigos.

O JSON tipado individual continua limitado a 1 MiB. Seus bytes são divididos em
arquivos físicos de até 128 KiB, sem ampliar a unidade lógica aceita pelo codec.
Cada parte tem tamanho, SHA-256 e identidade determinística ligada à versão,
escopo, ordinal e nome. O manifesto vincula o digest do payload integral, partes,
fontes, origem, sequência causal, manifesto anterior e raiz do índice. A referência
confiada fixa escopo/ordinal/SHA do manifesto; o caminho deriva dessa referência.
Repetir conteúdo exato no mesmo escopo/ordinal produz as mesmas identidades.

O diretório é novo e exclusivo. Arquivos são criados sem sobrescrita, gravados,
flush/fsync, selados com manifesto por último e movidos para nome imutável.
A cadeia nova e seu índice são lidos/verificados antes da troca do head em RAM.
Só após comprovar disponibilidade e resolução a sessão deixa de reter o motor.
Não há banco global, cache global, CAS ou compartilhamento mutável entre arquivos.

## Índices autenticados

Categorias: orders, events, activations, fills, cancellations, revisions, requests,
substitutions, liquidity, segments e references. Cada linha fixa categoria/chave,
ordinal do payload, campo/posição e prova do conteúdo. Eventos Market preservam o
wrapper Produced e seu evento B original. Ordens possuem entradas de intenção,
ordem local B e ordem operacional; estas apontam para a definição original, não
substituem a consulta do estado atual ou do histórico de revisões.

As chaves resolvem eventos/fills, pedidos de envio/cancelamento e propostas de
revisão, confirmações/cancelamentos, revisões, substituições e consumos específicos.
Segmentos e referências incluem as partes físicas do payload e das fontes.
O índice integral de cada geração é um snapshot canônico versionado ligado ao
manifesto e ao escopo. Snapshots antigos permanecem arquivados e cobrados.

A verificação reconstrói todas as linhas esperadas a partir dos payloads e compara
conteúdo, completude, escopo e sequência. Índice obsoleto, incompleto, adulterado ou
estrangeiro é recusado, mesmo quando um teste recalcula um hash local para ele.
Busca e manutenção atuais usam varreduras; não se afirma consulta/verificação
incremental de complexidade limitada ao delta ou alto desempenho.

A âncora local prova consistência contra o root confiado. Não autentica origem ou
protege contra quem reescreva coordenadamente todo o arquivo e a âncora. Assinaturas,
âncoras externas, proteção contra rollback e recuperação pertencem a contrato futuro.

## Unidades, residência e orçamento

| Parcela | Contabilidade |
|---|---|
| Financeiro atual/candidato | Custos E.4/E.5/B completos, sem alterar coeficientes ou apagar custos de criação/prefixo |
| Quente E.6 | Head/Current, perfil/admissão, contadores e última telemetria; atual e candidato coexistentes são reservados |
| Arquivo | Soma real de todos os arquivos experimentais, inclusive fontes, índices anteriores e órfãos de tentativas; entra também no teto combinado de bytes |
| Índices | 64 entradas por linha por cópia; cinco cópias conservadoras cobrem linhas atuais, candidatas, reconstruídas, decodificadas e temporárias. Bytes canônicos dessas cópias são reservados além do arquivo e scratch |
| Referências/registros | Vínculos de índice e reservas dos modelos/estados, sem descarte por hash; guardas independentes 4.096 referências e registros do perfil |
| Codec | Trabalho/entradas do Codec O12.7D, limitado aos tetos históricos de fonte; buffers de codificação/decodificação cobrados |
| Leitura/escrita/resolução | Tráfego integral contado a cada percurso, com 256+ceil(bytes/16) trabalho e 64+ceil(bytes/512) entradas; buffers sequenciais reutilizam somente o máximo de scratch |
| Manutenção de índice | Trabalho explícito por linha examinada, construção/comparação e I/O; snapshots completos não são gratuitos |
| Reconstrução para operar | Criação A mais todo replay B/E do prefixo no MESMO trabalho por operação e acumulador original |
| Auditoria/replay de verificação | Livro cumulativo separado, preservando o custo de todas as operações/tentativas originais |

Modelo E.4 preservado: balanceado 1.024 registros/200.000 entradas/4 MiB/4 M por
operação/64 M cumulativos; referência 256/100.000/1 MiB/2 M/2 M. Não há um orçamento
novo por segmento ou retomada. Não se eleva o teto de arquivo porque os dados foram
para disco. O envelope E.6 conta os bytes físicos arquivados mais reservas quentes,
transientes, índices e o maior envelope materializado; essa é uma adição explícita
de dimensão comparável, não redefinição dos custos financeiros históricos.

Entradas e bytes modelados não são RSS. Scratch sequencial e envelopes financeiros
usam máximos quando não coexistem; arquivo, atual/candidato, índices e codec vivos
continuam somados conservadoramente. Trabalho é sempre somado, inclusive reconstruções
repetidas, falhas, escrita/selagem e idempotência. O contador pode registrar a cobrança
que detectou excesso, sem publicar seu candidato, conforme os budgets históricos.

Guardas Windows E.4 são preservadas: RAM disponível ≥512 MiB, compromisso privado
≤256 MiB e 120 s por sequência operacional/replay. Amostras físicas são verificadas
antes/depois das chamadas e durante o motor aprovado, sem preempção ou proteção
contínua. Auditorias somente leitura têm relógio de execução próprio e livro de
verificação cumulativo; não renovam prazo ou trabalho da sessão operacional.

## Falhas, persistência e fronteiras

Falhas de segmento, selagem, índice, referência, identidade ou capacidade não trocam
o head anterior. O trabalho e o espaço realmente consumidos permanecem debitados.
Arquivos incompletos/órfãos não são adotados nem reparados automaticamente; são
isolados e entram no volume físico. Repetição após falha de publicação pode exigir
avaliação humana do laboratório: não há protocolo transacional de recuperação.

Durabilidade do estado operacional, ledger após reinício, solicitação sem resposta,
retomada exatamente uma vez e commit transacional não foram implementados. Há
fsync de evidências, não garantia de transação operacional após queda do processo.

Tape/Fixture 128, JSON/hash individual 1 MiB, referências 4.096, codec e fontes
matemáticas continuam limitados. Partir bytes físicos não segmenta semanticamente
Tape/Fixture. Levantar essas fronteiras ou introduzir validação incremental própria
exige avaliação/contrato mais abrangente; nenhuma remoção silenciosa foi feita.
