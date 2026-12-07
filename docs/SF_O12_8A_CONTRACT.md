# SF-O12.8A — contrato experimental de intenções

Data: 07/12/2026, America/Sao_Paulo. Contratos `sf-order-intents-1` e
`sf-instrument-metadata-1`. [Autorização integral](SF_O12_8A_AUTHORIZATION.md).
Implementação: `strategy_factory/order_intents_v1.py`. Adoção explícita:
`Book(definition_C, consumer_A, (instrument_metadata,), opt_in=True)`.
Nenhum caminho anterior passa a produzir intenções automaticamente.

## Arquitetura e fronteira de publicação

A Book compõe o motor C existente, sem mudar sua AST, regras, fórmulas ou runtimes.
Recebe uma `Decision` C original e um tuple de 1–8 `Spec`. Não aceita recibo, evento,
booleano de confiança, função de verificação ou intenção pronta como autorização.
A preparação C reexecuta admissão A, captura B e guardas C, usando os pedidos,
datasets, envelopes e avaliações originais. Uma intenção só nasce de uma transição
aplicada e com referências probatórias. False, indisponibilidade e evento repetido
não são convertidos em nova transição ou intenção.

O estado publicado é um único `_Head` imutável com head C, intenções e índice de
lotes. A preparação C e os cálculos B operam em cópias privadas. Validação de todos
os itens, preços, unidades, metadados, identidades e cotas precede a única troca de
head. Falha de qualquer item preserva consumo, memória, transições e intenções
anteriores. A atomicidade é volátil, sequencial e local ao objeto, sem concorrência
ou garantia após reinício. A persistência D continua independente e inalterada;
não se escreve intenção no SQLite O12.7D. A futura O12.8F exige contrato próprio.

`publish(decision, specs)` retorna `created`, `idempotent`, `duplicate`,
`no_transition`, `unavailable`, `rejected` ou `blocked`, com motivo e custo.
Somente `created` publica novo head. O chamador preserva as fontes originais para
reconstrução e replay. Os JSONs desta entrega são diagnósticos, sem API de importação.

## Representação e tipos admitidos

`Intent` é dataclass congelada. Contém Consumer A completo (estratégia, versões,
instância, produtor, dataset, revisão, proveniência e calendário), instrumento,
regra C selecionada, transição, evento nativo quando aplicável, chave individual,
tipo/lado, quantidade original e normalizada com unidade, preços por papel,
validade, emissão, parâmetros declarados, Spec original, Instrument completo,
proveniência, provas e versões. Campos futuros não são preenchidos por inferência.
`effective_execution_price` permanece sempre `None` na API de construção.

| Tipo | Lado | Preços estruturais obrigatórios |
| --- | --- | --- |
| market | buy / sell | Nenhum |
| stop | buy / sell | activation |
| limit | buy / sell | limit |
| stop_limit | buy / sell | activation e limit |

Assim estão admitidos os oito tipos: compra/venda a mercado, Buy/Sell Stop,
Buy/Sell Limit e Buy/Sell Stop Limit. Stop Limit é pertinente para preservar desde
já os dois significados, sem mecanismo de stop→limit, disparo ou preenchimento.
Não se impõe relação financeira entre os dois preços sem regras do ambiente.
Tipo desconhecido, papel duplicado, preço faltante ou preço incompatível é rejeitado;
não existe substituição silenciosa de tipo. `reference` é opcional nos quatro tipos.

Cada preço retém `original` solicitado, `normalized`, política, diferença, unidade
e identidade dos metadados. `reference` é apenas referência; `activation` é limiar
de ativação proposto; `limit` é limite proposto. Nenhum deles é preço efetivo ou
prova de envio/aceite. Mercado pode não ter preço de referência, sem inventar um.

## Metadados de instrumento

`Instrument` declara instrumento, mercado, provedor, revisão, moeda, point size,
tick size, precisão decimal, tamanho do contrato, unidade de quantidade, mínimo,
máximo, passo, classificação de origem, fonte, disponibilidade, referência de fonte
e versão. Todos são obrigatórios. Valores dimensionais são positivos, limites
ordenados e tick compatível com a precisão. Point e tick são independentes.

Origem distingue `synthetic`, `observed` e `authenticated`. Essa classificação é
uma declaração de proveniência, não uma autenticação implementada pela Book.
`source_reference` identifica a evidência externa que o chamador deve preservar;
hash local não autentica corretora. Todas as fixtures desta entrega são sintéticas.
Não há especificação atual da Rico ou de outra corretora nesta entrega.

A Book fixa até oito revisões imutáveis por identidade integral. Spec deve apontar
para hash e revisão exatos, instrumento da Definition C e disponibilidade anterior
ou igual à emissão. Ausência, revisão divergente ou alteração são recusadas.
Revisão dos metadados é separada da revisão do dataset no Consumer; ambas ficam
vinculadas ao conteúdo da intenção. Não se consulta nem atualiza metadado por rede.

## Unidades, números e normalização

Tipos matemáticos reutilizados: price, distance, points, ticks, scalar, percent,
integer e as operações B/C aprovadas. `prices` usa C Slot/Parameter, B Literal/Op.
Cada expressão continua limitada a 32 nós/profundidade 8 e um produtor. Slots podem
referenciar candle congelado ou observação verificada capturada na B. Parâmetros
precisam estar declarados na Definition C. Valores ausentes não viram zero.
Não se aceita Current, Live arbitrário ou callback de preço nesta interface.

