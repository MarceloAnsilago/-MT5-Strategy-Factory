# SF-O12.8D/D.1 — aprovação técnica experimental offline

07/12/2026, America/Sao_Paulo. Por decisão expressa do responsável na
[autorização E](SF_O12_8E_AUTHORIZATION.md), ficam formalmente registradas as
aprovações D/D.1, sobre `ce59724`, branch `sf-o12-offline`. Este registro supera
as pendências de aprovação dos relatórios anteriores, preservados integralmente.

Base: 1.779 testes aprovados, 201 históricos, catálogo público/privado 53/30.
A/B/C e suas restrições continuam vigentes. D.1 recuperou os cenários de duas
IOC Market, duas Limit IOC e Market/Buy Stop, usando `sf-pending-incremental-1`
e B como única autoridade financeira. Não se homologa produção ou execução real.

Ressalvas de equivalência: igualdade exata das quantidades, preços, unidades,
sequências, instantes e estados financeiros nos casos comparados. Raízes técnicas
e IDs dependentes do contexto D podem mudar; a matriz D.1 relaciona identidades
antigas/novas. Não se alega igualdade de hashes entre envelopes distintos,
equivalência MQL5, MT5 ou corretoras, nem generalização para todos os cenários.

Ressalvas de capacidade: máximos de 83.559 entradas para duas IOC Market,
60.898 para duas Limit IOC e 51.696 para Market/Buy Stop. Máximos de bytes
958.549 e 963.167 nos dois últimos. Tetos inalterados de 100.000 entradas e
1.048.576 bytes. Persistem serialização integral, manifestos cumulativos,
auditorias, índices e margens estreitas; não há solução geral de escala.

Escopo sintético, volátil, sequencial, opt-in e offline; PETR4 de referência,
demais limitações O12.7 preservadas. Sem autenticação da fonte, persistência
definitiva ou garantia de idempotência após reinício. Aprovação não autoriza
F–H/O12.9, posições, risco, ordens reais ou execução nativa.
