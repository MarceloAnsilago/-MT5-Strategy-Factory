# SF-O12.3 — Gramática booleana e tipos semânticos offline

Data: 03/12/2026. Projeto `C:\estrategia`; branch `sf-o12-offline`; base `b4600d1`. Git inicialmente limpo, HEAD igual ao remoto após fetch. SF-O12.1 e SF-O12.2 aprovadas pelo responsável apenas no âmbito offline. A validação anterior registrava 124 testes e 201 arquivos históricos íntegros; esta etapa acrescenta validação própria sem editar os relatórios anteriores.

## Contrato e arquitetura

Implementados `sf-expression-3`, `sf-types-1` e política explícita `strict_snapshot`. `sf-indicators-1` é reutilizado sem alteração. Módulos novos:

- `strategy_factory/expression_types.py`: tipos, compatibilidade instrumental e matriz de operações.
- `strategy_factory/expressions_v3.py`: validação completa, identidades, orçamento offline, snapshots e interpretação lógica/numérica.
- `tests/test_expression_logic.py`: aceitação, adversariais, tipos, causalidade e pins históricos.
- `config/generator/expressions_v3_examples.json`: exemplos A–M reproduzíveis, fonte aprovada e pins LF das dependências históricas.

Nenhum contrato v1/v2, registro de indicadores, fórmula, dataset, template g1 ou componente de preparação/compilação/execução foi alterado. A extensão usa o adaptador causal v2 para cada referência distinta resolvida, uma única decisão UTC e observações imutáveis. Não recebe valores de mercado arbitrários do chamador. Referências repetidas compartilham a observação. Preços/indicadores mantêm seus próprios timeframes e alinhamento por fechamento; não é necessário serem do mesmo timeframe, mas devem ser avaliáveis causalmente no mesmo instante e pelo contexto atualmente suportado.

V1 continua entendendo price como antes. V2 continua retornando price para amplitudes e ATR como antes. Somente na v3, range/body/pavios e ATR ganham o tipo semântico distance. O registro `sf-indicators-1` conserva a unidade física price de ATR; o mapeamento semântico adicional pertence expressamente à v3. Não há migração nem despacho automático entre versões. Identidades g1 permanecem históricas.

Documento com campos exatos:

```json
{
  "version": "sf-expression-3",
  "registry": "sf-indicators-1",
  "types": "sf-types-1",
  "evaluation": "strict_snapshot",
  "primary": {"instrument": "PETR4", "timeframe": "M5"},
  "parameters": {},
  "constraints": [],
  "expression": {
    "kind": "lt",
    "args": [
      {"kind": "constant", "type": "distance", "instrument": "PETR4", "value": "2"},
      {"kind": "constant", "type": "distance", "instrument": "PETR4", "value": "3"}
    ]
  }
}
```

Comparadores gt/lt/ge/le/eq/ne recebem args com dois operandos. AND/OR usam kind and/or e args de 2 a 8 booleanos. NOT usa kind not e arg. Seleção usa kind if_then_else, condition, then e else; condição deve ser boolean, ramos devem ser compatíveis. Os ramos podem retornar booleanos ou números. Aninhamento segue a mesma AST limitada, sem operador de grupo que aceite texto executável. Não há código arbitrário, eval ou interpolação MQL5.

Referências price_ref/indicator_ref preservam os campos estruturados da v2: instrumento, timeframe, série, modo, shift e, quando aplicável, indicador, buffer e período. São validadas pelo contrato existente depois de resolver parâmetros inteiros. Timeframes limitam-se a M1/M5/M15/H1; formando só onde a fonte menor permite reconstrução causal. D1/W1/MN1, Renko, boxes, indicadores novos ou encadeados e operadores Lowest/Highest não foram adicionados.

## Tipos e unidades

