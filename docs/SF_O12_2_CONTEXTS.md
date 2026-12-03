# SF-O12.2 — Preços, indicadores e contextos temporais offline

Data: 03/12/2026. Branch `sf-o12-offline`, base aprovada `5d35b6b`. SF-O12.1 aprovada somente no âmbito offline. Esta entrega implementa `sf-expression-2` e `sf-indicators-1`; SF-O12.3 não foi iniciada.

## Compatibilidade e componentes reutilizados

`strategy_factory/expressions.py`, os exemplos v1 e a identidade de `sf-expression-1` permanecem inalterados. Não há despacho automático, conversão implícita de versões ou aceitação de campos desconhecidos. A API v1 recusa v2 e a API v2 recusa v1. O gerador g1, os templates, o catálogo de candidatos, preparação, compilação e backtests não foram modificados.

A nova API está em `strategy_factory/expressions_v2.py`. Reutiliza validação de domínios/restrições, normalização decimal, álgebra dimensional e interpretação numérica v1. Resolve referências a valores constantes apenas dentro do avaliador offline, sem produzir texto MQL5. Não reconstrói o gerador existente.

`research/causal_dataset.py` reutiliza `history_audit.audit_snapshot` e, para arquivos, `local_dataset.load_dataset` dentro de `approved_dataset(ApprovedDataset(...))`. Mantém aprovação, hash, origem, escopo de caminho e manifesto não certificado do loader. A entrada em memória também passa pela auditoria; serve a fixtures sintéticas e não autentica arquivos. O loader existente suporta PETR4 M1/M5; não foi ampliado para outras fontes. ATR reutiliza exatamente `research/indicator_reference.atr`; não havia fórmulas offline de SMA/EMA/RSI/DMI/ADX nesse módulo, por isso foram acrescentadas uma vez em `research/indicator_registry.py`. ADX e DI compartilham a mesma implementação direcional.

## Contrato v2

Documento com campos exatos:

```json
{
  "version": "sf-expression-2",
  "registry": "sf-indicators-1",
  "evaluation": "decision_snapshot",
  "primary": {"instrument": "PETR4", "timeframe": "M5"},
  "parameters": {
    "period": {"type": "integer", "mode": "variable", "unit": "scalar", "instrument": null,
               "value": 2, "domain": [2, 3, 20]}
  },
  "constraints": [],
  "expression": {
    "kind": "indicator_ref", "instrument": "PETR4", "timeframe": "H1",
    "series": "close", "mode": "closed", "shift": 1,
    "indicator": "EMA", "buffer": "main", "parameters": {"period": {"parameter": "period"}}
  }
}
```

`primary` declara o contexto de decisão; não inicia agendador e não impõe que toda decisão seja abertura de M5. O instante explícito da chamada define a disponibilidade. Todos os timeframes são grades UTC fixas M1/M5/M15/H1. Instrumentos usam identificadores maiúsculos restritos. Cada referência contém instrumento, timeframe, série, modo e shift; indicadores também contêm nome, buffer e parâmetros exatos. Não há aliases ignorados, buffers numéricos inferidos ou resolução por código fornecido pelo usuário.

`price_ref` aceita séries: open, high, low, close; range=H−L; body=abs(C−O); upper_wick=H−max(O,C); lower_wick=min(O,C)−L; median=(H+L)/2; typical=(H+L+C)/3; weighted=(H+L+2C)/4. OHLC tem de envolver O/C, com preço positivo. Referências anteriores usam shift explícito.

Aritmética abs/add/sub/mul/div/min/max mantém os limites de profundidade 16 e 128 nós e as regras dimensionais v1. Constantes v2 exigem `instrument`, inclusive null para scalar/percent. Preço/pontos/ticks exigem dono instrumental; escalares e porcentagens literais exigem null. Referências carregam a proveniência instrumental mesmo quando retornam scalar. Toda operação com mais de um instrumento é recusada, inclusive razões que eliminariam unidade e multiplicação por RSI de outro ativo. Não há câmbio implícito. A infraestrutura atual avalia uma única fonte PETR4; o contrato prepara isolamento, não oferece execução multiactivo.

Conversões scalar↔percent são explícitas. Point/tick→price na v2 é recusado até existir binding versionado de metadados por instrumento. A v1 continua com suas conversões anteriores intactas. Pips não são uma unidade aceita. Nenhum arredondamento ao tick ou validação de ordem executável foi acrescentado.

## Parâmetros e identidade

