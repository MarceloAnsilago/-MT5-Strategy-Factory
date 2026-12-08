# SF-PROLONGADO-1 — desenvolvimento offline de produto

**PROPOSTA NÃO ATIVADA.** Depende da aprovação de SF-OFFLINE-1 e da integração/testes do perfil sucessor. Não depende de homologação MCP. Este plano não implementa funcionalidades nem ativa o worker nesta fase.

## Prioridade e dependências

| Tarefa | Prioridade | Depende de | Entrega e aceitação principal |
|---|---:|---|---|
| SF-O01 — dados locais e proveniência | P1 | Nenhuma | Adaptador CSV/JSON indicado por manifesto; conserva bytes/hash/origem e usa history_audit/dataset_policy. Rejeita OHLC inválido, não finitos, conflitos e fuso ambíguo. Mantém classificação não certificada. |
| SF-O02 — catálogo de estratégias | P1 | Nenhuma | Composição e grade determinística de MA/RSI/ADX pelo gerador existente, até 32 candidatos; preserva limites de regras/handles/risco e escreve somente fonte source_only em diretório novo. |
| SF-O03 — comparação de experimentos | P1 | Nenhuma | Relatórios conservadores de fixtures 1.1: contexto compatível, desconhecidos preservados, ordenação explicada e determinística. Sem produzir retorno financeiro de fonte não executada. |
| SF-O04 — referência de indicador | P2 | Nenhuma | ATR/Wilder com vetores sintéticos e valores esperados independentes; fonte MQL5 de indicador sem trading/rede. Warmup e ausência de lookahead testados; validação nativa permanece pendente. |
| SF-O05 — pipeline de pesquisa | P2 | O01, O02, O03 | CLI local com fixture sintética, auditoria, candidatos e relatório; hash de inputs/outputs, diretório exclusivo e interrupções identificadas. Reprodutibilidade de conteúdo demonstrada. |
| SF-O06 — validação integrada e entrega | P3 | O05 | Exemplo executável offline, E2E independente, quickstart e estado verificável. Limites medidos e pendências nativas explícitas; nenhum resultado sintético vira backtest homologado. |

As tarefas O01–O04 são independentes. Arquivos de saída, APIs a reutilizar e critérios negativos de cada tarefa estão em `config/research/sf_successor_plan.proposed.json`. O05 não depende de O04. Falta de credencial, listener, terminal, dados reais ou compilador não impede O01–O06.

## Execução com os componentes existentes

Reusar history_audit, dataset_policy, generator, analysis, reports e traceability por suas interfaces públicas. O novo código de pesquisa fica em `strategy_factory/research/`; fontes MQL5 não instaladas em `src/mql5/`. Não refazer gerador, validador, supervisor ou sistema de consentimento. Nenhum novo painel, serviço, automação de startup ou sistema de créditos.

Na primeira execução só entram fixtures sintéticas aprovadas. Arquivo histórico real exige manifesto de entrada explícito, hash, origem e classificação adequada; nenhum download ou varredura automática do acervo. Saídas e registros de candidatos usam `artifacts/offline/<id exclusivo>/`, nunca ledgers/run IDs antigos. O gerador mantém template e guardas intactos; somente famílias já suportadas são compostas. ATR é fonte/referência de pesquisa, sem alegação de compilação ou equivalência validada no MT5.

Aceitação independente é materializada no plano de controle antes de entregar a tarefa ao modelo. O worker não edita essa aceitação. O resultado precisa demonstrar comportamento, casos negativos e rastreabilidade; contagem de testes ou declaração de sucesso isoladas não bastam. Piso de regressão: 513 produto, 81 compatibilidade, 18 aceitação existente e 130 AutoDev, preservando todos os casos anteriores, sem pulos. O número cresce quando os testes novos forem implementados; esta proposta não declara esses testes já executados.

## Continuidade e paradas

Escolher tarefas prontas por prioridade e ID; congelar plano/critério antes da execução. Materializar O01/O02/O03/O04 antes de O05/O06 em blocos topológicos. Não colocar tarefa de autorização MCP no começo do plano de produto, nem adicionar uma dependência dela. O plano da fase 5 continua histórico com homologação pendente; não falsificar conclusão para avançar.

Se uma entrega encontrar impedimento técnico sem impacto de segurança, documentar seu estado e preservar critérios. A revisão auditada do plano pode mover outras tarefas independentes prontas para o próximo bloco; dependentes permanecem bloqueadas. O executor atual não comprova seleção automática por DAG: a integração deve usar blocos compatíveis com o supervisor existente e validar o replanejamento antes de prometer continuidade. Não desenvolver um agendador secundário para esta proposta.

Falha de integridade, budget, consumo desconhecido, limite oficial, negação de aprovação ou pedido de parada são **globais**: nunca ignorar para manter o worker ocupado. No máximo uma correção por tarefa sob os limites propostos. Sem loop infinito para preencher oito horas; concluir quando não houver trabalho pronto autorizado e registrar motivo.

## Trilha operacional separada

SF-MCP-DIAG: uma leitura autorizada para recuperar os literais de raízes e as flags descartadas na fase 8, sem Community ou corpo bruto, com nova guarda e contrato exato. SF-MCP-RESTRICT: depois dessa evidência, investigar restrição suportada ou propor isolamento. Ambas são opcionais para a fila offline e permanecem desativadas.

Compilação, backtests/Tester, aquisição histórica, Python MetaTrader5, criação/autenticação de conta demo e integração com a instalação dedicada não são aprovadas por este plano. Precisam de contratos e escopos operacionais próprios, quando realmente necessários. Nenhuma operação em conta real está admitida.

## Critério de prontidão para o atalho

O integrador precisa: validar a fronteira positiva/negativa; manter os 130 testes do controlador; executar regressões do produto no espelho; auditar a migração de uso para execução filha; comprovar que MCP ausente não é gate; validar seleção dos caminhos novos e impedir arquivos protegidos; realizar preflight/dry-run sem modelo/rede; manter o novo perfil desativado até ATIVAR.

Depois disso, o proprietário usa **AutoDev - Iniciar**, seleciona limites e confirma **ATIVAR**. A primeira abertura apenas configura; a segunda inicia após três segundos. **P** configura durante essa contagem; **Esc** cancela; **Retomar** recupera a execução filha. Estes são critérios futuros da integração: o atalho atual ainda aponta ao perfil antigo e não deve ser apresentado como pronto.

## Orçamento e próximos resultados

Proposta: 480 minutos, 50 chamadas acumuladas, uma correção por tarefa, 500.000 tokens novos/10.000.000 cache/100.000 saída, timeout 420s. Incluir três chamadas, 391,875s e o consumo histórico registrado; zero reinicialização de contadores. Credenciais e saldo monetário não são inferidos desses números. Sem compra de créditos.

Ao terminar o bloco, consolidar módulos/fontes novos, testes, artefatos sintéticos rastreáveis, commits locais e pendências. Planejamento posterior pode avançar arquitetura e estratégias dentro da fronteira aprovada, com critérios verificáveis e orçamento. Não transformar autonomia permanente em autorização financeira, de rede ou de autoconfiguração de segurança.


## Atualização aprovada — encerramento SF-O09 e sucessão SF-O10 (01/12/2026)

A SF-O09 está tecnicamente encerrada com ressalvas por aprovação explícita do usuário.
O registro formal está em `config/tester/sf_o09.closure.json`, apoiado pela consolidação
3F.3 e pelo registro operacional `sf_o09_mt5_6363.operational.json`. O ciclo real foi
executado uma vez pelo worker local e executor integrado. A homologação se restringe
ao candidato e cenário EURUSD/M5/M1 OHLC de 01/11/2023 a 02/11/2023 exclusivo,
USD 10.000, alavancagem 1:1, 0,01 lote, atraso zero, build 6363. Não há reservas
pendentes no estado final registrado. Não há autorização para execuções futuras.

Os campos financeiros disponíveis são consistentes; a reconciliação global mantém
`inconclusive` por limitações documentadas de posições, margem monetária, outros
custos, curva de patrimônio e agregações por período. Não se certifica robustez
financeira ou condições não testadas. Os planos anteriores acima permanecem históricos;
esta atualização não ativa o supervisor, MCP, novas instalações ou execução nativa.

| Etapa sucessora | Escopo aprovado | Aceitação |
|---|---|---|
| SF-O10.1 | Contratos offline candidato–cenário–tarefa; fila sequencial simulada | Reusar manifesto/ledger/cotas/cancelamento/retomada/comparação; isolar falhas definidas; nenhum resultado simulado ou parcial promovido a financeiro validado |
| SF-O10.2 (offline concluída) | Atribuição financeira, comparabilidade e contratos de chamada nativa com mocks | Vínculos de conteúdo e fontes reprocessadas, exclusões explícitas e guardas preservadas; admissão/procedência nativa dos novos candidatos pendentes |
| SF-O10.3 (primeiro lote nativo executado) | Três perfis EMA pelo worker sequencial e executor dedicado | 3/3 concluídas, uma tentativa cada; capturas seladas verificadas, ressalvas financeiras preservadas; próxima fase aguarda avaliação |
| SF-O10 consolidação (offline concluída) | Política determinística opt-in de compilação, correções de mapeamento e projeção de escala | Sem produção automática, sem backtests adicionais; homologação de procedência e limites depende de avaliação e novo escopo |
| SF-O10 produtor/política e canário sucessor (encerramento técnico) | Compilação autenticada reutilizada por vínculo sucessor imutável, worker e executor oficiais | Canário concluído, consumo único, orçamento 180/300, zero novas compilações; fechamento com ressalvas financeiras e de escala |

Componentes a reutilizar: `research/candidate_catalog.py` (geração/IDs),
`batch_manifest.py` (manifesto/cotas/deduplicação), `batch_control.py` (ledger, worker
exclusivo, reserva de tentativa, cancelamento/retomada), `analysis.compare_runs` e
`research/experiment_comparison.py` (comparação conservadora), `reports.py`,
`financial.py` e `results_sfo09.py` (contratos de evidência). Não criar outro agendador
ou sistema de autorizações. A etapa inicial não migra ledgers históricos.

## SF-O10 — Etapa 1: contratos implementados offline

Branch: `sf-o10-offline`, criada a partir do encerramento da `sf-o09-offline`.
Implementação: `research/experiment_batch.py`, sobre `BatchController` existente.
O exemplo versionado é `config/batches/sf_o10.offline.example.json`; os hashes de
fonte/pacote são de preparação offline, sem EX5 ou recibo quando não disponíveis.

| Contrato | Identidade e comportamento |
|---|---|
| Lote | Envelope `sf-o10-offline-1` contém manifesto 1.0 e um vínculo por tarefa; ID imutável e fingerprint persistido junto ao ledger existente |
| Candidato | `strategy_id == candidate_id`; versão do gerador, SHA da fonte e SHA do manifesto; EX5/recibo explicitamente nulos ou ambos declarados; nenhum hash declarado certifica bytes ou procedência em runtime |
| Cenário | Parâmetros estritos do manifesto; ID `sc_` + prefixo do SHA completo dos parâmetros, reutilizado entre candidatos; inputs vinculados separadamente |
| Tarefa/fila | `run_id` único no lote; ordem da lista `manifest.runs`; rejeita tarefa duplicada, candidato desconhecido ou alias do mesmo manifesto; deduplicação e consumo de tentativas no lote, sem prometer deduplicação global entre novos lotes intencionais |
| Estados | Reusa `pending`, `simulating`, `simulated`, `failed`, `interrupted`, `cancelled`; `simulated` nunca significa backtest real concluído |
| Falha definida | Somente na simulação SF-O10, `failed`/timeout conhecido permite processar a próxima tarefa independente; resultados válidos ficam preservados. O lote termina `failed` se houver falha, sem apagar sucessos individuais |
| Falha global | Hash/contrato/armazenamento/cota inválidos ou resultado ambíguo interrompem; nada contorna essas condições para continuar |
| Cancelamento | Cooperativo entre tarefas. Pendentes viram `cancelled`; resultados anteriores persistem. Não existe processo nativo a interromper nesta etapa |
| Retomada | Plano explícito do ledger escolhe tarefa/tentativa seguinte. Não repete sucesso, nem tentativa consumida; uma ambiguidade exige reconciliação sintética explícita antes de nova seleção |
| Exclusividade | Reusa `simulation.lock`, transações SQLite e reservas antes dos resultados; `max_concurrency=1`; raízes novas em artefatos offline ou temporários, sem migrar ledgers históricos |
| Recursos | Reusa orçamento de tentativas, tempo lógico/parede, tamanho por tarefa/lote e espaço livre. Até 32 candidatos e 128 tarefas nesta etapa, para limitar inclusive a comparação quadrática. Não mede nem promete isolamento de CPU/memória do MT5 |
| Resultados | `batch/runs/run_id/attempt_N`, vínculos no contexto do resumo e fingerprint no ledger; consolidação recusa adulteração e chama `analysis.compare_runs` |
| Comparação | Mantém motivos de exclusão/incompatibilidade/contexto incompleto; sem ranking ou total de portfólio. Todo resultado desta etapa é simulado e não financeiramente validado |

Uma extensão opt-in de `BatchController.simulate` permite continuar após falha
definida; o comportamento histórico padrão de parar na primeira falha permanece.
O envelope acrescenta apenas vínculos e verificação de snapshots à persistência
existente, não um segundo agendador. Não aceita callback/adaptador operacional,
não emite aprovação nativa e `execute()` continua bloqueado.

Nesta etapa os limites de timeout dos trabalhos são exercitados com duração
sintética finita; não há garantia de interrupção de um executável externo.
As cotas de artefatos não incluem o banco de controle, conforme a política e os
avisos do controlador existente; limites de CPU/memória nativos ficam pendentes.
Os SHA de pacote, fonte, EX5 e recibo são declarações rastreáveis; conferir seus bytes
e a coerência dos artefatos é requisito antes de qualquer futura admissão nativa.

