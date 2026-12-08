# E.4 — contrato de recursos, versão 1

08/12/2026. API opt-in `sf-profiled-operations-1`, contrato
`sf-resource-contract-1`, em `strategy_factory/profiled_operations_v1.py` e
`strategy_factory/resource_profiles_v1.py`. Ambiente sequencial, volátil, sintético,
offline. B mantém todas as transições financeiras; E.2/E.1/D.1 são reutilizadas.

## Unidades e contabilização

| Unidade | Definição executável / interpretação |
|---|---|
| Registros operacionais | Records do head D, ordens pendentes, pools, fonte A, recibos e aliases conforme `_record_count` E.1; não equivalem a ordens independentes |
| Registros financeiros | States B, fixtures e suas linhas, auditorias com coeficiente 2, fills, extensões e linhas dos deltas; reserva B soma candidato privado e proprietário anterior |
| Entradas modeladas | Soma conservadora histórica: 64 por registro retido e 64+ceil(bytes/512) por material serializado, além das cobranças matemáticas/invariantes existentes |
| Índices / referências | Fixture cumulativa, deltas e manifestos continuam cobrados; referências são contadores de vínculos, sujeitos também ao teto 4.096; não desconto por hash igual |
| Evidências retidas | Fonte original/A, provas completas, estados, auditorias, registros e segmentos resolvíveis; sem arquivo frio, truncamento ou deduplicação por hash |
| Residência quente | Reserva canônica/modelada do material retido agora; `_resident` discrimina atual e candidato, incluindo fonte uma vez por Budget conforme D.1 |
| Histórico acumulado | Todos os records, deltas, índices, auditorias e provas do head atual. Subconjunto da residência, não parcela física adicional a somar novamente |
| Scratch | Máximo token UTF-8+fragmento E.1, reserva sequencial B e envelopes integrais D.1 ainda existentes. O pico B inclui retenção/candidato; não é scratch puro |
| Bytes de serialização | `serialized_traffic` mede tráfego progressivo do proprietário; `evidence_bytes` mede reservas combinadas, incluindo temporários. Nenhum deles é RSS |
| Trabalho por operação | Unidades sintéticas históricas, incluindo verificações, preparação e B; cada Budget recebe min(teto da operação, saldo cumulativo) |
| Trabalho cumulativo | Criação mais todo trabalho tentado por operações admitidas, idempotentes, rejeitadas, bloqueadas ou excepcionais; nunca reiniciado |
| Verificação | Livro separado `verification_work`, com mesmas cotas por chamada e teto cumulativo do perfil para esta finalidade; não altera nem reduz o livro operacional |
| Replay | Nova reconstrução para auditoria, vinculada à admissão original; retorna criação+operações em `work` e finalização em `verification_work`; não substitui o débito original |

Coeficientes históricos preservados: 256+ceil(bytes/16) trabalho,
64+ceil(bytes/512) entradas e bytes completos por material. A selagem progressiva
continua cobrando todo tráfego/trabalho, reservando só o máximo temporário reutilizado.
Os comparadores históricos permanecem byte a byte no Git.

Novo custo legítimo: descritor completo de admissão e vínculo do hash do perfil na
selagem. Após construção, há ainda reserva conservadora de dois envelopes de
controle de 8 KiB (admissão, livro escalar e telemetria anterior/candidata):
16.384 bytes, 1.536 trabalho e 160 entradas por Budget. Os coeficientes são os
mesmos acima; não é redução ou redefinição das unidades E.3. A fachada conserva
somente a última amostra de telemetria; o harness exporta as amostras desejadas.
Não se trata de descarte de evidências operacionais, que continuam integrais.
A amostra exportada inclui tempos/contadores físicos, excluídos da identidade causal.
A leitura retorna cópia para evitar alteração do envelope interno pelo consumidor.

## Separação e publicação

A/B: teto por operação e acumulador de experimento são independentes; uma operação
pode ter saldo menor que seu teto. O contador pode ultrapassar o teto na primeira
cobrança que detecta excesso, conforme Budget histórico: trabalho tentado é registrado,
nenhum resultado desse excesso é publicado e chamadas seguintes ficam bloqueadas.

C/D: `residency` registra cobranças atuais/candidatas separadamente, com deltas de
trabalho/entradas/bytes/referências; fonte compartilhada mantém a regra D.1. A reserva
combinada continua conservadora e inclui estados coexistentes; não são novos
orçamentos que poderiam cada qual gastar o teto inteiro. `required_records` inclui
a maior reserva observada de proprietário anterior+ponte candidata e head final.
Margens são modeladas, não memória física livre.

E/F: scratch, pico B, tráfego, records e referências ficam explícitos na telemetria.
Histórico está retido e cobrado dentro das reservas atuais/candidatas; não se cria
um teto independente de arquivo de 16 MiB apenas porque foi proposto na E.3.
A autorização E.4 ativa somente os cinco limites dos perfis.

G: verificar/resolve e replay debitam livros explícitos separados. Resolver executa
verificação integral, podendo repetir traversias no mesmo Budget. Nada é O(delta).
Cada auditoria respeita também a deadline física original do seu experimento.

O ponto financeiro continua D._commit. A fachada retém uma âncora privada e só
publica ao retornar após conferências/guarda física/limite do envelope de telemetria.
Qualquer falha restaura head+selo anteriores; trabalho consumido permanece debitado.
Não há promessa de isolamento entre threads, durabilidade ou atomicidade de disco.
Mutação coordenada de todos os atributos privados de um processo Python não é
fronteira de segurança deste contrato; hashes locais não autenticam origem externa.

## Guardas físicas

Mesmos fundamentos Windows E.3, em módulo próprio, sem importar o laboratório:
GlobalMemoryStatusEx para RAM disponível/total; GetProcessMemoryInfo para WorkingSet,
PeakWorkingSet e PrivateUsage. Exige disponível ≥512 MiB, compromisso privado do
processo ≤256 MiB, tempo desde admissão ≤120 s. Amostra antes/depois de cada operação
e auditoria. Não usa toda RAM livre, scheduler ou gerenciamento de processos.

WorkingSet é observado; a guarda de 256 MiB aplica-se a compromisso privado,
não promete teto contínuo de WorkingSet. PeakWorkingSet é pico desde início do
processo. Não há preempção, deadline rígida nem monitoramento contínuo. Uma chamada
pode exceder um limiar entre amostras; a amostra posterior impede sua publicação
pela fachada. Falha na instrumentação impede admissão/continuidade.
