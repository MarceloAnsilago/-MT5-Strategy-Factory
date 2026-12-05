# SF-O12.6G.3 — arquitetura experimental incremental

Base congelada: `6e76f21`, branch `sf-o12-offline`. Contratos novos:
`sf-incremental-runtime-1` e `sf-incremental-math-1`. Uso exclusivamente offline,
versionado e opt-in. Nenhum import ou despacho dos runtimes anteriores foi alterado.

## Caminho de avaliação

`incremental.evaluate(envelope, dataset, decision, directory=..., revision=...,
opt_in=True)` usa executor isolado, liveness da G.1 e Arena/Archive da G.2.1.
Oito kernels selecionados processam uma observação por vez, sem construir os
vetores temporários `sequence/indices/leading/computed` do caminho integral.
As saídas históricas exigidas pelo grafo continuam presentes. Os demais kernels
seguem o caminho integral original, com custo e scratch integralmente contabilizados
e identificação em `integral_fallback_nodes`.

Esta versão percorre novamente o prefixo em cada chamada de avaliação. Não há
scheduler incremental entre avaliações, cache global, estado de negociação ou
API que injete checkpoints para omitir provas históricas do grafo.

## Ordem matemática

| Componente | Estado e trabalho por observação | Contrato preservado |
|---|---|---|
| SMA | janela p, soma cronológica O(p) | Decimal 34; nenhuma soma deslizante substituta |
| EMA | janela de seed; depois escalar O(1) | seed e atualização Decimal 34 na mesma ordem |
| SMMA | janela de seed; depois escalar O(1) | estado interno Decimal 128, saída 34 |
| SUM | janela p, O(1) | soma 128: acrescentar novo, depois subtrair antigo |
| CUMSUM | escalar O(1) | origem explícita, acumulação 128, saída 34 |
| SF_SIGNED_VOLUME | preço anterior O(1) | primeira saída indisponível, volume não negativo |
| SF_DONCHIAN | linha upper/lower O(1) | width, depois middle a 128; validar somente saídas demandadas |
| SF_PRICE_MIDPOINT | par de preços O(1) | a+(b-a)/2 a 128, saída 34 |

Os dois últimos são pointwise: não persistem checkpoint retomável ou cópia do
feed. OBV é a composição congelada signed-volume → CUMSUM. DEMA/TEMA preservam
as receitas e usam os estados EMA nas dependências. Donchian/Ichimoku são parciais:
o cálculo dos extremos no AST continua congelado.

Estados autônomos de highest/lowest usam deque monotônica com empate resolvido
pelo primeiro elemento cronológico, inclusive representação Decimal. CountTrue,
ConsecutiveTrue, AllTrue e AnyTrue usam janela booleana estrita de até 64 entradas.
Esses seis estados são testados, mas não substituem os operadores do grafo.
ConsecutiveTrue mantém a semântica congelada de toda a janela verdadeira.

O contraexemplo F `[1e25, 1e-20, -1e25, 7]`, p=3, integra os testes: uma
recorrência alternativa diverge e a SMA nova coincide exatamente com a congelada.
SUM a 128 não pode servir de substituto da soma SMA a 34. Não há tolerância,
conversão nova Decimal→float ou mudança no ATR legado float/Wilder.
Para período 1, SMA/EMA/SMMA preservam o caso especial congelado de identidade
com arredondamento de saída, sem aplicar recorrência suscetível a cancelamento.

## Identidade, continuidade e retomada

`State(name, parameters, binding, outputs=...)` fixa versão/fórmula, instrumento,
timeframe, identidade lógica do dataset e revisão, calendário, proveniência,
origem, dependências, parâmetros, saídas, seed, warmup e contexto Decimal.
O contexto explícito fixa precisão, arredondamento, expoentes e traps.
`update(value, at=..., ordinal=..., available_at=...)` exige ordem crescente,
ordinal contíguo e disponibilidade não posterior ao fechamento observado.
Lacuna torna o estado bloqueado, sem preenchimento ou reseed; erro invalida
a instância para continuação e exportação.

`checkpoint()` exporta JSON canônico, estado interno sem arredondamento indevido,
janela, contador, último horário, trabalho e identidade do prefixo. A identidade
não substitui a prova. `restore(checkpoint, binding=..., prefix=..., calendar=...)`
revalida o contrato, os fechamentos esperados no calendário e reexecuta todo o
prefixo; o checkpoint reconstruído deve ser idêntico. Um fraudador que altere
o acumulador e recalcule o hash continua sendo rejeitado. Não há desserialização
de objetos executáveis nem hidratação cega de estado não confiável.

A auditoria custa O(prefixo); a continuação após auditoria usa o estado limitado.
Os testes retomam durante warmup e após seed em diferentes posições, aceitam
extensão compatível e rejeitam prefixo alterado, falta, duplicação, reordenação,
revisão, calendário, origem, fórmula, precisão e dependências incompatíveis.
O calendário resolve sessões e fechamentos esperados; feriados/intervalos sem
candle esperado não criam lacuna. O marcador `synthetic-index-1` é reservado aos
ensaios matemáticos isolados, sem alegação de causalidade de mercado.

## Evidência e verificação

Os seis kernels com estado publicam páginas de até 16 observações com horário,
valor lexical exato e motivo de indisponibilidade. Cada página é um registro
nativo resolvível por ordinal e identidade, sujeito à integridade dos segmentos.
O checkpoint referencia essas páginas e suas dependências/warmup do grafo.
Estados não iniciados e componentes pointwise possuem status explícito.

`verify` verifica o bundle completo da G.2.1 e audita os estados por reexecução
das páginas, calendário e bindings. Reutiliza o leitor autenticado, contabilizando
conjuntamente trabalho de leitura, hashes e restauração. `replay` exige o dataset
e revisão completos, recalcula o grafo, verifica ambos os bundles e compara os
14 campos de provas e os checkpoints/feeds exatos. Verificar páginas estabelece
consistência do estado com o feed registrado; o replay completo com o dataset
estabelece também a derivação desse feed pelos produtores do grafo.

A identidade lógica de um estado permite extensão do mesmo prefixo/revisão.
O arquivo completo de evidências continua vinculado ao hash do dataset inteiro;
uma extensão não pode ser apresentada como replay do arquivo anterior.

## Orçamentos e limites

Permanecem 100.000 entradas modeladas, 2.000.000 unidades de trabalho por operação,
1 MiB cumulativo canônico e armazenado, 128 KiB por registro/segmento e 32.768 nós.
O modelo inclui metadados de checkpoint, referências de páginas, estado e scratch;
os custos do feed e de exportação/hash não ficam fora do orçamento. Histórico de
saídas, provas e calendário continuam crescendo. A persistência de inputs para
auditoria acrescenta armazenamento, verificação e replay.

O contrato nativo permanece `sf-evidence-stream-1`, com novo escopo do runtime.
Publicação atômica, selagem progressiva, leitores limitados e resolução localizada
continuam os da G.2.1, sem alterar CAS. A integração não modifica seus arquivos.
Os ensaios e inventário estão em `SF_O12_6G3_COST.json` e
`SF_O12_6G3_INVENTORY.json`. Resultados são experimentais e selecionados; G.4,
O12.7 e homologação nativa não foram iniciadas.
