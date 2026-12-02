# SF-O10 — Consolidação e preparação para escala

Estado em 02/12/2026, a partir de `d69c33aea5191af7865dbcf68ac19d90e5e2324e`,
branch `sf-o10-offline`. A Etapa 3 está operacionalmente concluída por aceitação
do usuário, com todas as ressalvas financeiras preservadas. Esta consolidação
é offline: zero backtests, compilações ou aberturas de terminal. A SF-O11 não foi iniciada.

## Auditoria e reaproveitamento

| Área revisada | O que já existe | Decisão desta etapa |
|---|---|---|
| Relatório e roadmap | Primeiro lote 3/3, decisões individuais, evidência selada, limites e ressalvas | Preservar resultados e registrar aceitação operacional; não migrar ledgers |
| `compile_receipt.py` | Verifica pacote, fonte, compiler/dependency snapshots, log, EX5 e vínculos; código 1 mantém `review_required` | Reusar integralmente; não alterar o contrato 1.0 ou sua classificação |
| `compile_capture.py` | Captura exclusivamente simulada, diretório novo, ausência prévia e recibo final após validação | Reusar como referência; não tratá-la como produtor nativo homologado |
| `prepare_profile.py` / `validate_launch_gate` | Pins finitos e revisão explícita por recibo, cenário e tentativa | Não conectar automaticamente a nova política ao gate |
| `financial.py` / `reports.py` | Ledger de ordens/negócios, valores explícitos, identidades monetárias e reconciliação conservadora | Não duplicar cálculo ou enfraquecer `verified` |
| `traceability.py` / `analysis.compare_runs` | Evidência por campo, configuração solicitada separada da efetiva, motivos de exclusão | Corrigir o formato nativo em modo opt-in; comparador permanece inalterado |
| Demo em `local_process.py` | Identidade em memória, servidor demo, sessão autenticada e janela de 900 s | Projetar renovação por orçamento; não persistir ou reutilizar um booleano de aprovação |
| Worker e executor | Ledger FULL, despacho único sequencial, pins, guardas/reservas individuais e captura selada | Manter o executor e o teto nativo de três tarefas; nenhuma fila paralela nova |

## Política determinística de compilação

Implementada em `strategy_factory/compile_policy.py`, API `assess_code1`, com
configuração versionada `config/tester/sf_o10.compile_policy.offline.json`.
Exige `opt_in=True`; o padrão recusa a chamada. A allowlist inicial identifica
nome, versão, build 6363 e hash exato do MetaEditor previamente homologado.
O hash liga o snapshot aos bytes do compilador aprovado; metadados declarados
de nome/build sem esse hash não bastam.

A avaliação reusa `validate_compile_receipt` e exige adicionalmente:

- Vínculo exato entre recibo, candidato, manifesto, fonte, EX5, log e invocação.
- Fonte, compilador e dependências coerentes antes/depois, sem troca de hashes.
- Diretório criado exclusivamente, log e EX5 ausentes antes, uma única invocação,
  processo terminado, sem timeout, com duração máxima contratada de até 600 s.
- Timestamps inteiros coerentes: EX5/log gerados dentro do intervalo da invocação.
- Declaração de log completo, tamanho em bytes e hash; uma compilação absoluta,
  árvore de includes vinculada às dependências, geração monotônica até 100%,
  encerramento `code generated` e um único resultado final com zero erros/avisos.
- Gramática nativa delimitada para o compilador revisado e CPU `X64 Regular`;
  linhas desconhecidas, fonte ambígua, dependências divergentes e saídas truncadas
  ou reaproveitadas são recusadas. EX5 não pode ser cópia de fonte, log, compilador
  ou dependência disfarçada sob outra extensão.
- Digest da captura fornecido separadamente pelo chamador. O avaliador não cria
  uma âncora substituta ao encontrar divergência.

O contrato completo de captura está em `CAPTURE_FIELDS`. A avaliação registra
versão/hash da política, hash da captura/recibo, tipo de evidência, motivos,
`original_exit_code` e `original_status`. Resultado favorável é somente
`eligible_offline`; mantém `production_approved=False`, `native_admission=blocked`,
`native_execution_authorized=False` e `invocation_authenticated=False`.
Não emite `accept_this_receipt_divergence`, não altera arquivos e não chama
compilador, worker, terminal ou APIs de conta.

**Limite de confiança:** hashes e flags de uma captura não autenticam seu produtor.
Um produtor malicioso capaz de substituir também a âncora pode fabricar alegações
coerentes. A política verifica deterministicamente integridade e coerência das
alegações de procedência; não certifica por si só que o compilador produziu o EX5.
Até homologar o produtor e proteger a âncora independentemente dos arquivos do
candidato, nenhuma avaliação constitui aprovação de produção. Allowlist injetada
em testes também não é autorização operacional.

Os três recibos históricos foram avaliados sem criar evidências retroativas.
Continuam `review_required` e são recusados pela política nova porque suas capturas
não registram o conjunto completo de pré-ausência, tempos, dependências antes/depois
e completude exigido agora. Isso **não revoga** as aprovações humanas específicas
nem o sucesso operacional da Etapa 3. Não houve recompilação para fazer os antigos
recibos passarem no contrato novo.

