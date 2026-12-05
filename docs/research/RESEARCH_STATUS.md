# Estado da pesquisa offline

| Tarefa | Estado | Evidência |
| --- | --- | --- |
| SF-O01 | Concluída no bloco offline | Ingestão e auditoria de dados sintéticos com proveniência local. [Dados locais](LOCAL_DATASETS.md) |
| SF-O02 | Concluída no bloco offline | Grade limitada e catálogo de especificações e fontes. [Catálogo](CANDIDATE_CATALOG.md) |
| SF-O03 | Concluída no bloco offline | Comparação conservadora de resumos sintéticos. [Comparação](EXPERIMENT_COMPARISON.md) |
| SF-O04 | Concluída no bloco offline | Referência de indicador ATR e fonte para futura validação nativa. [Indicador](INDICATOR_REFERENCE.md) |
| SF-O05 | Concluída no bloco offline | Pipeline de fixtures, manifesto e retomada verificável. [Pipeline](OFFLINE_PIPELINE.md) |
| SF-O06 | Aceita independentemente em 27/11/2026 | E2E real no mesmo processo: duas chamadas do exemplo em pastas temporarias, fontes, hashes, manifesto, checkpoint, retomada e recusas. [Teste](../../tests/test_research_offline_e2e.py) |
| Regression e acceptance | Aprovadas no espelho protegido MXC | 540 produto + 81 compatibilidade + 18 acceptance existente = 639; SF-O06: 640, sem pulos. Controlador: 173 aprovados. Evidencia: `C:/CodexAutoDev/reports/sf-o06-direct-acceptance.json`, incluindo espelho e hashes dos quatro arquivos. Execucao direta no Codex; AutoDev e checkpoint historico preservados. |
| Validação nativa | Bloqueada neste escopo, `native_validation_pending` | Fontes MQL5 geradas e verificadas como texto, sem compilação ou backtest. |
| SF-O07 — executor local | Implementação e testes offline; segunda homologação real pendente | Reutiliza configuração, parser e resumos existentes; bloqueio recuperável com guard do SO, recibos independentes por execução e recuperação explícita sem repetição. Fixtures sanitizadas da POC no build 6361. Não valida nativamente as estratégias de pesquisa. [Arquitetura e limites](../../README.md#sf-o07--executor-local-do-tester-homologação-do-adaptador-pendente) |
| Homologação MCP | Bloqueada, gate sem aprovação nesta tarefa | O diagnóstico prévio registra impedimento operacional. Os testes offline verificam somente o pipeline sintético. [Diagnóstico](AUTODEV_START_OFFLINE.md#mcp--diagnóstico-separado-concluído) |
| SF-O08 - Homologacao_002 EMA 5/20 | Nativa: inconclusive preservado; reanalise offline: offline_evidence_consistent; proposta funcional: APROVADO COM RESSALVAS | Parser geral corrigido para espaco antes de dois-pontos. 613 testes aprovados. Validacao financeira geral inconclusiva por comparacoes opcionais indisponiveis; reserva retida, nenhuma nova execucao autorizada. [Estados, evidencias e pendencias](../../README.md#sf-o08---encerramento-da-correcao-offline-do-parser) |

Os dados sintéticos são não certificados. O manifesto registra
`evidence_kind="simulation"`, `live_execution_enabled=false` e
`backtest_performed=false`. Permanecem desconhecidos a compatibilidade
das fontes com o compilador nativo, a paridade do indicador na plataforma
e o comportamento com dados certificados e condições reais de execução.

## Atualização formal — SF-O12.6, 05/12/2026

SF-O12.6 **formalmente encerrada por aprovação humana**, com ressalvas de capacidade,
sobre `bc1837a`, branch `sf-o12-offline`. Este registro atualiza o estado da etapa;
as linhas anteriores continuam sendo registros históricos dos respectivos escopos.

| Etapa | Estado atual | Evidência |
|---|---|---|
| O12.6A/B/C/D/E/F | Aprovadas offline: temporais, sequências, estruturas, interações, seletores e integração | [Registro formal e validações por etapa](../SF_O12_6_CLOSURE.md) |
| O12.6G.1/G.2/G.2.1/G.3 | Aprovadas experimentalmente offline: retenção, segmentação, fluxo progressivo e incremental selecionado | [Inventário consolidado](../SF_O12_6G4_RUNTIMES.md) |
| O12.6G.4 | Homologação experimental offline aprovada | [Relatório](../SF_O12_6G4_REPORT.md), [1.335 testes aprovados](../SF_O12_6G4_VALIDATION.json) |
| Integridade do fechamento documental | 201 históricos, catálogo 53/30 e runtimes preservados; sem nova suíte ou benchmark | [Verificações documentais](../SF_O12_6_CLOSURE_INTEGRITY.json) |
| Escala e desempenho | 14 famílias em 600/2.000; seis cenários concluídos e oito bloqueados em 5.000; 10.000/50.000/100.000 não homologados; sem ganho geral de velocidade | [Capacidade](../SF_O12_6G4_CAPACITY.json), [gargalos abertos](../SF_O12_6G4_BOTTLENECKS.md) |
| Custos e evolução | Checkpoints, auditoria, armazenamento/replay e limites cumulativos preservados; compartilhamento entre candidatos, scheduler e paralelismo permanecem requisitos futuros | [Roadmap atualizado](../SF_SUCCESSOR_PLAN.md) |
| Equivalência MQL5 nesta etapa | Não homologada | Escopo sintético offline; nenhum avanço nativo autorizado |
| O12.7 | Não iniciada e não autorizada; divisão A–D apenas proposta | [Retomada de 06/12](../SF_O12_RETOMADA_2026_12_06.md), [preparação G.4](../SF_O12_6G4_O12_7_PREPARATION.md) |

Encerramento de 05/12 exclusivamente documental. Próxima implementação depende de
nova autorização explícita; a passagem para 06/12 não agenda execução automática.
