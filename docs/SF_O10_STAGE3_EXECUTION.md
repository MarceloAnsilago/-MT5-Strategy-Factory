# SF-O10 — Etapa 3: execução integrada do primeiro lote nativo

Concluído em 02/12/2026, a partir de `8ec6d988301794e8a9171321967ffa80fe6ec120`,
na branch `sf-o10-offline`. **Três backtests concluídos, uma tentativa por tarefa,
zero retries. O limite autorizado foi integralmente consumido.**

## Pré-execução e fluxo integrado

As decisões `accept_this_receipt_divergence` foram registradas individualmente
para os três hashes expressamente aprovados, após reconfirmar pacote, fonte,
recibo, EX5 e log com zero erros e zero avisos. A aprovação não altera os recibos
originais, que preservam código 1 e `review_required`; a decisão aceita está
registrada na invocação de cada tentativa. Não autoriza compilações futuras.
Os três pacotes e o manifesto `config/batches/sf_o10.stage3.native.json` foram
reutilizados sem recompilação.

Hashes dos três binários homologados da build 6363 e origem da pasta de dados
conferidos. MCPs desabilitados nos controles locais e da instalação. Sem processo
conflitante ou reserva pendente; espaço livre acima da cota de 1 GiB. Reutilizada
a cobertura histórica nativa da SF-O09 3E.6: 1.440 barras M1 no intervalo e
576 barras M5 anteriores, suficientes também para o período lento 21.
O cache de 2023 continua disponível e teve seu hash registrado nesta execução.

Para renovar demo, o terminal dedicado foi aberto com EAs desabilitados, sem
script ou configuração do Tester. O journal estava parcialmente em buffer;
após `CloseMainWindow` e saída normal 0, a evidência recente foi reconhecida pelo
gate existente. Os três perfis passaram na pré-execução, e cada executor refez
os controles sob sua guarda individual.

`NativeExperimentWorker.execute` despachou 5/20 → 8/21 → 9/21, usando
`NativeSFO09Backend` e `RestrictedSFO09Executor.run_restricted`. O lote levou
39,125 segundos. Todas as saídas de processo foram 0. Não houve execução direta
contornando o worker, recuperação de reserva, retry ou otimização.

Cenário preservado: EURUSD/M5, 01/11/2023 a 02/11/2023 exclusivo, M1 OHLC,
USD 10.000, alavancagem 1:1, volume 0,01 lote, atraso solicitado zero.
Depósito/alavancagem e modelo foram confirmados nos journals nativos; todos os
22 negócios de mercado de cada variante têm volume 0,01. Configuração, inputs,
run ID e cenário permanecem vinculados às capturas seladas. Mantidos 180 segundos
por tarefa/540 por lote e 64 MiB por tarefa/192 MiB no lote.

## Resultados

Valores monetários em USD. Operações correspondem a `Total Trades`; ordens e
negócios mantêm suas próprias contagens. Cada histórico também contém um registro
de depósito, separado dos 22 negócios de mercado. Quantidade de posições não
foi inferida.

| Candidato | EMA | Estado | Operações | Ordens | Negócios | Lucro bruto | Prejuízo bruto | Lucro líquido | Retorno % | Profit factor |
|---|---|---|---|---|---|---|---|---|---|---|
| `g1_7c8b8c987b584dbb` | 5/20 | Concluído | 11 | 22 | 22 | 6,5 | -5,0 | 1,5 | 0,015 | 1,3 |
| `g1_3921eca6715ddfb7` | 8/21 | Concluído | 11 | 22 | 22 | 4,94 | -4,86 | 0,08 | 0,0008 | 1,02 |
| `g1_8065c5a6a62584ab` | 9/21 | Concluído | 11 | 22 | 22 | 4,83 | -4,86 | -0,03 | -0,0003 | 0,99 |

Retorno derivado como `100 × lucro líquido / saldo inicial`; não é anualizado.
Drawdowns máximos de saldo e equity permanecem distintos dos drawdowns absolutos.

| EMA | DD máximo saldo / % | DD máximo equity / % | DD absoluto saldo / equity | Comissão / swap | Outros custos | Reconciliação | Comparabilidade formal |
|---|---|---|---|---|---|---|---|
| 5/20 | 2,98 / 0,03% | 4,7 / 0,05% | 1,03 / 1,83 | 0,0 / 0,0 | null | Inconclusiva, sem divergências | Condicional |
| 8/21 | 3,28 / 0,03% | 4,64 / 0,05% | 2,45 / 3,25 | 0,0 / 0,0 | null | Inconclusiva, sem divergências | Condicional |
| 9/21 | 3,39 / 0,03% | 4,56 / 0,05% | 2,56 / 3,36 | 0,0 / 0,0 | null | Inconclusiva, sem divergências | Condicional |

