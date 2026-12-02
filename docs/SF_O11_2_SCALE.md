# SF-O11.2 — Escala e eficiência operacional offline

Autorização de 02/12/2026; branch `sf-o11-offline`, origem `9270b63`.
SF-O11.1 foi aprovada offline com ressalva de desempenho. Esta entrega corrige
o gargalo, prepara contratos e exerce escala com fixtures/mocks. Não homologa
produção, não inicia SF-O11.3/SF-O12 e não amplia os limites nativos.

## CAS incremental auditável

`ContentStore` mantém contratos `sf-cas-store-1` e `sf-cas-reference-1`, agora
usando `IndexedStoreMixin` de `content_index.py`. `LegacyContentStore` conserva
a implementação anterior para compatibilidade e ensaios; não é usada no fluxo
incremental. Objetos/referências/configuração existentes não são reescritos.

`index.jsonl` é um diário append-only de intenções e commits. Cada registro inclui
sequência, hash anterior, fase, caminho relativo restrito, tamanho, SHA-256 do
artefato e hash do próprio registro. Um mapa em memória permite consultas e
contabilidade incrementais; não há banco, serviço ou executor adicional.
O índice inclui objetos e referências; staging e arquivos auxiliares entram na
cota pela reconciliação. O próprio crescimento do diário é debitado da cota.

Publicação: guarda do SO existente; reserva de payload e registros; intenção
durável; staging exclusivo com flush/fsync e releitura; rename atômico; commit
durável. A referência só é publicada após o objeto. Vínculos já publicados não
podem ser alterados; conteúdo existente é comparado com bytes esperados.
A inicialização do índice é feita inteira em staging e publicada por rename,
após validação completa dos bytes, inclusive ao abrir explicitamente um CAS v1.
Não há migração/exclusão de recibos, capturas, ledgers ou arquivos históricos.

O caminho estável não enumera diretórios. Usa contadores/mapa, verificação de
metadados fixos e notificações síncronas Windows de criação, remoção, tamanho,
escrita, atributos e segurança. São quatro handles de
`FindFirstChangeNotificationW`; não há thread ou worker paralelo. Notificações
próprias são drenadas sob a guarda, com limite finito; erro/estado não quiescente
interrompe. O arquivo de guarda não é apagado. Uma segunda instância que observe
alterações reconcilia antes de usar seus contadores.

Reconciliação ocorre na abertura, em `reconcile()`, depois de falha ou mudança
externa. Confere cadeia, monotonicidade contra o último head conhecido, todos
os bytes dos objetos em blocos, referências, vínculos, caminhos, links, cotas e
arquivos estranhos. Objetos compartilhados são hasheados uma vez por auditoria,
não uma vez por referência. Objetos/refs sem registro são recusados após bootstrap.
Objeto com intenção e sem commit pode estar ausente ou integralmente publicado;
uma repetição explícita idempotente conclui o commit. Staging parcial fica
preservado e contabilizado. Não há coleta de lixo, descarte ou retry automático.

Uma cauda de diário interrompida é preservada byte a byte; após verificar os
artefatos contra o prefixo íntegro, acrescenta-se um registro de recuperação com
hash/tamanho da cauda, sem truncar evidência. Corrupção no meio da cadeia, rollback,
mudança de artefato comprometido ou recuperação repetidamente interrompida em
estado ambíguo exige revisão: falha fechada, sem reconstruir uma âncora substituta.

Toda `read(reference)` continua verificando referência persistida exata, caminho
regular sem redirecionamento, tamanho e SHA-256 dos bytes retornados. O índice
nunca certifica procedência. Reescrever toda a evidência e a cadeia sob o mesmo
usuário continua fora do modelo de confiança local; as âncoras autenticadas
anteriores permanecem necessárias. Outras plataformas fazem reconciliação por
operação como fallback conservador; o ganho medido é para Windows local.

Cotas permanecem as do CAS v1, incluindo diário, referências, staging e guarda.
O diário aumenta o uso de disco, mas evita varreduras quadráticas. As reservas
usam bytes lógicos mais espaço livre; alocação e metadados do filesystem exigem
folga física. Não há garantia contra consumo concorrente de disco por outros
aplicativos. Não há promessa de durabilidade física de diretório após falta de
energia. `usage_bytes()` é auditoria explícita completa; `reconcile()` retorna
contagem, head, sequência e uso lógico; `close()` libera os handles de observação.

## Compilação compartilhada: contrato separado e opt-in

`compile_shared.py` implementa `sf-compilation-cas-2`, envelope offline com
`compilation_id`, recibo 1.0 original e seus bytes exatos/hash, hash da captura e
lista de referências CAS ordenada para compilador/dependências. O próprio
envelope exige hash esperado fornecido separadamente pelo consumidor.
Não altera o parser 1.0 nem insere referências externas dentro de recibos antigos.

APIs:

- `export_shared(package, receipt, store=..., compilation_id=..., capture=..., opt_in=True)`:
  valida o recibo existente e exporta apenas os snapshots imutáveis. Não certifica
  nova invocação, não altera arquivos de origem e não dispensa autenticação.
