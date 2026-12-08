# sf-order-validity-1 — contrato funcional E.5

08/12/2026. Camada opt-in `strategy_factory/order_validity_v1.py`, sobre
`sf-profiled-operations-1`, E.2, E.1 e D.1. Seleção obrigatória e explícita de
`BALANCED`; os cinco limites da E.4, suas unidades e guardas são preservados.
Não há alteração de classes globais ou runtimes históricos. O proprietário privado
E.4 recebe métodos da nova camada somente na nova instância E.5.

## API e identidades

`Model(source, profile=BALANCED, opt_in=True)`. `Admission(request, policies)` liga
uma política tipada por ticket à declaração A original. `validity(intent, source)`
extrai os parâmetros declarados; candles exigem também identidade do candle de
referência. Sem política explícita, não se interpreta uma ordem externa como GTC.
O caminho de comandos históricos GTC da E.4 permanece disponível para regressão.
`market=True` conserva a delegação C/IOC Market, sem ampliar seu vocabulário.

`operate(Command, Tape)` admite `expire`, `invalidate`, `revise_request`,
`revise_confirm` e `reported_fill`. `control` reaproveita os comandos E.2 de
solicitação, início, confirmação, rejeição e unknown. `Replacement` vincula uma
ordem cancelada e uma nova intenção A previamente admitida na fonte, com admissão
operacional própria. `apply` e `replay` despacham esses comandos tipados.

Cada comando liga key, ordem, estado B anterior, número de revisão, ocorrência,
disponibilidade, sequência/domínio e provas explícitas. Propostas e revisões têm
hash canônico próprio; revisão registra solicitação, confirmação, estado anterior,
normalizações, preços, quantidade, sequência B, evento e evidências. Mesmo comando
publicado e prefixo retorna idempotent; conteúdo divergente é rejeitado. Falhas e
consultas sem publicação não criam identidades financeiras parciais. Sem promessa
de idempotência após reinício ou de autenticação externa por hash local.

A fonte A e seus Intent originais permanecem íntegros. A projeção operacional
`Projection`, versão E.5, expõe a identidade original da intenção e um hash próprio
da projeção/revisão, sem apresentar campos alterados como novo Intent A canônico.
O par intenção/revisão identifica a autorização efetiva; a referência original
continua resolvível. As declarações A, pedidos e normalizações anteriores não são
reescritos.

## Validade e expiração

Política versionada inclui intenção, início, disponibilidade do calendário, origem,
calendário/revisão por identidade, parâmetros e referência aplicáveis. O calendário
é reconstruído da fonte original admitida e precisa coincidir com a definição A.
Informação declarada indisponível na emissão é rejeitada. Não há calendário universal.

| Política | Regra explícita |
|---|---|
| GTC | Nenhuma expiração temporal artificial; cancelamento continua exigindo confirmação |
| Sessão | Início pertence à sessão identificada; expira no fim do último segmento, não na pausa. Fusos, regras TZIF, feriados, exceções, sessões noturnas e fechamento antecipado vêm da O12.4 |
| Timestamp | Intervalo válido até o limite exclusivo `[início, limite)`; relógio sintético de ocorrência/disponibilidade do comando, sem relógio de parede financeiro |
| Candles | Referência é o candle de sinal recém-fechado; contam-se os N próximos slots elegíveis do timeframe no calendário, com barras efetivamente observadas/fechadas e disponíveis na fonte original |

Para candles, a fronteira é o fechamento do N-ésimo candle seguinte. M15 pode ser
monitorado por relógios/observações mais finos; uma observação não vira um candle.
Lacuna ou cobertura insuficiente retorna unavailable e preserva a ordem: slots
esperados não bastam para provar candles observados. Sessões sem negociação não
criam barras fictícias. Os testes exercitam 1, 3 e 5 candles e origem M15.

`expire` é evento explícito B, com quantidade restante comprovada. Sua ocorrência
precisa atingir a fronteira e estar disponível no comando. Expiração efetiva impede
ativação/fill/revisão posteriores: a tentativa bloqueia até publicar a expiração,
sem escolher uma sequência financeiramente favorável. Não há scheduler automático;
a chamada causal explícita aplica a expiração. A passagem do tempo sem cotação não
é prova de expiração externa: estes são calendários e relógios sintéticos fixados.
Fills anteriores, preço médio e quantidades executadas permanecem no livro B.

## Cancelamento e fatos parciais

E.2 continua produzindo propose_cancel, cancel_started, cancel_confirmed,
cancel_rejected e unknown. Solicitação e início não cancelam; a ordem pode ativar ou
receber fill antes da confirmação. Unknown conserva quantidades e exige reconciliação
B; nova tentativa não restaura confiança implicitamente. Terminais são recusados
pelo produtor sem apagar fills ou presumir reconciliação de fatos externos tardios.

`reported_fill` é declaração sintética identificada, para testar fatos parciais
separados das tentativas IOC/FOK geradas por `evaluate`. Não implementa RETURN nem
altera a rotina IOC histórica. Exige cotação disponível no instante, quantidade
normalizada, remanescente suficiente, fase elegível e preço compatível com Limit.
Stop exige ativação em observação anterior. C valida a cotação/unidade/identidade
do pool e B aplica o fill. O consumo explícito é publicado com o novo pool e o
evento; reuso divergente de liquidez é rejeitado. Estes relatos não certificam regras
de execução de corretoras. Quantidade/preço/identidade dos fills permanecem B.

