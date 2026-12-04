# SF-O12.6A — Operadores temporais universais

Entrega exclusivamente offline, de 04/12/2026, para avaliação humana. Base verificada:
`fa739f14e30f34eb913ad73db8aef177026f0854`, branch `sf-o12-offline`, limpa e sincronizada;
509 testes, 201 arquivos históricos e registro 53 públicos/30 privados. Nenhum indicador
novo foi registrado. Não se declara homologação nativa ou equivalência de plataforma.

## Arquitetura e contratos

A fachada `indicator_library_v4` exige adoção explícita de `sf-library-4`,
`sf-buffer-demand-4`, `sf-expression-12`, `sf-types-5` e avaliação
`strict_temporal_snapshot`; produz `sf-library-snapshot-4`. Os nós temporais pertencem
a `sf-temporal-1`, separado de `sf-indicators-7`, que permanece congelado.
`temporal_graph` valida todo o documento antes da poda; `library_plan_v4` mantém a
deduplicação e a união de buffers; `library_executor_v4` reutiliza os kernels e o
`IntegratedContext` aprovados. O runtime temporal utiliza somente callbacks internos
do executor; documentos não podem injetar código, funções, fontes ou caches.

As versões anteriores continuam acessíveis e inalteradas. Não há migração automática.
O novo grafo/executor são derivados versionados: isso conserva as evidências antigas,
ao custo de manutenção paralela. Não se fez refatoração ampla nesta autorização.

## Fórmulas e igualdade

Seja X[i] a expressão inteira avaliada no fim da observação esperada selecionada,
com i=0 representando a âncora fechada e i=N a N observações anteriores. As sequências
são avaliadas em ordem cronológica, do passado para a âncora.

| Operador / AST | Fórmula e convenção |
|---|---|
| CrossAbove / `cross_above` | A[1] <= B[1] e A[0] > B[0] |
| CrossBelow / `cross_below` | A[1] >= B[1] e A[0] < B[0] |
| Delta / `delta` | X[0] − X[N] |
| ROC / `roc_temporal` | 100 × (X[0] − X[N]) / X[N], domínio descrito abaixo |
| Rising / `rising` | Cada uma das N transições é estritamente crescente |
| Falling / `falling` | Cada uma das N transições é estritamente decrescente |
| SlopeEndpoints / `slope_endpoints` | (X[0] − X[N]) / N, por observação de amostragem |
| Changed / `changed` | X[0] != X[N], igualdade numérica exata ou booleana |
| AtOffset / `at_offset` | X[N]; offset zero é a âncora fechada |

Igualdade anterior permite cruzamento; igualdade atual não permite. Permanecer acima
ou abaixo não constitui cruzamento. Empates interrompem Rising/Falling; N transições
exigem N+1 observações. Changed não exige cruzamento nem memória de eventos.
SlopeEndpoints não é o indicador SLOPE/OLS: no vetor [0,9,1,6], N=3, vale 2;
a regressão OLS vale 1. Delta positivo não implica Rising: [1,3,2] dá Delta=1 e Rising=false.
AtOffset desloca conjuntamente todos os operandos, indicadores e condições internas.

Cada nó declara `formula` exatamente como no catálogo temporal, `instrument`,
`timeframe` de amostragem e `sampling: closed_expected`. Cross usa `args` com dois
operandos; os demais usam `arg` e `period`, exceto AtOffset, que usa `offset`.
Não se aceita aproximação de igualdade configurável. A aritmética Decimal mantém
a precisão 34 e o contexto isolado do executor anterior.

## ROC, tipos e proveniência

