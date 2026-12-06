# SF-O12.7C — transições operacionais determinísticas offline

Contrato opt-in `sf-operational-transitions-1`, em
`strategy_factory/operational_transitions_v1.py`. `Engine(definition, consumer,
opt_in=True)` conserva A/B e todos os runtimes anteriores inalterados. A/B continuam
independentes; nenhuma AST matemática, fórmula, cota ou CAS foi modificada.

## Arquitetura e função de evolução

`Definition` declara estados abstratos, estado inicial, `Rule`s, parâmetros fixos
tipados e política de conflito. `Decision(at, inputs)` declara o instante causal e
os pedidos verificáveis. O motor possui um head privado com State, memória B,
consumos A, auditoria e índices de idempotência. Não recebe checkpoint matemático
como estado operacional, nem importa um head arbitrário do chamador.

`_prepare(head anterior, decision)` calcula um head candidato sem alterar o anterior.
Depende apenas de definição/Consumer/limites fixos e desses argumentos. `preview`
devolve o mesmo Outcome que step produziria, sem publicar nada, nem telemetria no
motor original. `step` publica o único novo head após sucesso completo. Não depende
de relógio implícito, aleatoriedade, ordem de dicts, callbacks ou efeitos externos.
Verificação herdada pode ler recursos locais versionados de calendário; não há
operações externas de negociação ou escrita de estado persistente.

Cada candidato usa uma cópia privada de `Memory` B. `capture` B admite/verifica o
evento, resolve OHLC e prepara consumo e registros. Guardas numéricas delegam a
`sf-memory-math-1`/sf-types-9. Só o candidato escolhido é publicado. Os demais não
consomem eventos nem deixam memória no motor. Falha de qualquer prova necessária,
guarda, conflito ou reserva abandona todos os candidatos. last_cost é diagnóstico,
não estado operacional publicado. Atomicidade é de uma única thread em memória.

## Estados e ações declarativas

Até oito nomes de estado e 16 regras, com alcance potencial calculado do inicial
pelas arestas declaradas. A análise não tenta provar satisfatibilidade matemática.
Nomes de execução financeira (awaiting_execution/active/closed/position/position_open/
execution) são reservados. Não há uma sequência de fases fixa para toda estratégia:
as fixtures usam máquinas de um, dois e três estados, incluindo ciclos entre decisões.

Rule vincula source, target, nome do input disparador, tipo de disparo, ação,
guarda, alias e eventual prioridade. Ações fechadas:

| Ação | Política |
|---|---|
| preserve | Preserva aliases/valores; pode mudar para estado de espera ou permanecer |
| capture | Associa alias livre a novo sinal nativo admitido |
| replace | Exige alias anterior; invalida seus registros e aponta para novo sinal |
| invalidate | Marca registros do sinal invalidated e retira seu alias ativo |
| expire | Marca expired e retira alias, mediante condição temporal obrigatória |
| reset | Exige allow_reset e destino inicial; invalida aliases ativos e os remove |

Não existe sobrescrita de OHLC, alteração implícita de sinal, reinicialização de
indicador ou exclusão de provas. Lifecycle troca somente o rótulo do MemoryRecord;
seu Value original, Signal B, evidência e consumo A são retidos. Changes guarda chave,
estado anterior/novo e referências probatórias. Reinicialização lógica não apaga
auditoria, consumos, geração ou histórico. Não há eviction por pressão de memória.

Até oito aliases ativos vinculam `(namespace A, event_identity)` e nomes de registros.
`trigger` é alias temporário reservado para ler o candidato nas guardas antes de
autorizar captura/substituição. Eventos de controle também preservam sua captura B
para replay, mas só ganham alias se a ação assim declarar. Não representam posições.

## Condições, parâmetros e contexto temporal

Inputs são event, condition ou observation. Todo input disparador deve vincular a
decisão explícita, instrumento/calendário declarados e namespace Consumer da estratégia,
versão, instância, revisão/proveniência e partição. Regras produtoras independentes
podem coexistir dentro desse namespace, sem compartilhar consumos por valor numérico.

Guardas são objetos fechados: Truth, BooleanInput, Predicate, Logic e After.
Predicate aceita matemática binária B com Slot(alias,name), Parameter(name),
Current(input) e literais tipados. Current exige observation e verifica/reexecuta seu
Request. Para um disparador já verificado, BooleanInput reutiliza a prova da admissão.
Parâmetros são até 16 literais fixos aprovados; não há código, eval ou linguagem livre.

Logic suporta and/or/not e avalia todos os operandos necessários, sem esconder
indisponibilidade sob False. Predicate precisa resultar em booleano tipado. Ausência,
valor indisponível, rejeição e bloqueio têm resultados distintos. Zero, False e
memória expirada não são promovidos a sinal/condição disponível.

After(seconds, alias) usa UTC explícito e a publicação operacional do sinal como
origem do atraso; não expira retroativamente desde o candle de origem de um pivô.
Todos os caminhos verdadeiros de uma guarda expire devem depender positivamente
de After para o próprio alias. OR com true e NOT de After não contornam essa exigência.
Não há relógio implícito nem contagem de candles por diferença de minutos.

Cada Predicate opera em um único Consumer produtor, por compatibilidade com B.
Logic pode combinar predicados de produtores distintos. Aritmética cruzando produtores
num único Predicate não é homologada nesta versão. Unidades/instrumentos seguem B;
não se converte implicitamente ticks/points em preço/distância.

## Condição persistente não é evento

condition exige Request com mode=persistent e Rule com política once_per_decision.
True disponível pode habilitar transição conceitual novamente em outra decisão;
não cria native_event, consumo A ou candle fictícios. Na mesma decisão, a avaliação
é idempotente por expressão/namespace/instante. Capture/replace de sinal por simples
persistência são recusados. False não gera transição; Missing não vira False.