`ValueType(kind,instrument)` expõe kind e unit. Tipos price e distance compartilham unidade física price, mas possuem álgebra semântica distinta. Integer tem unidade scalar, sem se tornar booleano; boolean possui unidade boolean. Constantes/definições de parâmetros exigem instrumento para price, distance, points e ticks; exigem null para scalar, percent, integer e boolean. Valores escalares de indicadores e resultados de comparações conservam proveniência instrumental.

| Operação | Tipos aceitos | Resultado |
|---|---|---|
| sub | price − price | distance assinada |
| add | price + distance; distance + price | price |
| sub | price − distance | price |
| add/sub | distance com distance | distance |
| add/sub | scalar/integer entre si | integer se ambos integer; senão scalar |
| add/sub | percent com percent; points com points; ticks com ticks | mesmo tipo |
| mul | número tipado × scalar/integer, qualquer ordem | preserva tipo dimensionado; scalar/integer promovem como acima |
| div | número tipado ÷ scalar/integer | preserva tipo dimensionado; scalar/integer resultam scalar |
| div | price/price, distance/distance, percent/percent, points/points, ticks/ticks | scalar, com proveniência conservada |
| abs | distance, scalar, integer, percent, points, ticks | mesmo tipo |
| min/max | tipos compatíveis | tipo comum |
| gt/lt/ge/le | tipos numéricos compatíveis | boolean |
| eq/ne | tipos compatíveis, inclusive boolean/boolean | boolean |
| and/or/not | booleanos | boolean |
| if_then_else | condição booleana; ramos compatíveis | tipo comum dos ramos |
| convert | percent → scalar (/100); scalar/integer → percent (×100) | destino explícito |

Compatibilidade significa mesmo tipo semântico, com única promoção numérica integer↔scalar. A proveniência instrumental deve coincidir quando presente. Não se somam preços absolutos, não se subtrai price de distance, não se multiplica distance por distance, não se divide price por distance e não se compara price com distance. abs(price) é recusado; para uma diferença absoluta deve-se construir abs(sub(price,price)). Booleanos não são ordenáveis nem numéricos, apesar da relação bool/int do Python.

Preço pode ser escalado por scalar, necessário para referências percentuais explícitas; percent não é automaticamente um fator fracionário. RSI/ADX/DI são scalar com escala 0..100, não percent. Preços/razões/condições de instrumentos diferentes são recusados também dentro de AND/OR e de ramos não selecionados; nenhuma divisão apaga a proveniência para permitir câmbio implícito. Pontos e ticks continuam distintos; não há conversão para price/distance sem metadados instrumentais aprovados. Moeda, volume, tempo e múltiplos de risco permanecem tipos futuros não registrados e são recusados.

Distância é assinada: sub(priceA,priceB) pode ser negativa. O exemplo de stop retorna somente distância. Não valida lote, ordem, positividade de stop, arredondamento ao tick ou execução. Essas obrigações ficam no futuro contrato operacional; não se enviam ordens nesta etapa. Da mesma forma, uma expressão tipada price não constitui preço de ordem válido por si só.

Comparações eq/ne são exatas sobre os valores finitos calculados (Decimal34; ATR reutiliza a referência float existente). Não há epsilon implícito nem equivalência algébrica prometida. Uma tolerância deve ser uma expressão explícita, por exemplo abs(sub(preçoA,preçoB)) <= distância.

## Parâmetros, estrutura e identidade

Parâmetros v3 possuem type, instrument, mode, value e domain. Tipos numéricos normalizam decimais pelo helper v2; boolean exige bool JSON; integer exige int JSON real, sem aceitar true, 2.0 ou string. Inteiros literais/parametrizáveis são limitados a −10000..10000; nos índices aplicam-se os domínios mais estreitos existentes: período 2..500, shift fechado 1..10000 e forming exclusivamente 0. Todos os elementos do domínio são validados para cada uso como índice, não só a atribuição corrente.