ROC exige `domain: strict_positive_path`: todas as N+1 observações da expressão
precisam ser estritamente positivas. Zero no denominador produz indisponibilidade
`undefined_temporal_roc`; qualquer outro valor não positivo produz
`temporal_domain_violation`. Queda entre valores positivos pode resultar em ROC negativo.
Essa variante conservadora explicita também o comportamento em mudanças de sinal.
Tipos conhecidos como volume assinado, taxas e produtos não suportados são recusados
na admissão. Uma expressão de distância/escalar potencialmente assinada recebe a
verificação dinâmica do caminho. Variante algébrica assinada permanece adiada.

O indicador ROC registrado permanece intacto. Não foi fundido com o operador, pois
domínio, caminho histórico, provas e identidade são diferentes; ambos podem compartilhar
suas fontes e buffers por meio do planejador. Nenhuma fórmula antiga foi alterada.

As regras dimensionais e de proveniência de sf-types-4 permanecem: Delta de preço é
distância; Delta de volume conserva natureza/unidade/fonte, com sinal permitido.
Rising/Falling/Cross/Changed retornam booleano com união das proveniências e contextos
dos operandos. Changed e AtOffset aceitam booleanos; operações numéricas os recusam.
AtOffset preserva o tipo integral. ROC retorna percentual conservando a proveniência.
Não há conversão implícita de preço para pontos/ticks/percentual nem mistura numérica
de volume real e ticks ou de fontes incompatíveis.

sf-types-5 acrescenta `rate_context=(instrumento,timeframe_amostragem)` às taxas.
SlopeEndpoints produz as unidades por observação já existentes (inclusive volume),
sem confundir taxas M5 e H1. Comparação/aritmética de taxas com denominadores conhecidos
diferentes é recusada. Taxas de ordens superiores, produtos e inclinações de dimensões
não suportadas são recusadas explicitamente. Uma constante tipada sem denominador
conhecido pode vincular-se ao contexto conhecido na comparação.

## Calendário, disponibilidade e multitimeframe

A decisão é explícita. A âncora é o último slot fechado esperado do timeframe declarado;
não existe shift zero forming dentro de uma operação temporal. Os shifts das folhas
fechadas continuam positivos. O deslocamento se refere a observações do calendário,
não a minutos corridos nem às últimas observações válidas encontradas no dataset.
Fins de semana, feriados, pausas, overnight e mudanças de horário seguem o calendário
aprovado. Lacunas reais não são puladas.

Todos os operandos necessários são avaliados, sem curto-circuito que oculte ausência.
Cross lê ambos nos dois instantes; Rising/Falling e ROC leem toda a sequência.
Delta/Changed/Slope leem os extremos; AtOffset lê o alvo. Adicionalmente, esta variante
valida conservadoramente a continuidade OHLC de todo o caminho esperado entre alvo e
âncora, inclusive para extremos e offset. Uma lacuna intermediária torna a consulta
indisponível. Não há recuperação genérica de janelas ou estados recursivos truncados.

Ausência, histórico insuficiente e domínio indefinido retornam `unavailable` com motivo;
false é resultado booleano disponível. Dimensão inválida é erro de documento; orçamento
excedido é `EvaluationLimitError`. A construção de provas também consome trabalho,
memória e orçamento de canonicalização.

CrossAbove(Close_M5,EMA20_H1), amostrado em M5, reavalia ambos os operandos em cada fim
M5 selecionado. A EMA usa exclusivamente o último H1 fechado naquele instante: repete
o valor causal entre fechamentos e muda quando há novo fechamento H1. Não utiliza o H1
em formação nem cria resampling implícito. Amostrar o mesmo cruzamento em H1 é outro
contrato, identidade e conjunto de observações. Provas registram decisão, âncora,
referências, disponibilidade, calendário e prefixos causais de fonte.

Composições multitimeframe temporais são suportadas na expressão raiz. Quando o resultado
numérico alimenta um `numeric_source` e outros indicadores, esta versão exige que a
amostragem e todos os contextos de entrada sejam do mesmo timeframe. Essa restrição
explícita conserva a unidade dos metadados escalares de histórico dos buffers. Booleanos
continuam como expressões; não se introduziu um produtor de vetores booleanos.