Preço precisa resultar em `price` do instrumento; distance, points e ticks não são
preços. `distance(value, unit, metadata, authorize=True)` converte explicitamente
distance→distance, points×point_size e ticks×tick_size. Sem autorização/metadados,
ou para outra unidade, rejeita. Não existem conversões de quantidade nesta versão.
`units`, `lots`, `shares` e `contracts` são quatro unidades distintas; Spec precisa
coincidir exatamente com a unidade dos metadados. Contract size é informativo,
sem conversão implícita lote/ação/contrato. Quantidade solicitada é parâmetro local
explícito, sem alegação de dimensionamento de risco aprovado.

Entrada decimal aceita string, inteiro ou Decimal, nunca float/bool; máximo 96
caracteres, 34 algarismos e expoente absoluto até 34. Rejeita NaN/infinito, zero,
negativos e valores fora dos limites declarados. Resultados B mantêm seu contexto
matemático de 34 dígitos. Normalização usa contexto local de 160 dígitos para grade,
diferença e conversão explícita, suficiente para os operandos limitados admitidos,
independente da precisão/arredondamento ambiente. Não altera fórmulas anteriores.

| Política obrigatoriamente explícita | Regra |
| --- | --- |
| reject | Valor fora da grade é rejeitado |
| floor | Múltiplo válido inferior |
| ceil | Múltiplo válido superior |
| nearest_half_up | Mais próximo; empate para cima para valores positivos |

Preço tem origem de grade zero e passo tick_size. Quantidade tem origem no mínimo
declarado e passo step. Quantidade original deve estar nos limites; resultado
também deve estar nos limites. Não se faz clamp nem arredondamento financeiro
automático. Preço arredondado a zero é rejeitado. Política de preço e de quantidade
é obrigatória inclusive para intenção a mercado. Cada Normalized contém original,
resultado, política, diferença exata, unidade e hash dos metadados usados.

## Identidade e idempotência

Identidade SHA-256 canônica inclui versão, chave, Consumer, instrumento, transição,
regra/evento, emissão, tipo/lado, quantidades, preços, validade, parâmetros ordenados,
metadados, provas, proveniência e declaração original. A identidade é calculada
com o próprio campo identity vazio. Alteração semântica exige nova identidade.
Não se promete equivalência entre formas lexicais diferentes de números/expressões.

A chave de solicitação é `Spec.key`, no escopo da Book/estratégia/instância/revisão.
Ela não é identidade da transição, de tentativa futura de envio, ordem externa
ou execução. Estes últimos IDs não são gerados nesta etapa.
Repetir a mesma decisão com mesmas chaves/declaracões revalida as provas C e retorna
as intenções anteriores (`idempotent`), sem trocar head. Mesmo lote pode ser
apresentado em outra ordem. Reutilizar chave com conteúdo ou contexto divergente
é rejeitado, inclusive numa transição posterior. Não se permite acrescentar novas
chaves retroativamente à mesma transição. Novo evento admite novo lote/chaves.
Consulta posterior do mesmo evento nativo retorna `duplicate`, sem nova intenção.
Chaves diferentes permitem intenções numericamente iguais na mesma transição.
Continuam permitidas somente uma transição por decisão e nenhuma posição presumida.

## Temporalidade e pendências

Emissão coincide com o instante causal da Decision C, normalizado em UTC.
Fontes/observações obedecem disponibilidade A/B/C; metadados também devem estar
disponíveis. `Validity` admite gtc, session, until e candles, com conjunto fechado
de campos. until precisa ser posterior à emissão; session e candles precisam
vincular o calendário C. Candles exige inteiro 1–4096 e timeframe explicitamente
admitido. Session é referência declarada, não comprovação de sessão atual ou de
suporte pela corretora; candles é contagem pretendida, sem motor de expiração.
Não há cancelamento, substituição de ordem, disparo por tempo ou execução O12.8E.

Toda intenção lista validações pendentes: Bid/Ask, distância mínima de stops,
margem, regras atuais de mercado, suporte de tipo e de validade pelo ambiente.
Validade estrutural não significa validade financeira ou aceite externo.

## Orçamento combinado

Mantêm-se 2.000.000 unidades de trabalho, 100.000 entradas modeladas, 1.048.576
bytes canônicos/probatórios, 4.096 referências e 256 registros combinados.
Eventos, memória B, transições, aliases, estados temporários C, intenções e
metadados entram no mesmo limite de registros. A Book contabiliza metadados,
intenções retidas, índice de lotes e declarações antes de reduzir as cotas passadas
à preparação C. Soma o custo C e passa somente o restante para cada avaliação B.
Não há crédito novo por intenção, expressão ou item do lote.

Canonicalização/reserva adicional cobra 256+4×bytes de trabalho, 64+ceil(bytes/512)
entradas e os bytes de cada material. Inclui identidades, normalização, provas,
índice e cópias temporárias, além dos custos C/B. Referências somam provas e
metadados. A soma conservadora modelada não é RSS; tracemalloc aparece separado.
Trabalho acumulado do replay pequeno é exposto, sem cota nova por ramo.
Excesso bloqueia sem publicação parcial; diagnóstico de tentativa pode exceder a
cota e não comprova capacidade aceita. [Medições pequenas](SF_O12_8A_COST.json).

## Limitações preservadas

Runtime matemático integral como referência; PETR4 único ativo de admissão real;
multiativo não homologado; sem adaptador operacional geral dos runtimes experimentais;
um produtor por expressão e uma transição por decisão. Sem autenticação de mercado,
execução financeira, posições, dimensionamento de risco ou garantia financeira
exatamente uma vez. Persistem as ressalvas de durabilidade, rollback, custos e escala
da [O12.7](SF_O12_7_CLOSURE.md). A Book é volátil; descartá-la perde idempotência.
Não há scheduler, cache global, CAS novo, MT5/Rico, compilação ou backtest.
Rollback funcional: deixar de instanciar Book; APIs e arquivos anteriores permanecem.
