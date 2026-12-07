# Preparação documental SF-O12.8D — não iniciada

A C admite somente Market/FOK/IOC sobre cotação sintética. A futura D depende de
autorização própria para os tipos pendentes A preservados, sem substituir tipos.

| Interface futura | Requisito para a D |
| --- | --- |
| Buy Stop / Sell Stop | Definir lado/fonte e elegibilidade do limiar de ativação |
| Buy Limit / Sell Limit | Limite solicitado distinto de preço efetivo; gap não implica fill no limite |
| Buy Stop Limit / Sell Stop Limit | Dois preços e transição explícita stop→limit, sem confundir ativação com preenchimento |
| Preços e metadados | Reusar originais/normalizados A; fonte, tick/point e disponibilidade explícitos |
| Gaps através do gatilho | Não preencher artificialmente em preço não observado |
| Ativação | Evento B declarado/produzido com identidade e prova própria; não é execução |
| Ambiguidade intrabar | OHLC não determina caminho; exigir dado mais fino ou declarar desconhecido |
| Concorrência de liquidez | Compartilhar capacidades já consumidas, com prioridade causal explícita e cotas combinadas |

A C oferece observações, políticas, pools/consumos, projeção versionada B e replay;
não oferece monitor de gatilhos, scheduler, ordem pendente ativa, modelo OHLC ou
profundidade de book. A D deverá avaliar suporte real de cada hipótese sob contrato
próprio; simulação continua distinta de envio/aceite/execução real e de MT5.

Validade/alterações completas pertencem à E; persistência à F; reconciliação e
modelos de conta à G; integração à H. Nenhuma dessas capacidades, nem risco O12.9,
foi iniciada por esta preparação. Não iniciar automaticamente a D.