Parâmetros possuem campos exatos type, mode, unit, instrument, value, domain. `number` usa decimal normalizado; `integer` exige inteiro JSON real, recusando bool, 2.0 e strings. Inteiros gerais são limitados a 0..10000. Períodos aceitam literal inteiro ou `{ "parameter": "nome" }`, com todos os valores do domínio entre 2 e 500. Shifts fechados exigem 1..10000; forming exige exclusivamente 0, inclusive em todo o domínio. Referência numérica não inteira a período/shift é recusada mesmo se seu valor atual for 2.

Há até 32 parâmetros, 64 valores por domínio e 32 restrições lt/le. Modo fixed exige domínio vazio; variable exige atribuição pertencente ao domínio. Restrições entre parâmetros exigem a mesma unidade e instrumento e validam a atribuição corrente; não se afirma satisfatibilidade de todas as combinações. Cada combinação deve ser validada novamente. Os testes exercitam nove combinações de período/shift, domínio fora de limites, atribuição fora do domínio e violações de restrição. Não há motor evolutivo.

`identities` retorna três SHA-256: expression inclui documento inteiro normalizado; structure inclui árvore, tipos, modos, domínios e restrições sem values dos parâmetros; assignment inclui nomes e valores de todos os parâmetros. Valores fixos também integram assignment. Ordem de chaves e ordem/duplicatas no domínio não mudam a identidade. Alterar atribuição preserva structure, mas altera assignment/expression. Alterar timeframe, buffer ou referência altera structure. Ordem de operandos continua significativa. Não se usa nenhum desses hashes como candidato g1.

Números finitos e magnitude máxima 1e30; aritmética Decimal com precisão 34. V2 limita a expansão decimal canônica a 80 caracteres antes de chamar o normalizador v1, recusando expoentes extremos. None, NaN, infinitos, divisão por zero e resultados fora do limite falham com ValueError. Não há eval, interpolação MQL5, callbacks ou execução de código arbitrário. Limite de 100.000 linhas por fonte offline; não é um aumento de limite nativo. O limite é aplicado após desserialização; o loader histórico não ganhou uma proteção nova de tamanho de arquivo.

## Disponibilidade e alinhamento causal

O adaptador exige política explícita `availability="synthetic_nominal_close"` e timezone UTC ou offsets explícitos. Isso modela a disponibilidade de uma fixture histórica sintética no fechamento nominal da barra menor. Não comprova latência, recepção, revisões ou disponibilidade real de dados de corretora. Fontes sem timezone conhecido são recusadas para alinhamento multitimeframe. Não se infere fuso por horário local do Windows. Não há conversão de calendário de bolsa, DST de sessão ou verificação de cobertura.

Cada barra menor representa [abertura, fechamento) e seu OHLC completo só fica disponível no fechamento. Barras M5/M15/H1 são agregadas de sub-barras consecutivas da fonte M1/M5. Uma barra alvo precisa de todas as sub-barras; não há preenchimento ou transporte do último preço. Duplicatas, inversões, timestamps fora da grade e OHLC inválido são recusados. Offsets são normalizados a UTC antes da grade.

Modo closed: shift 1 é o intervalo de grade imediatamente anterior ao intervalo que contém a decisão; shift 2 é o anterior a esse, e assim por diante. No instante exato de fechamento, a barra recém-fechada está disponível no modelo sintético. Às 01:59:59, H1 fechado ainda é 00:00–01:00; às 02:00:00 passa a ser 01:00–02:00. Uma lacuna nessa posição causa indisponibilidade, sem substituir por barra antiga. Sessões fechadas também causam recusa conservadora até que existam barras necessárias; não há calendário que distinga feriado de falha de coleta.

Modo forming: shift deve ser 0. Só há suporte para preços derivados de uma fonte estritamente menor e decisão exatamente na fronteira de uma sub-barra já fechada. Exemplo: às 04:02, M1 04:00 e 04:01 permitem reconstruir o M5 parcial até 04:02; o M1 04:02 e o restante do M5 são inacessíveis. High/low são extremos apenas desse prefixo; close é o último fechamento efetivamente observado até esse instante. Às 04:02:30, os 30 segundos adicionais não são reconstruíveis de OHLC M1, portanto a avaliação é recusada. No início exato do intervalo ainda não há sub-barra fechada e também se recusa. Uma fonte M5 não permite formar M5 ou inferir M1. Indicadores em candle forming são explicitamente pendentes e recusados.

