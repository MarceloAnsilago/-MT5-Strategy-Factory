# SF-O12.8E.2 — entrega parcial e interrupção por capacidade

07/12/2026, America/Sao_Paulo. Base `0bec84d`, branch `sf-o12-offline`.
[Autorização integral E.2](SF_O12_8E2_AUTHORIZATION.md) preservada byte a byte;
a [autorização original E](SF_O12_8E_AUTHORIZATION.md) continua aplicável.
Git inicial limpo, remoto na mesma revisão e `git fsck --no-dangling` sem erro.
Consultas/hashes em [registro](SF_O12_8E2_CONSULTED.json).
[Aprovação E.1](SF_O12_8E1_APPROVAL.md) registrada com todas as ressalvas.

## Resultado

A retomada produziu um módulo **funcional parcial**, opt-in,
`sf-order-controls-1`, sobre `sf-operational-evidence-1` e a ponte incremental D.1.
Foram implementados comandos sintéticos identificados para solicitação, início,
confirmação, rejeição e incerteza de cancelamento, com guarda do estado anterior,
ordenação causal, idempotência, referência histórica e publicação conjunta.
Não foi implementada uma máquina financeira: toda evolução passa por B.apply.

**A E permanece incompleta e não pode receber aprovação integral.** O cenário
funcional de cancelamento rejeitado seguido de nova solicitação/confirmacão para
duas Stop Limit ativadas bloqueou por capacidade. O item 5 da E.2 determina:
“Caso um cenário funcional fundamental seja bloqueado, documentar precisamente
e interromper para avaliação humana.” O desenvolvimento foi interrompido nesse
gate; seguiram somente diagnóstico, testes de fechamento e documentação.

Não há política funcional completa de validade GTC/sessão/timestamp/candles,
expiração por calendário, alterações de preço/quantidade, revisões, substituição
ou integração matemática/memória E. O vocabulário técnico expired apenas declara
um evento sintético B com quantidade comprovada; não é produtor de validade e
não satisfaz critérios de expiração E. Não se promove esse caminho a política
temporal homologada. [Contrato parcial](SF_O12_8E2_CONTRACT.md).

## Cenário fundamental bloqueado

Fixture pequena, sintética e determinística: duas Buy Stop Limit IOC, quantidade
10 cada, prioridades 100/99. Admissão às 09:20:00 UTC de 05/01/2026 e observação
de ativação um segundo depois, Bid 12,95/Ask 13. Não há fill na ativação nem
consumo. No instante da observação, sequência/domínio explícitos ordenam:

1. Solicitação de cancelamento de ambas.
2. Início/processamento.
3. Rejeição de ambas, preservando ordens ativadas e quantidades.
4. Nova solicitação de ambas, com request/attempt distintos.
5. Novo início/processamento.
6. Confirmação de ambas — **bloqueada antes de novo B.apply**.

Não há repetição artificial de dezenas de comandos ou benchmark de escala:
é uma rejeição e uma tentativa subsequente de cancelamento, comportamento
permitido pela B. As confirmações são declarações sintéticas, não fatos reais
de corretora. O propósito é demonstrar capacidade do produtor funcional com
fatos separados, em vez do lote diagnóstico monolítico E.1.

## Contagem exata e conservação

O proprietário já contém 160 registros modelados. A reserva incremental restante
para o candidato é 256−160=96. O novo livro privado precisaria, antes de aplicar
as duas confirmações, de:

| Componente candidato | Registros modelados |
|---|---:|
| Estados | 2 |
| Fixture cumulativa | 1 |
| Referências às linhas da fixture | 24 |
| Auditorias anteriores, coeficiente 2 | 44 |
| Fills | 0 |
| Envelopes de extensão | 8 |
| Referências às linhas dos deltas | 24 |
| Total candidato | **103** |

Logo, a reserva combinada existente tentaria **160+103=263**, sete acima do teto
256. O diagnóstico é `incremental bridge records`. Trata-se da contabilização
conservadora aprovada D.1 de materiais antigos/candidatos, referências e índices;
não é afirmação de 263 objetos financeiros distintos. Não se descontou prefixo,
reduziu coeficiente, reiniciou orçamento ou elevou cota para admitir o candidato.

O bloqueio ocorre em `_extend`, na reserva do candidato, antes de aplicar novos
eventos B ou trocar head/selo global. Nenhuma confirmação, evento, identidade,
manifesto, fill ou consumo foi publicado parcialmente. As duas ordens permanecem
activated, cancellation=processing, executed=0, remaining=10, sem fills/pools.
Os eventos anteriores e seus sete segmentos continuam resolvíveis. A solicitação
nunca é confundida com cancelamento confirmado.

