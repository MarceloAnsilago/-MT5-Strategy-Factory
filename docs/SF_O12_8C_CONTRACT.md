# SF-O12.8C — arquitetura e contrato do modelo causal

07/12/2026, America/Sao_Paulo. Implementação isolada
`strategy_factory/market_simulation_v1.py`. Versões: `sf-market-simulation-1`,
`sf-market-observations-1` e `sf-market-lifecycle-projection-1`.
[Autorização](SF_O12_8C_AUTHORIZATION.md). Adoção:
`Model(IntentSource_B, opt_in=True)`; não há ativação automática por A/B.

## Arquitetura e integração com A/B

Model reconstrói a fonte A original, usando Definition/Consumer/metadados e os
pares Decision/Spec do IntentSource B. Não admite uma Intent montada pelo chamador
como prova. Preserva os contratos A/B/C/D operacionais O12.7 e todos os runtimes.
Somente tickets Buy Market/Sell Market podem ser resolvidos; Stop, Limit e Stop
Limit são rejeitados sem substituição ou criação de gatilhos.

Separam-se Request/Ticket, Observation/Tape, Policy, Pool/Consumption, Result,
Produced e estado resultante B. Não se cria outra enumeração de estados ou máquina
financeira. State, Fill, Event, Audit, identidades de ordem e toda evolução são
os tipos e a implementação `order_lifecycle_v1.py` aprovados.

A B v1 admite apenas manifestos synthetic_fixture e permanece **inalterada**.
A interface versionada da C produz `Produced(origin=market_model_simulation)` com
producer, execution, observation e consumption. Seu `event` é a projeção estrutural
B, selada em manifesto de nome `model:<execution>` e proveniência
`sf-market-simulation-1:<execution>`. Origin interno synthetic_fixture identifica
exclusivamente o formato aceito pela B; não é apresentado como origem do resultado C.
Este adaptador não afirma que B v1 autentica ou executa o modelo C nativamente.

Não se aceita uma fixture manual como resultado C: `run` recebe somente Request e
Tape, deriva quantidades/preços/eventos e chama B.Book.apply. O hash de execução
vincula versão, solicitação/política, prefixo probatório da cotação e contexto causal
anterior, inclusive o consumo de liquidez. Cada Produced
liga o Event B à observação e, em fills, ao consumo específico. Replay refaz o modelo
e verifica a projeção e suas transições. Não há entrada pública para injetar fills
ou estados arbitrários no modelo.

Cada execução usa uma Book B privada com manifesto completo dos eventos gerados.
Apenas os estados das intenções daquele Request pertencem a essa Book. Uma intenção
é resolvida no máximo uma vez (FOK/IOC encerram o pedido); estados de outras intenções
existentes na Book B ficam registrados e não são promovidos. Model.states retorna
o State da Book proprietária, ou State B inicial registrado. Não escreve diretamente
um estado executado/cancelado. Essa composição evita mudar a admissão histórica B
e permite extensão de cotações sem reescrever auditorias de execuções anteriores.
Retenção duplicada das fontes/Books B é cobrada e limita capacidade; não é cache global.

## Contrato de observações

Observation imutável contém observation_id, instrumento, provedor, dataset/revisão,
observed_at, available_at, sequência/domínio causal, Bid/Ask/Last opcionais,
quantidade disponível e identidade de liquidez por lado, unidade, hash dos metadados,
market_open, continuous, origin, provenance, source_reference, evidence, kind/version.
Não contém OHLC nem converte volume de candle em quantidade executável.

`observation(row)` sela a declaração por SHA-256 do conteúdo, com evidence vazio.
Isso verifica integridade e vínculos, não autenticidade econômica. Origin distingue
synthetic/observed/authenticated no contrato; **somente synthetic é admitido pelo
modelo inicial**. Os demais são recusados até existir um protocolo próprio de origem.
As fixtures não são especificações atuais de corretora nem dados autenticados.

Tape fixa provedor/dataset/revisão, coverage_from/coverage_until e tuple de até
128 observações. Os IDs são únicos; cada prova precisa corresponder integralmente
ao conteúdo. As linhas devem pertencer à fonte e cobertura declaradas. Cobertura
e continuous são declarações sintéticas de completude, sem prova de completude de
um feed real. O chamador preserva Tape e referências originais para resolver provas.

