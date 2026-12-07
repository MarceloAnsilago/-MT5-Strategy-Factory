# SF-O12.8E — interrompida no gate de capacidade

07/12/2026, America/Sao_Paulo. Base `ce59724`, branch `sf-o12-offline`.
[Autorização integral](SF_O12_8E_AUTHORIZATION.md) preservada byte a byte.
[Aprovação D/D.1](SF_O12_8D_APPROVAL.md) registrada com ressalvas.

## Resultado

E iniciada somente em diagnóstico dirigido. Não há runtime público E implementado,
contrato funcional homologado, nem atendimento dos 40 critérios. A autorização,
item 16, determina: “Caso um cenário fundamental da E seja bloqueado, documentar
e interromper para avaliação humana.” Esse gate foi atingido. Nenhum trabalho
funcional posterior ao bloqueio foi executado; somente fechamento e validação.

Git inicial limpo, HEAD e remoto iguais; `git fsck` sem corrupção, com objetos
sem referência. Consultas e hashes em [registro](SF_O12_8E_CONSULTED.json).
Runtimes, fórmulas, CAS, fontes, contratos e testes anteriores preservados.

## Reprodução e orçamento combinado

`python tests/probe_order_validity_capacity.py` constrói duas Stop Limit IOC
sintéticas de quantidade 10, prioridade 100/99, admite ambas e observa Ask 13,
Bid 12,95, liquidez 20. Ambas ativam sem fill. No instante de disponibilidade
da ativação, em sequências B posteriores explícitas, declara para cada ordem
propose_cancel, cancel_started e cancel_confirmed, com request/attempt próprios.
Não há ambiguidade financeira escolhida por preferência nem relógio de parede.

A sonda usa a ponte D.1 existente, B.apply e a publicação conjunta D existente.
Ela prepara um único lote candidato de cancelamentos, sem publicar solicitações
anteriores separadamente. Isso é atomicidade interna sintética, não alegação de
atomicidade externa. Confirmações são declarações de fixture, não fatos de venue.
Não se afirma que todo desenho possível da E tenha o mesmo custo: o bloqueio
demonstrado vale para este caminho direto de extensão incremental aprovada.

Os candidatos B chegam corretamente a cancelled, executed=0, cancelled=10,
remaining=0. A reserva final bloqueia em `joint_publication` com
`combined evidence bytes`: **1.052.835 bytes tentados**, 4.259 acima do teto
1.048.576; 82.839 entradas e 171.158 unidades de trabalho na operação.
Reserva tentada não é capacidade admitida. Criação, admissão e ativação têm
custos próprios completos no [JSON](SF_O12_8E_CAPACITY.json).

O head e o selo publicados permanecem os mesmos; ambas continuam activated,
executed=0, remaining=10, sem fills ou consumo adicional. Nenhum cancelamento,
evento, manifesto ou identidade candidato foi publicado parcialmente. O orçamento
não foi renovado por ordem; ambos os livros e candidatos compartilham o Budget.
Referências, índices, estados, manifestos e scratch usam os coeficientes D.1.

A sonda ainda omite políticas/revisões/auditoria E e vínculos de substituição.
Portanto não demonstra admissão completa da E mesmo nos casos que coubessem.
Um ensaio exploratório anterior, duas Limit não ativadas, concluiu esse limite
inferior em 1.015.461 bytes; não é evidência de implementação ou aceitação E.
O gargalo residual de serialização/manifestações cumulativas permanece aberto.

## Validação e limites da entrega

Dois testes novos verificam valores manuais de estados candidatos/publicados,
ausência de publicação parcial e reconstrução determinística do diagnóstico.
Não são replay funcional da E. A consolidação final única está em
[validação](SF_O12_8E_VALIDATION.json): preserva IDs anteriores, 201 históricos,
catálogo 53/30 e verifica os três cenários recuperados D.1 sem reescrever suas
evidências aprovadas. Integridade LF dos arquivos rastreados anteriores e UTF-8
estrito dos novos documentos são verificados separadamente.

Matriz: critérios 15/35/36/40 têm diagnóstico parcial de capacidade/atomicidade,
não aceitação funcional E; critério 37 é regressão D.1; os demais permanecem
pendentes. Não foram implementadas validade, expiração, cancelamento público,
alterações, revisões, substituição ou integração de estratégias E.
Não há promessa de replay E, invariância de prefixo E ou idempotência durável.

Próxima decisão humana: avaliar este bloqueio antes de autorizar qualquer
tratamento localizado de capacidade ou retomada da implementação. Não se propõe
elevação de cotas, truncamento, coeficientes menores ou refatoração geral.

## Preparação documental F — sem implementação

A futura interface transacional deverá fixar fonte original verificável,
referência do experimento, políticas/calendários versionados, revisões,
solicitações pendentes, confirmações, ativações, fills, consumo de liquidez,
manifestos incrementais e resultados de todos os comandos. Restore deverá
reconstruir e verificar causalidade, identidades e replay sem duplicar efeitos.
Hashes locais não autenticam origem nem impedem rollback coordenado; a âncora
confiável e os limites de confiança exigem contrato próprio. Estado candidato
descartado não reverte execução financeira externa. E incompleta não fornece
essas interfaces operacionais; F–H/O12.9 permanecem não iniciadas.

Sem subagentes, MT5/Rico/MCP MT5, MQL5, backtest nativo, merge, ordens reais,
posições, netting/hedging, risco, PnL, persistência, scheduler ou cache global.
Encerrar após commit/push e Git limpo para avaliação humana.