Comissão e swap zero são valores explícitos das tabelas completas capturadas.
Outros custos permanecem nulos: spread embutido nos preços não é uma despesa
separadamente confirmada. O nível de margem disponível no relatório não prova
margem monetária por ordem e não foi convertido em tal valor.

## Reconciliação e comparação histórica

Nos três resultados, lucro líquido coincide com a soma dos componentes monetários
dos negócios e com a diferença entre saldos inicial/final. As verificações
monetárias disponíveis não apresentam divergência. A reconciliação global continua
`inconclusive`, pois as fontes não fornecem todas as referências independentes,
posições, margem monetária por ordem, série de equity ou agregação por período.
Não foi concedida validação financeira plena.

O comparador existente classificou os pares como `conditional`. Permanecem
incompletos os fingerprints de histórico/custos e a confirmação genérica de
agentes/configuração efetiva. A indicação genérica de build não confirmada é uma
limitação de mapeamento nessa trilha: os snapshots nativos independentes comprovam
a build 6363 e seu hash. Nenhum desses campos foi preenchido por suposição.
Os três resultados ficam excluídos de comparação financeira plena, com os motivos
por tarefa registrados no JSON; a tabela acima apresenta os valores observados.

A EMA 5/20 reproduziu exatamente todas as métricas normalizadas da SF-O09 e as
45 linhas de suas tabelas de ordens/negócios, incluindo o depósito. Fonte,
especificação, cenário e terminal/build coincidem. EX5 e recibo diferem: a execução
histórica usou compilação 6361; a atual, compilação 6363 aprovada individualmente.
Lucro líquido +1,50, PF 1,30, 11 operações e DD máximo saldo/equity 2,98/4,70 foram
reproduzidos. Esta é uma constatação descritiva de repetição do resultado; a
comparação formal com o histórico também permanece condicional pelos motivos
acima. Não se presume equivalência geral dos binários nem robustez financeira.

## Rastreabilidade, testes e encerramento

- EMA 5/20: `local_b6233b9fc01f2aefe07beec256fc4baa`; manifesto de captura `cc27911515251098e0f837aaf164107aea485ece0db4999e04f0a990c1172888`.
- EMA 8/21: `local_6459b20693a299990e08a851b092d0e0`; manifesto de captura `8b7f2ce7bebabdac33089fa9378ef511ec2622d86816c725802562ba9b8c008c`.
- EMA 9/21: `local_405e1fb4daf2854d37eea85c614b04a1`; manifesto de captura `2711bdcf60ee1e3d63bf6485ed6697dc9a33a24acc5127536bf96ff844cc9415`.

As três capturas foram recolhidas novamente com `collect_sfo09`, verificando
recibos externos, hashes, cenário, telemetria e vínculo com a identidade da tarefa
no ledger. Os hashes dos resultados persistidos coincidem com os registros do
worker. Verificados 66 arquivos das novas capturas/recibos e os 33 arquivos
históricos protegidos da SF-O09, todos preservados.

**75 testes de regressão passaram**, zero falhas/erros: worker nativo, executor
dedicado, preparação de perfil, coletor, histórico financeiro e contratos
financeiros de lote. Não foi necessário alterar o código aprovado em `8ec6d98`.

Terminal, MetaEditor e Tester dedicados encerrados normalmente; nenhum processo
ativo ou reserva pendente. Arquivo de guarda histórico preservado. MCPs continuam
desabilitados; Rico, GeraSet e Uni.mql5 intocados. Nenhuma negociação real,
recuperação de reserva ou próximo lote/fase foi iniciado.

Evidência pública consolidada: [SF_O10_STAGE3_EXECUTION.json](SF_O10_STAGE3_EXECUTION.json).
Originais privados em `runs/<run_id>/`, recibos em `runs/receipts/`, ledger em
`runs/sfo10_native/`; auditoria em `artifacts/sf_o10_stage3_execution_20261202/`.
Binários, journals brutos, dados de conta e reservas não integram a publicação.

A Etapa 3 encerra a execução autorizada com sucesso operacional e ressalvas
financeiras explícitas. A próxima fase aguarda avaliação; não há ranking,
estratégia vencedora ou autorização para mais backtests neste lote.