Validação da etapa: 121 testes aprovados, incluindo 14 testes do novo contrato,
além das regressões de lotes, segurança, integração simulada e análise.
Evidências locais: `artifacts/offline/sf_o10_stage1_20261201_165558/inspection.json`.
O exemplo foi preparado pelo catálogo e preparador existentes, com dois candidatos
e dois cenários, sem compilação ou execução nativa.

Uso offline pela API: carregar o JSON de exemplo com `analysis.read_artifact`,
criar `ExperimentBatchController` em uma nova raiz `artifacts/offline/<id>/ledger`,
chamar `plan(document)`, `simulate(batch_id)` e `consolidate(batch_id)`.
Cancelamento e planos explícitos de retomada usam os métodos herdados do controlador.

Próxima etapa proposta: ampliar os testes offline de atribuição financeira e de
comparabilidade entre cenários e pacotes, com fixtures completas/incompletas e
custos distintos. Depois, somente sob autorização separada, estudar admissão
sequencial de múltiplos perfis pelo executor dedicado já existente. SF-O09 não
homologa automaticamente esses novos candidatos, cenários, modelos ou corretoras.

## SF-O10 — Etapa 2: atribuição financeira e preparação nativa offline

Validação: 236 testes aprovados, incluindo 12 novos testes de atribuição,
comparabilidade e contrato de chamada, além das regressões financeiras, de lotes,
captura e executor dedicado com backends sintéticos/limites Windows mockados.
Evidências: `artifacts/offline/sf_o10_stage2_20261201/inspection.json`,
`fixture_consolidations.json`, `native_request_preview.json` e `tests.json`.

Implementação em `research/experiment_financial.py`. Reusa o envelope da etapa 1,
`analysis.summarize_run`, `financial.validate_financial` (pela normalização),
`reports.analyze_report`, `analysis.compare_runs` e a assinatura do
`RestrictedSFO09Executor.run_restricted`. Nenhum transporte nativo foi habilitado.

`task_identity` vincula lote/fingerprint, candidato/estratégia, manifesto, fonte,
EX5/recibo, cenário, inputs, tarefa e tentativa. O recibo da fixture inclui o
fingerprint canônico dessa identidade, relatório, referência e resumo. A importação
recusa troca de identidade, duplicidade, mutação, cenário efetivo/inputs divergentes
e métricas, qualidade ou reconciliação diferentes das fontes reprocessadas.
Esses hashes são vínculos de conteúdo e declarações offline, sem assinatura de
procedência nativa. A API de fixtures rejeita resultados `observed`.

`consolidate_financial_fixtures` aceita capturas sintéticas normalizadas e estados
sem captura (`pending`, `cancelled`, `failed`, `inconclusive`). Expõe planejadas,
concluídas, falhas técnicas, canceladas, pendentes, inconclusivas e motivos por
tarefa/par. Concluída descreve execução, enquanto inconclusiva descreve evidência;
esses dois contadores podem se sobrepor. `fixture_eligible` e `fixture_comparable`
não significam dinheiro validado: `financially_comparable` permanece zero nesta
API offline. Ranking e seleção evolutiva não foram acrescentados.

Regras de comparação:

- Mesmos parâmetros, moeda/depósito/alavancagem, período, modelo/atraso, build,
  histórico e custos efetivos, com rastreabilidade confirmada e reconciliação
  verificada. Diferenças nos modelos de custos também bloqueiam deltas diretos.
- Campos ausentes permanecem nulos. Zero só é preservado quando explícito;
  profit factor indefinido e ausência de operações mantêm sua semântica original.
- Retorno percentual é derivado explicitamente como `100 * net_profit /
  initial_balance`, com saldo inicial positivo e ambos os operandos disponíveis;
  não presume que variação de saldo seja lucro e não normaliza cenários distintos.
- Comissão e swap vêm do histórico nativo completo quando disponível. Outros
  custos ficam nulos. Drawdown absoluto, máximo e percentual e nível de margem
  mantêm campos distintos; nível de margem não comprova margem monetária.
- Falhas, simulações e evidências parciais/inconclusivas não ganham validação
  financeira real. Fixtures completas podem comparar cálculos entre si, sempre
  identificadas como sintéticas; evidências reais continuam no coletor selado.

`native_request_preview` mantém a ordem e os namespaces individuais.
`native_call_contract` prepara apenas argumentos, exige EX5/recibo e perfil
coerentes com o vínculo, preserva inputs e timeout máximo de 600 segundos e deriva
um run ID nativo determinístico por identidade/tentativa. Não emite decisões,
não chama o executor, não reserva instalação e não lê seus diretórios. Autorizações
recebidas são encaminhadas sem alteração; o executor continua responsável por
verificar bytes, gate, demo recente, lock/reserva individual, timeout e captura.
O namespace de lote é lógico; o executor preserva seu diretório dedicado por run ID.

Os testes usam mocks da assinatura existente para sucesso seguido de falha e
interrupção antes da terceira tarefa; os testes do ledger exercitam reservas
sintéticas e interrupção ambígua. As regressões do executor dedicado usam suas
fixtures temporárias existentes para integridade, reservas, captura e bloqueios.
Isso prepara a conexão, mas não constitui um worker nativo de múltiplos perfis.

### Proposta do primeiro lote real — pendente de aprovação e admissão

Três variantes distintas da família EMA cross já existente: períodos 5/20,
8/21 e 9/21, com regras/riscos explicitamente congelados antes da geração.
Um cenário comum: EURUSD, M5, 01/11/2023 a 02/11/2023 exclusivo, M1 OHLC,
USD 10.000, alavancagem 1:1, volume 0,01, atraso zero. Trata-se de proposta
de parâmetros, sem novos IDs, pacotes ou compilações homologados nesta etapa.
Não reaproveitar o run ID histórico da SF-O09.

Limites propostos: três tarefas, uma tentativa cada, sequenciais, até 180 segundos
por tarefa e 540 segundos no lote, sem retry automático, sem otimização;
cota de artefatos 64 MiB por tarefa/192 MiB por lote e ao menos 1 GiB livre,
a validar frente ao tamanho real dos relatórios antes de aprovar o manifesto.
Parar o lote se ocorrer falha de pré-execução, reserva, integridade, captura
ambígua ou cancelamento; preservar resultados anteriores, sem recuperar reservas.

Antes da execução: gerar e revisar os três pacotes pela biblioteca atual, compilar
e registrar recibos individualmente, admitir explicitamente cada perfil no fluxo
existente e resolver o vínculo fixo de `prepare_profile._BINDING` e `NATIVE_EXPERT`
sem afrouxar guardas ou duplicar o executor. Congelar manifesto/inputs/cenário,
IDs, cotas e política de parada; revisar o contrato do worker sequencial e a coleta
selada por tarefa; obter autorização individual, demo recente e pré-execução
conforme mecanismos existentes. A aprovação do cenário da SF-O09 não homologa
essas novas estratégias. Nenhuma dessas admissões foi efetuada nesta etapa.

Próxima decisão: avaliar esta preparação offline e autorizar separadamente a
admissão controlada dos perfis/worker antes de autorizar um lote nativo.

## SF-O10 — Etapa 3: retomada em 02/12/2026

O bloqueio inicial descrito nesta seção foi posteriormente resolvido por aprovação
explícita dos três recibos. O estado final está registrado na seção seguinte.

Integração com três perfis e worker sequencial verificada offline. Três compilações
com zero erros/avisos, todas com código 1 e revisão explícita pendente por recibo.
Zero despachos e zero backtests. Relatório e decisões necessárias em
[SF_O10_STAGE3.md](SF_O10_STAGE3.md), com evidência estruturada em
[SF_O10_STAGE3_INSPECTION.json](SF_O10_STAGE3_INSPECTION.json). A autorização
condicional desta etapa sucede a proposta da etapa 2, preservando todos os gates.

## SF-O10 — Etapa 3: primeiro lote nativo concluído em 02/12/2026

As três decisões individuais foram registradas e aplicadas aos recibos exatos,
sem alterar o estado original das compilações ou autorizar divergências futuras.
Pacotes e manifesto reutilizados, sem recompilação. O worker oficial concluiu
EMA 5/20, 8/21 e 9/21 sequencialmente em 39,125 segundos: três backtests,
uma tentativa por tarefa, zero retries e nenhum orçamento restante de execução.

Capturas observadas, recibos externos e vínculos ao ledger foram verificados pelo
coletor existente. 75 testes de regressão passaram. Não há processo dedicado ativo
ou reserva pendente. MCPs permaneceram desabilitados e a Rico não foi acessada.

As evidências monetárias disponíveis são consistentes, mas a reconciliação global
permanece inconclusiva por limitações das fontes. A comparação formal é condicional;
a EMA 5/20 reproduziu as métricas e 45 linhas das tabelas nativas da SF-O09, com o
mesmo fonte e cenário e EX5 distinto após recompilação. Não há ranking ou conclusão
de robustez. Relatório: [SF_O10_STAGE3_EXECUTION.md](SF_O10_STAGE3_EXECUTION.md).

Próxima decisão: avaliar este lote e as limitações de contexto efetivo, custos,
posições, margem e trajetória de equity antes de definir uma nova etapa.
Nenhuma execução adicional ou próxima fase está autorizada por este registro.

## SF-O10 — Consolidação e preparação para escala (02/12/2026)

O usuário considerou a Etapa 3 operacionalmente concluída, preservando as ressalvas
financeiras. A consolidação implementou `compile_policy.assess_code1` somente offline
e opt-in, reutilizando o validador de recibos. Exige compilador/build/hash aprovado,
vínculos de fonte/pacote/dependências/EX5, evidência de invocação única e fresca,
log completo e inequívoco e âncora de captura. Preserva código/classificação originais.
Uma avaliação favorável não é decisão de revisão nem autoriza o executor.

A API opt-in `reanalyze_native_sfo09` verifica o coletor selado e corrige o mapeamento
de journals nativos sem reescrever originais. As três capturas passaram a confirmar
9/10 parâmetros, inputs, builds, agente local observado, cloud desligada e totais
explícitos de comissão/swap. Três motivos de restrição foram eliminados; comparações
continuam `conditional`, reconciliações `inconclusive`, métricas/checks monetários
inalterados. Histórico consumido, modelos de custos, algumas configurações efetivas,
posições, margem monetária e série independente de equity continuam pendentes.

`project_demo_budget` é uma projeção offline, sem novo scheduler, renovação real ou
ampliação dos limites de três tarefas nativas/32 candidatos/128 tarefas offline.
O desenho mantém evidência demo por 900 s, identidade e guardas por tentativa,
com renovação planejada antes da expiração. Custos de snapshots do compilador e
comparação quadrática também foram identificados para futura evolução de contratos.

378 casos distintos de regressão/aceitação passaram. Zero compilações/backtests,
zero abertura de terminal, 150 arquivos protegidos preservados; MCPs desabilitados,
sem reservas/processos dedicados ativos. Relatório e critérios:
[SF_O10_SCALE_READINESS.md](SF_O10_SCALE_READINESS.md), com evidência estruturada em
[SF_O10_SCALE_READINESS.json](SF_O10_SCALE_READINESS.json).

Próxima fase recomendada dentro da SF-O10: avaliar a consolidação offline e,
mediante novo escopo explícito, homologar o produtor de evidência/âncora da política
e um canário sequencial, medindo custos e ampliando limites gradualmente somente
após aceitação. Não habilitar produção a partir de hashes/flags autodeclarados,
não inferir dados financeiros ausentes e não iniciar a SF-O11 nesta consolidação.

## SF-O10 — Homologação do produtor e piloto restrito (02/12/2026)

Consolidação offline aprovada pelo usuário. `compile_producer` implementa diretório
exclusivo, snapshots antes/depois, uma invocação, log completo, recibo existente e
avaliação determinística. A autenticação usa MAC com chave DPAPI em raiz fora do
workspace, ACL atual usuário/SYSTEM e ledger FULL independente do candidato.
O modelo confia no usuário Windows, produtor revisado, SO e compilador pinado;
não cobre execução arbitrária sob o mesmo usuário ou comprometimento administrativo.

Uma compilação nativa EMA 5/20 com MetaEditor 6363 concluiu com zero erros/avisos,
código 1 e `review_required` preservados. Captura autenticada e política aceitas
somente para o piloto, fixando candidato/manifesto/recibo/EX5, hashes do produtor e
da política e run ID. A revisão manual permanece; produção genérica não foi habilitada.

O worker oficial foi chamado uma vez. O manifesto do piloto alocou 180 s para o
lote, iguais ao teto individual; 0,5 s de controle tornaram insuficiente o envelope
restante. Parada antes da reserva/despacho: zero backtests e zero tentativas.
Não houve retry, reset de ledger ou troca do manifesto vinculado. A validação de
planejamento agora rejeita lote sem folga antes de persistir o plano.

86 casos distintos passaram. O produtor/política foram qualificados no escopo da
compilação autenticada; a execução ponta a ponta da decisão automatizada ainda
não foi demonstrada por backtest. Recomenda-se **não declarar encerramento integral
da SF-O10** antes de avaliar uma readmissão auditada da compilação preservada,
com novo vínculo explicitamente autorizado e folga de controle, sem recompilar.
Não há reserva operativa ou processo dedicado ativo. Relatório:
[SF_O10_PRODUCER_PILOT.md](SF_O10_PRODUCER_PILOT.md).

### Backlog proposto para SF-O11 — não iniciada nem aprovada

O roadmap anterior não definia um escopo fechado da SF-O11. Os itens abaixo
registram a proposta solicitada para avaliação futura; não autorizam implementação
ou execução e não dispensam as pendências da SF-O10:

- Armazenamento imutável compartilhado por conteúdo, com contratos versionados.
- Deduplicação segura dos snapshots de compilador/dependências, sem reutilização
  indevida de EX5/logs ou redirecionamentos silenciosos no recibo 1.0.
- Ampliação gradual dos limites de candidatos/tarefas, com cotas e aceitação medidas.
- Renovação automatizada da evidência demo preservando identidade, TTL e guardas.
- Agrupamento eficiente por contexto e comparação com saída limitada, mantendo
  exclusões e ressalvas financeiras; evidências ainda ausentes permanecem dívida.