## Reconciliação e comparabilidade

Foi acrescentada a API opt-in `results_sfo09.reanalyze_native_sfo09`. Ela primeiro
valida a captura pelo coletor existente, exige origem nativa e confere novamente
os hashes dos snapshots usados. Escreve-se um resumo novo fora da execução;
manifestos, relatórios, resumos e resultados históricos não são substituídos.

`summarize_run` e `build_traceability` receberam as opções `native_journal` e
`terminal_journal`, desativadas por padrão. Isso preserva importadores, pins e
comparações históricas do caminho legado. A correção remove o enquadramento
tabulado/timestamp do journal, preserva a indentação dos inputs e aceita o cabeçalho
nativo de teste sem parênteses de servidor. A build vem do registro nativo do
Terminal; a build do agente e sua presença local vêm de registros distintos.
Valores conflitantes permanecem conflitantes.

| Evidência | Antes | Depois, nas três capturas |
|---|---|---|
| Parâmetros efetivos | Falhas de mapeamento por enquadramento nativo | 9/10 confirmados: símbolo, período, expert, datas, depósito, moeda, alavancagem e modelo |
| Inputs | Bloco não interpretado | Bloco completo confirmado, incluindo o run ID |
| Build | Ausente na trilha genérica | Terminal 6363 e agente 6363 mapeados; snapshot nativo também confirma terminal |
| Agentes | Evidência não interpretada | Agente local observado e cloud desligada; exclusividade local e flags remotas ainda não comprovadas nessa trilha |
| Custos | Totais já disponíveis no parser, sem vínculo na trilha | Comissão/swap explícitos e moeda mapeados; modelos, taxas adicionais e fingerprint continuam ausentes |
| Histórico | Qualidade e cobertura sem fingerprint do conteúdo consumido | Sincronização/qualidade disponíveis; fingerprint efetivo continua nulo |
| Posições, margem e equity | Fonte insuficiente | Continuam indisponíveis; trades/ordens/negócios não viram posições, nível de margem não vira margem monetária |

Foram eliminados `missing_context:terminal_build`,
`unverified_effective_context:terminal_build` e `unverified_effective_context:currency`.
Os três pares continuam **`conditional`**, e os três resultados continuam
**`inconclusive`**, com 23 checks coincidentes e 29 sem referência disponível.
Todas as métricas monetárias e checks de reconciliação permanecem iguais.

O comparador não foi afrouxado. Restam os motivos de histórico/custos sem fingerprint,
configuração efetiva e agentes incompletos e evidência parcial. Um hash do arquivo
`2023.hcc`, um CSV diagnóstico ou a qualidade reportada de 100% não identificam,
isoladamente, quais barras/ticks o agente consumiu. O INI solicitado não comprova
atraso, modo visual, otimização, forward e flags efetivamente usados. Zero comissão
e swap não provam um modelo de custos ou ausência de outros encargos.

A reconciliação existente já compara o ledger capturado, a telemetria, os saldos
e identidades aritméticas. São verificações úteis sem divergências, mas grande
parte provém do mesmo motor e não fornece uma série independente de equity,
posições, margem ou referência externa para todos os campos. Não há fundamento
para substituir a classificação global por `verified`.

## Preparação para escala

Foi implementada apenas a projeção matemática offline `project_demo_budget`, no
módulo do worker existente. Não agenda tarefas, não renova demo e não modifica
os limites operacionais. Usa a duração total assumida por tarefa, TTL, margem
e custo de renovação, rejeitando valores inválidos ou tarefa que não caiba na janela.

| Projeção de 100 tarefas | Duração assumida por tarefa | Tarefas por janela | Janelas | Renovação assumida | Total projetado |
|---|---|---|---|---|---|
| Orçamento de timeout ilustrativo | 180 s + 15 s de guarda/captura | 4 | 25 | 60 s por janela | 350 min |
| Média observada do lote, apenas estimativa | 39,125 / 3 s | 64 | 2 | 60 s por janela | 23,74 min |

Ambos usam TTL de 900 s e margem de 60 s. Os 15 s e 60 s são parâmetros de
planejamento, não limites de runtime medidos/homologados. A média de três tarefas
não é P95 nem base segura de admissão. Custos de guarda/captura precisam ser
medidos antes de assumir uma fronteira de duração. Há projeções de 32/100/1000
tarefas nos artefatos offline; isso não autoriza tais volumes.

Projeto para evolução, sem ativação nesta etapa:

1. Aprovação de escopo por manifesto imutável, com candidatos, compilador/política,
   cenário, tentativas, cotas e expiração. O ledger atual continua controlando
   consumo; não criar outro agendador ou sistema de autorização.
2. Avaliação por candidato pode dispensar intervenções repetitivas somente depois
   da homologação explícita do produtor/política. Mudança de build/hash/gramática,
   evidência incompleta ou timeout volta à revisão conservadora.
3. Planejar renovação entre tarefas antes de a idade da autorização demo somada
   ao orçamento da próxima tentativa/captura atingir a janela. Usar o timestamp
   de autenticação, não o horário de fechamento ou leitura do log. Revalidar
   identidade e freshness em cada gate; não persistir `demo_verified=True`.