Para indicadores, o adaptador constrói o histórico agregado contíguo encerrado no candle selecionado. Interrompe no primeiro bucket incompleto/lacuna e reinicia a semente após essa interrupção. Todas as linhas usadas fecham antes ou no instante da decisão. Não usa o histórico posterior ao candle selecionado, nem mesmo para inicialização.

## Registro de indicadores efetivamente implementados

Todos usam período inteiro 2..500. `registry()` retorna descritores independentes e versionados, com parâmetros/domínios, série, buffers, unidade, contexto, semente, minimum_bars, warmup e capacidades pendentes. Alterar o objeto retornado não muda o registro. `history_requirements` resolve os números para um período concreto.

| Nome | Série/buffers | Unidade | Mínimo e warmup implementado |
|---|---|---|---|
| SMA | close / main | price do instrumento | p barras; média da janela |
| EMA | close / main | price do instrumento | p barras; semente SMA(p), depois alpha=2/(p+1) |
| RSI | close / main | scalar, escala 0..100 | p+1 barras; p deltas, suavização Wilder |
| ADX | ohlc / main, plus_di, minus_di | scalar, escala 0..100 | 2p barras para todos os buffers |
| DI_PLUS (DI+) | ohlc / main | scalar, escala 0..100 | p+1 barras; DM/TR Wilder |
| DI_MINUS (DI−) | ohlc / main | scalar, escala 0..100 | p+1 barras; DM/TR Wilder |
| ATR | ohlc / main | price do instrumento | p barras; referência Wilder existente |

RSI sem ganhos/perdas retorna 50; sem perdas e com ganhos retorna 100. DMI usa maior movimento direcional positivo, empatados retornam zero, TR com fechamento anterior; denominadores zero retornam DI/DX zero por regra específica do indicador. ADX inicia pela média de p DX e continua Wilder. A recusa geral de divisão por zero da AST permanece. ATR conserva a semente existente, incluindo high−low na primeira barra. ATR usa float como a implementação reutilizada; demais fórmulas usam Decimal34. Referências independentes usam tolerância numérica quando a divisão não tem representação decimal finita.

Disponibilidade mínima é a quantidade necessária para uma saída definida pela semente. Warmup operacional desta versão é deliberadamente igual a esse mínimo. Convergência não é certificada e retorna null; não se afirma que p barras tornem EMA/RSI/ADX independentes da semente ou equivalentes ao MT5. A avaliação usa todo o prefixo contíguo disponível. Adicionar histórico mais antigo pode mudar indicadores recursivos; adicionar futuro válido não pode mudar a avaliação passada.

MACD, Bandas de Bollinger, Estocástico e CCI permanecem não registrados e são recusados. Uma extensão exige descritor, fórmula/reutilização, tipos/buffers, requisitos e fixtures independentes; mudança de semântica de nomes existentes requer nova versão do registro. Nenhum nome desconhecido recebe fallback.

## Snapshots e exemplos de aceitação

`build_snapshot(document, dataset, decision, opt_in=True)` produz `sf-causal-snapshot-1`, com identidade da expressão, decisão UTC e observações imutáveis: referência resolvida, valor, unidade, instrumento/timeframe, abertura, disponibilidade, modo/shift, observed_until, nominal_close, hash do histórico agregado usado, mínimo/warmup/quantidade de barras e convergência null. Para forming, observed_until difere de nominal_close. Os hashes detectam alterações, sem autenticar a origem.

`evaluate(...)` sempre constrói o snapshot pelo adaptador; não aceita um dicionário de valores supostamente causais do chamador. Snapshot não concede autoridade para ordens ou execução. Manifesto bruto e hash de arquivo ficam no objeto produzido por from_approved; observações usam hash somente dos dados causais utilizados, permitindo igualdade de snapshots ao acrescentar futuro.

JSON completo: `config/generator/expressions_v2_examples.json`. Fonte: `tests/fixtures/research/expression_contexts_m1.csv`, com hash aprovado no JSON e 300 barras M1 sintéticas desde 05/01/2026 00:00 UTC. Para índice i: O=C=100+i, H=102+i, L=98+i. Decisão padrão 04:00 UTC e contexto M5.

