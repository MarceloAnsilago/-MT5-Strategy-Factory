# SF-O11.3A — Revisão e preparação da homologação integrada

Branch `sf-o11-offline`, origem `ac0f363`, autorização em 02/12/2026.
SF-O11.2 aprovada somente offline. Esta entrega não executa nem inicia SF-O11.3B.

## Método da revisão

Revisão separada da implementação, realizada pelo mesmo agente, sem subagentes.
Foram consultados os relatórios SF-O11.1/SF-O11.2, encerramento SF-O10 e roadmap.
O código foi relido por estados/transições, pontos de interrupção, fronteiras de
confiança, persistência e uso efetivo de bytes. Foram escritos testes adversariais
novos; três deles falharam na versão anterior antes das correções. Não se trata
de revisão por outro profissional ou certificação independente da implementação.

## Falhas fundamentadas e correções

| Item | Constatação | Correção/evidência |
|---|---|---|
| R1 — notificações | `FindFirstChangeNotificationW` só indicava alteração; o reset ao sair da guarda podia consumir a alteração de outro objeto ocorrida durante uma leitura, deixando cota/estado desatualizados | Observação dos caminhos com `ReadDirectoryChangesW`; alterações inesperadas exigem reconciliação, inclusive na saída. Teste modifica outro objeto durante o SHA da leitura e exige parada |
| R2 — transições/replay | Uma linha rehasheada no head atual podia repetir commit ou rebaixar commit para intenção, embora o conteúdo do vínculo não mudasse | Commit é terminal para o artefato; replay/rebaixamento recusados. Commit novo exige intenção, exceto prefixo de bootstrap encerrado por `store.json`; tipos/campos/hashes estritos |
| R3 — cota após alteração externa | Reconciliação automática contabilizava staging externo, mas uma leitura podia continuar acima da cota | Verificação de orçamento após reconciliação automática; teste ultrapassa cota com staging e exige recusa antes de uso |
| R4 — metadado corrompido excessivo | O scanner podia carregar uma referência arbitrariamente grande antes de recusar seu JSON | Limite de 4 KiB para metadados CAS v1 e verificação de tamanho do diário/arquivo contra a cota antes de leitura. Teste proíbe ler uma referência corrompida de 4.097 bytes |

Nenhum parser de recibo 1.0, produtor original, política, verificador histórico,
worker/executor nativo ou limite nativo foi alterado. Não houve refatoração ampla
de componentes não envolvidos nessas falhas.

## Notificações, guarda e recuperação

A observação Windows usa um handle de diretório, um evento e um pedido overlapped,
sem thread adicional ou worker paralelo. A API informa nomes alterados; a guarda
mantém a lista dos arquivos que a própria operação pode escrever, incluindo
staging, destino e diário. O buffer é copiado antes de rearmar a observação.
Overflow exige auditoria; erro ou fluxo não quiescente causa falha fechada.
Mudanças posteriores à última coleta ficam pendentes para a próxima operação,
em vez de serem descartadas no `finally`. O handle é cancelado/encerrado por
`close()`. Outras plataformas mantêm reconciliação conservadora por operação.

O índice continua sendo cache/contabilidade auditável, não autoridade de bytes
ou procedência. Cada leitura confere a referência persistida e o SHA-256 dos bytes
retornados. A guarda de escritor do SO, escrita exclusiva, flush/fsync e rename
continuam sendo os mecanismos anteriores. As cotas incluem diário, referências,
objetos, configuração, guarda e staging. Não há limpeza/GC automática de restos.

Testes interrompem **processos Python filhos sequenciais**, por `os._exit`, nos
pontos: intenção sincronizada; objeto publicado antes de commit; referência
publicada antes de commit; commit antes do retorno; antes/durante/depois da
recuperação. Nenhum teste desliga máquina, SO ou energia, nem executa compilador.
Uma segunda requisição de escritor é testada enquanto a guarda fica reservada;
não há processamento paralelo de candidatos/backtests.

Interrupções de publicação são reconciliadas sem substituir objetos: uma repetição
explícita dos mesmos bytes conclui a operação idempotente. Não é retry automático.
Uma recuperação completamente gravada pode ser validada na reabertura. Se o
processo interrompe a própria recuperação após acrescentar só parte dela, a
ambiguidade é **recusada**, preservando todos os bytes do diário para revisão.
Não se afirma recuperação automática de toda sequência de falhas repetidas.
ENOSPC foi injetado em fsync; arquivo parcial continua em staging e conta na cota.
Overflow/erro de notificações foram injetados sem falha do SO.

## Envelope CAS autenticado e armazenamento persistente

