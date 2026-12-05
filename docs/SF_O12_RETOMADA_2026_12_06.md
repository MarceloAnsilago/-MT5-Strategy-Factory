# Retomada — 06/12/2026

Preparado em 05/12/2026, timezone America/Sao_Paulo. Documento de passagem para a
próxima sessão, sem agendamento, execução automática ou autorização de O12.7.

## Estado atual e base aprovada

- Workspace `C:\estrategia`; branch `sf-o12-offline`.
- Último commit técnico aprovado: `bc1837a9fe120e5e703dc469e205e39152ac61ae` (G.4).
- SF-O12.6 formalmente encerrada por aprovação humana expressa, com ressalvas de
  capacidade; etapas A–F e G.1/G.2/G.2.1/G.3/G.4 aprovadas no alcance offline descrito
  no [registro formal](SF_O12_6_CLOSURE.md).
- 1.335 testes distintos aprovados na G.4; nenhum teste completo ou benchmark
  repetido no fechamento documental. 201 históricos, catálogo 53/30 e runtimes
  preservados, com integridade registrada separadamente.
- O commit posterior, exclusivamente documental, tem título
  `SF-O12.6: record formal closure and prepare December 6 handoff`.
  Obter seu hash em `git log -1 --format=fuller` e no recibo local
  `artifacts/SF_O12_6_CLOSURE_DELIVERY.json`; não confundir esse commit de publicação
  com a base técnica aprovada. Conferir Git e remoto antes de qualquer retomada.
- O12.7 não iniciada e não autorizada. O trabalho de 05/12 termina após esta entrega.

## Contratos e capacidades disponíveis

O integral continua referência/rollback: `sf-library-8`, política
`sf-buffer-demand-8`, expressão `sf-expression-16`, tipos `sf-types-9`.
Os contratos versionados de domínio são `sf-temporal-1`, `sf-sequence-1`,
`sf-structural-1`, `sf-interaction-1` e `sf-session-selection-1`.
Não há alteração ou ativação de contratos por este documento.

As capacidades implementadas incluem operadores temporais causais, sequências
booleanas, estruturas confirmadas de preço, interações com referências de níveis,
seletores de sessão/tempo, proveniência e composições multitimeframe. Os 28 casos
integrados e seus oráculos permanecem na regressão aprovada.

As alternativas experimentais opt-in continuam disponíveis explicitamente:

| Caminho | Contrato/interface | Alcance |
|---|---|---|
| G.1 | `sf-retention-1`, `retention_executor_v1` | Retenção por último consumidor com histórico exigido preservado |
| G.2 | `sf-evidence-segments-1`, `evidence_v1` | Segmentos resolvíveis, integridade e replay, com seus limites originais |
| G.2.1 | `sf-evidence-stream-1`, `evidence_stream` | Produção/publicação progressiva e leitores limitados |
| G.3 | `sf-incremental-runtime-1` e `sf-incremental-math-1`, `incremental` | Estados selecionados e checkpoints auditáveis integrados à evidência progressiva |

G.3: SMA preserva recomputação cronológica da janela; EMA/SMMA/SUM/CUMSUM e
signed-volume usam estados limitados; Donchian/midpoint privados são pointwise.
Receitas compostas podem ser parciais e conter fallback integral, incluindo ATR
legado inalterado. Extremos e quatro operadores booleanos têm estados autônomos
testados, mas seu despacho no grafo continua congelado. Não existe scheduler
incremental entre avaliações nem memória operacional.

## Limites conhecidos e requisitos futuros

Foram concluídas 14 famílias representativas em 600 e 2.000 observações. Em 5.000,
seis cenários concluem e oito bloqueiam, por memória, bytes canônicos ou registros.
Esses resultados são restritos às fixtures e parâmetros documentados, sem equivalência
universal. Comparações de raiz em 5.000 não se tornam igualdade dos 14 campos probatórios.
Não há homologação em 10.000, 50.000 ou 100.000, nem ganho geral de velocidade ou
equivalência MQL5 homologada nesta etapa.

Persistem retenção O(n), dados/calendário/metadados, evidência cumulativa de 1 MiB,
limites de trabalho/registros e custos de checkpoints, auditoria de prefixo,
armazenamento, resolução e replay. Mantêm-se 100.000 entradas modeladas e 2.000.000
unidades de trabalho por operação; não ampliar limites para aprovar um cenário.
Compartilhamento entre candidatos, reutilização de estados entre avaliações,
scheduler e processamento paralelo são requisitos futuros não resolvidos.

Esses bloqueios não impedem propor testes offline pequenos da O12.7, mas o orçamento
do novo estado operacional deverá caber junto ao cálculo e às provas. A capacidade
combinada ainda não foi demonstrada. Resultado bloqueado ou não verificado não pode
ser promovido a entrada operacional auditada.