## SF-O10 — Canário final e encerramento técnico (02/12/2026)

Readmissão sucessora explicitamente autorizada pelo usuário e orçamento corrigido
compatível com os contratos existentes: uma tarefa, uma tentativa, 180 s individual,
300 s de lote e zero retries. EX5, recibo, captura e âncora do produtor foram reutilizados
sem recompilação. O novo ledger independente vincula o sucessor ao piloto bloqueado;
manifesto, vínculo e ledgers anteriores foram preservados byte a byte.

O canário `local_fc898f391cf48050e630c05ef19a2850` concluiu pelo worker e backend
oficiais em 15,562 s, com consumo único da decisão autenticada e saída normal 0.
Captura selada e atribuição ao ledger verificadas; 169 arquivos históricos/anteriores
permaneceram intactos. Nenhum processo dedicado ativo ou reserva operativa pendente.

11 operações, 22 ordens/negócios, líquido +USD 1,50, retorno 0,015%, PF 1,30,
DD máximo saldo/equity USD 2,98/4,70. Métricas coincidem com a referência anterior;
comparabilidade continua `conditional`, reconciliação `inconclusive` com 23 checks
coincidentes e 29 indisponíveis, sem divergências. Não se presume igualdade de
histórico/custos não comprovados ou robustez financeira.

62 testes pertinentes passaram, incluindo sete novos testes da readmissão.
Pelos critérios operacionais atendidos e pela autorização condicional do usuário,
**SF-O10 tecnicamente encerrada com ressalvas**, conforme
[sf_o10.closure.json](../config/tester/sf_o10.closure.json) e
[SF_O10_FINAL_CANARY.md](SF_O10_FINAL_CANARY.md). As dívidas financeiras e de escala
registradas acima permanecem não bloqueantes para este encerramento limitado.

Não há autorização genérica de produção nem mais backtests neste escopo.
SF-O11 não iniciada: seu backlog proposto acima depende de nova avaliação e
planejamento explícito antes de qualquer implementação ou execução.

## SF-O11.1 — Armazenamento inteligente (02/12/2026)

O usuário autorizou exclusivamente a Etapa 1 em `sf-o11-offline`, a partir de
`ab59d7290c7fdca8944582d564188ba1c2c1e513`. Esta atualização sucede o backlog
proposto acima, preservando o encerramento técnico e as ressalvas da SF-O10.

Implementado CAS SHA-256 local opt-in com objetos imutáveis pela API, staging e
rename, guarda do SO reutilizada, integridade, cotas e vínculos versionados por
candidato/compilação. Somente snapshots de compilador/dependências; nenhum
recibo 1.0, gate, produtor, ledger ou âncora histórica foi modificado. Não há
migração/exclusão ou deduplicação retroativa. Integração nativa permanece desativada.

Arquitetura, APIs, medição física para 32/100/1.000 candidatos sintéticos,
regressões, ressalvas de desempenho e critérios futuros estão em
[SF_O11_STORAGE.md](SF_O11_STORAGE.md). Economia de armazenamento sintética não
homologa execução massiva. Limites nativos e resultados financeiros permanecem
inalterados. SF-O11.2 é apenas proposta: índice incremental auditável e estudo
offline de novo contrato explícito, mediante avaliação e nova autorização.

## SF-O11.2 — Escala e eficiência operacional offline (02/12/2026)

SF-O11.1 aprovada pelo usuário no âmbito offline com ressalva de desempenho.
SF-O11.2 autorizada a partir de `9270b63`, na mesma branch `sf-o11-offline`.

Entregas: índice CAS incremental auditável com reconciliação e verificação dos
bytes utilizados; envelope versionado opt-in `sf-compilation-cas-2`, reutilizando
captura/validador/política existentes; tiers 32/100/1.000 apenas offline sobre o
controlador atual; orçamento de tentativas, controle e refresh demo com TTL 900 s;
agrupamento e comparação conservadora com saída limitada e hashes no ledger.
Nenhum recibo 1.0, produtor autenticado, gate, âncora ou ledger histórico foi alterado.

Medições 32/100/1.000 e testes estão em [SF_O11_2_SCALE.md](SF_O11_2_SCALE.md).
A economia física permanece; as varreduras quadráticas do CAS foram removidas
do fluxo estável Windows. Auditorias completas continuam na abertura/alteração.
Limites nativos, catálogo e contrato SF-O10 permanecem inalterados. Zero execução
nativa, MCPs ou subagentes; fixtures bloqueadas preservadas.

SF-O11.3 não iniciada: proposta de revisão independente, testes de interrupção e
energia/notificações, medições reais de tamanho/P95 e eventual canário mínimo,
somente com autorização específica, invocação fresca e gates atuais preservados.
SF-O12 não iniciada. Entrega aguarda avaliação.

## SF-O11.3A — Preparação da homologação integrada (02/12/2026)

SF-O11.2 aprovada no âmbito offline. Autorizada a revisão SF-O11.3A a partir de
`ac0f363`, sem execução nativa, subagentes, MCPs ou paralelismo de trabalhos.

Revisão separada, feita pelo mesmo agente, encontrou e corrigiu perda de sinal
de alterações externas na saída da guarda, replay/rebaixamento de estado no
diário, cota não aplicada em leitura após reconciliação e leitura excessiva de
metadado corrompido. Testes incluem interrupções de processos e da recuperação,
com preservação de estado ambíguo para revisão, sem desligamento físico.

Ponte autenticada offline usa produtor/política/verificadores e MAC/SQLite de
`PilotTrust` existentes, em nova namespace. Saídas de sucesso conservam fonte,
EX5, log, envelope/captura/attestation; snapshots persistem uma vez no CAS.
Falhas preservam a visão completa nova do produtor. Recibo 1.0 e todos os
ledgers/âncoras/guardas nativos históricos permanecem inalterados.

Medições usam snapshots históricos do tamanho real (compilador 70.224.264 bytes
e sete dependências), orçamento explícito de 900 s / 512 MiB e reserva livre
de 2 GiB, com mediana/P95 e N discriminados. Somente referências crescem até
1.000 candidatos; não são criadas milhares de cópias do compilador.

Relatório: [SF_O11_3A_REVIEW.md](SF_O11_3A_REVIEW.md).
SF-O11.3B é apenas [proposta condicionada](SF_O11_3B_PROPOSAL.md), com uma
compilação fresca, um candidato conhecido e um backtest sequencial oficial,
sob nova autorização. Namespace nativa e adaptador de gate exigem revisão
antes do canário; a ponte 3A recusa autoridade nativa. SF-O11.3B e SF-O12 não
iniciadas. Entrega aguarda avaliação.

Aceitação offline 3A: 121 testes distintos aprovados, 201 arquivos históricos
conferidos intactos. Ensaio representativo em 323,676 s; 1.000 candidatos/8.000
referências ocupam 78.120.576 bytes alocados, sem cópias persistentes adicionais
do compilador. Leitura do compilador com SHA: mediana/P95 57,03/57,86 ms (N=20);
reconciliação 15,711/16,047 s (N=5). Symlink nativo não pôde ser criado pelo usuário
Windows; rejeição coberta por mock, com junctions/hardlinks reais. Essa limitação,
ACL/DPAPI nativos, namespace nova e adaptador de gate permanecem critérios da
proposta futura; não se declara homologação nativa com base na preparação offline.

## SF-O11.3B — Autorizada; parada na preparação (02/12/2026)

SF-O11.3A aprovada offline. O usuário autorizou condicionalmente um canário com
compilação fresca e um backtest, candidato EMA 5/20 conhecido, gates oficiais,
orçamento 900 s e nova namespace protegida. Adaptador versionado implementado
sem alterar os arquivos dos verificadores históricos ou o registro de perfis.

126 testes passaram antes da entrada nativa. A preparação verificou ambiente,
ACL/DPAPI novos e 201 arquivos históricos, mas parou em 4,5 s por erro de caminho
do adaptador: pasta de especificações usada como pacote preparado, sem manifesto.
Zero compilações, renovações demo, backtests, reservas de compilação e autorizações
CAS emitidas. Namespace nova preservada, ledgers vazios, zero processos dedicados
ativos e nenhuma reserva operacional pendente. Não houve retry ou reset.

Correção realizada apenas offline: preparar e validar o pacote conhecido antes
de inicializar trust/chaves. 16 testes finais do adaptador passaram; 127 casos
distintos pertinentes no total. A operação nativa não foi repetida; marcador e
snapshot do preflight interrompido permanecem íntegros, e não há homologação nativa.

Relatório: [SF_O11_3B_EXECUTION.md](SF_O11_3B_EXECUTION.md). Uma retomada depende
de avaliação explícita do estado preservado e novo congelamento/aceitação, sem
contornar a namespace ou os ledgers. Não se propõe encerramento técnico da SF-O11,
pois os critérios nativos não foram demonstrados. SF-O12 não iniciada.


## SF-O11.3B.1 — Retomada controlada concluída (02/12/2026)

A parada anterior foi aceita e a sucessora finita foi expressamente autorizada.
Origem `192502f`; implementação `d252ee4`. Namespace predecessora integralmente
preservada: 82 arquivos iguais, zero reservas/consumos/compilações/backtests.
Os 201 arquivos históricos permanecem íntegros. Pacote novo materializado pelo
preparador oficial, preflight completo CAS antes da nova autoridade e 25 testes
pertinentes aprovados (nove de readmissão e dezesseis do adaptador).

Canário integrado concluído em 86,046 s de 900 s: uma compilação fresca
autenticada e um backtest pelo worker/executor oficiais, uma tentativa, sem retry.
Consumo único e fechamento duráveis; captura selada, demo renovada e CAS validado
após encerrar a visão temporária. Código original do compilador 1 preservado.
Oito objetos CAS mantidos, referências 8 → 16; incremento lógico real 8.087 bytes.
Pico conservador amostrado 213.367.808 bytes, abaixo de 512 MiB; CAS abaixo de
256 MiB. A medição complementar inclui captura/recibo externos omitidos pelo
rastreador original; não se afirma pico contínuo nem incremento físico exato.

Métricas observadas iguais à SF-O10, com comparação condicional e reconciliação
inconclusiva preservadas. Não há certificação financeira ou produção geral.
Propõe-se encerramento técnico da SF-O11 para avaliação do usuário, limitado
ao escopo demonstrado e às ressalvas documentadas. Zero processos dedicados e
reservas operacionais pendentes. SF-O12 não iniciada. Relatório e proposta:
[SF_O11_3B_1_EXECUTION.md](SF_O11_3B_1_EXECUTION.md).

## Encerramento formal SF-O11 ? 03/12/2026

Encerramento t?cnico limitado e corre??o residual do rastreador conclu?dos offline conforme [SF_O11_CLOSURE.md](SF_O11_CLOSURE.md). Ressalvas hist?ricas preservadas. SF-O12.1 autorizada em branch pr?pria; SF-O12.2 n?o iniciada.

## SF-O12.1 — Arquitetura da linguagem (03/12/2026)

Base formal SF-O11 `aee00db`; implementação opt-in `sf-expression-1` em `sf-o12-offline`. Auditoria, regras dimensionais, segurança, exemplos JSON e limitações em [SF_O12_1_LANGUAGE.md](SF_O12_1_LANGUAGE.md). Contratos g1, templates e integração nativa preservados. Avaliação exclusivamente offline; nenhuma equivalência MQL5 declarada. SF-O12.2 é proposta não iniciada e depende de avaliação. Ressalvas de homologação anteriores permanecem.

## SF-O12.2 — Contextos temporais offline (03/12/2026)

SF-O12.1 aprovada no âmbito offline; base `5d35b6b` na mesma branch `sf-o12-offline`. Implementados contrato opt-in `sf-expression-2`, registro `sf-indicators-1`, preços derivados, parâmetros inteiros de períodos/shifts e snapshots causais M1/M5/M15/H1 sobre dataset auditado existente. V1 e identidade histórica preservadas. Candle forming somente a partir de sub-barras já fechadas, com recusa quando falta reconstrução causal. Testes por prefixos, lacunas, sessões e adversariais; nenhuma equivalência MQL5 declarada. Arquitetura, exemplos JSON, capacidades e limitações em [SF_O12_2_CONTEXTS.md](SF_O12_2_CONTEXTS.md). SF-O12.3 é apenas proposta, não iniciada. Ressalvas de homologação anteriores permanecem. Entrega aguarda avaliação.

## Roadmap criativo revisado — SF-O12.3 (03/12/2026)

Esta sequência aprovada pelo responsável substitui os backlogs prospectivos anteriores, preservando todos os registros e ressalvas históricos. O planejamento não autoriza execução das etapas futuras.

| Etapa | Escopo vigente | Estado |
|---|---|---|
| SF-O12.1 | Linguagem matemática | Concluída e aprovada offline |
| SF-O12.2 | Indicadores e contextos temporais | Concluída e aprovada offline |
| SF-O12.3 | Gramática booleana e tipos | Entrega offline implementada; aguarda avaliação humana |
| SF-O12.4 | Séries históricas, calendário e sessões | Futura; não iniciada |
| SF-O12.5 | Indicadores extensíveis e compostos | Futura; não iniciada |
| SF-O12.6 | Condições temporais e estruturas de preço | Futura; não iniciada |
| SF-O12.7 | Memória, eventos e estados | Futura; não iniciada |
| SF-O12.8 | Ordens e execução | Futura; não iniciada |
| SF-O12.9 | Gerenciamento e risco | Futura; não iniciada |
| SF-O12.10 | Contrato completo de estratégia | Futura; não iniciada |
| SF-O12.11 | Geração MQL5 e homologação incremental | Futura; não iniciada |
| SF-O13 | Seleção, robustez e validação financeira | Futura; não iniciada |
| SF-O14 | Motor criativo, mutações, evolução e entrada de estratégias por linguagem natural | Futura; não iniciada |
| SF-O15 | Interface gráfica inspirada no EA Studio | Futura; não iniciada |

