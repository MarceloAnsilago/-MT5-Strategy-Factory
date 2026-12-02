# SF-O11.1 — Armazenamento inteligente offline

Implementação limitada à Etapa 1, autorizada em 02/12/2026. Branch
`sf-o11-offline`, origem `sf-o10-offline`, commit
`ab59d7290c7fdca8944582d564188ba1c2c1e513`. SF-O10 permanece tecnicamente
encerrada com suas ressalvas; nenhuma etapa anterior foi reaberta.

## Auditoria e arquitetura

Foram consultados `SF_SUCCESSOR_PLAN.md`, `SF_O10_SCALE_READINESS.md`,
`SF_O10_FINAL_CANARY.md`, os contratos de recibo/captura/política, produtor,
autenticação sucessora e cotas de `BatchController`. O compilador histórico
tem snapshot de 70.224.264 bytes; recibos 1.0 exigem arquivos planos locais.
Alterar produtor/política/verificadores também invalidaria hashes de confiança.

`strategy_factory/content_store.py` implementa uma biblioteca separada. Reutiliza
`InstallationLock.enter_guard/close`, `identifier`, `_object`, `_file`,
`_unredirected` e `validate_compile_receipt`. Não cria executor, autorização,
agendador ou validador alternativo de compilação. A camada acrescenta `lstat`
contra junctions NTFS porque `stat` do verificador histórico segue junctions.
O verificador histórico e seus pins foram preservados.

Estrutura de uma raiz CAS dedicada:

```text
store.json                 contrato sf-cas-store-1 e cotas fixadas
writer.guard               guarda do SO existente; nunca removida
objects/<sha256>           bytes efetivos, sem interpretação textual
references/<slot>.json     vínculo imutável candidato/compilação/papel/nome
staging/<uuid>.pending     gravações incompletas preservadas
```

Não existe instância global nem conexão ao produtor/worker. Criar `ContentStore`
exige `opt_in=True`; o padrão recusa antes de criar arquivos. A API aceita apenas
`compiler_snapshot` e `dependency_snapshot`. Nomes de arquivos de origem não
integram o endereço do objeto. Bytes idênticos, mesmo entre candidatos e
compilações distintas, compartilham um único objeto.

Publicação: guarda exclusiva não bloqueante, conferência do namespace/cotas,
arquivo temporário exclusivo, flush/fsync, releitura e comparação, rename no
mesmo filesystem, publicação posterior da referência. Nenhum caminho usa links.
No Windows o rename recusa destino existente; escritores cooperantes são
serializados pela guarda do SO. Contenção retorna `BlockingIOError`, sem espera,
retry automático ou implementação de execução paralela.

Objeto existente é conferido e nunca substituído. Repetir o mesmo vínculo e bytes
é idempotente; tentar vincular bytes diferentes ao mesmo slot é recusado antes
de publicar outro objeto. Toda leitura exige referência registrada exatamente
igual, tamanho correto e SHA-256 dos bytes. Corrupção não dispara reparo ou
recálculo silencioso de referência. Caminhos derivados são hashes fixos;
identificadores não aceitam separadores, drives, streams ou traversal. Junctions,
symlinks, hardlinks, entradas especiais e arquivos estranhos são recusados.

## Contratos e APIs

Referência `sf-cas-reference-1`, campos exatos:

```json
{
  "schema_version": "sf-cas-reference-1",
  "algorithm": "sha256",
  "sha256": "<64 caracteres hexadecimais minúsculos>",
  "size_bytes": 262144,
  "candidate_id": "c0",
  "compilation_id": "compile_0",
  "role": "compiler_snapshot",
  "name": "input_0"
}
```

`slot` é SHA-256 do JSON canônico dos quatro campos
`candidate_id/compilation_id/role/name`. O digest completo identifica o conteúdo,
sem prefixos abreviados. IDs e nome seguem `batch_manifest.identifier`.

```python
from strategy_factory.content_store import ContentStore

store = ContentStore('artifacts/offline/nova_raiz_cas', opt_in=True)
reference = store.put(b'SYNTHETIC COMPILER SNAPSHOT',
    candidate_id='c0', compilation_id='synthetic_0',
    role='compiler_snapshot', name='compiler')
assert store.read(reference) == b'SYNTHETIC COMPILER SNAPSHOT'
```

