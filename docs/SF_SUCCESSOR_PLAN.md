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
| SF-O10.2 (proposta) | Matriz offline de múltiplos pacotes e cenários com dados sintéticos atribuídos | Proveniência de fonte/manifesto/EX5/recibo, custos/ordens/negócios/posições e comparabilidade verificáveis |
| SF-O10 nativa (não autorizada) | Integração de múltiplos perfis com o executor dedicado | Nova aprovação por escopo, guardas atuais e aceitação de cada cenário; sem paralelização presumida |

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