Domínios discretos limitados; fixed exige domínio vazio, variable exige atribuição pertencente ao domínio. Restrições lt/le exigem parâmetros numéricos compatíveis e atribuição atual válida. Não se resolve satisfatibilidade de todo o espaço de combinações. Parâmetros booleanos podem controlar seleções, mas não períodos/shifts ou operações aritméticas.

`identities` retorna expression (documento inteiro normalizado), structure (documento sem value dos parâmetros) e assignment (nomes/valores atribuídos). Tipos, proveniência, contexto, política, versões, domínios e restrições integram structure. Literais da árvore permanecem na estrutura. Valores de parâmetros fixos também pertencem a assignment. Ordem de chaves e duplicatas/ordem de domínio não alteram identidade; ordem de operandos e ramos é significativa. Integer 1, scalar 1 e boolean true possuem identidades distintas. Não são fingerprints de candidatos g1.

## Verdade, falsidade, indisponibilidade e erros

`evaluate(document,dataset,decision,opt_in=True)` retorna `Evaluation(status,type,value,snapshot)`. Verdadeiro e falso possuem status available e value true/false. Indisponibilidade possui status unavailable, value null e razões por referência. Resultado numérico disponível contém Decimal e seu tipo semântico. `bool(Evaluation)` é recusado para evitar tratar resultado indisponível ou falso como um objeto Python verdadeiro; o consumidor deve inspecionar status e value explicitamente.

Política estrita, sem curto-circuito:

| Operador | Dados disponíveis | Algum operando/ramo indisponível |
|---|---|---|
| AND | verdadeiro se todos verdadeiros | unavailable, inclusive false AND unavailable |
| OR | verdadeiro se algum verdadeiro | unavailable, inclusive true OR unavailable |
| NOT | inverte o booleano | unavailable |
| if_then_else | avalia condição e ambos os ramos, retorna o selecionado | unavailable, mesmo se o ramo ausente não seria selecionado |

Primeiro valida-se o documento inteiro, incluindo ramos não selecionados. Depois resolve-se o conjunto de referências no mesmo instante. Se qualquer referência está ausente, suspende-se toda a expressão antes da aritmética, conservando as observações disponíveis e razões das ausentes. Não há substituição por zero/false nem escolha de ramo com dados parciais. Não se aplica lógica de Kleene que permitiria certos resultados com operandos desconhecidos.

Se todos os dados estão presentes, ambos os ramos de seleção e todos os operandos lógicos são avaliados. Divisão por zero ou erro numérico em ramo não selecionado gera EvaluationError; não é escondido por condição verdadeira/falsa. Caso haja indisponibilidade de referência em outro ramo, a suspensão ocorre antes da execução numérica; o consumidor não deve inferir ausência de erros numéricos posteriores de uma avaliação suspensa.

Categorias distintas:

- `InvalidDocument`: schema, tipo, dimensão, instrumento, versão, domínio ou complexidade inválidos; falha antes de acessar o dataset.
- `Evaluation` indisponível: somente falhas conhecidas de acesso causal, resolução, warmup e calendário do adaptador existente, com razões explícitas.
- `EvaluationLimitError`: orçamento offline estimado excedido antes de construir indicadores; não é documento inválido nem falta de dado de mercado.
- `EvaluationError`: operação numérica insegura, como divisão por zero, não finito ou magnitude excedida, em expressão estruturalmente válida.
- Invocação inválida (dataset incorreto, timestamp sem timezone, ausência de opt-in) e falhas inesperadas de provedor/programação propagam suas exceções; não são convertidas em indisponibilidade.

A v2 usa ValueError para disponibilidade. Para preservá-la integralmente, v3 mantém uma fronteira de compatibilidade fechada que traduz somente suas mensagens conhecidas em razões versionadas (por exemplo incomplete_causal_bucket, intrabar_unavailable e warmup_unavailable). Mensagem desconhecida ou invariantes quebradas propagam; testes injetam RuntimeError, TypeError e ValueError desconhecido. Essa dependência explícita precisa de revisão se uma versão futura do adaptador mudar mensagens; não há captura ampla de Exception transformada em unavailable.

