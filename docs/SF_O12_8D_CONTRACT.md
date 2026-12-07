# SF-O12.8D — contrato experimental de pendentes

07/12/2026, America/Sao_Paulo. Base `6d483e6`. Contrato
`sf-pending-orders-1`, ponte `sf-pending-lifecycle-projection-1`;
implementação `strategy_factory/pending_orders_v1.py`.
[Autorização integral](SF_O12_8D_AUTHORIZATION.md),
[aprovação C](SF_O12_8C_APPROVAL.md). Opt-in obrigatório:
`Model(IntentSource_B, opt_in=True)`. Nenhum caminho histórico é ativado.

## Camadas e autoridade

Intenções A são reconstruídas desde Definition, Consumer, metadados e pares
Decision/Spec originais. Tipos, validade, preços originais/normalizados,
memória operacional, fórmulas e evidências A/O12.7 são preservados.

Admission contém chave, instante, sequência/domínio, 1–4 tickets C e Policy D.
Evaluation identifica uma observação original por ID e sua entrega `as_of`.
Tape/Observation/Price/Pool/Consumption são os tipos C, sem extensão OHLC.
Order retém vínculos de monitoramento, não outro estado financeiro. Toda
evolução execution/submission/cancellation/reconciliation e todo Fill são B.

Separam-se intenção, solicitação, aceite sintético, pendência, observação,
condição, Activation, elegibilidade, tentativa, fill, consumo e estado B.
Market também pode ser admitida neste experimento para disputar os mesmos
pools; não se compartilha liquidez entre duas Models independentes.

## Política fechada e admissão

Policy exige execution C integral, admission=`reject_marketable`,
stop_limit_relation=`pullback`, activation_fill=`next_observation`,
validity=`gtc_only`. Não existem defaults financeiros no construtor.

Admissão usa a última cotação entregue naquele instante, com idade máxima,
origem sintética, mercado/continuidade conhecidos e metadados compatíveis.
No mesmo timestamp, cotação deve preceder solicitação por sequência explícita
no mesmo domínio. Esse preço serve somente à admissão, nunca ativa ou preenche.
Não existe validação nativa de corretora, stops level, margem ou suporte de tipo.

Buy Stop é recusada se Ask >= stop na admissão; Sell Stop se Bid <= stop.
Buy Limit é recusada se Ask <= limit; Sell Limit se Bid >= limit.
Stop Limit segue a admissão Stop. Modelo pullback exige limit <= stop para
compra e limit >= stop para venda, inclusive igualdade; não é regra universal
de corretora. Validades session/until/candles são explicitamente rejeitadas.
GTC representa permanência somente nesta sequência finita; não implementa
cancelamento geral, expiração, renovação ou relógio da E.

## Observação e ordenação

Reutiliza validação/esquema/prova sintética C, identidade de fonte/revisão,
instrumento, unidade, preço em tick, Bid/Ask não cruzados e metadados disponíveis.
Last nunca substitui Bid/Ask. Liquidez negativa ou fora de passo é inválida;
desconhecida continua distinta de zero. Sem preço/lado/mercado/continuidade,
avaliação retorna unavailable e não publica. Origem observed/authenticated
não é aceita como evidência econômica autenticada.

Tape tem até 128 linhas; toda entrada, inclusive futuro, é validada/cobrada.
Só seu prefixo disponível participa da decisão/identidade. Ocorrência e entrega
não podem regredir; observações simultâneas exigem domínio e sequência crescentes.
A avaliação deve ocorrer na entrega da próxima observação elegível, sem pular
uma observação perdida nem selecionar retrospectivamente um preço melhor.
Uma observação ocorrida antes da admissão/elegibilidade nunca dispara a ordem,
mesmo quando entregue posteriormente. Igualdade temporal sem ordem verificável
bloqueia. O prefixo anteriormente comprometido não pode ser removido/alterado.

Latência C é aplicada após admissão e novamente após disponibilidade da ativação.
Observações anteriores à elegibilidade são ignoradas como oportunidades financeiras.
Na igualdade com o limiar temporal exige-se também sequência posterior verificável
segundo a política sintética conservadora. Idade é disponibilidade menos ocorrência.
Não há relógio do sistema, scheduler ou acompanhamento contínuo de corretora.

## Stop, Limit e Stop Limit

Buy Stop ativa em Ask >= stop; Sell Stop em Bid <= stop. Activation é única,
retém observação, ocorrência, disponibilidade e Normalized original do stop.
O evento B activated representa processamento na entrega; Activation distingue
a ocorrência da cotação dessa disponibilidade. Ativação nunca consome liquidez.

Nesta versão **Stop e Stop Limit sempre exigem outra observação** para executar.
Após Stop, tentativa usa Ask/Bid elegível posterior e slippage C declarado;
gap não preenche no stop. Após Stop Limit nasce somente uma identidade de fase
Limit, vinculada à mesma intenção/ordem B, sem transformá-la em Market ou
fabricar uma segunda intenção. Activation retém preços stop e limit completos.

Buy Limit/fase Limit exige Ask <= limit; Sell exige Bid >= limit. Preço candidato
é lado observado + slippage adverso explícito em ticks. Compra acima do limite
ou venda abaixo dele não preenche, não cancela nem consome: aguarda outra
observação, com motivo `limit_price_incompatible_slippage` quando aplicável.
Melhoria de preço é preservada, sem clamp para o limite. Não se promete fila,
prioridade de bolsa ou fill só pelo toque. Price registra candidato, não fill.