- `validate_reference(reference)`: valida estritamente o novo contrato, sem I/O.
- `put(bytes, *, candidate_id, compilation_id, role, name)`: publica e retorna referência.
- `read(reference)`: verifica vínculo e integridade, retorna bytes.
- `usage_bytes()`: inventário lógico de todos os arquivos da raiz, incluindo restos.
- `store_validated_inputs(package, receipt, *, compilation_id)`: chama o validador
  histórico, reconfere hashes e copia somente compiler/dependency snapshots para
  o CAS. Não altera recibo ou captura. ID de compilação é metadado do chamador,
  não prova uma invocação; o recibo continua sendo a evidência independente.

Cotas padrão: 1 GiB lógico total, 128 MiB por objeto e reserva de 1 GiB livre.
São configuráveis somente ao criar a raiz; reabertura com valores diferentes
é recusada. Referências, configuração, guarda, objetos órfãos e staging contam.
Reserva de espaço usa `shutil.disk_usage`, como o controle existente. Não se
altera orçamento de lotes ou limite nativo. A cota lógica não inclui metadados
do filesystem; a reserva livre precisa cobrir alocação, metadados e outros usos.

## Compatibilidade e confiança

Nenhum recibo 1.0, manifesto, captura autenticada, ledger, política, âncora ou
verificador anterior foi migrado, excluído ou modificado. O adaptador é cópia
opt-in e não economiza espaço do acervo histórico já existente. A economia medida
vale para novos consumidores do contrato CAS; integração futura exige aprovação.
O validador 1.0 continua recusando referências CAS. Não há materialização por
symlink/hardlink nem extensão silenciosa do contrato histórico.

CAS comprova integridade contra a referência esperada, não identidade/autorização
do produtor. Um atacante com escrita arbitrária sob o mesmo usuário pode
substituir objeto e referência juntos; autenticidade continua dependendo das
âncoras e verificadores existentes. Não há nova chave, MAC ou concessão de gate.
EX5/logs não são aceitos como papéis CAS e não substituem evidências frescas de
compilações futuras. O nome de um papel não permite autenticar bytes enviados
diretamente a `put`; consumidores devem manter validação de procedência.

## Testes e medição

202 casos distintos aprovados: 18 do CAS e 184 regressões históricas. A rodada
integrada inicial passou 200 casos em 16,350 s. Após os ajustes exclusivos do
CAS e a inclusão dos casos entre processos e de raiz histórica, seus 18 testes
foram reexecutados na versão final em 1,428 s; as 184 regressões inalteradas não
foram repetidas.

Regressões pertinentes: recibos, captura, política, produtor, readmissão sucessora,
pacotes, perfis, lotes/segurança/integração e experimentos offline/nativos mockados.
Os novos testes cobrem bytes iguais/distintos, corrupção, substituição, referência
inválida/adulterada, opt-in, cota por objeto/total, espaço livre, cotas persistidas,
hardlink, junction, contenção no mesmo processo e entre processos, interrupção
real de um processo Python antes da publicação, interrupção entre objeto e
referência, retomada idempotente e preservação do contrato 1.0.

Evidências: [validação](SF_O11_STORAGE_VALIDATION.json) e
[medições](SF_O11_STORAGE_MEASUREMENTS.json). O inventário histórico compara
201 arquivos com hashes preexistentes do encerramento SF-O10, sem gerar âncoras
substitutas. A verificação não abre bancos em modo de escrita.

Reprodução da medição, sempre sequencial:

```powershell
python -m strategy_factory.content_store_benchmark --output artifacts/offline/nova_medicao.json
```

Fixtures: um compilador sintético de 256 KiB e uma dependência de 16 KiB por
candidato, bytes pseudoaleatórios determinísticos. Baseline grava cópias reais;
CAS grava objetos e todas as referências reais. Ambos fazem flush/fsync na
gravação. Leitura baseline compara bytes; CAS também confere SHA e vínculo.
A medição de alocação Windows usa `GetFileInformationByHandleEx`,
`FileStandardInfo.AllocationSize`, incluindo streams de arquivos CAS auxiliares.
Exclui diretórios/MFT; não confundir com tamanho lógico ou simples projeção.