Toda entrada é validada e cobrada, inclusive linhas futuras retidas pelo chamador.
Só o prefixo disponível até as_of participa da seleção e identidade semântica.
Prefixo canônico fixa fonte, início da cobertura, fim limitado a as_of e linhas
com available_at ≤ as_of. Extensão futura válida e dentro das cotas mantém os mesmos
resultados/IDs do prefixo anterior. Alterar/remover o prefixo comprometido é rejeitado.
Uma extensão excessiva pode bloquear por capacidade, sem promover confiança parcial.

## Solicitação e política causal

Request declara key, submitted_at, as_of, sequence/domain, 1–4 Ticket e Policy.
Ticket contém identidade da intenção, FOK/IOC e prioridade opcional explícita.
Request não pode anteceder emissão de nenhuma intenção; revisão/dataset/provedor/
instrumento/unidade/metadados precisam ser compatíveis com a fonte A.

Policy exige todos os campos: latency_ms, max_age_ms, selection
first_eligible_at_delivery, same_timestamp sequence_or_block, competition
unique_priority/reject_conflict, slippage synthetic_zero/adverse_ticks,
slippage_ticks, price_normalization reject e costs unavailable. Não há defaults
financeiros no construtor. Latência/idade são inteiros 0–60.000 ms; slippage é
inteiro 0–1.000 ticks. Solicitação/observação têm sequência limitada e domínio explícito.

Elegibilidade = submitted_at + latência. Nunca se usa observação ocorrida antes da
elegibilidade, mesmo se disponível depois. Só entram linhas disponíveis em as_of;
observed_at ≤ available_at. O modelo escolhe a primeira ocorrência elegível do
prefixo, sem procurar preço melhor. Entrega/ocorrência fora de ordem bloqueia.
Descontinuidade ou cobertura insuficiente permanece indisponível.

**O chamador deve avaliar na entrega dessa primeira cotação elegível**:
available_at da escolhida deve ser exatamente as_of. Uma entrega perdida não
autoriza preencher retroativamente ou saltar para uma cotação posterior. A API
não é um scheduler de polling; uma nova oportunidade exige outra solicitação
explícita ainda não resolvida e elegibilidade adequada. Sem cotação, retorna
unavailable sem publicação de fills, consumos ou estado de ordem.

Idade = as_of − observed_at; acima de max_age_ms é stale/unavailable. Mercado
fechado ou situação de mercado/descontinuidade desconhecida não vira aberto.
Model não usa relógio do sistema nem calendário atual de corretora.

Quando observed_at=elegibilidade, exige sequência posterior à Request no mesmo
domínio causal explicitamente declarado. Observações simultâneas exigem sequências
distintas e domínio compatível; escolhe-se a menor sequência causal, não menor Ask
ou maior Bid. Ausência/empate/incompatibilidade bloqueia. São relações declaradas
verificáveis na fixture sintética, sem autenticação de ordenação de um feed real.

Eventos de proposta/início/ack projetados registram ocorrência submitted_at; sua
disponibilidade é as_of, quando o certificado completo do produtor está disponível.
Aceite/rejeição/fill/cancelamento ocorrem e ficam disponíveis em as_of. Assim a prova
do modelo que usa a cotação não é declarada disponível antes dela. Sequência B
explicita as fases de processamento idealizado; não é uma simulação de transporte.

## Preços, spread e slippage

Buy usa Ask elegível; Sell usa Bid. Last nunca substitui um dos lados. Lado exigido
ausente permanece indisponível; ausência do lado oposto mantém spread indisponível,
sem inventar spread zero. Bid>Ask, preço não positivo/não finito/fora de tick,
unidade, metadado ou provedor incompatível são rejeitados.

Price preserva referência A, Bid/Ask observados, spread em preço/pontos/ticks quando
ambos existem, base do lado escolhido, slippage, preço simulado, observação e custos
financeiros None. Point size e tick size são independentes. As conversões de spread
usam metadados fixados e aritmética decimal; não se converte unidade de quantidade.