Diretrizes permanentes: gramática tipada e combinável para estratégias próprias, candles temporais convencionais, exclusão de Renko/boxes, independência de GeraSet/Uni.mql5, sem EAs exclusivos por setup e sem inventar fórmulas de indicadores personalizados. Resultados de terceiros não são homologação financeira. Preservar contratos, identidades, evidências e componentes existentes.

SF-O12.3 usa sf-expression-3/sf-types-1 sobre o registro sf-indicators-1 intacto. Validação semântica distingue preço absoluto/distância, booleanos/inteiros e unidades; avaliação estrita suspende por qualquer referência indisponível, inclusive em ramos não selecionados. V1/v2, g1 e templates preservados. Arquitetura, matriz de tipos, exemplos A–M, limites e recomendação fundamentada para SF-O12.4 em [SF_O12_3_LOGIC.md](SF_O12_3_LOGIC.md). Nenhuma etapa posterior iniciada; sem autorização nativa nova. Ressalvas de homologação mantidas.

## SF-O12.4 — Séries históricas, calendário e sessões (03/12/2026)

SF-O12.3 aprovada no âmbito offline; base `0442bb5`, branch sf-o12-offline. SF-O12.4 entregue offline para avaliação, com sf-expression-4, sf-calendar-1, consultas de períodos D1/W1/MN1/SESSION, Highest/Lowest sobre AST numérica, cobertura declarada e indisponibilidade tipada. Calendários sintéticos por instrumento/provedor, TZif pinado, pausas/feriados/reduzidas/overnight/DST; continuidade dos indicadores entre sessões válidas sem esconder candles ausentes. V1/v2/v3, sf-types-1, sf-indicators-1, g1 e evidências anteriores preservados. Arquitetura, casos A–V, limites e recomendação para SF-O12.5 em [SF_O12_4_HISTORY.md](SF_O12_4_HISTORY.md). Não há calendário real ou execução nativa homologados nesta etapa.

SF-O12.5 permanece futura e não iniciada: indicadores extensíveis/compostos deverão consumir fontes causais tipadas, com identidades e custo de dependências definidos antes de implementar encadeamento. Etapas SF-O12.6–SF-O15 continuam apenas planejadas; nenhuma autorização para iniciá-las decorre deste roadmap.

Ampliação explícita do planejamento SF-O14:

- Biblioteca de estratégias tradicionais parametrizáveis.
- Geração criativa.
- Geração híbrida a partir de estratégias tradicionais.
- Mutações e evolução.
- Entrada de estratégias por linguagem natural.

Estratégias tradicionais também poderão ser referências futuras de homologação, sem adotar resultados de terceiros como homologação financeira. Pesquisas complementares de setups, incluindo Stormer, continuam abertas. A varredura do manual não está declarada integralmente concluída. Nenhuma funcionalidade SF-O14 implementada. Renko/boxes continuam excluídos, sem EAs exclusivos por setup e sem dependência de GeraSet/Uni.mql5. Ressalvas históricas preservadas; entrega aguarda avaliação humana.

## SF-O12.5 — Subdivisão aprovada e entrega A (03/12/2026)

SF-O12.4 aprovada offline, base `ac1a789`. Subdivisão prospectiva aprovada; não constitui autorização para executar as etapas posteriores:

| Etapa | Escopo | Estado |
|---|---|---|
| SF-O12.5A | Arquitetura de composição | Entregue offline; aguarda avaliação humana |
| SF-O12.5B | Médias móveis e estatística | Futura; não iniciada |
| SF-O12.5C | Osciladores e tendência | Futura; não iniciada |
| SF-O12.5D | Volatilidade e canais | Futura; não iniciada |
| SF-O12.5E | Volume e indicadores associados | Futura; não iniciada |
| SF-O12.5F | Consolidação e extensibilidade | Futura; não iniciada |

Inventário **candidato**, sujeito à validação de fórmula/variante, tipos, dados, sementes, histórico e custo:

- Médias: SMA, EMA, WMA, SMMA, HMA, DEMA, TEMA e KAMA.
- Tendência: ADX, DI+, DI−, MACD, Parabolic SAR, HiLo, Supertrend, Ichimoku e Aroon.
- Osciladores: RSI, Estocástico, CCI, Momentum, ROC, Williams %R, TRIX, Awesome Oscillator e RVI.
- Volatilidade: ATR, True Range, desvio padrão, Bollinger, Bollinger %B, Bandwidth e volatilidade histórica.
- Canais: Donchian, Keltner, Envelopes e regressão linear.
- Volume: OBV, VWAP, MFI, Acumulação/Distribuição, Chaikin Money Flow, volume relativo, Force Index e volume médio.
- Estatística: regressão linear, inclinação, Z-Score, correlação, percentil, variância, soma acumulada, normalização e interpolação.

A lista não autoriza implementar todos os indicadores nem significa que suas fórmulas estejam homologadas. Em A, somente SMA/EMA/RSI/ATR/ADX/DI existentes demonstram arquitetura. sf-expression-5 e sf-indicators-2 acrescentam DAG explícito, tipos e buffers, requisitos de cadeia e cache local. Composição inicialmente no mesmo contexto; comparação multitimeframe preservada. Contratos 1–4, sf-types-1, sf-calendar-1, sf-indicators-1, g1, CAS e evidências preservados. Arquitetura, A–X, métricas e limites: [SF_O12_5A_COMPOSITION.md](SF_O12_5A_COMPOSITION.md). SF-O12.5B não iniciada.

SF-O12.6–SF-O15 continuam futuras conforme o roadmap anterior. Modalidades SF-O14, referências tradicionais futuras, pesquisas Stormer/manual abertas, exclusão de Renko/boxes e independência GeraSet/Uni.mql5 permanecem. Sem execução nativa ou autorização operacional adicional.

## SF-O12.5B — Médias e estatística (03/12/2026)

SF-O12.5A aprovada offline; base `2e8f78b` na branch sf-o12-offline. SF-O12.5B entregue offline para avaliação com sf-expression-6, sf-indicators-3 e extensão restrita sf-types-2. WMA/SMMA/HMA/DEMA/TEMA/KAMA, somas móvel/acumulada com origem, variância/desvio populacional/amostral, OLS/fitted/intercept/slope/R², Z-Score e quantil Type 7. Derivados expandidos no DAG e contabilizados; sem liberar soma genérica de preços. Versões anteriores, sementes originais SMA/EMA, calendário, g1, CAS e evidências preservados. Arquitetura, variantes, A–AF e limites em [SF_O12_5B_STATISTICS.md](SF_O12_5B_STATISTICS.md).

SF-O12.5C continua futura e não iniciada: osciladores/tendência dependerão de fórmulas, variantes, tipos, buffers, histórico e custo explicitamente validados. SF-O12.5D–F e demais etapas continuam apenas planejadas. Não há autorização nativa ou operacional nova. Pesquisas Stormer/manual abertas, modalidades SF-O14 e ressalvas anteriores permanecem.

## SF-O12.5C — Osciladores e tendência (03/12/2026)

SF-O12.5B aprovada pelo responsável no âmbito offline; base `a79c4eb` em sf-o12-offline. Extensão opt-in sf-expression-7/sf-indicators-4, mantendo sf-types-2 e todos os contratos anteriores. Dez famílias prioritárias implementadas: MACD, Estocástico, CCI, Momentum, ROC, Williams %R, TRIX, Awesome Oscillator, Relative Vigor Index e Aroon. ADX_GENERIC acrescenta períodos direcionais e do ADX independentes e métodos fechados, sem alterar ADX/DI legados. Registro com 32 componentes públicos; receitas expandidas, buffers, sementes, tipos, custo, evidências e limitações em [SF_O12_5C_OSCILLATORS.md](SF_O12_5C_OSCILLATORS.md). Entrega offline aguarda avaliação humana; SF-O12.5D–F continuam futuras.

### Setup 019 — matriz formal de capacidades

| ID | Etapa responsável | Cobertura verificada e trabalho restante |
|---|---|---|
| 019.1 | SF-O12.5C | Implementados parâmetros independentes em MACD, Estocástico e ADX_GENERIC. |
| 019.2 | SF-O12.5C | Métodos e períodos independentes nos estágios autorizados; conjunto fechado SMA/EMA/WMA/SMMA. |
| 019.3 | SF-O12.5C | ADX Factory 9/9,14/14,14/9,9/14; equivalência com ADX Profit pendente de especificação/referência confiável. Não equivale automaticamente a iADX/iADXWilder. |
| 019.4 | SF-O12.6 | Seleção por horários não consecutivos ainda não implementada. |
| 019.5 | SF-O12.6 | Seleção ordinal de candles da sessão ainda não implementada; seletores anteriores não bastam. |
| 019.6 | SF-O12.6/O12.8 | Horários relativos a abertura/encerramento; aproveitar fronteiras do calendário, sem confundir com operador já implementado. |
| 019.7 | SF-O12.6 | Delta genérico de AST; Momentum difference específico da C não cria operador temporal universal. |
| 019.8 | SF-O12.5B/O12.6 | SLOPE/OLS composto já coberto na B; verificar inclinação entre dois pontos e complementar na O12.6 sem duplicar OLS. |
| 019.9 | SF-O12.6 | Rising/Falling consecutivos pendentes. |
| 019.10 | SF-O12.5C/O12.6 | ROC composto implementado para tipos básicos; generalização temporal/papéis adicionais na O12.6. |
| 019.11 | SF-O12.6 | if_then_else numérico já existente; valores condicionais por horário exigem integração temporal futura. |
| 019.12 | SF-O12.7 | Valores condicionais por estado operacional pendentes. |
| 019.13 | SF-O12.9 | Stops e alvos condicionais pendentes. |

**SF-O12.10:** validar integração de todas as capacidades acima, parâmetros, históricos, causalidade, estados, indisponibilidade e custo. Nenhum EA exclusivo para Setup 019. Requisitos de etapas posteriores não foram antecipados.

Parabolic SAR e HiLo adiados para especificação de variantes/sementes/reversões na consolidação O12.5F. Supertrend depende de especificação de bandas, ATR e recorrência após O12.5D, com eventual consolidação O12.5F. Ichimoku depende de contrato que separe cálculo, disponibilidade e deslocamento gráfico (O12.6 e eventual consolidação O12.5F); não usar futuro. Nenhum desses adiados é contado como implementado/aprovado. Aprovação de C não inicia D automaticamente.

## SF-O12.5D — Volatilidade, bandas e canais (03/12/2026)

SF-O12.5C aprovada offline pelo responsável; base `46c4d79` em sf-o12-offline. Extensão opt-in sf-expression-8/sf-indicators-5, preservando sf-types-1/2 e todos os contratos anteriores. Implementados Bollinger, %B (escala scalar100, incluindo7/1), Bandwidth, Donchian com offset explícito, Keltner média/ATR independentes, Envelopes percentuais, True Range, canal OLS por resíduos e volatilidade histórica simple/log não anualizada. Registro final 41 componentes públicos e18 privados. Fórmulas, tipos, histórico, disponibilidade, causalidade, A–AJ e custos em [SF_O12_5D_VOLATILITY.md](SF_O12_5D_VOLATILITY.md).

Capacidades levantadas: Bollinger5/1, %B7/1, médias de %B e largura, ATR normalizado por sua média, Donchian20 excluindo referência, Keltner20/10/1,5, extremos históricos de bandas, distância/posição dentro de canais e comparação de larguras entre instantes/indicadores. Não representam cobertura integral de estratégias: ordens, estados, gerenciamento, cruzamentos e seleção temporal continuam pendentes. A matriz formal Setup019 acima permanece integralmente válida, com integração prevista na O12.10.

### Consolidação SF-O12.5F — pendências explícitas

- Revisar disponibilidade independente de buffers, propagação e planejamento sob demanda, preservando os joins v7; v8 introduz apenas encaminhamento privado de buffers com metadados próprios.
- Avaliar contrato de parâmetros categóricos exploráveis, sem callbacks ou nomes arbitrários.
- Avaliar limites para estratégias compostas e eventual especialização segura de extremos móveis; não elevar limites silenciosamente.
- Especificar Parabolic SAR e HiLo (sementes, igualdade, reversões e variantes).
- Supertrend permanece pendente: ATR/mediana/bandas agora disponíveis, mas regime inicial, bandas finais, ordem da recorrência e igualdade ainda exigem contrato explícito. Não registrado ou contado como aprovado em D.
- Ichimoku condicionado à separação entre cálculo, disponibilidade e deslocamento gráfico, coordenado com contrato temporal O12.6.
- Revisar fórmulas/variantes e consolidar registro, identidades, tipos, buffers, histórico e custos.

SF-O12.5E continua futura. Antes de volume/OBV/VWAP/MFI, definir fonte tick/real, proveniência, unidades e disponibilidade; não tratar dados sintéticos como homologação de volume real. Entrega D aguarda avaliação humana; nenhuma etapa posterior, operação nativa ou financeira é autorizada por este registro.

## SF-O12.5E — Fontes de volume e composição (03/12/2026)

SF-O12.5D aprovada offline pelo responsável; base `9203f7e` em sf-o12-offline. Extensão opt-in sf-volume-source-1/sf-volume-dataset-1, sf-types-3, sf-expression-9 e sf-indicators-6, preservando datasets/calendários/tipos/expressões anteriores. Fontes tick_count e traded_quantity com unidade/provedor/origem/cobertura/dataset explícitos, estados observados/ausentes/pendentes/inválidos/não suportados e sem fallback. Fixture sintética auditada, sem homologação real de mercado.

Implementados OBV com origem, VWAP candle session/origin/rolling, RVOL por janela, MFI, A/D, CMF, Force Index bruto/suavizado e Chaikin Oscillator. Composição demonstrada OBV>EMA50/SMA20, EMA9, Highest10, delta por referências, SLOPE10 e comparação dimensional, além de médias de volume, produtos/acumulados e proxies por ticks explicitamente identificados. Registro final49 públicos/26 privados. Fórmulas, tipos, A–AS, custos, limites e ressalvas: [SF_O12_5E_VOLUME.md](SF_O12_5E_VOLUME.md). Não representa cobertura integral de estratégias. **Matriz Setup019 preservada integralmente**, com validação integrada O12.10.

