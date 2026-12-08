# SF-O12.8E.5 — conclusão funcional delimitada da E

08/12/2026, America/Sao_Paulo. Base `dbd3adc`, branch `sf-o12-offline`.
[Autorização integral transcrita](SF_O12_8E5_AUTHORIZATION.md),
[aprovação humana E.4 e ressalvas](SF_O12_8E4_APPROVAL.md),
[fontes consultadas e hashes](SF_O12_8E5_CONSULTED.json).
Git inicial limpo; remoto origin conferido por fetch e integridade por fsck.

## Entrega e parecer

Nova camada opt-in `sf-order-validity-1` sobre a fachada E.4 aprovada, sempre com
perfil balanceado explicitamente selecionado. Implementa validade GTC, sessão,
timestamp e candles; expiração causal; reutiliza cancelamentos E.2; acrescenta
revisões identificadas de preço/quantidade, substituição e tratamento de conflitos.
Reutiliza D.1/E.1, calendário O12.4, memória/eventos/matemática O12.7 e intenções A.

**Parecer favorável à conclusão funcional delimitada da E para avaliação humana**,
condicionado aos resultados efetivos da consolidação e ao escopo do
[contrato funcional](SF_O12_8E5_CONTRACT.md). Não é homologação de backtests
prolongados, produção, MT5/corretora, reconciliação externa geral ou novas finanças.
Aprovação humana da entrega não é presumida. E.6/F–H/O12.9 não iniciadas.

Runtimes e testes históricos, inclusive seus bloqueios negativos, permanecem
intactos. Somente roadmap e tracker anteriores recebem acréscimos. Não foram
ampliadas cotas, fontes matemáticas, Tape, codecs, referências ou perfis globais.

## Funcionalidades e arquitetura

Validade é uma política identificada vinculada à declaração A, calendário e fonte
originais. Sessão usa fechamento do último segmento: pausa não expira, e sessões
noturnas/exceções de fechamento seguem o compilador O12.4. Timestamp tem fronteira
exclusiva. Candles contam os próximos slots elegíveis a partir do candle de sinal,
mas exigem barras observadas e disponíveis: lacuna retorna unavailable. Há casos
1/3/5 candles e M15 monitorado em instantes mais finos. Expiração é evento B
explícito; comandos de execução/ativação/revisão após a fronteira são bloqueados
sem publicar até aplicar expiração, sem preferência financeira arbitrária.

Cancelamento usa a implementação E.2: solicitação/início/confirmacão/rejeição/unknown
permanecem distintos. Há fill parcial e fill entre solicitação e confirmação,
com conservação manual executado=4/cancelado=6, preço médio=9 e consumo=4.
Cancelar terminais não apaga fatos anteriores. Unknown preserva quantidades e a
exigência B de reconciliação; não habilita substituição automaticamente.

Revisão possui solicitação e confirmação distintas, normalização original A,
metadados, valores anteriores/solicitados/normalizados, evidências e revisão anterior.
Cotação atual é exigida para revalidar preço. Um fill entre pedido e confirmação
pode tornar a quantidade solicitada inválida: o pedido de total 5 é rejeitado na
confirmação após execução 6, preservando autorizado=10 e o fill. Mudança de activation
após ativar é recusada; fase Limit pode revisar preço futuro. Novas prioridades
são explícitas ou indefinidas; evidências antigas não são reescritas.

B é a autoridade financeira. A política nova `sf-B-revision-policy-1` define somente
a confirmação identificada de autorização sobre eventos accepted sintéticos. Usa
B.Book.apply, vínculos, admissão, auditorias, sequência, evolução de fills e
invariantes B contra a autorização efetiva; não implementa uma máquina financeira
alternativa. B v1 fica intacta e não interpreta esse novo dialeto isoladamente.
O replay E.5 fixa a política necessária. Fonte A original e suas intenções
permanecem preservadas; projeções E.5 e revisões têm identidade própria de versão.

Substituição requer cancelamento confirmado e intenção A distinta, sem transferir
fills, liquidez, prioridade ou ativação. A admissão nova revalida condições próprias.
Se rejeitada, o cancelamento anterior continua publicado; não se afirma atomicidade
externa. O caso com fill durante cancelamento conserva executado=4/cancelado=6 e
admite uma nova ordem com executado=0/restante=10. Relato tardio contra a antiga é
recusado, preservando a nova.

## Integração genérica A–H da autorização original

| Exemplo | Demonstração executável |
|---|---|
| A — Buy Stop na máxima, candle seguinte | `test_08_one_candle`, expressão Slot SignalHigh |
| B — Sell Stop na mínima, três candles | `test_09_three_candles`, Slot SignalLow e Bid inicial não marketable |
| C — Buy Limit por retração, fim da sessão | `test_02_session`, SignalLow menos distância 1,5 |
| D — Invalidação operacional cancela sinal | `test_signal_invalidation_event`, receipt O12.7 verificado solicita cancelamento B |
| E — Nova máxima confirmada revisa preço | `test_new_confirmed_high`, 13 → 17, capturas causais distintas |
| F — Indicador mais distância matemática | `test_indicator_distance`, EMA(2) menos 0,5, normalizado para 9,90 |
| G — Mudança causal causa substituição | `test_signal_invalidation_event`, receipt vinculado à nova intenção e admissão independente |
| H — Validades independentes | `test_36_independent_validity`, timestamp em uma ordem e GTC na outra |