Gap favorável usa preço efetivamente observado permitido. Gap através do stop
sem limit executável apenas ativa e aguarda. OHLC foi adiado; máxima/mínima de
candle não prova sequência, liquidez ou fill. Os candles congelados somente
produzem níveis da intenção, sem determinar trajetória intrabar de execução.

## Liquidez, FOK e IOC

_quote C define identidade do pool por fonte/revisão/instrumento/metadados/lado/
chave e fingerprint de capacidade/preço/unidade. Repetir chave não renova volume;
conteúdo divergente é rejeitado. Pool guarda capacidade/consumo; Result e
Consumption preservam observação, quantidade, unidade, lado via intenção e ID.
Consumo de todas as ordens admitidas é compartilhado numa Model volátil.

Ordem executável FOK insuficiente recebe order_rejected B sem consumir. IOC
preenche o disponível positivo e confirma cancelamento sintético do remanescente,
inclusive zero; esses eventos são exclusivamente a disposição da tentativa IOC,
não implementação do cancelamento solicitado/expiração da E. RETURN é rejeitada.
Não se afirma suporte nativo dessas combinações de pendentes e FOK/IOC.

Concorrentes executáveis no mesmo pool requerem prioridades inteiras distintas
0–255 e unique_priority; maior prioridade primeiro. Ausência/empate/reject_conflict
bloqueiam atomicamente. Não há preferência financeira por identidade lexical.
Os planos são calculados, mas a barreira de capacidade pode impedir publicação:
duas IOC e Market/Stop mistos ainda bloqueiam, conforme diagnóstico separado.

## Ponte versionada, identidade e publicação

Arquivos A/B/C permanecem inalterados. A ponte privada reconstrói B.Book com
fonte A original e manifesto completo do produtor, incluindo eventos anteriores
com mesmos bytes/provas/source e novos eventos. Preserva a identidade de venue
vinculada à fonte; não injeta State, Fill ou quantidade diretamente em B.
Somente resultados applied de B são aceitos para publicação D.

Como a raiz inicial B vincula o manifesto completo, sua rematerialização pode
mudar raízes/audits anteriores, sem mudar eventos/estados reexecutados. D não
alega continuidade inalterada da raiz B: certifica explicitamente raiz B anterior,
nova raiz e manifesto, sob o contexto D anterior. Results já publicados ficam
imutáveis. Replay reexecuta esse protocolo completo; fixture B manual não é
entrada pública da D nem prova de resultado D.

Identidade da operação vincula versão, comando, prefixo e contexto anterior
(records/results, pools, ordens, watermark e raízes B). Ordem, admissão, avaliação,
ativação, fase Limit, eventos, fill, consumo e resultado têm IDs determinísticos
distintos. Origem pública é pending_model_simulation. Eventos B preservam seu
formato synthetic_fixture como projeção explícita, não execução real.

Retry exato de comando confirmado retorna idempotent, inclusive depois de outras
entregas; divergência de conteúdo/prefixo é rejeitada. Observação já avaliada sob
novo envelope não reativa/não preenche novamente. Estratégia/instância/versões
fazem parte da intenção e dos vínculos. Não há garantia após reinício.

Preparação privada inclui ordens, eventos, B.Books, resultados, identidades e pools.
Reserva/integridade de todo o candidato precedem troca única de head. Falha
de causalidade, integridade ou capacidade descarta tudo. Uma ativação bem-sucedida
sem fill fica registrada; não se confunde com operação blocked sem publicação.
`last_cost` é diagnóstico e não altera fatos financeiros.

## Orçamento, replay e limitações

Tetos originais: 256 registros, 100.000 entradas, 2.000.000 trabalho,
1.048.576 bytes canônicos/probatórios, 4.096 referências. Nenhum teto é ampliado.
Limites adicionais: 4 tickets, 128 observações/eventos e 8 operações por replay.
Retenção/cópias/temporários D, fontes A e rematerialização B são cobrados usando
o orçamento combinado C. Scratch sequencial usa pico; trabalho/entradas somam.
O replay compartilha o teto cumulativo de trabalho, sem orçamento novo por turno.

`replay(source, operations, expected=results, opt_in=True)` reconstrói A/B/D e
compara resultados completos sem custos, incluindo estados, eventos e pools.
Não importa JSON como restauração; chamador preserva fontes/intenções/observações/
políticas/evidências originais. Extensão futura válida conserva resultados do
prefixo; extensão além da capacidade pode bloquear integralmente.

[Custos](SF_O12_8D_COST.json), [replay](SF_O12_8D_REPLAY.json) e
[gargalo/proposta sem implementação](SF_O12_8D_CAPACITY.md). Capacidade pequena
não é homologação de escala. D possui cobertura funcional individual, mas os
cenários concorrentes fundamentais bloqueados impedem considerá-la integralmente
concluída/aprovada. A correção depende de autorização humana localizada.

Persistem todas as ressalvas O12.7: referência integral, PETR4 único ativo admitido,
multiativo não homologado, sem adaptador operacional geral dos runtimes experimentais,
sem autenticação de mercado ou exactly-once financeiro, sem posições/conta/risco/
lucro/patrimônio/persistência definitiva. Não há alterações CAS, GeraSet, Uni.mql5,
MT5/Rico, MCP MT5, compilação, backtest ou merge. Rollback: não instanciar Model D.