4. Manter a renovação separada de backtests, com EAs desabilitados, fechamento normal
   e captura auditável. O buffer do journal explica a espera observada; um produtor
   de evidência read-only com fechamento/flush controlado requer homologação própria.
   Não executar esse produtor nesta etapa nem prolongar a janela de 900 s.
5. Manter guardas/reservas individuais, revalidar artefatos antes de cada partida
   e parar diante de ambiguidade. Timeout não autoriza matar processos, liberar
   reservas ou repetir tentativas. Não trocar guardas individuais por um booleano
   de sessão ou pela aprovação do lote.

Outros limites concretos: gerador até 32 candidatos, envelope offline até 128
tarefas e worker nativo atual até três. Não foram ampliados. A comparação entre
pares é quadrática: 100 resultados geram 4.950 pares; 1.000, 499.500. Uma futura
consolidação deve agrupar contextos e limitar materialização, conservando motivos
de exclusão e identidades. Nenhuma otimização prematura desse algoritmo foi feita.

Cada snapshot atual do compilador ocupa 70.224.264 bytes: 100 cópias somam
7.022.426.400 bytes, antes de EX5, fontes e dependências. O recibo 1.0 exige arquivos
planos locais e rejeita redirecionamentos; deduplicação por symlink/hardlink ou
referência externa não pode ser introduzida silenciosamente. Um futuro arquivo
imutável por conteúdo precisa de contrato versionado e verificação de bytes.
Somente compilador/dependências imutáveis poderiam ser deduplicados dessa forma;
EX5 e logs continuam associados a uma invocação fresca. O orçamento atual de
artefatos nativos não cobre automaticamente todos os snapshots de compilação.

## Aceitação, riscos e homologação

**378 casos distintos aprovados.** A rodada integrada passou 377 casos; os 11 da
política foram executados após o endurecimento final, substituindo seus dez casos
anteriores e acrescentando um. Os demais 367 casos válidos não foram repetidos.
São 19 testes novos: 11 de política e oito de mapeamento/projeção/reanálise.
Regressões incluem parser/captura de compilação, traceability, análise, finanças,
perfil, captura/coletor, executor dedicado, worker, lotes, segurança e auditoria.

Casos adversariais cobrem troca de fonte/EX5/recibo/candidato/compilador/dependências,
hash externo divergente, saídas anteriores, timestamps inválidos, timeout, múltiplas
invocações, log desconhecido/truncado/duplicado, erros/avisos, builds não aprovadas,
EX5 disfarçado, inputs/builds conflitantes, run ID incorreto e fonte de journal
indevida. Um resultado favorável da política não satisfaz o gate nativo.

Antes de homologar produção:

- Revisar produtor de captura independente e vincular uma invocação única, diretório
  exclusivo, pré-ausência, hashes antes/depois, saída terminada, bytes completos do
  log e criação do EX5. Proteger a âncora fora do controle do candidato.
- Demonstrar falhas fechadas para replay, rehash malicioso, troca de binários,
  interrupção do produtor, concorrência e relógios. Timestamps e flags sozinhos
  não comprovam procedência. Não fabricar esses campos para recibos históricos.
- Congelar identidade do compilador, versão/hash da política e domínio de gramática;
  validar evidências nativas de compilação em quarentena. Qualquer drift exige revisão.
- Obter autorização explícita para uma integração de produção/canário sequencial.
  O canário não está autorizado nem foi executado aqui. Manter os gates atuais e
  a alternativa de revisão manual.
- Medir custos de guarda/demo/compilação/captura, armazenamento e limites de saída.
  Capturar configuração/custos/histórico efetivamente usados e referências
  independentes antes de ampliar comparabilidade financeira.

Os principais riscos remanescentes são alegações de captura forjadas, confiança
excessiva em média de tempo ou mtime, evolução da gramática nativa, extrapolação de
um dia/ativo/modelo e confusão entre valores monetários consistentes e verificação
financeira completa. Não houve ranking, seleção de vencedores ou alegação de robustez.

## Encerramento e próxima decisão

150 arquivos protegidos foram conferidos, incluindo capturas/recibos históricos,
pacotes e snapshots compilados; nenhum foi alterado. O ledger permanece com as
mesmas três tentativas concluídas, sem novas reservas ou execução. MCPs continuam
desabilitados; Rico, GeraSet e Uni.mql5 intocados. Nenhum processo dedicado ativo.

Evidência pública: [SF_O10_SCALE_READINESS.json](SF_O10_SCALE_READINESS.json).
Evidência local: `artifacts/offline/sf_o10_scale_20261202/`, com testes, avaliações
históricas, novos resumos/comparações, projeções e inventário de integridade.

Segundo o roadmap, a próxima decisão é **avaliar esta consolidação da SF-O10 e,
se aprovada em outro comando, homologar o produtor/política e um canário sequencial
com expansão gradual**. O roadmap não autoriza pular para execução massiva ou
iniciar a SF-O11. Esta etapa deixa a avaliação offline implementada e a produção
explicitamente bloqueada.