Synthetic_zero exige zero ticks explicitamente e só demonstra teste controlado.
Adverse_ticks acrescenta ticks×tick_size ao Ask de compra e subtrai do Bid de venda.
Valida o resultado pela grade, sem arredondamento silencioso; preço não positivo
é rejeitado. Spread já está no lado Bid/Ask e não é somado novamente. A C não usa
close/high/low de sinal, Last, melhor preço posterior ou preço solicitado como fill.
Gaps de preço são preservados na cotação elegível, sem preencher no preço anterior.

Comissão, taxa, swap, custo de liquidez e demais custos permanecem **None**. Há
campo reservado para custos explícitos futuros; nenhuma função de lucro líquido,
patrimônio, exposição, margem ou posição foi implementada. Slippage é hipótese do
modelo, não observação de um fill real. Contextos decimais locais preservam a
aritmética A/B; resultado não depende do contexto decimal ambiente.

## Liquidez e políticas de preenchimento

Pool é identificado por versão, fonte/revisão, instrumento, metadados, lado e chave
de liquidez declarada. Capacidade, preço-base, unidade e metadados têm fingerprint
de conteúdo. Repetir a chave em nova observação não renova o volume; divergência
de conteúdo é rejeitada. Renovação requer uma nova identidade explicitamente
declarada, não inferida do relógio, do volume de candle ou da mudança de preço.

O escopo de consumo é **uma Model sequencial em memória**, compartilhada entre
todas as intenções da fonte e execuções nela admitidas. Models distintas são
experimentos independentes, sem promessa de liquidez global compartilhada. Não
há garantia de consumo após reinício. Bid e Ask têm disponibilidades próprias;
não se inventa profundidade adicional de book.

Quantidade disponível é obrigatória por lado utilizado; None não vira ilimitada
nem zero. Quantidade zero é uma declaração distinta. Valores negativos ou fora
do passo são rejeitados. Fill só usa min(solicitada normalizada, capacidade−consumo).
Consumption tem identidade própria vinculada a execução, pool, intenção e observação;
o somatório nunca ultrapassa a capacidade. Novo cálculo usa a capacidade restante.

| Política | Comportamento demonstrado |
| --- | --- |
| FOK | Se todo o pedido couber, aceita e preenche integralmente; senão rejeita solicitação, sem consumir |
| IOC | Aceita; preenche o disponível, quando positivo; produz pedido e confirmação simulados de cancelamento do restante |
| RETURN | Reservada; rejeitada nesta versão, sem manter remanescente ativo |

IOC com zero liquidez aceita e cancela todo o pedido, sem fill. Parcial IOC preserva
o fill e a quantidade cancelada separadamente. Essas políticas são comportamentos
do modelo sintético, sem alegar suporte por instrumento/corretora ou equivalência MT5.
Não se implementam mecanismos gerais de validade/cancelamento/substituição da E.

Tickets que competem pelo mesmo pool em um Request exigem prioridades inteiras
distintas sob unique_priority; maior prioridade consome primeiro. Reject_conflict,
prioridade ausente ou empate bloqueiam, mesmo sem publicação parcial. Grupos de
liquidez independentes não recebem preferência financeira por sua ordenação canônica.
Requests separados que consomem o mesmo pool no mesmo instante exigem sequência
causal crescente e mesmo domínio; formas UTC equivalentes não contornam essa regra.

## Identidade, estados e publicação

Execution ID = SHA-256 de versão, Request integral, prefixo utilizado e hash do
contexto causal anterior (Records/Results, pools, watermark/prefixo e raízes B).
Result.causal_context expõe esse vínculo. A mesma solicitação/cotação em históricos
de consumo diferentes tem identidade de execução diferente; retry confirmado mantém
o contexto original. Chaves de
Request pertencem à Model; reutilização admitida com conteúdo/prefixo divergente
é rejeitada. IDs de evento, solicitação, tentativa, venue/fill e Consumption são
determinísticos e separados. Venue/fill projetados usam synthetic:, requests usam
local:, conforme B. Identidade de observação vincula todos os seus campos/prova.