Pendências: RVOL por horário equivalente na O12.6; volume em formação na etapa temporal correspondente; homologação de fontes reais na etapa nativa apropriada; equivalência MQL5 na O12.11; agressão dependente de fonte comprovada e contrato próprio. Sem delta/CVD sintético, footprint, book, Times & Trades ou distribuição intrabar inventada. Publicação tardia/backfill não homologados pelo contrato sintético de fechamento nominal.

SF-O12.5F permanece futura: SAR, HiLo, Supertrend, Ichimoku condicionado ao contrato temporal; revisão de disponibilidade independente/planejamento sob demanda; categorias evolutivas; limites de estratégias compostas; revisão de fórmulas e consolidação do registro. Não antecipados. Entrega E aguarda avaliação humana; nenhuma implementação de F ou operação nativa/financeira é autorizada por este registro.

## SF-O12.5F — Subdivisão e entrega exclusiva F.1 (04/12/2026)

SF-O12.5E aprovada offline pelo responsável; base `e9bedae`, branch sf-o12-offline.

| Subetapa | Escopo | Estado |
|---|---|---|
| F.1 | Consolidação arquitetural | Implementada offline; aguarda avaliação humana |
| F.2 | Indicadores pendentes | Não iniciada; depende de autorização própria |
| F.3 | Validação integrada e encerramento | Não iniciada; depende de autorização própria |

Fachada opt-in sf-library-1/sf-buffer-demand-1 sobre expression-9/indicators-6/types-3,
inventário gerado de 49 públicos e 26 privados, planejamento por buffer, compartilhamento
através de encaminhamentos e categorias restritas a métodos/dispersion. Contratos anteriores,
matriz Setup019, g1, calendário, fontes/datasets de volume, CAS e evidências preservados.
Limites anteriores mantidos. Seis cenários de capacidade executam; E/H bloqueados na
admissão (33/39 nós expandidos, 21/27 kernels declarados), sem reduzir as especificações.
Recuperação de janelas, comparações explícitas entre proveniências e perfis ampliados são
diagnósticos/propostas, sem mudança automática de política. Nenhum SAR, HiLo, Supertrend,
Ichimoku ou operador da O12.6 implementado. Requisitos e bloqueios de F.2, medições e decisões:
[SF_O12_5F_1_ARCHITECTURE.md](SF_O12_5F_1_ARCHITECTURE.md).

Entrega limitada a F.1 para avaliação humana; F.2/F.3 e SF-O12.6 não iniciadas. Zero operação
nativa, subagentes, uso Rico/MT5 MCP, alteração GeraSet/Uni.mql5 ou merge.

## SF-O12.5F.2 — Indicadores recorrentes e referências dinâmicas (04/12/2026)

SF-O12.5F.1 aprovada offline; base `177a678d4aec576b33f17edaae2eae948d75d232`.
Entrega F.2 com SAR Factory, Supertrend/ATR legado, HiLo SMA de médias anteriores
(referência Sierra Chart e semente explícita) e componentes Ichimoku_RAW sem deslocamento.
Registro fechado sf-indicators-7: 53 públicos/30 privados. Adoção explícita da mesma
superfície canônica em sf-library-2/sf-buffer-demand-2, expression-10, mantendo sf-types-3.
Versões anteriores, identidades, dados/calendários, CAS e matriz Setup019 preservados.

Regimes booleanos são estado matemático local, sem posição/ordem/memória operacional.
Nenhuma equivalência MetaTrader/TradingView/Profit declarada. Ichimoku convencional
com alinhamento visual/temporal fica adiado à O12.6. HiLo permite somente SMA/lag1 nesta
variante, sem inferir fórmula proprietária. Fórmulas, sementes, igualdades, requisitos e
medições: [SF_O12_5F_2_RECURRENT.md](SF_O12_5F_2_RECURRENT.md).

F.3 não iniciada: limites de admissão versus execução, E/H da F.1, referências Ichimoku
(17>16 no cenário conjunto com extremo adicional), proveniências múltiplas, recuperação de
janelas finitas, especializações e manutenção/validação integrada permanecem propostas.
O12.6 mantém cruzamentos universais, Delta/Rising/Falling/ROC universal, sequências,
toques/rompimentos/retestes, pivôs/fractais e seleção temporal. Stops/trailing stops
operacionais encaminhados à O12.9. Nenhuma dessas funcionalidades foi antecipada.
Entrega F.2 para avaliação humana; sem iniciar F.3 automaticamente ou executar operações nativas.

## SF-O12.5F.3 — Validação integrada e proposta de encerramento offline (04/12/2026)

SF-O12.5F.2 aprovada offline; base `e1f9274f70d8eb0ec3533ad699d1759eca118147`.
Registro mantido em 53 públicos/30 privados, sem indicadores novos. Extensão opt-in da
fachada canônica sf-library-3/expression-11/types-4/buffer-demand-3: admissão integral
limitada antes da poda, orçamento efetivo após compartilhamento e proveniências múltiplas
explícitas em booleanos, mantendo avaliação estrita e proteção dimensional numérica.

Perfil legado preservado; perfil composition_offline explicitamente selecionado, sem
homologação automática de produção. E/H/Ichimoku originais disponíveis em 600 observações;
execução continua limitada por 2.000.000 unidades de trabalho e 100.000 entradas modeladas.
Limites estruturais e dois tetos efetivos seletivos documentados, sem aumentos proporcionais.
Séries maiores possuem resultados e bloqueios individualizados; não truncar origens de
recorrências para fazê-las caber. Memo de fingerprints AST é local por avaliação.

Recuperação genérica de janelas permanece adiada; consultas locais a extremos que já eram
recuperáveis conservam o comportamento anterior. Deque, estatística incremental, refatoração
ampla e perfis de produção ficam como propostas. O arquivo F.2 com texto corrompido foi
preservado por hash, com errata complementar UTF-8. Critérios, custos, cobertura e limitações:
[SF_O12_5F_3_CLOSURE.md](SF_O12_5F_3_CLOSURE.md).

Propõe-se encerramento offline limitado da biblioteca inicial para avaliação humana,
sem declarar homologação nativa ou prontidão de produção. Matriz Setup019 preservada.
SF-O12.6 não iniciada: cruzamentos/Delta/Rising/Falling/ROC universal/Slope temporal,
sequências booleanas, toques/rompimentos/retestes, pivôs/fractais, seleção por horário/posição
na sessão e deslocamentos causais Ichimoku continuam encaminhados aos contratos temporais.
Sem subagentes, Rico/MT5 MCP, execução nativa, merge, ordens, risco, motor criativo ou MQL5 novo.

## SF-O12.6A — Operadores temporais universais (04/12/2026)

F.3 aprovada offline; base `fa739f14e30f34eb913ad73db8aef177026f0854`.
A atualização abaixo é aditiva; os registros anteriores e o bloqueio formal do Setup019 permanecem válidos.

| Subetapa | Escopo | Estado |
|---|---|---|
| SF-O12.6A | Operadores temporais universais | Implementação offline para avaliação humana |
| SF-O12.6B | Sequências booleanas | Preparação documental; não implementada |
| SF-O12.6C | Estruturas de mercado | Não iniciada |
| SF-O12.6D | Interações com níveis | Não iniciada |
| SF-O12.6E | Seleção temporal e alinhamento | Não iniciada |
| SF-O12.6F | Validação integrada | Não iniciada |

Fachada opt-in sf-library-4/expression-12/types-5/buffer-demand-4 e sf-temporal-1.
CrossAbove/CrossBelow, Delta, ROC de caminho estritamente positivo, Rising/Falling,
SlopeEndpoints, Changed e AtOffset avaliam expressões inteiras em observações fechadas
esperadas. Registro de indicadores permanece 53 públicos/30 privados. Sem migração automática.

Complemento de cobertura Setup019, sem retirar seu bloqueio formal:

| Requisito | Cobertura após A | Pendência |
|---|---|---|
| Delta de preço/indicador/expressão | Disponível offline | Homologação nativa |
| Inclinação temporal por observação | SlopeEndpoints; distinta do OLS | Equivalências de plataforma |
| Crescimento/queda consecutiva numérica | Rising/Falling estritos | Sequências booleanas em B |
| Variação relativa | ROC com domínio positivo explícito | Variante assinada não implementada |
| Cruzamentos/alteração/deslocamento | Operadores genéricos causais | Seleção discreta por horário em E |
| Posição na sessão/horários relativos | Não coberta por A | E |
| Estado operacional/stops/targets/risco | Não cobertos | Etapas operacionais próprias |
| ADX Profit | Equivalência não demonstrada | Referência e homologação específicas |

Prioridade alta antes da homologação em escala: retenção seletiva/streaming com preservação
de estados e provas. A referência F.3 continua sendo 10/10 disponíveis em 600, 8/10 em
2.000 e 0/10 em 5.000 observações. A não eleva tetos nem trunca recorrências; seus custos
adicionais e bloqueios estão em [SF_O12_6A_TEMPORAL.md](SF_O12_6A_TEMPORAL.md).
Nenhuma implementação exclusiva para Setup019. B aguarda autorização após avaliação humana de A.

## SF-O12.6B — Sequências booleanas e persistência (04/12/2026)

SF-O12.6A aprovada offline; base `ef7abceb6d69df3b2e22bdeb54eb81b562761dc6`.
Entrega exclusiva B para avaliação humana, em extensão opt-in: sf-library-5,
sf-expression-13, sf-types-6, sf-buffer-demand-5, sf-library-snapshot-5,
sf-sequence-1 e sf-boolean-series-1. Contratos anteriores e registro de indicadores
53 públicos/30 privados preservados. C–F permanecem não iniciadas.

ConsecutiveTrue/AllTrue compartilham semântica e implementação; CountTrue conta
observações, AnyTrue verifica existência e BarsSince busca offsets inclusivos limitados.
Todas exigem disponibilidade integral da janela. Ausência de ocorrência em BarsSince
é indisponibilidade específica, sem sentinela numérica. Observações e provas são
compartilhadas localmente; janelas adjacentes usam atualização incremental equivalente.
As séries booleanas são consultas limitadas, sem liberação como fontes numéricas.

Complemento aditivo à matriz Setup019, preservando integralmente seu bloqueio formal:

| Capacidade | Cobertura em B | Pendência preservada |
|---|---|---|
| Bollinger %B abaixo de nível por três observações | ConsecutiveTrue com nível escalar tipado | Homologação específica |
| ADX crescente em sequência | ConsecutiveTrue(Rising(ADX,N),M) | Equivalência ADX Profit |
| Condições compostas persistentes | AllTrue/ConsecutiveTrue sobre AND/OR/NOT | Horários e estado operacional |
| Cruzamentos recentes | AnyTrue/BarsSince sobre CrossAbove/CrossBelow | Seleção temporal e execução |
| Quantidade de condições/ocorrências | CountTrue, com distinção condição/evento | Contrato completo de estratégia |

Não se declara qualquer setup completo. Ordens, candles em formação, horários, estados,
stops, targets e risco permanecem fora desta entrega. Nenhum EA exclusivo foi criado.

Retenção de provas: agregados referenciam observações completas compartilhadas e definições
resolvíveis, com verificação de integridade e replay causal usando o dataset fixado.
Não há descarte de evidências nem alteração dos snapshots antigos. O gargalo de A em
2.000 observações continua reproduzível e de prioridade alta; esta extensão limitada não
constitui solução geral para vários anos. Cotas de memória/trabalho/canonicalização mantidas.

Preparação de C apenas documental: estruturas deverão separar candle de origem, candle
de confirmação e instante de disponibilidade, sem revelar antes da confirmação o evento
estrutural futuro. Sequências poderão servir como condições de confirmação/persistência;
máximas/mínimas locais, pivôs e fractais não foram implementados. Detalhes, custos e
limitações: [SF_O12_6B_SEQUENCES.md](SF_O12_6B_SEQUENCES.md).
B encerra para avaliação humana. Não iniciar C automaticamente.

## SF-O12.6C — Estruturas de preço e referências causais (04/12/2026)

SF-O12.6B aprovada offline; base `742b1fa2d4c94e6f80c440f2b3795de679817c9f`.
Entrega exclusiva C para avaliação humana. Extensão opt-in sf-library-6/expression-14,
sf-types-7, buffer-demand-6, snapshot-6 e sf-structural-1, mantendo 53 indicadores
públicos/30 auxiliares privados e todos os contratos/evidências anteriores congelados.

Pivôs/fractais estritos geram eventos apenas na confirmação; NthConfirmedPivot consulta
valores confirmados em janela limitada, e a referência por origem distingue estrutura
ainda pendente. Linhas utilizam dois pontos confirmados e eixo de observações explícito.
Topos/fundos ascendentes/descendentes, suporte/resistência como referências matemáticas,
retrações e projeções reutilizam comparações, calendário, extremos e aritmética existentes.
Nenhum kernel duplicado de CrossAbove, Fractal 2/2, níveis ou projeções simples.

Complemento de cobertura aditivo, sem remover o bloqueio formal do Setup019:

| Capacidade | Cobertura em C | Pendência preservada |
|---|---|---|
| Máximas/mínimas locais e topos/fundos | Pivôs/fractais estritos confirmados | Homologação específica |
| Extremos históricos/sessão anterior | Componentes anteriores reutilizados | Seletores por horário e forming |
| Retrações 50%/75% e projeções de amplitude | Composições dimensionais explícitas | Uso operacional de stops/targets |
| Condições estruturais compostas | Comparações de ocorrências confirmadas, AND/OR e sequências | Estratégia completa, ordens, estado e risco |
| Níveis e linhas disponíveis | Referências causais com origem/confirmação distintas | Interações específicas em D |

Não se inventaram regras de estratégias originais, nem se criou EA exclusivo. A referência
matemática de suporte/resistência não promete reação do preço. A pendência de escala é
mantida em prioridade alta: C compartilha evidências locais, mas não resolve retenção geral
nem homologa históricos de vários anos. Não se ampliaram limites ou truncaram recorrências.