`compile_shared_auth.py` prepara uma ponte offline que chama o **mesmo**
`produce_compilation`, `PilotTrust`, `export_shared`, `validate_shared`,
`validate_compile_receipt` e `assess_code1`. O produtor original continua construindo
e autenticando sua captura, com candidato conhecido, identidade do compilador,
dependências antes/depois, fonte/manifesto, log/EX5, frescor e invocação única.

`SharedEnvelopeLedger` reutiliza a chave já fornecida por `PilotTrust`, MAC HMAC
SHA-256 e transações SQLite FULL existentes, em **nova sub-raiz**
`shared_cas_offline/ledger.sqlite`. Não acrescenta tabelas ao ledger original.
O domínio `sf-o11-authenticated-cas-offline-1` separa o MAC novo do recibo antigo.
Assina envelope, captura, pacote/candidato, namespace do emissor, caminhos de
store/saída, política, hashes de fonte/log/EX5, attestation e payload do produtor
original e hashes dos códigos verificadores envolvidos. O chamador fornece a
âncora esperada; rehash de arquivo do candidato não produz um MAC válido.

Há reserva durável antes da compilação simulada, emissão única e consumo único
de handoff mockado. Consumo reconfere bytes/CAS/política antes da transação. Replay
de emissão/consumo e cópia dos ledgers para outro emissor com a mesma chave são
recusados. Troca de key, código, pacote, caminho, envelope, captura ou artefatos é
recusada. A chave não é incluída em outputs ou documentação.

APIs opt-in:

- `produce_authenticated_shared(package, output, store=..., trust=..., backend=..., opt_in=True)`.
- `verify_authenticated_shared(package, output, store=..., trust=..., attestation=..., opt_in=True)`.
- `SharedEnvelopeLedger.consume_offline(attestation, run_id=..., package=..., store=...)`.

Uma visão 1.0 completa nova fica em diretório exclusivo `.sf_shared_producer_*`,
irmão da saída. Depois de validar e armazenar todos os snapshots no CAS, a ponte
persiste somente fonte, EX5, log, envelope CAS, captura e attestation na saída.
O envelope arquiva os bytes exatos do recibo 1.0; não é apresentado como recibo
1.0 local completo. Verificadores anteriores são usados em uma materialização
temporária comum, sem links. Após emissão autenticada verificada, apenas a visão
temporária criada por essa chamada pode ser removida. O alvo é canonizado e
conferido dentro do diretório pai autorizado. **Falhas preservam a visão completa**
para não eliminar evidência ainda não garantida pelo CAS/âncora nova.

Dois produtores sintéticos frescos, com invocações diferentes e âncoras separadas,
produziram saídas verificáveis após remover suas visões temporárias de sucesso.
Persistiram oito objetos e dezesseis referências, em vez de dezesseis snapshots.
Log e EX5 continuam locais por invocação; igualdade possível de bytes sintéticos
do EX5 não dispensa frescor. Nenhuma evidência histórica foi excluída.

Esta ponte **recusa `NativeCompiler` e trust nativo**. Seus tokens não são decisões
aceitas pelos gates atuais. ACL/DPAPI reais não foram inicializados, alterados ou
homologados nesta etapa. Reutilizou-se a implementação existente de chave/MAC/
transação com autoridade sintética; a compatibilidade do bootstrap ACL/DPAPI
nativo precisa de revisão específica antes do canário. O `PilotTrust` nativo
original tem escopo único já consumido: ele não pode ser resetado ou reutilizado
como autorização para uma compilação nova. O contrato requer uma nova namespace
finita e revisão de pins/adaptador, como condição da proposta SF-O11.3B.

## Medições representativas

Execução sequencial usando **bytes reais dos snapshots históricos**, conferidos
com hashes preexistentes e allowlist do compilador. Nenhum binário foi executado.
Compilador: 70.224.264 bytes; sete dependências: 146.498 bytes no total.

Orçamento explícito: 900 s de parede, até 512 MiB lógicos/alocados em streams de
arquivos novos, reserva livre de 2 GiB. Um único CAS cresce cumulativamente para
32/100/1.000 candidatos e 256/800/8.000 referências. Há somente oito objetos
distintos. Não há baseline de milhares de cópias: a comparação com cópias é
**projeção explicitamente identificada**, a partir da alocação observada de um
conjunto de snapshots existente. Uso CAS, diário e tempos são medidas efetivas.

P95 usa nearest-rank, com N no JSON. Escritas por candidato incluem oito puts;
os incrementos têm N=32, 68 e 900. Leitura verificada do compilador tem N=20 por
marco; todas as leituras de oito inputs têm N=160. Reconciliação tem N=5 por marco.
Fresh write do compilador tem N=1; não se interpreta esse valor como distribuição
de cold writes. Escritas deduplicadas e primeiras publicações são discriminadas.
Cache/FS local aquecido; P95 empírico não é garantia de cauda sob carga/energia.