## Revisões de preço e quantidade

Revisão tem solicitação e confirmação separadas. A solicitação avalia expressão
pelo compilador/memória A/O12.7 existentes: Slot, Parameter, Literal e operações
tipadas. Evidências e disponibilidade do valor são preservadas. Aplicam-se
normalização A, tick, passo, limites, unidade e metadados originais. Matemática
continua sob tetos históricos, mesmo quando o Budget operacional é balanceado.

Preço só admite papéis activation/limit existentes. Stop pendente pode revisar
activation; após ativação, ela é imutável. Limit e fase Limit de Stop Limit podem
revisar limit, preservando relação pullback e fatos anteriores. Solicitação e
confirmação de preço exigem cotação atual, revalidam marketability e fase. Papéis
não suportados são recusados. Não há alteração retroativa ou trailing de posição.

Aumento e redução de quantidade são nova autorização identificada, distintos de
cancelamento. Total normalizado não pode ser inferior ao já executado. Fills que
cheguem entre pedido e confirmação revalidam esse limite; confirmação obsoleta ou
incompatível é rejeitada. Se o novo total igualar o executado, não há novo fill:
o estado financeiro fica preenchido por B, com remanescente zero. Quantidade zero
exige cancelamento explícito. Os valores originais permanecem na fonte/revisões.

Confirmação usa a política versionada `sf-B-revision-policy-1`, em
`order_revision_policy_v1.py`: evento sintético `accepted`, identificado pelo hash
da revisão no motivo, confirma nova autorização. O aplicador B.Book.apply,
admissão de evento, vínculos, sequência, auditorias e transições de fills são os
mesmos B. A extensão B valida confirmação/quantidade e reutiliza integralmente as
invariantes B contra a autorização efetiva identificada; não copia outra máquina
de estados. Um replay B v1 isolado não interpreta esse novo dialeto: é necessário
o replay E.5 com sua política fixada. Sem mudança de semântica silenciosa em B v1.

Uma revisão afeta somente o futuro. A prioridade anterior permanece nas evidências;
a nova prioridade é explícita ou fica indefinida, sem herança automática. Ativação,
fills e consumo anteriores nunca são recalculados. Relatos tardios de revisão/fill
são recusados por este produtor delimitado; reconciliação geral de fatos externos
permanece fora da camada, conservando o contrato de quarentena B existente.

## Substituição e integração

Substituição exige cancelamento confirmado, estado antigo esperado e intenção nova
distinta. Pedido rejeitado ou unknown não permite substituição. A nova ordem passa
por seus metadados, validade/admissão e condições de mercado; não herda fills,
ativação, liquidez ou prioridade. Rejeição da nova admissão conserva o cancelamento
já publicado. Não se presume atomicidade externa de cancelamento mais criação.

Um trigger opcional deve resolver receipt operacional da fonte A, disponível no
instante, com mudanças e vínculo com a transição que produziu a nova intenção.
`invalidate` exige receipt de regra O12.7 com ação invalidate e mudanças ligadas ao
sinal nativo daquela intenção; produz somente solicitação de cancelamento B. Não
basta fornecer um hash inventado. As fontes/batches dessas experiências são pequenas,
fixadas no início e causalmente consultadas por disponibilidade; não há expansão
silenciosa de fontes durante o experimento.

## Publicação, orçamento e replay

Head E.5 acrescenta políticas, propostas, revisões e vínculos de substituição à
representação E.1/D.1. O selo cobre todos esses conteúdos e o perfil original.
Os manifestos B de revisão são selados e cobrados conservadoramente também na ponte,
com seus registros/referências. Planos/intervalos temporários de calendário, provas
de barras, matemática, comandos, estado anterior/candidato e scratch entram no
mesmo Budget. Mantidos 256+ceil(bytes/16) trabalho, 64+ceil(bytes/512) entradas,
64 entradas/registro e contabilidade E.4, sem descontos por hashes iguais.

Toda evolução financeira ocorre em candidato B. O único head global muda após
reserva e selagem completas; E.4 restaura head/selo se houver falha de publicação,
integridade, causalidade ou recursos. Trabalho tentado permanece acumulado. O saldo
não é renovado por revisão, ordem, substituição ou falha.

Replay exige admissão E.4 original, reconstrói todos os comandos e compara resultados
sem telemetria de custo. Auditoria final e resolução continuam integrais, cobradas
separadamente, sem alegação O(delta). Prefixos/segmentos anteriores são resolvíveis.
Replay de prefixo válido não apaga o custo de tentativas negativas do experimento.

Guardas mantidas: 1.024 registros, 200.000 entradas, 4 MiB, 4 M/operação e 64 M
cumulativos; JSON/hash individual 1 MiB, Tape/Fixture 128, referências 4.096,
fontes/matemática/calendário/codec históricos. RAM disponível ≥512 MiB, compromisso
privado ≤256 MiB e 120 s por experimento/replay são verificados nos pontos E.4.
Não há monitoramento físico contínuo ou preempção. A camada é sequencial e volátil.
