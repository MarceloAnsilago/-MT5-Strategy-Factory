# Retomada após entrega técnica SF-O12.8C

07/12/2026, America/Sao_Paulo. A/B aprovadas tecnicamente experimentalmente offline,
com [registro formal B](SF_O12_8B_APPROVAL.md). C implementada e **aguardando
avaliação humana**. D–H e O12.9 não iniciadas.

Branch `sf-o12-offline`, diretório `C:\estrategia`, base aprovada `16a2743`.
Commit desta entrega no Git e no recibo local `artifacts/SF_O12_8C_DELIVERY.json`.
Conferir HEAD, remoto, Git limpo e integridade antes de qualquer retomada.

Ler [relatório](SF_O12_8C_REPORT.md), [contrato](SF_O12_8C_CONTRACT.md),
[aceitação](SF_O12_8C_ACCEPTANCE.md), [validação](SF_O12_8C_VALIDATION.json),
[custos](SF_O12_8C_COST.json), [replay](SF_O12_8C_REPLAY.json) e
[interfaces futuras D](SF_O12_8C_PREPARATION_FOR_D.md). Preservar os 1.626 IDs prévios,
201 históricos, catálogo 53/30, contratos/runtimes e cotas.

C é sf-market-simulation-1, opt-in, somente Market/FOK/IOC, cotações sintéticas,
Ask/Bid, liquidez declarada e projeção versionada B. RETURN/OHLC adiados. Avaliar
na entrega elegível; não preencher retrospectivamente ou presumir liquidez global.
Lote pequeno com duas IOC pode bloquear por memória modelada; diagnóstico explícito.
Não há execução real, posição, risco ou persistência. Próximo passo é avaliação
humana, sem autorização automática da D.