| Candidatos | Escrita de oito inputs por candidato mediana / P95 (ms) | N escrita | Leitura SHA do compilador mediana / P95 (ms) | Reconciliação mediana / P95 (s) |
|---:|---:|---:|---:|---:|
| 32 | 224,11 / 237,45 | 32 | 57,02 / 57,49 | 0,580 / 0,590 |
| 100 | 223,71 / 226,03 | 68 | 56,94 / 57,93 | 1,668 / 1,674 |
| 1.000 | 223,50 / 228,31 | 900 | 57,03 / 57,86 | 15,711 / 16,047 |

| Candidatos | Uso lógico CAS (bytes) | Alocação medida CAS (bytes) | Diário (bytes) | Economia contra cópias **projetadas** |
|---:|---:|---:|---:|---:|
| 32 | 70.622.481 | 70.637.696 | 189.108 | 96,86% |
| 100 | 71.145.747 | 71.161.728 | 579.230 | 98,99% |
| 1.000 | 78.097.965 | 78.120.576 | 5.754.848 | 99,89% |

Tempo total observado: **323,676 s**, abaixo de 900 s. Escrita das três fases:
7,317 / 15,185 / 201,215 s, com todos os puts reais e verificação de deduplicação.
Publicação inicial do compilador: 190,50 ms (N=1). Escrita deduplicada do
compilador: mediana/P95 de 104,00/106,31 ms (N=31), 104,41/105,62 ms (N=68)
e 103,90/105,38 ms (N=900). O custo do diário e referências é medido, não omitido.
As auditorias continuam lineares e não são chamadas a cada put/read estável.

## Testes e preservação

**121 casos distintos aprovados**: 27 novos e 94 regressões pertinentes. A rodada
integrada passou 117 em 23,508 s; após os últimos reforços, o bloco CAS/escala e
novos testes passou 61 em 16,675 s, e as duas suítes novas finais passaram 27 em
11,965 s. Os 58 casos de compilação/política/autenticação histórica não alterados
após a primeira rodada não foram repetidos. Não se soma rerun como caso novo.

Os 201 arquivos históricos foram conferidos contra seus hashes preexistentes,
incluindo snapshots usados no ensaio. Todos permanecem iguais. Código original
de produtor, política, captura, recibo, sucessor e gates não tem diff contra a base.
Medições incluem hashes do código efetivamente medido.

Junctions Windows e hardlinks de objetos/índice foram exercitados fisicamente.
Criação de symlink nativo foi negada por privilégio Windows indisponível; a rejeição
de symlink/reparse foi validada por `lstat` mockado, e essa limitação consta do JSON.
Não se alterou Developer Mode, permissões do SO ou políticas para contornar isso.
Nenhuma falha física de energia/SO foi provocada. Testes e benchmarks foram
serializados, sem jobs de medição/teste concorrentes; observação overlapped é somente I/O
de notificação do filesystem, sem subprocesso de trabalho ou thread adicional.

Evidências: [medições](SF_O11_3A_MEASUREMENTS.json) e
[validação](SF_O11_3A_VALIDATION.json). Código e método de reprodução:

```powershell
python -m strategy_factory.cas_representative_benchmark --output artifacts/offline/nova_medicao_3a.json --max-seconds 900
python -m unittest discover -s tests -p test_cas_review.py
python -m unittest discover -s tests -p test_shared_auth.py
```

## Modelo de confiança e pendências

CAS/diário não impedem um administrador, kernel comprometido ou código arbitrário
sob o mesmo usuário de substituir todo o store e suas âncoras. O diário detecta
rollback contra o head mantido na sessão e inconsistência entre cadeia e arquivos.
Após reinício, rollback coerente de todo o conjunto só pode ser impedido por uma
âncora externa protegida; a cadeia sem chave não fornece essa garantia. O envelope
autenticado adiciona a âncora de conteúdo/captura no ledger independente, mas a
proteção desse ledger depende do modelo Windows/ACL/DPAPI existente.

Notificações não transformam diretórios em fronteira contra um processo hostil
que ignora guardas e modifica exatamente os arquivos esperados durante uma
operação. São detectadas alterações inesperadas; os bytes usados continuam sendo
verificados. Não se promete uma transação de filesystem contra administrador.
Não há compactação do diário, garantia de energia, isolamento de RAM/CPU ou
homologação de filesystem remoto. Auditorias de abertura/mudança são lineares.
O total físico de diretórios/MFT não é medido por `AllocationSize` dos arquivos.

O recibo 1.0, autenticadores/políticas anteriores e os arquivos históricos
permanecem intactos. As fixtures de limpeza anteriormente bloqueada não foram
tocadas. [SF-O11.3B](SF_O11_3B_PROPOSAL.md) é uma proposta condicionada, não ativação.
SF-O12 não iniciada. Não se declara prontidão nativa integrada com base em mocks.
