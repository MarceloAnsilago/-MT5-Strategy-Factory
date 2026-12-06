# SF-O12.8 — proposta documental de subdivisão

**O12.8 não iniciada e não autorizada. Nenhuma capacidade abaixo foi implementada.**
Proposta para avaliação humana de 06/12/2026, após o
[encerramento formal O12.7](SF_O12_7_CLOSURE.md). Fonte de requisitos:
[preparação da D](SF_O12_8_PREPARATION_FROM_7D.md). Cada subetapa depende de
autorização específica, orçamento preservado e critérios definitivos próprios.

## Fronteiras de evidência

| Camada futura | O que poderá demonstrar | O que continuará exigindo outra evidência |
| --- | --- | --- |
| Intenção operacional | Decisão local tipada e causal de solicitar uma ordem | Não comprova envio, aceite, execução ou posição efetiva. |
| Simulação offline | Resultado de um modelo explícito sobre fixtures e hipóteses auditáveis | Não comprova preço real, fila, liquidez, slippage ou comportamento da corretora. |
| Confirmação de execução | Evento externo identificado/autenticado e reconciliado, se futuramente autorizado | Ack de recebimento/aceite não é fill; estado operacional não substitui estado efetivo da corretora. |
| Homologação nativa | Evidência delimitada por ambiente, instrumento, tipo de conta e cenário sob autorização própria | Não decorre de simulação, contrato de intenção ou encerramento offline. |

Recomenda-se concluir e avaliar primeiro os contratos e cenários offline. Qualquer
integração nativa requer gate e autorização separados; esta proposta não agenda
MT5/Rico, compilação, backtest, conexão, envio ou conta real.

## Divisão recomendada e dependências

| Subetapa proposta | Dependências | Escopo futuro recomendado | Critérios preliminares de aceitação | Riscos a discriminar |
| --- | --- | --- | --- | --- |
| O12.8A — intenções e unidades | O12.7 encerrada; nova autorização A | Contrato versionado de intenção, estratégia/instância/revisão/transição, tipo/lado, instrumento, quantidade, preços, validade, política e identidade; múltiplas intenções independentes por chave própria | Identidades determinísticas; mesma chave/conteúdo reconhecidos; chave reutilizada com conteúdo diferente rejeitada; preços/quantidades com unidades e regras de normalização explícitas; ausências/incompatibilidades bloqueadas | Misturar preço e ticks, lote e quantidade; arredondamento silencioso, metadados/revisões divergentes, converter intenção em execução |
| O12.8B — ciclo e eventos de ordem | A | Máquina declarativa para intenção, envio proposto, aceite/pendência, rejeição, execução parcial/total, cancelamento/expiração e resultado desconhecido; IDs de ordem, solicitação e fill separados | Tabela de transições positivas/negativas; eventos repetidos/fora de ordem; fills parciais cumulativos sem exceder quantidade; ack separado de execução; desconhecido preservado; terminais e correções explicitados | Fill tardio após pedido de cancelamento, rejeição parcial, estado aparentemente terminal que ainda requer reconciliação |
| O12.8C — modelo de mercado offline | A, B | Simulação pequena de ordens a mercado com fonte de preço, lado bid/ask quando disponível, instante causal, custos e disponibilidade explicitados | Oráculos independentes; zero lookahead; sem preço/volume suficiente, declarar indisponível/ambíguo; cenário de gap, ausência de cotação e fill parcial; resultado classificado simulation | Usar fechamento conhecido só depois da decisão; inventar liquidez, preço de abertura ou execução no mesmo instante sem evidência |
| O12.8D — pendentes e gatilhos offline | A, B, C | Buy Stop, Sell Stop, Buy Limit e Sell Limit; Stop Limit somente se pertinência e semântica forem aprovadas; separar ativação de ordem de execução | Fixtures por tipo/lado, fronteiras exatas de preço, gaps e ativação sem fill; Stop Limit, se admitida, exige dois preços e passagem stop→limit explícita; nunca substituir tipo não suportado silenciosamente | Base de disparo bid/ask/last, salto sobre preço, ordem relativa intrabar desconhecida e limitações de suporte nativo |
| O12.8E — validade e alterações | A, B, C, D | Validade/expiração, horários/calendário/fuso, pedido de cancelamento e substituição com nova revisão/vínculo; política de fill durante alteração | Testes de fronteira de sessão, vencimento, atraso, fill simultâneo com cancel/replace, repetição e rejeição; preservação do histórico; prioridade temporal explicitada | Confundir pedido com confirmação; cancelamento tardio; alteração que duplique exposição; timezone/horário de verão e sessão atravessando datas |
| O12.8F — identidade durável de intenções/eventos | A, B, E; reuso avaliado de D/O12.7 | Contrato de persistência local para intenção, tentativas, confirmações e resultado incerto; estudar outbox/inbox ou equivalente, sem adaptador financeiro | Testes de processo antes/depois do commit, resposta perdida, retry, isolamento e colisão entre múltiplas intenções; provas completas e custos cumulativos; sem publicação parcial ou promessa financeira exactly-once | Transação local não cobre corretora; retry inseguro, ausência de chave externa, retorno desconhecido e capacidade de restore insuficiente |
| O12.8G — reconciliação e modelos de conta | B, F; dados externos somente sob autorização própria | Separar estado operacional, ordens confirmadas, fills e posição efetiva; cenários sintéticos netting e hedging; intenções independentes e exposição agregada sem implementar risco | Fixtures de múltiplas ordens/intents, fills fora de ordem, reinício, diferenças de quantidade e snapshots/eventos divergentes; IDs por modelo; diferença não resolvida permanece desconhecida/bloqueada | Netting não preserva uma posição por intenção; hedging exige identidade por posição; alteração manual/externa, histórico incompleto e atribuição indevida de fills |
| O12.8H — integração offline e fronteiras de risco/nativa | A–G aprovadas individualmente | Sequência pequena intenção→modelo offline→parciais→alteração→reinício→reconciliação, matriz de capacidade, consolidação e proposta de encerramento; interfaces futuras O12.9 | Todos os IDs anteriores preservados; oráculos independentes; negativos, limites combinados e replay; sem ativação nativa automática; aceite humano das hipóteses e pendências | Promover coerência offline a homologação nativa; ocultar custo cumulativo, resolver ambiguidade com uma trajetória inventada, acoplar risco sem contrato |