Não foram criados mecanismos para setups particulares, posições ou trailing de
posição. As fontes pequenas são previamente admitidas e consultadas causalmente
por disponibilidade; não há expansão de datasets durante a execução.

## Aceitação, equivalência e integridade

[Matriz dos 40 critérios originais](SF_O12_8E5_ACCEPTANCE.md), com uma entrada por
critério e teste correspondente. O [resultado executável](SF_O12_8E5_ACCEPTANCE.json)
classifica aprovado, parcial, bloqueado e não executado, sem substituir os textos
originais. Há 40 testes de critérios e oito testes adicionais de integração/negativos.
Os oráculos usam instantes e valores manuais, não reproduzem a implementação.

[Equivalência dos cinco cenários E.4](SF_O12_8E5_EQUIVALENCE.json): duas IOC Market,
duas Limit IOC, Market/Buy Stop, cancelamento conjunto E.1 e sequência E.2 de
rejeição/nova solicitação/confirmação. A camada E.5 despacha operações históricas
sem ativar novas políticas; os resultados completos sem custo são iguais, incluindo
identidades, fills, ativações, preços, estados e consumo. Todos têm replay verificado.

[Atomicidade](SF_O12_8E5_ATOMICITY.json) registra falhas e comparação de head/selo;
[integridade](SF_O12_8E5_INTEGRITY.json) identifica testes de adulteração de políticas,
calendários/revisões, resultados e referências/prefixos. Falha injetada após commit
privado E.5 é desfeita pela fachada antes de retorno, conservando o prefixo e o
trabalho debitado. A falha de capacidade é injetada em fixture pequena: não se
buscou um novo gargalo com sequências longas. Nenhum cenário fundamental válido
foi contornado com orçamento renovado ou novo experimento após bloqueio de recurso.

Replay reconstrói fonte, admissão original E.4, políticas, pedidos, confirmações,
revisões, substituição, ativações/fills e pools. Resultados e estados são comparados;
segmentos de prefixo continuam íntegros/resolvíveis após extensão. Custo de replay e
auditoria final são separados do livro operacional. Prefixo válido pode excluir
uma tentativa negativa: isso não elimina seu custo no experimento original.

## Capacidade e validação

Limites preservados: 1.024 registros, 200.000 entradas, 4 MiB, 4 M/operação e
64 M cumulativos. Coeficientes históricos preservados; políticas, propostas,
revisões, manifestos B, vínculos, planos/intervalos de calendário, prova de barras,
matemática, candidatos e scratch são cobrados conservadoramente. A matemática
continua limitada a seus tetos históricos; não recebe 200.000 entradas por selecionar
um perfil operacional maior.

[Medições por experiência e operação](SF_O12_8E5_CAPACITY.json) registram custos,
trabalho acumulado, resultados, estados, revisões, margens e amostra física E.4.
[Resumo de máximos efetivamente medidos](SF_O12_8E5_SUMMARY.json) inclui os cinco
cenários de referência. São fixtures pequenas de funcionalidade, sem repetição da
curva de 128 operações ou benchmarks matemáticos de escala. Medições de desenvolvimento
foram atualizadas por testes direcionados após revisão da contabilização; a entrega
usa evidências da única consolidação final.

Guardas físicas E.4 permanecem em pontos antes/depois de operações/auditorias:
RAM disponível ≥512 MiB, compromisso privado ≤256 MiB e 120 s por experimento/replay.
Não são proteções contínuas nem garantia de deadline rígida. Bytes e entradas
modeladas não equivalem a RAM física, WorkingSet ou compromisso privado.

Consolidação final única após revisão: 1.836 IDs anteriores e 48 novos, total 1.884.
[Resultados efetivos, IDs e integridade](SF_O12_8E5_VALIDATION.json), preservação dos
201 históricos e catálogo 53/30, UTF-8 estrito e hashes dos arquivos da base.

## Limitações e próximo gate

Histórico/provas permanecem quentes; auditoria, resolução e replay são integrais,
sem O(delta), persistência ou checkpoint. JSON/hash individual 1 MiB, Tape/Fixture
128, referências 4.096, fontes e calendários/codec conservam seus limites.
Não há scheduler de expiração, adapter de relatos reais, confirmação automática de
corretora, reconciliação geral de fatos externos tardios ou fontes dinâmicas sem nova
admissão. O produtor delimitado recusa terminais/relatos tardios e preserva fatos;
o contrato B de quarentena permanece disponível em seu domínio histórico.

[Preparação documental da E.6 e futuras interfaces F](SF_O12_8E5_NEXT.md).
Segmentação física, índices autenticados e checkpoints continuam somente propostos,
sem implementação antecipada. Sem subagentes, CAS, novas cotas, MT5/Rico/MCP MT5,
MQL5, backtests nativos, GeraSet/Uni.mql5, posições/risco/PnL/netting/hedging ou merge.
Encerrar após commit/push e Git limpo, aguardando avaliação humana.