| Aceitação | Cálculo independente | Esperado |
|---|---|---:|
| EMA período variável p=2 M5 | closes 104,109,...339; semente 106,5; incremento 5 | 336,5 price |
| Distância mínima M5 até média | EMA 336,5 − low 333 | 3,5 price |
| ATR2 M5 × parâmetro 3 | TR M5 constante 8 ×3 | 24 price |
| Preço M5 versus EMA2 H1 fechada | close 339 − EMA H1 309 | 30 price |
| RSI2 M15 no contexto M5 | somente ganhos nos deltas fechados | 100 scalar |
| Amplitude H1 anterior usada no M5 | H=341 − L=278 | 63 price |
| M5 formando às 04:02 | H dos M1 fechados 343 − L 338 | 5 price |
| Recusas temporais | 04:02:30 sem intrabar; 05:05 sem futuro coletado | ValueError |

Comparação numérica é representada pela diferença; condições booleanas ainda não existem nesta versão. Há também testes de todos os campos derivados de candle e referências manuais não monotônicas para RSI, ADX, DIs e ATR, evitando validar somente tendências triviais.

## Validação causal e limites

Testes em `tests/test_expression_contexts.py`: exemplos JSON via loader aprovado; todos os indicadores/buffers; prefixos em sete decisões incluindo fronteiras; prefixo versus sufixo futuro com os mesmos valores ou preços futuros alterados; preservação tanto de valores quanto de indisponibilidade/warmup; fronteiras inclusivas de fechamento; offset equivalente; sessões/lacunas; ausência de timezone; timestamps/duplicatas/OHLC/NaN; domínios de período/shift; instrumentos misturados; versão/registro/buffer/campos extras desconhecidos; profundidade/complexidade; divisão por zero e expoentes extremos. Pins da implementação e fixtures v1 vêm de `5d35b6b`.

A propriedade de prefixos vale para sufixos futuros válidos. Corrupção de fonte é recusada na auditoria global, inclusive se estiver numa linha futura; não se promete ignorar arquivo inválido. Retificação de barras passadas, cobertura de mercado e disponibilidade real de ticks não são modeladas. O snapshot é causal dentro da política sintética declarada, sem homologação de execução real ou equivalência MQL5.

## Integração futura e proposta SF-O12.3 (não iniciada)

Consumidor booleano deverá validar versão/registro e tipos instrumentais, avaliar todos os operandos no mesmo decision snapshot e propagar indisponibilidade como suspensão, nunca como false/zero. Comparadores só poderão comparar unidades e instrumentos compatíveis; RSI usa scalar, não percent. Binding de stop/alvo deverá exigir distância positiva em preço do instrumento e aplicar limites de ordem/escala em camada própria. Não há booleanos ou ações nesta entrega.

Lowering MQL5 futuro deverá usar visitor fechado de nós validados, resolver período/shift tipados antes de criar handles, mapear buffers de forma explícita, reproduzir alinhamento por timestamp e guardas de disponibilidade e impedir acesso a OHLC futuro/forming não comprovado. Cache terá de incluir instrumento, timeframe, indicador/registro, parâmetros, buffer, seed e instante. Identidade de candidato e contratos de pacote/recibo requererão versão própria e opt-in; não incluir AST v2 em g1 silenciosamente. Diferenças de sementes, warmup, calendários, fontes e buffers exigem comparação controlada, sem prometer equivalência pela semelhança de fórmula.

Proposta limitada SF-O12.3: revisar os contratos v2, desenhar condições booleanas e bindings tipados a risco sobre snapshots causais, e fixtures offline de suspensão e causalidade. Multiactivo, metadados de pontos/ticks, calendário, ticks reais, indicadores forming e lowering nativo continuam pendentes de escopo e autorização específicos. Nenhuma dessas funcionalidades foi iniciada nesta entrega.

Mantêm-se todas as ressalvas SF-O11/SF-O12.1: comparabilidade conditional, reconciliação partial/inconclusive, ausência de certificação financeira/de custos/histórico, limites de confiança local e homologação finita. Zero compilações nativas/backtests reais; sem MCPs, subagentes, paralelismo ou GUI. Rico, GeraSet, Uni.mql5, evidências históricas e limites nativos não foram alterados.

## Resultado final da validação

124 testes offline aprovados em uma rodada sequencial: 17 contextos/aceitação/adversariais, oito AST v1, quatro referência ATR existente, cinco dataset local, 33 auditoria de histórico, 19 gerador, sete preparação, 13 validação de pacote, quatro catálogo e 14 telemetria. Os 201 arquivos históricos da âncora SF-O11 foram conferidos intactos. Implementação e fixtures v1 conferidas contra pins de `5d35b6b`. Relatório com contagens e hashes normalizados LF: [SF_O12_2_VALIDATION.json](SF_O12_2_VALIDATION.json). Verificação de whitespace do diff aprovada. Entrega exclusivamente offline para avaliação.