Preparação de D apenas documental: Touch, Breakout, Rejection, Retest e TouchCount devem
definir tolerância dimensional, direção, nível fixo/dinâmico, identidade e mudanças do nível,
contagem de interações distintas e conhecimento antes do candle versus confirmação no seu
fechamento. Esses operadores não foram implementados. O CrossAbove existente sobre nível
confirmado continua sendo comparação temporal genérica, sem antecipar mecanismos de D.
Detalhes: [SF_O12_6C_STRUCTURES.md](SF_O12_6C_STRUCTURES.md).
C encerra para avaliação humana. Não iniciar D automaticamente.

## SF-O12.6D — Interações causais com níveis e zonas (04/12/2026)

SF-O12.6C aprovada offline; base `580aeb7f43d36172dc8fba30122573d8ef25bd7d`.
Entrega exclusiva D para avaliação humana: sf-library-7/expression-15/types-8,
buffer-demand-7/snapshot-7 e sf-interaction-1. Catálogo de indicadores 53/30 e todos
os contratos/evidências anteriores preservados, sem migração automática.

Touch, Breakout, Rejection, Retest e contagem de episódios consomem níveis/zonas
com conhecimento comprovado até a abertura do candle analisado. O reteste congela
a zona no rompimento anterior. CountTrue(Touch,N) conta candles; touch_episodes
distingue episódios iniciados na janela dos que a intersectam. Zonas usam aritmética
existente, com vista causal para nível/limites. Não há reconstrução de trajetória intrabar.

Complemento aditivo de cobertura, preservando integralmente a matriz/bloqueio Setup019:

| Capacidade | Cobertura D | Pendência preservada |
|---|---|---|
| Rompimento de máxima/mínima anterior | Dois fechamentos versus mesma zona previamente conhecida | Validade financeira/execução |
| Toque em retração e aproximação de médias | Touch geométrico e distância matemática, distintos | Horários e forming |
| Rejeição de bandas e reteste de nível | Geometria OHLC explícita; zona congelada no evento | Trajetória/negócios efetivos |
| Contagem de contatos | Candles e episódios separados; identidade explícita | Rearmes avançados |
| Interações com filtros | Tendência, amplitude/corpo, volume e sequências existentes | Estratégia completa, ordens, estado e risco |

Nenhum EA exclusivo ou regra ausente de estratégia foi inventado. Interações de OHLC
não representam ordens executadas, tick replay ou validade financeira comprovada.

**SF-O12.6F — avaliação específica de escalabilidade obrigatória antes do encerramento
da O12.6:** diagnosticar retenção de vetores/provas, bytes canonicalizados, consultas,
referências congeladas e picos modelados, confrontando os bloqueios F.3/A e o impacto
incremental de B–D. Propor encaminhamento fundamentado e separar capacidade offline de
homologação em escala. Prioridade alta. Este registro não autoriza ampliar cotas,
truncar recorrências, descartar provas ou iniciar refatoração geral automaticamente.

Preparação de E apenas documental: seleção de candles por horário, primeira/última
observação e ordinal da sessão, horários não consecutivos/relativos, referências de
períodos e alinhamento causal Ichimoku devem fornecer origem e disponibilidade explícitas
às interações. Encaminhamentos do Setup019 permanecem. Essas ferramentas não foram
implementadas. Detalhes: [SF_O12_6D_INTERACTIONS.md](SF_O12_6D_INTERACTIONS.md).
D encerra para avaliação humana. Não iniciar E automaticamente.


## SF-O12.6E — Seleção temporal e alinhamento causal (04/12/2026)

SF-O12.6D aprovada offline; base `fe26305c5f3e55ab1ff112029816630c318e8ddb`.
Extensão opt-in sf-library-8/expression-16/types-9/buffer-demand-8/snapshot-8 e
sf-session-selection-1. sf-types-9 acrescenta duração explícita em segundos; os
contratos anteriores e os 53 indicadores públicos/30 privados permanecem congelados.
Autorização integral recuperável em [SF_O12_6E_AUTHORIZATION.md](SF_O12_6E_AUTHORIZATION.md).

select_at seleciona abertura civil exata ou ordinal esperado, sessão/segmento explícitos,
último previsto e último fechado. time_gate/session_gate fornecem eventos discretos no
fechamento nativo com base na abertura; session_metric separa cronologia, negociação
prevista e contagem. same_time_volume usa todas as sessões previstas anteriores e
fonte explícita, sem incluir o atual na média. Faixas de abertura, referências de
períodos e Ichimoku alinhado são composições dos componentes aprovados.

Complemento aditivo de cobertura Setup019; o bloco formal e seu bloqueio permanecem íntegros:

| Capacidade | Cobertura após E | Pendência preservada |
|---|---|---|
| Horários não consecutivos e ordinais | select_at e time_gate, calendário esperado | Homologação nativa |
| Horários relativos a abertura/fechamento | Segundos cronológicos/de negociação e observações explícitas | Calendário previsto não certifica realização de mercado |
| Thresholds e parâmetros por horário | if_then_else estrito, preservando unidades | Sem períodos recursivos dinâmicos |
| ADX e médias de períodos independentes | Nós previamente declarados e saídas selecionadas | ADX Profit sem equivalência demonstrada |
| Delta, SlopeEndpoints, Rising/Falling e ROC | Ferramentas A preservadas e combináveis com filtros E | Fórmulas/contextos próprios, sem ignorar candles intermediários |
| Faixas de abertura e interações | Extremos/seleções + D na abertura analisada | Sem reconstrução intrabar |
| Volume comparável e nuvem Ichimoku | Fonte registrada e alinhamento por AtOffset | Sem equivalência integral de plataforma |
| Forming adicional, memória operacional, ordens/stops/targets/risco | Não cobertos | Etapas operacionais próprias; setup permanece incompleto |

Provas resolvíveis, integridade e replay causal; nenhuma migração automática ou novo
kernel técnico. Custos em 600/2.000: 12/12 disponíveis em 600; em 2.000, oito disponíveis,
três ainda não fechados no horário requerido e Ichimoku bloqueado pelo teto de memória.
Não se alteraram consultas para forçar disponibilidade. F.3 em 5.000 e o gargalo A de
1 MiB após 1.211 provas permanecem prioridade alta, sem repetição desses diagnósticos.

Preparação documental A–E e avaliação de escala propostas para SF-O12.6F: vetores,
estados recursivos, provas, canonicalização, compartilhamento e planejamento de demanda.
Sem refatoração geral, truncamento ou ampliação de cotas. F não iniciada nem autorizada.
Critérios, exemplos, inventário e evidências: [SF_O12_6E_SELECTIONS.md](SF_O12_6E_SELECTIONS.md).
E encerra para avaliação humana, sem MT5/Rico, execução nativa, subagentes, merge,
MQL5 novo, CAS/templates ou alteração de GeraSet/Uni.mql5.


## SF-O12.6F — Integração e diagnóstico de escala (04/12/2026)

SF-O12.6E aprovada tecnicamente offline; base `3f662dc`. Autorização integral em
[SF_O12_6F_AUTHORIZATION.md](SF_O12_6F_AUTHORIZATION.md). Catálogo 53 públicos/30
privados, contratos A–E, fórmulas, identidades, calendários, CAS e templates preservados.
Inventário gerado dos registros e catálogos executáveis, com tipos/dependências dos
grafos compilados; nenhuma ferramenta ou kernel técnico novo.

Os 28 casos integrados foram executados pela fachada v8, com oráculos explícitos,
integridade e replay. Incluem unidades e referências matemáticas, volume/OBV, médias,
sequências, confirmação estrutural H1 e interação M5, horários, períodos e Ichimoku.
False não é Missing; causalidade é verificada antes/depois da disponibilidade e com
futuro válido. A matriz formal Setup019 continua no prefixo original; este registro
somente consolida sua cobertura. O12.7/O12.8/O12.9, homologação nativa e esclarecimento
de fórmulas proprietárias continuam pendentes; nenhum setup completo ou EA exclusivo.

Reproduções seletivas: F.3 A/Ichimoku bloqueados em 5.000; A bloqueado em 1 MiB após
1.211 provas; Ichimoku E em 2.000 tenta 101.966 entradas, incluindo reserva temporária
27.958, sem nenhum pass de kernel concluído. Os demais dez diagnósticos históricos
não foram repetidos indiscriminadamente. Custos separam memória modelada, RSS amostrado,
provas, vetores, contexto, kernels e tempos inclusivos. Nenhuma cota foi ampliada.

Protótipos numéricos isolados em tests: SMA/EMA, extremos móveis, contagens e registros
compartilhados. Vetores comuns coincidem; contraexemplo SMA por cancelamento e diferença
float demonstram que velocidade não comprova equivalência. Checkpoints exigem prefixo
resolvível; nenhum protótipo foi integrado ao runtime. Medições numéricas até 100.000
excluem dados/calendário/provas canônicos. Em 10.000+ canônicos, limites inferiores de
fontes já impedem a execução; diagnóstico estático separado de medição efetiva.

Experimentos estruturais com 1/10/32/100 candidatos mostram potencial de compartilhamento;
1.000 é somente projeção estática, sem lote executado ou alegação de capacidade real.
Sem cache global nem compartilhamento de estado operacional.

**Recomendação de continuidade: opção 2 — subetapa específica de escalabilidade antes
da O12.7**, com autorização humana separada e marcos de demanda/retenção, provas
resolvíveis, precisão, checkpoint e rollback. Alternativas e consequências em
[SF_O12_6F_ARCHITECTURE_OPTIONS.md](SF_O12_6F_ARCHITECTURE_OPTIONS.md).
Preparação operacional e viabilidade MQL5 são documentais; não se implementaram
memória de negociação, ordens, risco, geração/compilação MQL5 ou refatoração geral.

Única correção localizada: o teste da fronteira E verifica a ausência do relatório F
no commit aprovado da E, preservando ID e critério histórico. Nenhum runtime alterado.
Regressão e critérios A–AR: [SF_O12_6F_INTEGRATION.md](SF_O12_6F_INTEGRATION.md).
F encerra para avaliação humana. O12.7 e qualquer refatoração/subetapa recomendada
permanecem não iniciadas. Zero subagentes, MT5/Rico, execução nativa, merge ou migração.


## Aprovação SF-O12.6F e proposta SF-O12.6G (04/12/2026)

O responsável aprovou tecnicamente a F offline com base no commit `e61509d`:
**28 casos integrados e 1.085 testes distintos aprovados**. Aprovação registrada em
[SF_O12_6F_APPROVAL.md](SF_O12_6F_APPROVAL.md). Os 201 históricos, contratos, fórmulas,
catálogo 53/30, CAS/templates e evidências permanecem preservados. A aprovação não
resolve os gargalos de escalabilidade nem representa homologação de produção.

Acrescenta-se a proposta **SF-O12.6G — Escalabilidade**, anterior à O12.7:

| Subetapa proposta | Escopo | Dependência preliminar | Estado |
|---|---|---|---|
| G.1 | Retenção, demanda e orçamento de memória | Diagnóstico F, planos/aliases e vidas úteis | Proposta; não iniciada |
| G.2 | Segmentação e compartilhamento de provas | G.1 avaliada; identidades e replay resolvível | Proposta; não iniciada |
| G.3 | Processamento incremental e equivalência matemática | G.1 e política de prova/checkpoint G.2 | Proposta; não iniciada |
| G.4 | Validação offline progressiva de escala | Entregas autorizadas e avaliadas G.1–G.3 | Proposta; não iniciada |

Dependências, critérios preliminares e riscos constam em
[SF_O12_6G_PROPOSAL.md](SF_O12_6G_PROPOSAL.md). O runtime integral aprovado permanece
oráculo de equivalência e rollback. Manter fórmulas, precisão, disponibilidade, provas
e orçamentos; não truncar recorrências, descartar evidências ou ampliar cotas.
Continuam pendentes canonicalização A/1.211 provas, memória Ichimoku/2.000 e bloqueios
F.3/5.000. Protótipos numéricos não demonstram capacidade canônica nem equivalência geral.

O consumidor operacional futuro deverá deduplicar eventos multitimeframe por
query/anchor ou event_identity. Reconsultar um valor booleano conhecido não cria novo
evento; esse consumo operacional ainda não foi implementado.

Próxima autorização necessária: G.1 com escopo e critérios finais explícitos; sem avanço
automático para G.2–G.4 ou O12.7. A entrega atual autoriza apenas encerramento documental,
verificações pertinentes de integridade, commit e push. Nenhuma G ou O12.7 iniciada;
nenhum runtime, fórmula ou orçamento modificado, suíte integral repetida, compilação,
backtest, subagente ou merge. Retomada preparada para 05/12/2026 em
[SF_O12_RETOMADA_2026_12_05.md](SF_O12_RETOMADA_2026_12_05.md).
Encerrar os trabalhos de 04/12 após esta publicação documental e aguardar nova instrução.


## SF-O12.6G.1 ? Reten??o experimental por demanda (05/12/2026)

G.1 autorizada integralmente em [SF_O12_6G1_AUTHORIZATION.md](SF_O12_6G1_AUTHORIZATION.md).
Contrato opt-in `sf-retention-1` implementado isoladamente, com runtime integral v8 como
or?culo/rollback, kernels, f?rmulas e cotas preservados. Grafo de consumidores, liveness,
pins hist?ricos e reserva/libera??o de vetores por propriet?rio. Provas completas retidas.

Relat?rio, matriz e medi??es: [SF_O12_6G1_REPORT.md](SF_O12_6G1_REPORT.md),
[arquitetura](SF_O12_6G1_ARCHITECTURE.md), [custos](SF_O12_6G1_COST.json) e
[valida??o](SF_O12_6G1_VALIDATION.json). Ichimoku/2.000 admitido experimentalmente com
scratch congelado; equival?ncia integral observ?vel nos tamanhos admitidos pelo integral,
replay experimental para a execu??o que o integral bloqueia. Bloqueios de 5.000 e
canonicaliza??o A/1.211 provas permanecem; cat?logo 53/30 e 201 hist?ricos preservados.

