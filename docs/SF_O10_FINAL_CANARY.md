# SF-O10 — Canário final e encerramento técnico

**Canário aprovado e SF-O10 tecnicamente encerrada com ressalvas**, em 02/12/2026,
a partir de `14653c781be8d98b7d6652fe2c187d99b222f161`, branch `sf-o10-offline`.
A autorização do usuário permite este encerramento após aceitação operacional;
as dívidas financeiras e de escala permanecem documentadas e não foram ocultadas.

## Readmissão e execução

`compile_successor.SuccessorAdmission` reutiliza a âncora/DPAPI, chave e política
aprovadas. O produtor original e a política não foram modificados. Um ledger
separado, protegido pela ACL existente, registra o vínculo sucessor com MAC e o
consumo único por escopo de compilação. O manifesto, vínculo e ambos os ledgers
anteriores permanecem byte a byte intactos; nenhuma tabela original foi migrada,
resetada ou marcada retroativamente como consumida.

- Predecessor bloqueado: `local_1dbc756cb231453db38e1878c96f97c1`, zero despachos/tentativas.
- Sucessor concluído: `local_fc898f391cf48050e630c05ef19a2850`, uma tentativa/despacho.
- Compilação, EX5, recibo e captura existentes reutilizados; **zero novas compilações**.
- Uma tarefa, **180 s individual / 300 s de lote**, com 120 s de folga para controle
  e encerramento; cotas de artefatos/disco preservadas e zero retries.
- O token antigo é recusado pelos gates oficiais após a readmissão. Unicidade de
  vínculo e consumo são transacionais no novo ledger, sem alterar o anterior.

O novo contrato exige exatamente esse orçamento/candidato/cenário, fonte, EX5,
recibo e política. Confere o estado bloqueado não consumido, hashes dos arquivos
anteriores e vínculo original, além dos hashes dos verificadores. Não constitui
aprovação automática genérica ou ampliação dos limites de estratégias/tarefas.
O modelo de confiança continua local ao usuário Windows/SO/ACL/DPAPI e código
revisado; não cobre comprometimento do mesmo usuário, administrador ou kernel.

Demo renovada imediatamente antes da tentativa, sem EA/Script/Tester, com saída
normal 0; refresh de cerca de 11,4 s. O worker oficial `NativeExperimentWorker`
consumiu a decisão uma vez e chamou `NativeSFO09Backend` e
`RestrictedSFO09Executor`. Execução do worker: **15,562 s**, abaixo de 300 s;
processo/captura observados em cerca de 9,49 s, abaixo de 180 s. Processo nativo
terminado com código 0, relatório fresco, telemetria e captura selada aceitos.

Cenário preservado: EMA 5/20 autenticada, EURUSD/M5, 01/11/2023 a 02/11/2023
exclusivo, M1 OHLC, USD 10.000, alavancagem 1:1, 0,01 lote e atraso solicitado zero.

## Resultado e ressalvas

| Campo | Resultado |
|---|---:|
| Operações / ordens / negócios de mercado | 11 / 22 / 22 |
| Lucro bruto / prejuízo bruto | USD 6,50 / −5,00 |
| Lucro líquido / retorno derivado | USD +1,50 / 0,015% |
| Saldo inicial / final | USD 10.000 / 10.001,50 |
| Profit factor | 1,30 |
| DD máximo saldo | USD 2,98 / 0,03% |
| DD máximo equity | USD 4,70 / 0,05% |
| Comissão / swap explícitos | USD 0 / 0 |
| Outros custos / posições | null / null |
| Reconciliação / comparabilidade | `inconclusive` / `conditional` |

23 checks financeiros coincidem e 29 não têm referência disponível; nenhum diverge.
Ledger de negócios, telemetria e saldos conciliam os valores monetários disponíveis.
O retorno é `100 × lucro líquido / saldo inicial`, sem anualização ou inferência
de robustez. Zero comissão/swap vem da fonte; outros campos ausentes não viraram zero.

As métricas normalizadas coincidem com a referência EMA 5/20
`local_b6233b9fc01f2aefe07beec256fc4baa`. O comparador permanece condicional:
fingerprints de histórico/custos, confirmação completa de configuração/agentes
e referências financeiras independentes continuam incompletos. Igualdade das
métricas não prova equivalência desses contextos. Margem monetária por ordem,
posições e série independente de equity permanecem dívida técnica.

## Aceitação e encerramento

**62 testes pertinentes aprovados**, zero erros/falhas: sete novos da readmissão,
além das regressões do produtor, worker, executor e coletor. Cobrem replay,
segundo escritor, consumo duplicado, orçamento diferente de 180/300, troca de
artefatos/escopo/código, alteração do predecessor e recusa de autoridade sintética.
Testes anteriormente válidos fora das alterações não foram repetidos.

Consumo autenticado confirmado: **um no sucessor, zero no predecessor**. A captura
foi recolhida novamente, com recibo externo, hashes e vínculo ao resultado do
worker verificados. Foram conferidos 169 arquivos anteriores, todos preservados.
Nenhuma reserva operativa pendente ou processo dedicado ativo; guarda preservada.
Sem recuperação de reserva, MCPs, subagentes, paralelismo, negociação real ou
alteração de Rico/GeraSet/Uni.mql5. Nenhum merge automático.

Registro formal: [sf_o10.closure.json](../config/tester/sf_o10.closure.json).
Evidência: [SF_O10_FINAL_CANARY.json](SF_O10_FINAL_CANARY.json).
Auditoria local: `artifacts/sf_o10_final_canary_20261202/`; captura original em
`runs/local_fc898f391cf48050e630c05ef19a2850/`, ledger do worker em
`runs/sfo10_final_canary/` e ledger sucessor separado na raiz protegida existente.
Chaves, ledgers privados e dados de conta não são publicados. Preservar snapshots
exatos dos verificadores para validação histórica; code drift continua falhando fechado.

O encerramento é técnico e restrito aos critérios operacionais exercitados.
Não concede aprovação genérica de produção nem autorização para mais backtests.

**SF-O11 não iniciada.** Proposta para avaliação futura: armazenamento imutável por
conteúdo, deduplicação segura de compilador/dependências, ampliação gradual de
limites com cotas, renovação automática de demo e agrupamento eficiente de
resultados comparáveis. Nenhuma dessas ampliações foi implementada nesta etapa.