| Candidatos | Baseline alocado (bytes) | CAS alocado (bytes) | Economia | Gravação baseline / CAS (s) | Leitura baseline / CAS (s) |
|---:|---:|---:|---:|---:|---:|
| 32 | 8.912.896 | 295.040 | 96,69% | 0,065 / 1,151 | 0,236 / 0,957 |
| 100 | 27.852.800 | 329.856 | 98,82% | 0,194 / 4,144 | 0,687 / 4,158 |
| 1.000 | 278.528.000 | 790.656 | 99,72% | 2,074 / 131,638 | 6,944 / 226,284 |

São sempre dois objetos únicos; as referências crescem de 64 para 200 e 2.000.
No último caso, tamanho lógico CAS é 785.202 bytes, distinto da alocação acima.
Tempos foram medidos durante o desenvolvimento, antes dos últimos reforços de
identidade explícita de diretório, pré-checagem do tamanho de objeto existente
e recusa de raiz histórica antes de criar a guarda. Esses reforços passaram nos
testes finais; os tempos são observações do ensaio, não benchmark certificado do
commit final. Não foi repetida a medição completa após esses reforços.

Uma medição preliminar foi descartada ao corrigir a coleta de alocação física.
A revisão automática bloqueou a limpeza recursiva das suas fixtures temporárias
com a razão genérica `blocked by policy`; elas permanecem no TEMP do sistema,
fora do repositório. As fixtures da medição final foram removidas pelo contexto
temporário do próprio ensaio. Nenhum arquivo histórico está nessa limpeza.

## Riscos, limites e homologação futura

É uma amostra por tamanho, cache aquecido, fixtures reduzidas e filesystem local;
não é P95, benchmark do binário nativo ou homologação de 1.000 candidatos.
Cada operação percorre metadados do namespace, inclusive em leitura, para recusar
redirecionamentos e conferir uso. O custo acumulado cresce quadraticamente com
referências em uma sequência; a economia de disco não implica ganho de latência.
Não há índice persistente adicional, cache de confiança ou coletor de lixo.

Falha entre objeto e referência pode deixar objeto órfão íntegro; repetição
explícita com os mesmos bytes pode concluir o vínculo. Falha durante staging
preserva o arquivo e a cota consumida, sem retomá-lo como objeto publicado.
Importação de vários snapshots pode deixar somente os primeiros publicados
se houver falha: atomicidade é por objeto/referência, não por conjunto de inputs.
Não há limpeza automática ou exclusão histórica. Não há promessa de durabilidade
de diretório frente a perda abrupta de energia; fsync de arquivo e atomicidade
de rename foram exercitados, não falhas físicas do filesystem.

Antes de homologar: revisão independente do contrato e ameaça local; testes de
interrupção/energia e recuperação em filesystem alvo; medição com binário real
sem executá-lo, cotas físicas e volume representativo; definição de retenção e
referências autenticadas; contrato novo explícito de compilação que resolva CAS
sem mudar 1.0 e preserve invocação fresca, EX5/logs e todos os gates atuais.
Qualquer canário nativo exige autorização separada.

Proposta objetiva SF-O11.2 (não iniciada): projetar e testar offline um índice
incremental auditável de referências/cotas, com reconciliação após interrupção,
para reduzir varreduras completas; depois propor um contrato de recibo novo e
adaptador ao produtor existente. Aceitação: mesmas recusas adversariais, leitura
compatível com 1.0 inalterada, economia física medida, orçamento de latência
explícito e nenhuma ampliação de limites nativos ou execução paralela implícita.

Zero backtests reais, compilações nativas, abertura de MT5/MetaEditor, habilitação
de MCP, subagentes, mudanças em Rico/GeraSet/Uni.mql5 ou interface gráfica.
Entrega da Etapa 1 permanece offline, opt-in e aguardando avaliação.

## Atualização posterior — SF-O11.2

SF-O11.1 foi aprovada offline com ressalva de desempenho. O índice incremental,
novos ensaios e contratos da etapa seguinte estão em
[SF_O11_2_SCALE.md](SF_O11_2_SCALE.md). Os números e limitações acima permanecem
como registro histórico da Etapa 1; não descrevem o caminho incremental atual.