- `validate_shared(package, envelope, store=..., invocation_root=..., capture=...,
  expected_envelope_sha256=..., opt_in=True, policy=None)`: resolve os bytes CAS,
  confere vínculo exato de candidato/compilação/papel/nome e hashes, e usa um
  diretório temporário comum para chamar **os mesmos** `validate_compile_receipt`
  e `assess_code1`. A identidade lógica Windows do log original é preservada.
- `capture_shared_compilation(..., backend=..., store=..., compilation_id=...,
  opt_in=True)`: chama uma vez o produtor de captura simulada existente em diretório
  novo e depois exporta o envelope. Backend nativo/default é recusado.

Fonte, EX5 e log vêm exclusivamente do diretório da invocação, com seus hashes;
não têm papéis CAS. Capturas de política completas continuam sujeitas a todas as
guardas de frescor, completude e invocação única existentes. A captura simples
simulada não se torna automaticamente elegível pela política autenticada.
Resultados preservam `review_required`, quando aplicável, e
`invocation_authenticated=False`, `native_admission=blocked`,
`native_execution_authorized=False`. Um teste com a captura completa sintética
existente obtém `eligible_offline`, sem conceder autorização nativa.

O produtor autenticado, política, recibo 1.0, verificadores históricos, pins e
âncoras não foram modificados. O exportador pode preparar seus outputs existentes
em modo somente leitura; integração ativa no produtor nativo continua desligada.
O produtor simulado mantém suas cópias locais originais: não se alega economia
retroativa nem remoção de evidência. Um consumidor novo do envelope pode validar
usando CAS mais fonte/log/EX5 locais, sem snapshots duplicados nessa nova visão.

## Escala, demo e comparação

`research/operational_scale.py` implementa `OfflineScaleController` sobre
`BatchController`. Reutiliza SQLite, state machine, guarda de worker, reservas,
simulação, cancelamento, retomada e cotas. Não cria outro agendador. Reutiliza
também os guardas de raiz/ledger do controlador de experimentos offline.

| Tier explícito opt-in | Candidatos | Tarefas/orçamento máximo de tentativas | Tentativas por tarefa |
|---|---:|---:|---:|
| `pilot` | 32 | 128 | até 3 |
| `expanded` | 100 | 400 | até 3 |
| `large` | 1.000 | 4.000 | até 3 |

O manifesto existente valida identidade, cenários, tentativas, concorrência 1,
duração integral de pior caso e cotas por tarefa/lote. Estes são limites apenas
da preparação/simulação opt-in. Catálogo/gerador mantém teto 32, contrato SF-O10
32/128 e worker nativo até três tarefas; não foram ampliados. As fixtures de
1.000 candidatos são declarações sintéticas, não 1.000 programas compilados.
`execute()` do novo controlador recusa sempre.

`plan_demo_refresh(durations, proof_age_seconds=..., ...)` simula renovações
**antes** de tarefas que possam atingir expiração/margem, com TTL fixo 900 s,
incluindo custo da renovação. Reseta idade somente no ponto simulado posterior
ao refresh. Reusa `project_demo_budget`; recusa tarefa que não caiba na janela,
valores não finitos e durações inválidas. Não renova conta nem emite prova.

`plan_operational_budget(manifest, ...)` reserva duração por tentativa, overhead
de controle/captura e todas as renovações. Recusa orçamento sem folga suficiente.
É um relatório separado de planejamento, não gate nativo. Identidade, servidor,
timestamp de autenticação e freshness devem continuar sendo revalidados em cada
tentativa real pelos mecanismos existentes; nenhum booleano persistido substitui
essas verificações.

`compare_grouped(summaries, max_pairs=..., opt_in=True)` valida cada resumo pelo
comparador original e agrupa somente campos de cenário/contexto/tipo de evidência.
Para até `max_pairs` pares determinísticos chama `analysis.compare_runs` sem
afrouxar exclusões, checks ou deltas. Grupos contêm IDs e hashes completos dos
inputs; pares entre contextos e pares não selecionados são contados como **não
avaliados**, nunca como comparáveis ou descartados por qualidade. Não há ranking,
delta financeiro ou conclusão para pares não avaliados. Custo O(N log N + K),
com K limitado, sem lista de todos os pares ou cópia de todos os resumos na saída.

`OfflineScaleController.consolidate(..., max_pairs=...)` usa esse comparador,
após conferir hashes dos resumos ancorados no ledger existente durante `_write`.
Adulteração interrompe. Consolidação ativa é bloqueada e resultados continuam
simulados, não financeiramente validados. Persistência/execução simulada de muitos
trabalhos ainda carrega estados do ledger existente; não se homologa throughput
de 4.000 tarefas pelo simples fato de o planejamento caber no contrato.

## Aceitação e evidências

Evidências: [validação](SF_O11_2_VALIDATION.json),
[medição comparativa](SF_O11_2_MEASUREMENTS.json),
[baseline SF-O11.1 preservada](SF_O11_STORAGE_MEASUREMENTS.json).

