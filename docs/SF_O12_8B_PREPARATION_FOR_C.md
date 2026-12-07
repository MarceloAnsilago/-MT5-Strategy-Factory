# Preparação documental SF-O12.8C — não iniciada

A B processa exclusivamente eventos sintéticos declarados. Não constitui modelo
de mercado e não demonstra que um preço/volume seria negociável. A futura C deverá
definir sob autorização própria um produtor de eventos de simulação com origem
distinta de synthetic_fixture e sem promover seu resultado a execução real.

| Interface futura | Exigência a definir na C |
| --- | --- |
| Fonte de preço | Dataset/origem/revisão resolvíveis, política e referência probatória |
| Bid/Ask/Last | Lado explícito, disponibilidade e sem substituição silenciosa |
| Temporalidade | Ocorrência e disponibilidade; emissão da intenção anterior ao instante causal de execução proposto |
| Quantidade disponível | Volume observável com unidade e capacidade demonstráveis; não inferir disponibilidade da quantidade solicitada |
| Liquidez | Hipótese explícita e verificável; falta de fonte permanece indisponível/ambígua |
| Gaps | Preço saltado não autoriza execução artificial no solicitado |
| Custos | Fonte/unidade/moeda e política; nenhum custo inventado |
| Slippage | Hipótese declarada e versionada; não inferir do ack ou aceite |
| Execuções parciais | Fills identificados, acumulado limitado, sem usar volume futuro |
| Ambiguidades | Preservar desfechos indeterminados; OHLC isolado não determina trajetória intrabar |

A B oferece Intent A íntegro, identidades locais, contrato de Fill/State/Audit,
contabilidade determinística e replay. A C não deverá contornar a admissão de origem
com origin synthetic_fixture para fingir que uma fixture manual é resultado de
modelo. Mudança de origem, regras e política exige contrato próprio e orçamento
combinado. Envio/aceite externo não decorrem de simulação.

Gatilhos de pendentes pertencem à D; validade, relógios e alterações à E;
persistência à F; reconciliação/modelos de conta à G; integração à H. Nenhuma dessas
capacidades, nem risco O12.9, foi implementada ou autorizada por este documento.