`temporal_requirements()` expõe limites de caminho por operador e mínimos/máximos de
domínio por buffer/contexto. O grafo combina requisitos transitivos em cadeias de mesmo
contexto. Não se somam contagens M5 e H1 como um único lookback; em raízes multitimeframe,
o calendário e as referências efetivamente selecionadas são a autoridade sobre cobertura.
Essa descrição por contexto não promete um escalar de histórico suficiente para todo
calendário possível. Todos os valores do domínio dos parâmetros são validados na admissão.

## Reutilização, identidade e limites

Vetores de indicadores são calculados uma vez por identidade causal e buffers unidos.
Consultas temporais equivalentes compartilham resultado e prova por avaliação, inclusive
aliases de buffers e parâmetros discretos que resolvem ao mesmo valor. A chave inclui
AST normalizada, fórmulas, valores atribuídos, identidades dos buffers, calendário e slot
âncora. Estrutura mantém os domínios; expressão e atribuição mudam quando muda o valor.
Os caches de AST, resultados e provas são locais; não existe cache global.

| Limite novo | Valor |
|---|---:|
| Operadores temporais declarados | 16 |
| Profundidade temporal | 3 |
| Offset / Delta / Changed / Slope máximo | 255 |
| Rising/Falling/ROC: máximo de transições | 64 |
| Consultas/provas temporais únicas por avaliação | 4.096 |
| Expansão histórica conjunta | 4.096, teto anterior mantido |
| Canonicalização temporal (chaves + provas) | 1 MiB; 128 KiB por valor |

Os perfis `legacy` e `composition_offline` e todos os tetos anteriores permanecem:
32 nós declarados, 40 expandidos, 28 kernels estruturais, 24 referências estruturais,
128 nós AST conjuntos, profundidade 16, composição 8, 32 grupos lógicos; efetivos
32 nós, 18 kernels/18 referências (16/16 no legacy), 64 arestas e buffers.
Documento limitado a 64 KiB/4.096 itens/profundidade de containers 32/string 8.192.
Execução limitada a 2.000.000 unidades de trabalho e 100.000 entradas modeladas de
512 bytes. Memória inclui caches, caminhos, operandos, provas e dependências temporais,
além dos vetores/contextos anteriores. A estimativa não é medição de RSS.
Expansões multiplicativas aninhadas são recusadas antes de executar; consultas e provas
recebem cotas antes de crescer. Nenhum limite anterior foi ampliado.

## Evidências e medições

Comandos reproduzíveis: `python -m unittest discover -s tests -p test_temporal.py -q`,
`python tests/measure_temporal.py` e `python tests/validate_temporal.py`.
Os exemplos executáveis estão em `SF_O12_6A_EXAMPLES.json`; os valores esperados usam
vetores manuais ou o avaliador de calendário anterior como oráculo pontual, sem chamar
os operadores novos para gerar expectativas. Os 49 casos A–AW são classificados
individualmente no JSON de validação. Diagnósticos e preparação de B não são anunciados
como funcionalidades implementadas. A validação consolidada aprovou 585 testes distintos:
509 anteriores e 76 novos, sem falhas, erros, testes ignorados, duplicação de identidades
ou contagem de subtests. A–AW: 42 aprovações funcionais e sete diagnósticos concluídos.
Os 201 hashes históricos foram conferidos antes e depois da rodada de 62,996 segundos.

`SF_O12_6A_COST.json` registra uma amostra por cenário (tempo diagnóstico), trabalho,
consultas declaradas/requisitadas/efetivas/compartilhadas, nós, kernels, passes, buffers,
células vetoriais e memória modelada, com execução parcial para bloqueios.
Os 15 cenários estão disponíveis em 600; em 2.000, 14 disponíveis e um bloqueado.
Os 12 cenários pontuais solicitados ficam disponíveis nos dois tamanhos.