Ordem sugerida: A → B → C → D → E → F → G → H. Contratos podem identificar
interfaces posteriores, mas dependência satisfeita não autoriza a etapa seguinte.
Esse número de subetapas pode ser revisto por avaliação humana antes de implementação.

## Preços, tempo, causalidade e ambiguidades

A deverá propor escala decimal/tick size, lote/unidade mínima e passo de quantidade,
moeda e origem/revisão dos metadados. Normalização deve ser explícita, determinística
e auditável, com valor solicitado e normalizado separados e rejeição quando não
definida. Não presumir que dígitos de exibição equivalem ao tick size ou que metadata
local é regra atual da corretora. Regras nativas dependem de evidência futura específica.

Para Stop/Limit, distinguir limiar de ativação, preço solicitado, eventual limite
de execução e preço efetivo. Em Stop Limit, avaliar pertinência e suporte antes de
admitir o tipo: gatilho alcançado não implica ordem limit executada.
Gaps não autorizam preencher artificialmente no preço solicitado.

Definir autoridade temporal de emissão, validade e confirmação; calendário,
restrições de horário, timestamps e sequência de eventos devem manter proveniência.
Políticas de validade (por exemplo por sessão, prazo explícito ou até cancelamento)
são alternativas a avaliar, sem presumir suporte do ambiente futuro.

OHLC isolado pode não determinar a ordem dos eventos intrabar. Quando duas
trajetórias compatíveis gerarem desfechos distintos, registrar ambiguidade ou exigir
dados mais finos/hipótese explícita de simulação; não escolher a trajetória mais
favorável. Mesma barra para emissão/ativação/fill requer evidência causal suficiente.

## Risco O12.9 e homologação nativa

Reservar interface futura de risco com identidade da intenção, quantidade solicitada,
unidades, exposição confirmada e pendente, conta/modelo, instante, revisão da política,
decisão de admissão/recusa e motivo. Quantidade solicitada não representa limite
financeiro aprovado. Risco agregado deve considerar múltiplas intenções, fills
parciais e reconciliação incerta. O12.9 deverá definir essa política sob autorização
própria; a O12.8 proposta não implementa dimensionamento, stops/targets/trailing
efetivos, limites financeiros, posições reais ou gerenciamento de risco.

Antes de homologação nativa futura, exigir protocolo de autenticação da origem,
identidades do provedor, semântica de rejeição/duplicação, tipos efetivamente suportados,
conta netting/hedging, granularidade temporal e reconciliação de resultado desconhecido.
Intenções e eventos sintéticos não suprem essas evidências. Qualquer ensaio nativo
deve ter autorização, limites e critérios próprios; não está autorizado aqui.

## Condições preservadas

Toda a [lista de ressalvas O12.7](SF_O12_7_CLOSURE.md#ressalvas-obrigatórias-preservadas)
continua vigente. Não se ampliam cotas, escala, ativos homologados ou transições por
decisão por efeito desta proposta. Persistência de intenções e modelos de ordem são
requisitos novos a avaliar; o banco O12.7 não contém ordens/posições aprovadas.
Sem implementação de A–H nesta entrega; aguardar avaliação humana e autorização específica.