## Orçamento efetivo

| Operação | Entradas | Bytes combinados | Trabalho |
|---|---:|---:|---:|
| Construção | 11.730 | 372.126 | 174.898 |
| Admissão | 61.772 | 299.254 | 145.151 |
| Ativação | 33.607 | 438.210 | 96.402 |
| Primeira solicitação | 39.069 | 543.222 | 112.888 |
| Primeiro início | 44.326 | 644.117 | 128.850 |
| Rejeição | 49.583 | 749.352 | 144.984 |
| Nova solicitação | 54.851 | 859.520 | 161.441 |
| Novo início | 60.131 | 974.384 | 178.170 |
| Confirmação bloqueada, reserva tentada até o bloqueio | 14.459 | 556.354 | 71.476 |

Trabalho cumulativo tentado, incluindo construção: 1.214.260, abaixo de 2.000.000.
Não foi trabalho, entrada ou byte que disparou esse bloqueio; foi a reserva de
registros. O máximo publicado de bytes já deixava apenas 74.192 de margem.
Não se extrapola qual seria o custo final caso o primeiro bloqueio não existisse.
As fontes, estados, provas, manifestos cumulativos, deltas, referências e scratch
mantêm os coeficientes E.1/D.1. [Medições completas](SF_O12_8E2_COST.json).

## Validação parcial

14 testes novos, positivos/negativos, verificam cancelamento antes e após ativar,
fase Limit, não cancelamento por mera solicitação, rejeição, nova solicitação,
duplicata idêntica e divergente, guarda obsoleta, simultaneidade sem ordem,
unknown/reconciliação, referência estrangeira/provas limitadas, prefixo resolvível,
falha de segmento candidato e capacidade real sem publicação parcial.

Há fill total ocorrido entre solicitação e confirmação: executado=10, preço médio
11, um fill, consumo 10. A confirmação posterior é rejeitada pelo produtor por
alvo terminal; o fill anterior permanece intacto. Não se declara tratamento geral
de fatos externos tardios ou de fills parciais neste módulo.

Cancelamento simples de duas Stop Limit ativadas conclui nas etapas separadas
solicitação/início/confirmação, com executed=0, cancelled=10, remaining=0 por ordem,
sem fills ou consumo. Replay completo desse caminho: 803.192 unidades de trabalho.
Replay do prefixo admitido do caso bloqueado: 1.142.784, com estados/pools iguais.
Dois ensaios independentes recompõem exatamente resultados e bloqueio; replay
que encontra capacidade insuficiente não recebe verified=true. [Evidências](SF_O12_8E2_REPLAY.json).

A [matriz dos 40 critérios](SF_O12_8E2_ACCEPTANCE.md) diferencia exercitado,
parcial e pendente; não declara cobertura funcional completa. A consolidação
final única em [validação](SF_O12_8E2_VALIDATION.json) preserva os 1.798 IDs
anteriores, acrescenta 14 e verifica 201 históricos, catálogo 53/30, hashes LF dos
arquivos anteriores e UTF-8 estrito. As regressões mantêm os três casos D.1 e o
caso E.1; não foram refeitos benchmarks históricos de escala.

## Parecer e preparação documental F

**Parecer contrário à aprovação integral da E neste estado.** Submeter o bloqueio
de registros/candidatos à avaliação humana antes de outra retomada. Não se propõe
elevar cotas, descartar evidências ou modificar a natureza dos limites. Não se
implementou nova otimização geral em E.2. A necessidade futura de checkpoints
operacionais e verificação incremental permanece no rastreador, sem implementação.

F deverá futuramente recuperar transacionalmente fontes, políticas de validade,
ordens/revisões, solicitações sem resposta, request/attempt, ativações, fills,
consumos, identidades e raízes/segmentos. Fonte e calendário precisam ser
resolvíveis; replay deve preservar resultados sem duplicar efeitos. Aqui só existe
o contrato parcial em memória: hashes não autenticam a fonte nem impedem rollback
coordenado. Descartar um candidato não reverte execução financeira externa.
Interfaces persistentes, checkpoints e recuperação após interrupção não foram
implementados. F–H/O12.9 permanecem não iniciadas.

Sem subagentes, MT5/Rico/MCP MT5, MQL5/backtest nativo, merge, ordens reais,
posições, risco, PnL, netting/hedging, CAS, scheduler ou cache global.
Encerrar após commit/push e Git limpo, para avaliação humana.