Não há reentrada financeira, preenchimento de ordem ou múltiplas posições. A política
conceitual aqui declarada não muda a semântica dos operadores A–E nem eventos A.

## Identidades, simultaneidade e ordem

State vincula namespace, definição, phase, aliases, geração, decisão, watermark de
disponibilidade nativa, identidade da memória e raiz da auditoria. Receipt vincula
estado anterior/novo, regra, versão, parâmetros, disparador nativo ou avaliação de
condição, decisão, definições, provas e mudanças de ciclo de vida.

A identidade é hash canônico do material completo de transição. O material inclui
todos os inputs disparadores verificados, seus Consumers/eventos, condições avaliadas,
evidências de candidatos não escolhidos e observações utilizadas. A cadeia vincula
estado anterior e raiz anterior sem dependência circular. future_effects é sempre
tupla vazia; valores/estados dependentes de execução continuam indisponíveis.

O status accepted no material de um candidato descreve admissão na cópia privada,
não consumo comprometido. Só o evento escolhido indicado por Receipt.native_event
é publicado no ledger; candidatos suprimidos continuam não consumidos.

Ordem de declarações/inputs não escolhe regra. Se há exatamente um candidato
habilitado, ele é aplicado. Se há vários, conflict=reject rejeita; conflict=priority
exige prioridades inteiras explícitas e maior prioridade única. Empate é rejeitado.
intent buy/sell é anotação auditada, nunca critério implícito de desempate financeiro.
Ordenação lexical aparece apenas na canonicalização/apresentação, não na escolha.

Esta versão limita a **uma transição comprometida por decisão**, para qualquer máquina.
Não há execução automática de arestas encadeadas. chain_limit diferente de 1 é
recusado; tentativa de estender uma decisão já comprometida é rejeitada. Ciclos entre
decisões causais distintas são permitidos; ciclos ilimitados na mesma decisão não.

Decisões anteriores à última comprometida são rejeitadas. Evento nativo novo com
disponibilidade anterior ao watermark global da instância também é rejeitado, mesmo
quando chega numa decisão posterior. Duplicata verificada mantém o consumo anterior
e não muda estado, registros ou auditoria, inclusive após reset lógico. Nova consulta
M5 do mesmo H1 continua a mesma identidade A. Não existe reordenação silenciosa.

## Auditoria, verificação e replay

verify_receipts verifica cadeia, escopo, hashes, metadados, efeitos vazios e memória
final com orçamento. É verificação de integridade, não autenticação de mercado nem
substituto para resolver provas de origem. replay reconstrói motor inicial e executa
as Decisions originais verificáveis; compara-se State/Receipts/MemoryRecord e IDs.
ReplayResult.verified só é true se todas as decisões tiverem resultados legítimos e
a verificação final couber nas cotas. Falta/adulteração de prova impede esse resultado.

O replay completo tem também teto cumulativo de 2.000.000 unidades, incluindo a
verificação final. Resultado parcial de replay bloqueado/rejeitado é diagnóstico,
sem promoção como sequência verificada ou publicação num motor externo.
O arquivo SF_O12_7C_REPLAY.json é evidência diagnóstica reproduzível pela fixture,
não formato de importação/restauração persistente.

## Orçamento combinado

Preservados 100.000 entradas modeladas, 2.000.000 unidades por decisão e por chamada
de replay, 1 MiB canônico/probatório e 4.096 referências. Eventos, registros B,
auditorias, aliases e estados temporários entram no limite combinado de 256 registros.
Auditoria adicional: até 128 recibos, 32 KiB por material. Inputs: até 8; guardas:
32 nós/profundidade 8; estados/regras/parâmetros/aliases têm os limites acima.

Cada chamada B recebe somente os recursos restantes do orçamento C. Custos de
candidatos concorrentes, guardas, provas, retenção, estados antigo/novo, fingerprints,
auditoria e temporários são acumulados. Uma operação não recebe 2 milhões para cada
ramo. Fingerprints e integridade também são cobrados; quotas não podem ser ampliadas.
Modelo adicional usa 64 entradas por auditoria/alias e 128 por par de estados/novo
recibo, além dos custos de B e das mudanças de lifecycle. Bytes canônicos processados
incluem cópias/retomadas de metadados; não são bytes físicos únicos ou RSS.

Memoização existe apenas durante a decisão, para o mesmo predicado, disparador,
Consumer e contexto imutável. Não compartilha resultados entre avaliações ou motores.
Evita replay matemático redundante sem dispensar as provas iniciais. Não é cache global,
scheduler ou retomada incremental. Reserva bloqueada pode exceder a cota como custo
tentado, sem significar trabalho/capacidade aceitos.

## Limites e preparação exclusiva da D

Permanecem memória volátil, single-thread, PETR4-only, integral-only operacional,
limites de escala O12.6 e origem de mercado não autenticada. Nenhuma homologação
de throughput, longas sequências ou escala geral é inferida das fixtures pequenas.
Não há garantia de consumo único após reinício, ordens, posições, stops, targets,
trailing, persistência, CAS novo ou máquina de execução financeira.

A D precisará vincular atomicamente State, memória B (inclusive lifecycle e sinais
arquivados), consumos A, índices de idempotência, recibos/material, aliases, geração,
ordem/watermarks, versões/definição/parâmetros, revisões e provas resolvíveis de todos
os inputs, inclusive candidatos não escolhidos. Precisará de detecção de corrupção,
publicação parcial, recuperação após interrupção e replay autenticado da origem
admitida. Um checkpoint matemático ou hash isolado não restaura isso.
Nenhum mecanismo de escrita/importação/restauração D é implementado nesta entrega.
