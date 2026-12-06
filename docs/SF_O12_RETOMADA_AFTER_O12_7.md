# Retomada após encerramento formal da SF-O12.7

Registro de 06/12/2026, America/Sao_Paulo, para a próxima autorização; sem data
automática de execução. O12.7 formalmente encerrada por avaliação humana no escopo
experimental offline. **O12.8 não iniciada e não autorizada.**

Base técnica: `2842c7c6e760d5b83744f543af14a50543fd46c2`, branch sf-o12-offline,
C:\estrategia. Base documental de retomada: commit de encerramento identificado no
recibo local `artifacts/SF_O12_7_CLOSURE_DELIVERY.json` e no histórico Git.
Ao retomar, conferir HEAD, remoto, Git limpo e [integridade](SF_O12_7_CLOSURE_INTEGRITY.json).
Não confundir a base técnica com o commit documental posterior.

## Leituras e decisões necessárias

1. [Encerramento formal](SF_O12_7_CLOSURE.md) e
   [autorização documental](SF_O12_7_CLOSURE_AUTHORIZATION.md).
2. [Rastreador corrente](research/DEVELOPMENT_TRACKER.md) e
   [último acréscimo do roadmap](SF_SUCCESSOR_PLAN.md#encerramento-formal-aprovado--sf-o127-06122026).
3. Contratos [A](SF_O12_7A_CONTRACT.md), [B](SF_O12_7B_CONTRACT.md),
   [C](SF_O12_7C_CONTRACT.md), [D](SF_O12_7D_CONTRACT.md), relatório/validação/custos
   [D](SF_O12_7D_REPORT.md), [gargalos G.4](SF_O12_6G4_BOTTLENECKS.md).
4. [Preparação original](SF_O12_8_PREPARATION_FROM_7D.md) e
   [proposta A–H da O12.8](SF_O12_8_SUBSTAGES_PROPOSAL.md).

Próxima decisão recomendada: avaliar a divisão e, se desejado, autorizar somente
O12.8A com contrato de intenção, unidades/metadados, identidade e aceitação definidos.
Esta recomendação não inicia A nem qualquer outra subetapa. Confirmar orçamento,
fixtures, oráculos, classificação simulation e fronteiras das APIs antes de implementar.
Não iniciar adaptador financeiro/nativo ou risco por inferência de dependência.

## Estado a preservar

1.502 IDs de testes e aprovação técnica prévia, zero falhas/erros/skips; 201 arquivos
históricos por hash; catálogo 53/30; contratos, runtimes, fórmulas e cotas intactos.
Este fechamento executou somente testes de integridade pertinentes e coleta dos
IDs, sem repetir suíte completa ou benchmarks. Resultados exatos no registro JSON.

Ressalvas: persistência experimental local/opt-in em SQLite; referência matemática
integral; PETR4 único ativo de admissão real; multiativo não homologado; sem adaptador
operacional geral experimental; uma transição/decisão e um produtor/predicado;
sem autenticação de origem, execução financeira ou garantia financeira exatamente
uma vez; interrupção de processo testada, sem ensaio de corte de energia; dependência
de flush SQLite/OS/disco e âncora externa contra rollback coordenado; restore por
replay integral; custos cumulativos e ausência de checkpoint operacional semântico
incremental; limitações de escala O12.6 preservadas. Não homologado para produção.

O `research/RESEARCH_STATUS.md` histórico permanece na revisão exata e026a1e/hash
regularizados em A. Atualizações correntes usam o rastreador sucessor. Não editar
esse arquivo protegido nem relaxar testes como parte de uma autorização futura
genérica; cada alteração precisa de escopo próprio. O roadmap foi somente acrescido,
com hash do trecho autorizado registrado na integridade deste fechamento.

Sem subagentes, CAS, GeraSet/Uni, MT5/Rico/MCP MT5, compilação, backtest ou merge.
Encerrar após commit/push e Git limpo e aguardar avaliação humana.