G.1 entregue para avalia??o humana, sem homologa??o de produ??o ou avan?o autom?tico.
G.2/G.3/G.4 e O12.7 permanecem n?o iniciadas e dependem de autoriza??o pr?pria.

## SF-O12.6G.2 — Organização experimental de evidências (05/12/2026)

G.1 aprovada exclusivamente como opção experimental offline. A autorização integral
da G.2 está em [SF_O12_6G2_AUTHORIZATION.md](SF_O12_6G2_AUTHORIZATION.md).
Contrato opt-in `sf-evidence-segments-1`: registros imutáveis tipados, metadados
compartilhados, DAG de referências, segmentos limitados, verificação e replay.
Integral e G.1 permanecem independentes e inalterados; CAS preservado.

Os 28 casos comparáveis coincidiram semanticamente com ambas as referências.
Há redução observada de bytes/retorno quente, com sobrecarga de tempo e pico Python.
A/2.000 produz as 2.000 provas dentro da cota canônica compartilhada, mas bloqueia
depois por memória antes do kernel SMA. Ichimoku/2.000 bloqueia no empacotamento G.2;
G.1 continua disponível. Em 5.000, os cenários medidos continuam bloqueados.
Não se declara equivalência final de cenários que não concluem.

Relatório e evidências: [SF_O12_6G2_REPORT.md](SF_O12_6G2_REPORT.md),
[arquitetura](SF_O12_6G2_ARCHITECTURE.md), [matriz/custos](SF_O12_6G2_COST.json),
[validação](SF_O12_6G2_VALIDATION.json). A corrupção documental da G.1 foi confirmada;
a [errata UTF-8](SF_O12_6G1_ERRATA_UTF8.md) preserva os originais e seus hashes.

G.2 entregue para avaliação humana com limitações explícitas. Catálogo 53/30 e
201 históricos preservados. G.3, G.4 e O12.7 permanecem não iniciadas; não há avanço
automático ou dependência necessária da G.3 demonstrada pelos bloqueios restantes.

## SF-O12.6G.2.1 — Fluxo progressivo de evidências (05/12/2026)

G.2 aprovada experimentalmente em integridade/equivalência comparável/compactação,
com ressalvas de desempenho e escala. Autorização integral da intervenção localizada:
[SF_O12_6G21_AUTHORIZATION.md](SF_O12_6G21_AUTHORIZATION.md).

Contrato opt-in `sf-evidence-stream-1`, reutilizando a G.2, com selagem progressiva,
liberação de payloads, reutilização de identificações, índices numéricos compactos,
buffers limitados e resolução sob demanda. Integral, G.1, G.2 e CAS preservados.
Nenhum processamento incremental de indicador, fórmula nova ou estado operacional.

Ichimoku/2.000 foi admitido e comparado exatamente com G.1; A/2.000 também concluiu,
com oráculo matemático e replay, sem inventar comparação com referências bloqueadas.
Os 28 casos integrados coincidiram com integral/G.1/G.2. Picos Python em 600 foram
reduzidos; identificação redundante e armazenamento também caíram. Custos de leitura,
verificação e replay são maiores e permanecem explícitos. Cotas foram preservadas.

Relatório: [SF_O12_6G21_REPORT.md](SF_O12_6G21_REPORT.md),
[arquitetura](SF_O12_6G21_ARCHITECTURE.md), [matriz/medições](SF_O12_6G21_COST.json)
e [validação](SF_O12_6G21_VALIDATION.json). O limite inferior de SMA/5.000 ainda excede
100.000 entradas; não houve ensaio de 5.000 sem admissibilidade demonstrada.

Recomendação: opção 1, avançar para G.3 após avaliação humana e autorização própria.
G.3, G.4 e O12.7 continuam não iniciadas. Margens estreitas e limites de evidências
em tamanhos maiores exigem futura validação progressiva, sem promessa de homologação.

## SF-O12.6G.3 — estados matemáticos selecionados (2026-12-05)

G.3 implementada experimentalmente offline sobre 6e76f21, em caminho opt-in novo.
SMA/EMA/SMMA/SUM/CUMSUM/signed-volume usam estados limitados; Donchian/midpoint
privados são pointwise. Checkpoints possuem prefixos resolvíveis e restauração
por reexecução auditada. Operadores extremos/booleanos têm estados autônomos
testados; seus despachos no grafo permanecem congelados. Fallback integral,
ATR legado, histórico de saídas e cotas continuam preservados.

Há redução demonstrada de scratch, com custo adicional de feeds/checkpoints e
sem ganho geral de velocidade. A sonda dirigida SMA/5.000 foi admitida após
justificativa técnica; não representa homologação ampla de escala. Consultar
[relatório G.3](SF_O12_6G3_REPORT.md), [arquitetura](SF_O12_6G3_ARCHITECTURE.md),
[inventário](SF_O12_6G3_INVENTORY.json), [custos](SF_O12_6G3_COST.json) e
[validação](SF_O12_6G3_VALIDATION.json). Aguardar avaliação humana; G.4 e O12.7
não iniciadas, exigindo autorização própria.

## SF-O12.6G.4 — homologação delimitada e proposta de encerramento (2026-12-05)

G.4 autorizada sobre `19e7314`: consolidação dos cinco runtimes, matriz progressiva,
repetições instrumentadas e não instrumentadas, equivalência, integridade e regressão.
Consultar [relatório](SF_O12_6G4_REPORT.md), [capacidade](SF_O12_6G4_CAPACITY.json),
[inventário](SF_O12_6G4_RUNTIMES.md), [gargalos](SF_O12_6G4_BOTTLENECKS.md) e
[validação](SF_O12_6G4_VALIDATION.json). Escopo sintético offline e por cenário;
aprovação e encerramento formal da O12.6 dependem de avaliação humana.

Necessidades futuras de escalabilidade: retenção quente delimitada de dados/calendário
com backing histórico verificável; custos cumulativos de evidências e registros;
auditoria de checkpoints; margens de cadeias/fallback; resolução e replay. Para
10.000/50.000/100.000 M5 densos sobre base M1, o limite inferior dos índices já excede
a cota atual. Não houve execução desses tamanhos nem homologação universal.

Múltiplos candidatos, compartilhamento de indicadores, reutilização de estados entre
avaliações, scheduler e paralelismo exigem proposta própria, identidades matemáticas
completas, invalidação por revisão, quotas agregadas e isolamento operacional.
Não implementados. Não ampliar cotas ou truncar histórico como atalho de aprovação.

A [preparação O12.7](SF_O12_6G4_O12_7_PREPARATION.md) é exclusivamente documental:
memória/identidade de eventos multitimeframe, candle de sinal, transições determinísticas,
persistência/restauração e separação de estado matemático/operacional. A futura etapa
exige autorização própria, fixtures limitadas auditáveis e orçamento de estado
operacional explicitado. O12.7 não iniciada. Aguardar avaliação humana da G.4.

## Encerramento formal aprovado — SF-O12.6 (05/12/2026)

Por aprovação expressa do responsável, SF-O12.6 está formalmente encerrada com
ressalvas de capacidade, sobre `bc1837a`, branch `sf-o12-offline`. Estão aprovadas
O12.6A (temporais), B (sequências), C (estruturas), D (interações), E (seletores),
F (integração), G.1 (retenção), G.2 (segmentação), G.2.1 (fluxo progressivo),
G.3 (incremental selecionado) e G.4 (homologação progressiva delimitada).
Esta decisão supera as pendências de avaliação humana dos registros anteriores,
que permanecem históricos e inalterados. Registro: [encerramento](SF_O12_6_CLOSURE.md).

Base aprovada: 1.335 testes distintos, 201 históricos, catálogo 53/30 e runtimes
preservados. Encerramento exclusivamente documental, sem nova suíte ou benchmark.
14 famílias representativas concluídas em 600/2.000; seis cenários concluídos e oito
bloqueados em 5.000. Não há homologação em 10.000/50.000/100.000, ganho geral de
velocidade demonstrado ou equivalência MQL5 homologada nesta etapa.

Permanecem abertos os limites de escala, processamento incremental restrito aos
componentes selecionados e custos de checkpoints, auditoria, armazenamento e replay.
Compartilhamento entre candidatos, scheduler, reutilização entre avaliações e
processamento paralelo continuam requisitos futuros não implementados.

O12.7 não iniciada nem autorizada. A [retomada de 06/12](SF_O12_RETOMADA_2026_12_06.md)
propõe A — identidade/consumo único e deduplicação multitimeframe; B — candle de sinal
e estados operacionais; C — transições determinísticas; D — persistência/restauração
e integração. Cada subetapa exige autorização própria, contratos delimitados, orçamento
combinado e separação entre estado matemático e operacional. Sem agendamento automático.
Encerrar os trabalhos de 05/12 após commit/push e Git limpo.

## Encerramento formal aprovado — SF-O12.7 (06/12/2026)

Por avaliação humana expressa, SF-O12.7 está **formalmente encerrada no escopo
experimental offline**, sobre a base técnica `2842c7c`, branch `sf-o12-offline`.
Aprovadas O12.7A, regularização histórica da A, B, C e D. A decisão supera as
pendências de aprovação das entregas anteriores, preservadas como registros
históricos. [Registro formal, commits e evolução dos testes](SF_O12_7_CLOSURE.md).

Base aprovada: 1.502 testes distintos, zero falhas/erros/skips; 201 históricos e
catálogo 53/30 preservados. Este fechamento executa somente verificações documentais
e testes de integridade diretamente afetados, sem nova suíte completa ou benchmarks.
[Registro de integridade](SF_O12_7_CLOSURE_INTEGRITY.json).

Ressalvas vigentes: persistência experimental local/opt-in em SQLite; runtime
matemático integral como referência; PETR4 único ativo de admissão real; multiativo
não homologado; sem adaptador operacional geral experimental; uma transição por
decisão e um produtor por predicado matemático; sem autenticação da origem de
mercado, execução financeira ou garantia financeira exatamente uma vez.
Durabilidade demonstrada para interrupção de processo, não corte de energia,
dependente de flush SQLite/OS/disco e âncora externa confiável contra rollback
coordenado. Restore depende de replay semântico integral; custos de integridade,
memória, armazenamento e replay crescem cumulativamente; não há checkpoint
operacional semântico incremental. Limitações de escala O12.6 preservadas.
Não se homologa produção.

O [rastreador corrente](research/DEVELOPMENT_TRACKER.md) registra a atualização;
RESEARCH_STATUS.md permanece histórico, no hash exato regularizado em A.
Não se cria permissão genérica para futuras alterações documentais.

**O12.8 não iniciada e não autorizada.** A [proposta de subdivisão A–H](SF_O12_8_SUBSTAGES_PROPOSAL.md)
abrange contratos de intenção/unidades, ciclo de ordem, simulação de mercado,
Stop/Limit e eventual Stop Limit, validade/alterações, identidade durável,
reconciliação netting/hedging e integração offline com interfaces futuras O12.9.
São propostas documentais, sem ordens/posições, simulador ou adaptador implementados.
Cada subetapa depende de autorização específica; homologação nativa tem gate próprio.
[Retomada para a próxima autorização](SF_O12_RETOMADA_AFTER_O12_7.md).
Encerrar esta entrega após commit/push e Git limpo, aguardando avaliação humana.

## Entrega técnica SF-O12.8A — 07/12/2026

Autorizada a subdivisão A–H e exclusivamente a implementação A, conforme
[autorização integral](SF_O12_8A_AUTHORIZATION.md). A entregue experimentalmente
offline para avaliação humana: intenções imutáveis opt-in, unidades/metadados,
normalização explícita, identidade/idempotência volátil e integração causal A/B/C.
[Relatório e limitações](SF_O12_8A_REPORT.md), [validação](SF_O12_8A_VALIDATION.json)
e [retomada corrente](SF_O12_RETOMADA_AFTER_O12_8A.md). Não declara aprovação humana.
O12.8B–H e O12.9 não iniciadas. Sem envio, execução, posição ou risco; todas as
ressalvas e cotas anteriores preservadas. Registros acima permanecem históricos.

## Aprovação A e entrega técnica SF-O12.8B — 07/12/2026

[O12.8A aprovada tecnicamente offline](SF_O12_8A_APPROVAL.md), base `37d4cc8`.
Autorizada somente a B pela [autorização integral](SF_O12_8B_AUTHORIZATION.md).
B entregue para avaliação humana: ciclo de ordens opt-in, eventos sintéticos
verificáveis, fills declarados/quantidades/PMP, idempotência, quarentena e replay.
[Relatório e limitações](SF_O12_8B_REPORT.md), [validação](SF_O12_8B_VALIDATION.json),
[retomada corrente](SF_O12_RETOMADA_AFTER_O12_8B.md). Sem aprovação automática da B.
C–H e O12.9 não iniciadas; não há simulador, transporte, execução real, posição,
risco ou persistência de ordens. Contratos, runtimes, históricos e cotas preservados.

## Aprovação B e entrega técnica SF-O12.8C — 07/12/2026

[B aprovada tecnicamente experimentalmente offline](SF_O12_8B_APPROVAL.md), base
`16a2743`; somente C autorizada na [autorização integral](SF_O12_8C_AUTHORIZATION.md).
C entregue para avaliação humana: modelo opt-in Market/FOK/IOC, Bid/Ask sintéticos,
slippage explícito, liquidez compartilhada, projeção B, atomicidade e replay.
[Relatório/limitações](SF_O12_8C_REPORT.md), [validação](SF_O12_8C_VALIDATION.json),
[retomada corrente](SF_O12_RETOMADA_AFTER_O12_8C.md). RETURN/OHLC adiados; lote pequeno
com duas IOC pode bloquear por memória, sem ampliar cotas. D–H e O12.9 não iniciadas.
Sem execução real, gatilhos pendentes, posições, risco ou persistência de ordens.

## Aprovação C e entrega parcial SF-O12.8D — 07/12/2026