| Cenário | 600: ms / entradas / trabalho | 2.000: ms / entradas / trabalho |
|---|---|---|
| Cruzamento simples | 173 / 18.053 / 15.087 | 564 / 60.053 / 50.116 |
| Cruzamento EMA/DEMA | 235 / 19.861 / 29.409 | 722 / 66.061 / 98.023 |
| M5 versus EMA20 H1 | 108 / 7.603 / 7.398 | 326 / 25.215 / 24.410 |
| Rising(Delta(X,10),20) | 133 / 10.784 / 11.366 | 427 / 33.184 / 32.380 |
| Delta de Supertrend | 253 / 27.375 / 124.990 | 781 / 91.775 / 421.804 |
| Série Delta alimentando SMA | 244 / 34.203 / 48.585 | Bloqueada por canonicalização |
| Série equivalente sem operador temporal | 152 / 16.216 / 18.009 | 497 / 54.016 / 60.023 |

Operadores aninhados reutilizam os mesmos vetores; 22 consultas efetivas nesse exemplo
não significam 22 reconstruções do indicador. O caso de consultas idênticas registra
duas requisições e uma consulta/prova efetiva. Delta e ROC compartilham a fonte, mas são
consultas matematicamente diferentes. Cotas não são elevadas para melhorar resultados.

**Pendência de escala de prioridade alta:** F.3 tinha 10 cenários disponíveis em 600,
8 em 2.000 e zero em 5.000. Esse resultado anterior permanece válido e não foi reexecutado.
Consultas pontuais têm custo temporal limitado; já uma série temporal inteira conserva
uma prova por âncora e agrava o custo. Em 600, o exemplo cresce de 16.216 para 34.203
entradas modeladas; em 2.000, atinge 1 MiB de canonicalização antes da conclusão, com
1.211 provas efetivas. Esse é um bloqueio computacional diagnosticado, não uma aprovação
em escala. A execução interrompe sem emitir resultado parcial como disponível.
Retenção seletiva/streaming e representação compacta de provas exigem projeto próprio
antes de homologação em escala; não foram implementados. Não se truncam estados,
origens ou provas, e não se aumenta a memória. Nenhuma rodada de 5.000 foi necessária.

## Encerramento e preparação de B

Setup019 recebe somente cobertura aditiva de Delta, inclinação por observação,
Rising/Falling, ROC positivo, cruzamentos, Changed e AtOffset. O bloqueio formal original
foi preservado. Posição na sessão, horários relativos, condições por horário, estado
operacional, stops/targets condicionais, risco e equivalência ADX Profit permanecem
pendentes. Não se criou EA exclusivo nem se alteraram GeraSet/Uni.mql5 ou CAS/templates.

Para B, ConsecutiveTrue, CountTrue, AllTrue e AnyTrue poderão consumir expressões
booleanas avaliadas em cada slot fechado usando a infraestrutura de âncora/calendário
e proveniência desta etapa. Será preciso um contrato de série booleana causal com
validade por slot e cotas de retenção/provas; não converter booleano em fonte numérica.
BarsSince exige política explícita de início de busca, ausência de evento, lacunas,
retomada e estado matemático limitado, sem antecipar memória operacional. Definir
primeiro Missing versus false e a disponibilidade estrita de cada agregação.
Recomenda-se autorizar B separadamente, com revisão da retenção antes de depender de
vetores booleanos longos. Nada disso foi implementado nesta entrega.

Pivôs, fractais, suportes/resistências, toques, rompimentos/retestes, seletores por
horário, alinhamento gráfico Ichimoku, ordens, stops, risco, motor criativo, AG, UI,
geração MQL5 e Renko/boxes permanecem fora desta autorização. Zero subagentes, MCP MT5,
Rico, compilação/backtest/paralelismo nativo ou merge. A encerra para avaliação humana;
B–F não foram iniciadas.