245 casos distintos aprovados: 18 novos e 227 regressões, incluindo os 18 casos
CAS anteriores. A rodada integrada passou 244 antes do último caso de orçamento;
os novos testes foram executados novamente após os ajustes finais. As regressões
inalteradas não foram repetidas sem motivo.

Cobertura: deduplicação, bytes diferentes/corrompidos, adulteração de referência,
índice/rollback, cadeia malformada, crescimento externo, cauda interrompida,
interrupção real de processo, interrupção entre publicação/commit, reconciliação
idempotente, cotas/espaço, links/junctions, concorrência de escritores, preservação
CAS v1/recibo 1.0, política antiga com inputs CAS, duas invocações simuladas novas,
recusa de backend nativo, planos 32/100/1.000, orçamento de tentativas/renovação,
simulação pelo worker existente e comparação limitada de 1.000 resumos.
O teste de fluxo estável proíbe `_scan` em 100 puts e 100 reads: nenhuma enumeração
completa é tolerada ali. Os vereditos dos pares selecionados coincidem exatamente
com o comparador histórico. Resumo adulterado no lote é recusado.

Medição: mesmas fixtures de 256 KiB + 16 KiB por candidato, baseline de cópias
reais, gravação sequencial com flush/fsync e leitura com verificação. Alocação
Windows por `FileStandardInfo.AllocationSize`, incluindo diário/auxiliares;
exclui diretórios/MFT. Uma amostra por volume, cache aquecido, sem garantia P95.
Comparação histórica usa os tempos observados de SF-O11.1 com sua ressalva de
revisão documentada; não foi reexecutado o gargalo já conhecido. O benchmark novo
foi repetido após os ajustes de segurança/performance para medir o código entregue.
Auditoria completa é medida separadamente, fora do tempo de leitura/gravação.

| Candidatos | Gravação CAS antes / depois (s) | Leitura verificada antes / depois (s) | Ganho combinado | Alocação CAS final (bytes) | Economia física |
|---:|---:|---:|---:|---:|---:|
| 32 | 1,151 / 0,960 | 0,957 / 0,541 | 1,41x | 344.192 | 96,14% |
| 100 | 4,144 / 2,906 | 4,158 / 1,648 | 1,82x | 477.312 | 98,29% |
| 1.000 | 131,638 / 29,542 | 226,284 / 16,574 | 7,76x | 2.228.352 | 99,20% |

Redução combinada de latência: 28,83%, 45,15% e 87,12%, respectivamente. O índice
acrescenta espaço em relação ao CAS anterior (790.656 bytes para 1.000), mantendo
economia expressiva sobre 278.528.000 bytes de cópias. Existem dois objetos,
2.000 referências e três auxiliares no maior ensaio. Auditorias explícitas
levaram 0,140 / 0,394 / 3,921 s. A contagem de scans antes da auditoria foi sempre
três, restritos à inicialização; nenhuma varredura foi acrescentada pelos 64,
200 ou 2.000 puts/reads. O crescimento dos tempos passou a acompanhar o número
de referências, em vez da antiga soma quadrática de varreduras.

Baseline novo de cópias: gravação 0,061 / 0,189 / 1,882 s e leitura
0,220 / 0,683 / 6,669 s. O CAS mantém custo de integridade, guarda e diário,
portanto não se alega que seja mais rápido do que simples cópias sem esses
controles. Os ganhos acima comparam o CAS anterior ao CAS incremental.

Os hashes do código medido constam do JSON. Os 201 arquivos históricos da
evidência SF-O11.1 foram novamente comparados com seus hashes preexistentes,
todos preservados. Planos persistidos nas três escalas e envelopes de duração/
renovação têm fingerprints no relatório de validação.

## Limitações e proposta de homologação SF-O11.3

O índice tem crescimento linear e não é compactado automaticamente. Abertura e
mudanças externas custam uma auditoria linear em arquivos/bytes, propositalmente.
Não há autenticação nova, prova física de energia, lock contra administrador ou
contra processo hostil com acesso irrestrito sob o mesmo usuário. Um ambiente
continuamente alterado causa parada/reconciliação, não promessa de baixa latência.

Proposta objetiva para SF-O11.3, **não iniciada**: revisar independentemente o
contrato/diário e ameaça Windows; homologar notificações e interrupções inclusive
na recuperação e energia; medir snapshots do tamanho real, quotas físicas e P95;
revisar envelope autenticado e integração do produtor existente; somente após
autorização específica executar canário mínimo sequencial com uma compilação
fresca e uma tentativa, nova âncora adequada ao contrato e orçamento incluindo
controle/renovação/captura. Preservar todos os gates e limites nativos até essa
decisão. Critérios: corrupção/replay recusados, recuperação auditável, nenhuma
duplicação de despacho, prova demo com identidade/TTL válida, artefatos frescos,
cotas respeitadas e compatibilidade histórica demonstrada. Não há aprovação
automática para esse canário ou para expansão nativa a 100/1.000 candidatos.

Zero backtests reais, compilações nativas, abertura MT5/MetaEditor, MCPs, subagentes
ou paralelismo de backtests. Rico, GeraSet e Uni.mql5 permanecem intocados.
As fixtures cuja limpeza foi bloqueada anteriormente não foram excluídas.