## Leituras obrigatórias antes da próxima autorização

1. [Encerramento e ressalvas](SF_O12_6_CLOSURE.md),
   [integridade documental](SF_O12_6_CLOSURE_INTEGRITY.json) e
   [roadmap](SF_SUCCESSOR_PLAN.md), incluindo a atualização formal mais recente.
2. [Preparação O12.7 da G.4](SF_O12_6G4_O12_7_PREPARATION.md),
   [relatório G.4](SF_O12_6G4_REPORT.md), [validação](SF_O12_6G4_VALIDATION.json),
   [capacidade](SF_O12_6G4_CAPACITY.json), [equivalência](SF_O12_6G4_EQUIVALENCE.json),
   [runtimes](SF_O12_6G4_RUNTIMES.md) e [gargalos](SF_O12_6G4_BOTTLENECKS.md).
3. F: [integração](SF_O12_6F_INTEGRATION.md), [28 casos](SF_O12_6F_CASES.json),
   [custos](SF_O12_6F_COST.json), em especial `higher_event_identity_diagnostic`.
4. G.3: [arquitetura/checkpoints](SF_O12_6G3_ARCHITECTURE.md),
   [inventário](SF_O12_6G3_INVENTORY.json) e [custos](SF_O12_6G3_COST.json).
   Consultar também contratos, arquiteturas, matrizes e validações A–E/G.1/G.2/G.2.1
   das interfaces que a proposta utilizar, preservando seus hashes e a errata UTF-8 G.1.

## Divisão preliminar proposta da O12.7

A separação é recomendada porque identidade/consumo, transições e persistência têm
critérios de correção diferentes. As identificações abaixo são propostas documentais,
não etapas iniciadas nem autorizações implícitas.

| Subetapa proposta | Dependência | Escopo e aceitação preliminar |
|---|---|---|
| O12.7A — Identidade e consumo único de eventos | Base O12.6 aprovada; autorização própria | Fixar contrato de evento, namespace da estratégia/versão, query/anchor nativo ou `event_identity`, revisão, calendário e proveniência; consultas M5 ao mesmo evento H1 não podem consumi-lo novamente; valor true isolado não cria evento; definir ordem, simultaneidade e política de revisão |
| O12.7B — Memória do candle de sinal e estados operacionais | A aprovada; autorização própria | Vincular candle nativo/OHLC ou prova resolvível, confirmação/disponibilidade e evento consumido; definir estados e invariantes separados de `State` matemático; leitura posterior não substitui silenciosamente o candle de sinal |
| O12.7C — Transições determinísticas offline | A/B aprovadas; autorização própria | Especificar função estado anterior + evento auditado + parâmetros; ordenação, idempotência, consumo único, lacunas e indisponibilidade; replay do mesmo prefixo produz a mesma sequência; sem envio de ordens |
| O12.7D — Persistência, restauração e integração | A–C aprovadas; autorização própria | Publicação atômica de estado e consumo juntos, versões e vínculos completos, retomada/replay operacional; rejeitar corrupção, referências ausentes, duplicação, reordenação e revisão incompatível; testar interrupção sem duplicar consumo |

A poderá especificar o registro mínimo necessário às demais, mas não antecipar
persistência ou máquina operacional completa. B/C não devem criar arquitetura paralela
de evidências; D deverá reutilizar interfaces existentes quando compatíveis, sem
confundir integridade de hash com prova de origem. Checkpoint matemático não é estado
de sinal, ordem ou posição, e não autoriza omitir o prefixo auditado.

## Critérios para solicitar autorização da próxima etapa

Antes de implementar, apresentar proposta delimitada da O12.7A com entradas e
identidades versionadas, invariantes de consumo, política multitimeframe e de revisão,
fixtures causais pequenas, oráculos independentes e casos negativos. Fixar orçamento
combinado de cálculo/provas/estado, runtime escolhido, persistência fora do escopo
inicial quando aplicável, rollback e critérios de parada. Preservar as 1.335 identidades
de testes anteriores e os contratos matemáticos; a estratégia de testes da futura
etapa deverá ser explicitamente autorizada, sem repetir hoje a suíte aprovada.

A autorização futura deverá identificar base/branch, arquivos e alterações permitidas,
critérios de aceitação e limites operacionais. Nenhuma aprovação de A autoriza B–D
automaticamente. Não iniciar cache global, scheduler de produção, paralelismo,
compilação, backtest, MT5/Rico ou execução financeira por decorrência deste plano.

Na retomada, inspecionar estado dos arquivos/Git e evidências, preservar trabalho válido,
consultar este documento e aguardar autorização explícita. Não reiniciar a O12.6 nem
repetir benchmarks apenas para recuperar contexto.
