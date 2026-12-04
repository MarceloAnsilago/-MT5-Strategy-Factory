# Retomada — 05/12/2026

Preparado em 04/12/2026, timezone America/Sao_Paulo. Documento de passagem para amanhã;
não é agendamento nem autorização automática de execução.

## Estado atual

- Workspace `C:\estrategia`; branch `sf-o12-offline`.
- Base técnica aprovada da F: `e61509d5ceddc5bb98eb9e69ceb01c3c0e75fcc4`.
- F aprovada tecnicamente offline: 28 casos integrados e 1.085 testes distintos;
  201 históricos preservados, catálogo 53 públicos/30 privados.
- A entrega seguinte é exclusivamente documental: aprovação F e proposta G.1–G.4.
  Seu commit será identificado pelo título
  `SF-O12.6F: record approval and prepare staged scalability proposal`.
  Consultar `git log -1 --format=fuller`, `git status` e o remoto para obter o hash dessa
  entrega e conferir sincronização. O hash da própria entrega é informado na resposta
  de publicação, sem inserção circular no conteúdo do commit.
- Runtime, fórmulas, contratos, orçamentos e evidências F continuam inalterados.
- G.1, G.2, G.3, G.4 e O12.7 **não iniciadas**.

## Ler antes de continuar

1. [Aprovação e encerramento da F](SF_O12_6F_APPROVAL.md).
2. [Proposta G.1–G.4](SF_O12_6G_PROPOSAL.md) e trecho aditivo do
   [roadmap](SF_SUCCESSOR_PLAN.md).
3. [Integração F](SF_O12_6F_INTEGRATION.md), [validação](SF_O12_6F_VALIDATION.json),
   [diagnóstico de escala](SF_O12_6F_SCALE_DIAGNOSTIC.md),
   [custos](SF_O12_6F_COST.json) e [alternativas](SF_O12_6F_ARCHITECTURE_OPTIONS.md).
4. [Autorização integral da F](SF_O12_6F_AUTHORIZATION.md), que não autoriza executar G.

## Pendências que continuam abertas

Canonicalização A em 1 MiB após 1.211 provas; Ichimoku em 2.000 com tentativa de 101.966
entradas, incluindo 27.958 de scratch; cenários F.3 bloqueados em 5.000; retenção de
dados/vetores/provas e equivalência incremental. O contraexemplo SMA e a diferença float
impedem assumir equivalência geral. O integral permanece oráculo e rollback.

A futura memória operacional precisará deduplicar eventos nativos multitimeframe por
query/anchor ou event_identity; consultar o mesmo booleano conhecido não cria novo evento.
Não implementar isso antes da autorização operacional correspondente.

## Próxima autorização necessária

Solicitar/receber autorização explícita do responsável para **SF-O12.6G.1 — Retenção,
demanda e orçamento de memória**, com escopo e critérios finais. Sem essa autorização,
não editar runtime, executar protótipos novos ou iniciar qualquer G/O12.7.
Uma autorização de G.1 não autoriza automaticamente G.2–G.4.

Na retomada, conferir Git/arquivos modificados e os hashes das evidências antes de
agir; aproveitar trabalho válido sem duplicação. Não repetir a suíte integral apenas
para recuperar contexto. Divergência relevante deve ser investigada antes de implementar.

## Encerramento de hoje

Autorizados somente documentos e verificações documentais/de integridade, commit,
push e confirmação de Git limpo. Sem subagentes, merge, compilação, backtest, mudança
de fórmula/orçamento ou execução da G. Encerrar após essa entrega e aguardar nova
instrução do responsável.
