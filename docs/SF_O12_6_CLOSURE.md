# SF-O12.6 — encerramento formal aprovado

Em 05/12/2026, timezone America/Sao_Paulo, o responsável aprovou expressamente a
SF-O12.6G.4 para homologação experimental offline e a SF-O12.6 para encerramento
formal, com ressalvas de capacidade. Este registro materializa a autorização
«ENCERRAMENTO FORMAL — SF-O12.6» recebida nesta sessão.

Base técnica aprovada: `bc1837a9fe120e5e703dc469e205e39152ac61ae`, branch
`sf-o12-offline`, workspace `C:\estrategia`. A validação G.4 registra 1.335 testes
distintos aprovados, 201 históricos preservados, catálogo 53 públicos/30 privados
e preservação dos runtimes. Esses testes e benchmarks não foram repetidos neste
encerramento exclusivamente documental.

## Aprovação das etapas

| Etapa | Aprovação formal registrada | Evidência de referência |
|---|---|---|
| O12.6A — Operadores temporais | Aprovada offline | [Contrato e capacidades](SF_O12_6A_TEMPORAL.md), [validação](SF_O12_6A_VALIDATION.json) |
| O12.6B — Sequências booleanas | Aprovada offline | [Sequências](SF_O12_6B_SEQUENCES.md), [validação](SF_O12_6B_VALIDATION.json) |
| O12.6C — Estruturas de preço | Aprovada offline | [Estruturas](SF_O12_6C_STRUCTURES.md), [validação](SF_O12_6C_VALIDATION.json) |
| O12.6D — Interações com níveis | Aprovada offline | [Interações](SF_O12_6D_INTERACTIONS.md), [validação](SF_O12_6D_VALIDATION.json) |
| O12.6E — Seletores temporais | Aprovada offline | [Seletores](SF_O12_6E_SELECTIONS.md), [validação](SF_O12_6E_VALIDATION.json) |
| O12.6F — Integração | Aprovada offline | [Integração](SF_O12_6F_INTEGRATION.md), [validação](SF_O12_6F_VALIDATION.json) |
| O12.6G.1 — Retenção seletiva | Aprovada experimentalmente offline | [Relatório](SF_O12_6G1_REPORT.md), [errata UTF-8](SF_O12_6G1_ERRATA_UTF8.md), [validação](SF_O12_6G1_VALIDATION.json) |
| O12.6G.2 — Segmentação de evidências | Aprovada experimentalmente offline | [Relatório](SF_O12_6G2_REPORT.md), [validação](SF_O12_6G2_VALIDATION.json) |
| O12.6G.2.1 — Fluxo progressivo de evidências | Aprovada experimentalmente offline | [Relatório](SF_O12_6G21_REPORT.md), [validação](SF_O12_6G21_VALIDATION.json) |
| O12.6G.3 — Processamento incremental | Aprovada experimentalmente offline | [Relatório](SF_O12_6G3_REPORT.md), [validação](SF_O12_6G3_VALIDATION.json) |
| O12.6G.4 — Homologação progressiva delimitada | Aprovada experimentalmente offline | [Relatório](SF_O12_6G4_REPORT.md), [validação](SF_O12_6G4_VALIDATION.json) |

A O12.6 está formalmente encerrada neste alcance. Declarações de avaliação humana
pendente nos relatórios anteriores descrevem o estado à época da entrega e ficam
superadas por esta aprovação. Seus arquivos, resultados, contratos e hashes históricos
permanecem preservados; o encerramento não reescreve evidências anteriores.

## Ressalvas que permanecem abertas

- 14 famílias representativas concluíram nas fixtures de 600 e 2.000 observações.
- Em 5.000, seis cenários concluíram e oito bloquearam, com motivos discriminados
  na [matriz de capacidade](SF_O12_6G4_CAPACITY.json).
- Não há homologação em 10.000, 50.000 ou 100.000 observações. Nas fixtures densas
  M1→M5, os tamanhos maiores foram barrados por limite inferior estático, sem execução.
- Não foi demonstrado ganho geral de velocidade. Redução de scratch não garante
  menor pico total, menor tempo ou maior capacidade do grafo completo.
- Processamento incremental é restrito aos componentes selecionados da G.3.
  Receitas parciais, pointwise e estados autônomos sem despacho integrado mantêm
  suas classificações; o integral continua referência/rollback e fallback explícito.
- Checkpoints, auditoria linear do prefixo, armazenamento, resolução e replay têm
  custos e cotas próprios/cumulativos; checkpoint curto não comprova retomada barata.
- Compartilhamento de indicadores entre candidatos, reutilização entre avaliações,
  scheduler e processamento paralelo são requisitos futuros, ainda não implementados.
- Não há equivalência MQL5 homologada nesta etapa, nem homologação de produção,
  corretora ou comportamento operacional.

Os bloqueios de escala permanecem requisitos futuros não resolvidos, conforme o
[diagnóstico G.4](SF_O12_6G4_BOTTLENECKS.md). Não se ampliaram cotas, truncaram
históricos ou descartaram provas para formalizar esta aprovação.

## Continuidade autorizada

Esta entrega abrange apenas documentação, rastreadores, integridade pertinente,
commit e push. Não autoriza O12.7, alteração de runtime/fórmula/contrato/CAS,
compilação, MT5/Rico, backtest, subagentes ou merge. Não houve nova suíte completa
nem repetição de benchmark.

A [retomada de 06/12](SF_O12_RETOMADA_2026_12_06.md) consolida estado, leituras,
dependências e uma divisão proposta da O12.7, sem implementá-la. Não constitui
agendamento ou autorização automática para amanhã. Encerrar os trabalhos de hoje
após a publicação e confirmação de Git limpo.

As verificações deste encerramento constam de
[SF_O12_6_CLOSURE_INTEGRITY.json](SF_O12_6_CLOSURE_INTEGRITY.json). O recibo local
`artifacts/SF_O12_6_CLOSURE_DELIVERY.json` identifica o commit documental publicado,
o remoto e o estado final, sem inserir o hash do próprio commit em seu conteúdo.
