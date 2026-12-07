# SF-O12.8D — entrega técnica parcial para avaliação humana

07/12/2026, America/Sao_Paulo. Base `6d483e6`, branch `sf-o12-offline`,
workspace `C:\estrategia`. [Autorização integral](SF_O12_8D_AUTHORIZATION.md)
preservada byte a byte e UTF-8 validado efetivamente. Remoto origin apontava para
a mesma base, Git inicial limpo e `git fsck --no-dangling` sem erro. A inspeção
sem esse filtro mostrou somente objetos dangling, sem corrupção; nada foi removido.

Consultados contratos A/B, relatório/contrato/preparação/custos/replay/validação C,
proposta A–H, fechamento O12.7 e roadmap. [Aprovação C](SF_O12_8C_APPROVAL.md)
registra 1.696 consolidados antes do ajuste de identidade e 316 direcionados depois.
Todos os fontes anteriores, incluindo a C corrigida, são preservados.

## Comportamento implementado

Novo módulo opt-in `pending_orders_v1.py`, sem modificar A/B/C. Buy/Sell Stop,
Buy/Sell Limit e Buy/Sell Stop Limit sobre observações sintéticas verificáveis.
[Contrato completo](SF_O12_8D_CONTRACT.md) e [aceitação](SF_O12_8D_ACCEPTANCE.md).

Admission exige cotação disponível, preço não negociável pela política inicial,
validade GTC e relação Stop Limit pullback explícita. Monitor offline bounded
separa ativação de execução; Stop/Stop Limit exigem observação posterior e
latência da nova fase. Buy usa Ask e Sell Bid, sem fallback Last/OHLC.
Limit preserva o teto/piso após slippage, permite melhoria e não fabrica preço
de gap. Sem liquidez conhecida não há fill; ativação válida pode ser publicada
sem execução. FOK insuficiente rejeita ordem; IOC parcial separa fill/remanescente.

B continua sendo a única máquina de estados financeiros. A ponte versionada
reconstrói fontes/manifesto e aplica todos os eventos pela B; D certifica a
rematerialização de raízes, sem alegar imutabilidade de uma raiz B cujo manifesto
mudou. Não há entrada para injetar fixtures manuais, fills ou estados prontos.
Resultados, cursores, identidades, provas e consumo são publicados num head único.

Integração A/O12.7 demonstrada por máxima/mínima congeladas, máxima acrescida e
mínima reduzida por percentual, EMA verificada com distância, amplitude congelada
e nível estrutural confirmado. Nenhuma AST/fórmula histórica foi modificada.

## Testes, replay e integridade

59 testes direcionados D aprovados antes da consolidação, com oráculos manuais,
positivos/negativos, determinismo, identidade/contexto anterior, namespace,
prefixo futuro, latência, integridade e cotas combinadas. As primeiras rodadas
direcionadas detectaram erro de cotação de admissão na fixture de mínima e janela
insuficiente na fixture estrutural; foram corrigidas sem alterar contratos antigos.

A new final consolidation attempt, explicitly authorized in
[the retry record](SF_O12_8D_RETRY_AUTHORIZATION.md), completed successfully:
1,755 tests, 59 new, zero failures, errors or skips. The interrupted attempt
has its marker and log preserved with suffix `_INTERRUPTED`. Command:
`python tests/validate_pending_orders.py`, depois da revisão. Resultado efetivo,
IDs, contagens, hashes e duração: [validação](SF_O12_8D_VALIDATION.json).
Inclui os 1.696 IDs anteriores, a C corrigida e os novos testes D. O script impede
repetição automática da consolidação. Não se confunde teste que comprova bloqueio
atômico com aceitação funcional de um cenário impedido por capacidade.

201 históricos, catálogo 53/30, runtimes, contratos, fórmulas, CAS e todos os
arquivos da base são comparados; apenas acréscimos delimitados ao roadmap e
rastreador são permitidos. Nenhum teste anterior foi reescrito ou removido.

`measure_pending_orders.py` mede três sequências individuais e dois bloqueios.
Replay integral refaz A/B/D, ativações, fills, IDs, estados e consumo; Results
comparam integralmente sem custos. JSON é diagnóstico, não persistência definitiva.

| Sequência pequena | Trabalho cumulativo = replay | Entradas das operações |
| --- | ---: | --- |
| Stop, ativação, fill posterior, retry | 917.549 | 39.285 / 50.163 / 58.928 / 6.501 |
| Stop Limit, ativação, Limit posterior, retry | 928.445 | 40.397 / 51.279 / 60.056 / 6.505 |
| Limit IOC, parcial 4/cancelado 6, retry | 678.352 | 39.285 / 66.815 / 6.502 |

[Custos completos](SF_O12_8D_COST.json), [provas de replay](SF_O12_8D_REPLAY.json).
Pico tracemalloc observado: 5.183.322 bytes, separado das entradas modeladas e
sem equivalência a RSS. Não foi repetido benchmark histórico ou de escala.

## Bloqueio e avaliação humana necessária

Duas IOC 10+10/liquidez 15 bloqueiam em **103.134 entradas tentadas**. Cenário
misto Market/Stop bloqueia em **100.027**, sem publicar nem ativação parcial.
Gargalo C anterior de 106.132/100.000 permanece explicitamente pendente.
Não houve aumento de cotas, truncamento, descarte de provas, múltiplas Models
para contornar o limite ou refatoração geral. [Diagnóstico e proposta localizada
para autorização](SF_O12_8D_CAPACITY.md).

Portanto **D não está integralmente concluída nem aprovada**: cenários individuais
funcionam, mas concorrência fundamental está limitada por capacidade. A correção
proposta não foi implementada; interrompe-se a evolução funcional para decisão
humana conforme a seção 14 da autorização. Testes/replay/integridade e entrega
Git não removem essa ressalva nem concedem aprovação automática.

Sem mercado real, MT5/Rico, MCP MT5, compilação, backtests, posições,
netting/hedging, risco, PnL, persistência definitiva, scheduler/cache global,
alterações GeraSet/Uni.mql5, merge ou O12.9. RETURN/OHLC e validade completa
permanecem adiados. Referência integral, PETR4 e todas as ressalvas O12.7 mantidas.
[Preparação da E somente documental](SF_O12_8D_PREPARATION_FOR_E.md).

Entrega com commit/push e confirmação de Git limpo. Recibo local posterior:
`artifacts/SF_O12_8D_DELIVERY.json`. Não iniciar E, nem correção do gargalo,
sem nova autorização. Encerrar para avaliação humana.