## Causalidade, contexto e custo

`sf-logical-snapshot-1` contém identidade da expressão, decisão UTC, observações v2, razões de indisponibilidade e estimativa de trabalho. Mantém available_at, observed_until, nominal_close e hash do histórico de cada observação. A função não aceita snapshots forjados como fonte de avaliação. Como na SF-O12.2, a fonte é PETR4 M1/M5 auditada, com política explicitamente sintética synthetic_nominal_close; o suporte M15/H1 deriva desses dados, sem comprovar disponibilidade real, latência ou calendário de corretora.

Preservados profundidade 16, 128 nós totais, 32 parâmetros, 64 valores/domínio e 32 restrições. Booleanos e ramos contam junto com aritmética na mesma árvore. Limites adicionais offline: 32 grupos lógicos (AND/OR/NOT/seleções), aridade lógica máxima 8 e 16 referências estruturais distintas, contadas antes de resolver atribuições. Não se elevou nenhum limite nativo; grupos até oito reduzem profundidade desnecessária com custo ainda delimitado por 128 nós. Repetições de uma referência são cacheadas, mas não permitem exceder limites pela forma de atribuir parâmetros.

Preflight de custo: nós + quantidade de barras-fonte disponíveis até a decisão × soma de pesos por referência resolvida. Peso de preço=1; indicador não-SMA=8; SMA=período+8 (a referência SMA existente soma janelas). Limite 2.000.000 unidades estimadas por avaliação. É um teto conservador de trabalho estimado, não uma medição de CPU, tempo real ou garantia contra processo hostil. Permite fixtures usuais e recusa combinações grandes antes de construir indicadores; o dataset continua limitado a 100.000 linhas. O acesso à tupla interna de barras do adaptador é uma dependência local versionada/pinada, sem alterar a API v2.

Só o prefixo causal entra no orçamento: adicionar futuro válido não muda nem o resultado nem a decisão de orçamento. Os testes comparam resultados completos, snapshots e indisponibilidade em vários instantes de fronteira; toda referência compartilha o mesmo decision timestamp. Sufixos corrompidos continuam sendo recusados pela auditoria global da fonte; a propriedade não promete ignorar corrupção. Histórico mais antigo ou retificação de passado podem mudar sementes recursivas. Warmup mínimo não certifica convergência ou equivalência MT5.

## Exemplos A–M e referências independentes

Reutilizada, sem editar, a fixture M1 sintética da SF-O12.2: índice i desde 05/01/2026 00:00 UTC; O=C=100+i, H=102+i, L=98+i. Decisão 04:00 UTC; contexto M5. Cálculos de referência: último M5 O=335, H=341, L=333, C=339, amplitude=8; EMA2 M5=336,5; SMA3 M5=(329+334+339)/3=334; RSI2 M15=100; EMA2 H1=309; H1 fechado tem H=341. Esses esperados são cálculos separados das funções avaliadas.

| Caso | Expressão representada | Esperado |
|---|---|---|
| A | abs(L−EMA2) < 2×amplitude anterior | 3,5 <16 → true |
| B | 1×amplitude anterior como distância de stop | 8 distance, sem ordem |
| C | C < H1.high×(1−percentual/100), percentual parametrizável 0,5 | 339 <339,295 → true |
| D | C>O AND H−C <=0,25×amplitude | true AND 2<=2 → true |
| E | EMA2>SMA3 AND RSI2 M15>=70 | true |
| F | C<O OR EMA2>SMA3 | false OR true → true |
| G | NOT(C<O) | true |
| H | se C>O então EMA2 senão O | 336,5 price |
| I | se C>O então amplitude senão 2×ATR2 | 8 distance |
| J | se true então C senão EMA500 H1 | unavailable, ramo não selecionado sem warmup |
| K | C > amplitude | InvalidDocument, price versus distance |
| L | C M5 > EMA2 H1 fechada | 339>309 → true |
| M | repetir L com prefixo de 240 M1 versus 300 M1 | mesmo resultado e snapshot |