[C aprovada experimentalmente offline](SF_O12_8C_APPROVAL.md), base `6d483e6`,
com distinção de 1.696 consolidados antes/316 direcionados após ajuste de identidade.
D autorizada exclusivamente no [documento integral](SF_O12_8D_AUTHORIZATION.md).
Modelo opt-in de Stop/Limit/Stop Limit, ativação distinta de fill, Bid/Ask,
limites de preço, liquidez, identidade/contexto e replay com ciclo B preservado.
[Relatório](SF_O12_8D_REPORT.md), [contrato](SF_O12_8D_CONTRACT.md),
[validação](SF_O12_8D_VALIDATION.json), [retomada](SF_O12_RETOMADA_AFTER_O12_8D.md).
**D parcial, aguardando avaliação humana:** concorrência de duas IOC e Market/Stop
bloqueia por capacidade, sem efeitos parciais. [Diagnóstico/proposta não executada](SF_O12_8D_CAPACITY.md).
Cotas, históricos, catálogo 53/30 e runtimes preservados. Nenhuma correção do gargalo,
E–H ou O12.9 iniciada; sem execução real, posições/risco/persistência de ordens.


## Entrega SF-O12.8D.1 - 07/12/2026

Correcao localizada autorizada sobre `5f1b334`: nova ponte opt-in incremental,
sem alterar A/B/C/D historicas. Recuperados dois IOC Market, dois Limit IOC e
Market/Buy Stop abaixo das cotas, com B como autoridade das transicoes,
equivalencia individual, integridade, atomicidade e replay. Fontes compartilhaveis
sao verificadas e cobradas com referencias/indices/candidatos/scratch.
[Relatorio e ressalvas](SF_O12_8D1_REPORT.md), [contrato](SF_O12_8D1_CONTRACT.md),
[validacao](SF_O12_8D1_VALIDATION.json). D permanece sem aprovacao humana integral;
margens de bytes estreitas, sem extrapolacao de escala. E-H/O12.9 nao iniciadas.


## SF-O12.8E ? gate de capacidade (07/12/2026)

D/D.1 aprovadas tecnicamente no escopo experimental offline, com ressalvas de
capacidade, equival?ncia e escopo; [registro](SF_O12_8D_APPROVAL.md).
E autorizada e iniciada apenas em diagn?stico: cancelamento conjunto de duas
Stop Limit ativadas bloqueou a publica??o em 1.052.835 bytes, teto 1.048.576,
sem altera??o do estado anterior. Implementa??o interrompida conforme item 16
da autoriza??o, para avalia??o humana. [Relat?rio](SF_O12_8E_REPORT.md).
N?o h? runtime funcional E entregue; F?H/O12.9 n?o iniciadas. Cotas e runtimes
aprovados preservados.


## SF-O12.8E.1 ? arquitetura probat?ria (07/12/2026)

Vers?o opt-in sf-operational-evidence-1: selagem progressiva, segmentos l?gicos
e refer?ncias verific?veis, com fontes/heads/evid?ncias integralmente cobrados.
O diagn?stico conjunto de duas Stop Limit ativadas e canceladas foi recuperado
em 611.954 bytes, margem de 41,64%, sob as cotas anteriores. N?o h? altera??o
de transi??es B ou runtimes hist?ricos. [Relat?rio e limites](SF_O12_8E1_REPORT.md),
[contrato](SF_O12_8E1_CONTRACT.md). Entrega para avalia??o humana,
sem aprova??o autom?tica ou retomada funcional E. F?H/O12.9 n?o iniciadas.


## SF-O12.8E.2 ? retomada parcial interrompida (07/12/2026)

[E.1 aprovada tecnicamente offline, com ressalvas](SF_O12_8E1_APPROVAL.md).
E.2 retomou comandos causais de cancelamento sobre E.1/D.1/B. Cancelamento
simples conclui; rejei??o seguida de nova solicita??o de duas Stop Limit
ativadas bloqueia a confirma??o: reserva 160+103=263 registros, teto 256.
Head anterior preservado; E continua incompleta, sem validade/altera??es/revis?es/
substitui??o completas. [Relat?rio](SF_O12_8E2_REPORT.md).
Desenvolvimento interrompido para avalia??o humana conforme autoriza??o.
Manter necessidade futura de checkpoints operacionais e verifica??o incremental;
n?o implementados. Cotas e runtimes hist?ricos preservados; F?H/O12.9 n?o iniciadas.


## SF-O12.8E.3 ? revis?o integrada de capacidade (07/12/2026)

Diagn?stico distingue cotas modeladas, guardas estruturais e mem?ria f?sica.
Laborat?rio isolado: aumentar s? records desloca o bloqueio para bytes; perfil
balanceado conclui E.2 em 1.094.232 bytes e observa 128 opera??es/replay integral.
Checkpoint em mem?ria demonstra continuidade, mas ainda verifica integralmente
e cobra hist?rico retido. [Relat?rio](SF_O12_8E3_REPORT.md),
[recomenda??o h?brida e plano](SF_O12_8E3_DECISION.md),
[perfis propostos](SF_O12_8E3_PROFILES.md). Nenhuma cota de runtime
aprovado foi alterada; perfis definitivos e verifica??o incremental exigem
avalia??o humana e autoriza??o pr?pria. E funcional n?o retomada; F?H/O12.9
n?o iniciadas. Necessidade de checkpoints operacionais/segmenta??o e or?amento
de hist?rico permanece aberta, sem persist?ncia ou scheduler implementados.

## SF-O12.8E.4 — perfis e orçamentos (08/12/2026)

[E.3 aprovada como estudo arquitetural, com ressalvas](SF_O12_8E3_APPROVAL.md).
Somente E.4 autorizada: fachada opt-in versionada com dois perfis fechados,
admissão vinculada ao experimento, propagação a E.2/E.1/D.1/B, trabalho por operação
e cumulativo separados, auditoria/replay contabilizados e guardas físicas amostradas.
Runtimes/testes históricos e seus bloqueios permanecem intactos. Balanceado exige
seleção explícita; não há ampliação global nem ampliação de fontes matemáticas.
[Relatório e evidências](SF_O12_8E4_REPORT.md), [contrato de recursos](SF_O12_8E4_RESOURCES.md),
[perfis/admissão](SF_O12_8E4_PROFILES.md), [propagação/limites](SF_O12_8E4_PROPAGATION.md).
E.4 entregue para avaliação humana, sem aprovação automática. E funcional continua
parcial. Segmentação física, índices autenticados e checkpoints continuam pendentes;
[próxima etapa apenas proposta](SF_O12_8E4_NEXT.md). E.5/F–H/O12.9 não iniciadas.

## SF-O12.8E.5 — conclusão funcional delimitada (08/12/2026)

[E.4 aprovada experimentalmente offline, com ressalvas](SF_O12_8E4_APPROVAL.md).
E.5 autorizada exclusivamente sobre `dbd3adc`: camada opt-in de validade,
expiração, cancelamento, revisões de preço/quantidade, substituição e conflitos,
utilizando E.4 com perfil balanceado explícito, E.2/E.1/D.1 e B como autoridade.
[Relatório](SF_O12_8E5_REPORT.md), [contrato](SF_O12_8E5_CONTRACT.md),
[40 critérios](SF_O12_8E5_ACCEPTANCE.md), [validação](SF_O12_8E5_VALIDATION.json).
Entrega para avaliação humana de conclusão funcional delimitada, sem homologação
de backtests prolongados ou produção. Runtimes/cotas/fontes históricos preservados.
E.6/F–H/O12.9 não iniciadas; [preparação apenas documental](SF_O12_8E5_NEXT.md).
Gargalos de histórico/fixtures/JSON/referências e auditoria integral permanecem.

## SF-O12.8E.6 — segmentação física experimental parcial (08/12/2026)

[E.5 aprovada funcionalmente offline, com ressalvas](SF_O12_8E5_APPROVAL.md).
E.6 autorizada exclusivamente sobre `aa7b146`: arquivo físico opt-in, fontes
imutáveis, manifestos encadeados e índices verificados por reconstrução integral.
Há redução medida de residência entre operações e equivalência nos cenários E.4/E.5,
mas a curva bloqueou na operação 35 por trabalho por operação. Prefixo de 34 íntegro,
com replay. Entrega **parcial**, para avaliação humana; não avançar automaticamente.
[Relatório](SF_O12_8E6_REPORT.md), [contrato](SF_O12_8E6_CONTRACT.md),
[medição/gargalo](SF_O12_8E6_GROWTH.json), [validação](SF_O12_8E6_VALIDATION.json).
Tape/Fixture, codecs, fontes e perfis antigos preservados; sem O(delta), checkpoint
ou persistência operacional pronta. [Preparação F apenas documental](SF_O12_8E6_PREPARATION_FOR_F.md).
F–H/O12.9 não iniciadas; manter necessidade de verificação incremental e decisão humana.

## SF-O12.8F.1 - checkpoints semanticos, entrega parcial (08/12/2026)

[Avaliacao humana E.6](SF_O12_8E6_ASSESSMENT.md) registrada como parcial.
F.1 usa certificados locais e estado tipado, sem replay operacional anterior em
cada chamada. Dez cenarios obrigatorios demonstram continuidade e replay integral.
Curva Stop admite 66; tentativa 67 bloqueada por 1.026 registros ante teto 1.024.
Auditoria integral do prefixo 66 bloqueada por trabalho/chamada. Entrega parcial,
sem nova correcao arquitetural, para avaliacao humana. [Relatorio F.1](SF_O12_8F1_REPORT.md),
[contrato](SF_O12_8F1_CONTRACT.md), [validacao](SF_O12_8F1_VALIDATION.json).
E.6 fisica permanece historicamente intacta; integracao F.2 nao demonstrada.
F.2/F.3/G/H/O12.9 nao iniciadas. [Preparacao apenas documental](SF_O12_8F1_PREPARATION_FOR_F2.md).

## SF-O12.8F.2 - integracao fisica e auditoria progressiva parcial (08/12/2026)

[F.1 parcialmente aprovada](SF_O12_8F1_PARTIAL_APPROVAL.md), mantidas as ressalvas.
F.2 integra certificados semanticos com chunks/manifestos fisicos e indices por
deltas, sem arena historica residente ou replay financeiro anterior por operacao.
Dez cenarios equivalentes ao replay integral; residencia final observada 79.493
bytes contra 911.509 da F.1. Curva admite 66, bloqueia 67 por registros acumulados.
Auditoria progressiva confirma 54/66 e bloqueia no saldo cumulativo 64M, 12 pendentes.
Entrega parcial para avaliacao humana, sem nova correcao arquitetural automatica.
[Relatorio](SF_O12_8F2_REPORT.md), [diagnostico de registros](SF_O12_8F2_RECORD_PRESSURE.md),
[validacao](SF_O12_8F2_VALIDATION.json). Cotas/unidades/runtimes historicos preservados.
F.3/G/H/O12.9 nao iniciadas; [preparacao F.3 apenas documental](SF_O12_8F2_PREPARATION_FOR_F3.md).

## SF-O12.8F.2.1 - recursos e auditabilidade delimitados (08/12/2026)

[F.2 parcialmente aprovada](SF_O12_8F2_PARTIAL_APPROVAL.md). Sucessor opt-in corrige
read_only inclusive helpers/reinicializacao, usa indice imutavel compartilhado e
separa registros acumulados/residentes e livros operacional/auditoria/combinado.
Operacional permanece 64M; auditoria finita 520M e combinado 584M, contrato explicito.
Curva unica admite 74, recupera 67 e bloqueia retomada 75 por trabalho operacional.
Auditoria independente integral do alvo 66 concluida, zero pendencias, sem debitar
execucao. Credito na admissao e conservador, sem garantia universal de viabilidade.
[Relatorio](SF_O12_8F21_REPORT.md), [recursos](SF_O12_8F21_RESOURCES.md),
[validacao](SF_O12_8F21_VALIDATION.json). Historicos preservados; F.3/G/H/O12.9 nao iniciadas.
[Preparacao F.3 somente documental](SF_O12_8F21_PREPARATION_FOR_F3.md). Avaliacao humana requerida.

## SF-O12.8F.3 ? persist?ncia transacional delimitada (08/12/2026)

F.2.1 aprovada no escopo delimitado. F.3 implementa sucessor opt-in SQLite FULL/DELETE,
reserva dur?vel, recupera??o real de processo, resultados incertos/idempot?ncia,
?rf?os retidos, exclus?o de escritores e ?ncora independente contra rollback.
Dez cen?rios com continuidade/replay independente; cotas e runtimes hist?ricos intactos.
[Relat?rio](SF_O12_8F3_REPORT.md) e [valida??o final](SF_O12_8F3_VALIDATION.json).
Garantia delimitada: Windows offline, prazo original 120 s incluindo desligamento,
sem teste de perda de energia, sem autentica??o externa ou auditabilidade universal.
Prefixo 74 permanece n?o auditado. Encerramento da F sujeito ? avalia??o humana.
G/H/O12.9 n?o iniciadas; prepara??o G apenas documental.

## SF-O12.8G — reconciliação, netting e hedging (08/12/2026)

F.3 aprovada no escopo delimitado e F tecnicamente encerrada, preservando ressalvas.
G entrega contrato opt-in, posições derivadas de fills B, médias racionais exatas,
netting, hedging com alvo explícito e atribuição lógica sem FIFO/LIFO implícito.
Reconciliação detecta divergências e persiste estado inconclusivo, bloqueando novas
publicações sem corrigir fatos. Integração transacional F.3 com versão G própria,
recuperação representativa e auditoria independente. Dez cenários F preservados.
[Relatório](SF_O12_8G_REPORT.md), [validação final](SF_O12_8G_VALIDATION.json).
PETR4 offline, um Consumer por experimento; sem gestão completa/portfólio, corretora
ou equivalência MT5. Cotas e prazo absoluto 120 s preservados; prefixo 74 não auditado.
Encerrar para avaliação humana. H/O12.9 não iniciadas; H apenas preparada documentalmente.