Repetição do mesmo Request/prefixo confirmado retorna idempotent e os eventos
anteriores, sem novo fill/consumo/head. Retry pode fornecer extensão futura válida.
Novo Request para uma intenção já resolvida é rejeitado. Falhas/unavailable/blocked
não registram solicitação financeira; o chamador preserva resultados dessas
tentativas para replay. Idempotência cobre admissões concluídas, voláteis.

run prepara planos, consumo de pools, Books B, eventos, preços e resultado em cópias
privadas. Todo evento precisa ser applied pela B; erro ou blocked descarta todas
as mudanças, inclusive fills privados já preparados em uma Book. Após reserva e
integridade do estado composto, uma única troca de head publica Result, Books B,
consumo, IDs e provas. Não há efeitos financeiros externos nem publicação parcial
quando o segundo ticket ou uma etapa tardia excede cota.

## Orçamento e replay

Mantêm-se 256 registros combinados, 100.000 entradas modeladas, 2.000.000 unidades
de trabalho, 1.048.576 bytes canônicos/probatórios e 4.096 referências. Novos limites
adicionais são até 4 tickets/Request, 128 observações/Tape e 8 operações no replay.
Não concedem outro orçamento. A criação reconstrói A com os recursos restantes.
Cada Book B e transição recebe somente o trabalho/entradas/bytes/registros restantes.

Retenção conta fonte A, estados registrados, Books B com suas fontes A, manifestos,
eventos, fills, auditorias, resultados, observações, pools, consumos e temporários.
Não se deduz custo por compartilhar um objeto Python. Entradas e trabalho de
etapas sequenciais B são somados conservadoramente. Bytes de scratch B usam seu
maior pico, pois as etapas são sequenciais; bytes C retidos/temporários são cobrados
separadamente. Não se trata tráfego cumulativo de buffers transitórios como se
estivessem todos vivos simultaneamente. Essa distinção não concede cotas novas.

Modelo adicional C: 256+ceil(bytes/16) de trabalho e 64+ceil(bytes/512) entradas
por material canônico, bytes integrais; 64 entradas por registro retido; reserva
antecipada de 1.024 unidades e 64 entradas por linha da Tape, incluindo futuras,
além da serialização/validação/hash da Tape e prefixo. Referências acumulam fonte,
observações, Books e resultados, sem orçamento independente por ticket.

[Medições](SF_O12_8C_COST.json) distinguem individual, criação, cumulativo e replay.
Reserva bloqueada pode exceder a cota como tentativa, sem capacidade aceita. Duas
IOC com pedido 10+10 e liquidez 15 foram integralmente bloqueadas em **106.132
entradas tentadas**, sem publicação. Não se infere homologação de lotes maiores;
esse limite pequeno é explícito e não motivou refatoração nem ampliação de cotas.
Tracemalloc é separado, sem equivalência a RSS ou entradas modeladas.

`replay(source, pairs, expected=results, opt_in=True)` reconstrói A, cotações,
políticas, projeções e transições B desde o início, na sequência original. Compara
Result completo sem custo, estados, pools e provas; criação e operações dividem
teto cumulativo de trabalho de 2.000.000. Falha/divergência/bloqueio não promove
replay verificado. Source, Tape, Request e Results originais devem ser preservados
pelo chamador. JSON de replay é diagnóstico, não persistência/restauração da F.

## OHLC, limitações e rollback

Modelo OHLC foi avaliado e **adiado**. Cotação, abertura, fechamento e intervalo OHLC
não são equivalentes; OHLC isolado não revela ordem intrabar, spread ou liquidez.
Sem contrato separado não se admite kind ohlc, execução em abertura futura ainda
indisponível ou trajetória intrabar inventada.

Somente cotações sintéticas, PETR4 e referência integral; multiativo não homologado,
sem adaptador operacional geral experimental. Persistem uma transição operacional
C por decisão e todas as ressalvas O12.7/A/B. Sem ordens reais, gatilhos pendentes,
posição, netting/hedging, risco, stops/targets/trailing efetivos, lucro/patrimônio,
persistência, CAS novo, cache global, scheduler, MT5/Rico, compilação ou backtest
nativo. Não substitui o Strategy Tester. Rollback: não instanciar Model; todos os
caminhos anteriores permanecem inalterados. D–H e O12.9 não iniciadas.