JSON completo em `config/generator/expressions_v3_examples.json`; testes carregam a fonte por ApprovedDataset/hash existente. Não há Lowest, Highest, cruzamento ou persistência temporal nova. Outras fixtures verificam resultados false, todos os comparadores, seleções booleanas/numéricas, promoção integer/scalar, falhas numéricas e tipos/unidades incompatíveis.

## Roadmap revisado e dependências futuras

O roadmap vigente foi registrado em SF_SUCCESSOR_PLAN.md, distinguindo aprovadas, entrega em avaliação e futuras. Estratégias devem ser próprias e combináveis sobre candles temporais; sem EA exclusivo por setup, sem dependência do GeraSet/Uni.mql5 e sem inventar fórmulas personalizadas. Renko e boxes ficam permanentemente excluídos. Resultados de terceiros não homologam desempenho financeiro.

Recomendação para SF-O12.4: priorizar um contrato explícito e versionado para séries históricas, calendário e sessões, antes de operadores temporais. Ele deve distinguir ausência de mercado de falha de coleta, fixar fuso e limites de sessão, impedir transporte silencioso de barra antiga e manter a política causal de disponibilidade. Deve definir como consultas históricas afetam orçamento, warmup e identidade, testar fronteiras/feriados/lacunas e preservar estas versões. Um caminho de consulta estruturada evita adaptar a AST a setups particulares. Nada disso foi implementado agora.

SF-O12.5 deverá tratar extensões de indicadores/compostos; SF-O12.6 condições temporais/estruturas de preço; SF-O12.7 memória/eventos/estados; SF-O12.8 ordens/execução; SF-O12.9 gerenciamento/risco; SF-O12.10 contrato completo; SF-O12.11 geração MQL5 e homologação incremental. Essa sequência é planejamento, não autorização.

Fora desta entrega: novos indicadores, indicadores encadeados, calendário completo, D1/W1/MN1, Lowest/Highest, persistência, cruzamentos universais, ordens pendentes, memória operacional, break-even, trailing, saídas parciais, reversões, motor evolutivo, lowering MQL5 e GUI. Sem compilação ou backtest nativo, MCPs MT5 ou subagentes. Rico, GeraSet, Uni.mql5, limites nativos e evidências anteriores permanecem intocados.

Continuam as ressalvas de homologação: comparabilidade conditional, reconciliação partial/inconclusive, sem certificação financeira, de custos, histórico ou equivalência integral/nativa; disponibilidade sintética e confiança local não são garantias operacionais gerais. Não há certificação financeira por estas fixtures. SF-O12.4 não foi iniciada; entrega aguarda avaliação humana.

## Resultado da validação

Rodada única consolidada: 143 testes aprovados (19 novos de lógica/tipos e 124 regressões pertinentes). Foram verificados verdade/falsidade/indisponibilidade, todos os comparadores, ramos não selecionados, propagação de falhas inesperadas, limites e orçamento, exemplos A–M, determinismo e causalidade por prefixos. Os 201 arquivos históricos protegidos foram conferidos antes e depois e permaneceram idênticos. Pins LF de v1/v2, registro, fórmulas, adaptador, gerador, preparação e templates também passaram. Zero compilações e backtests nativos.

Contagens e hashes dos novos artefatos: [SF_O12_3_VALIDATION.json](SF_O12_3_VALIDATION.json). Diff revisado; somente módulos novos, testes/JSON/documentação novos, registro de arquivos revisados no .gitignore e atualização aditiva do roadmap. Verificação de whitespace aprovada. Publicação em sf-o12-offline sem merge; entrega encerra a SF-O12.3 para avaliação humana.
