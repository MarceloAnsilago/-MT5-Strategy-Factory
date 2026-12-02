# SF-O10 — Etapa 3: integração preparada, lote pendente

Registro histórico anterior à aprovação dos recibos. Em 02/12/2026, as decisões
individuais foram concedidas e o lote foi executado. Estado atual no
[relatório de execução](SF_O10_STAGE3_EXECUTION.md); o conteúdo abaixo preserva
o ponto de interrupção anterior.

Estado em 02/12/2026, retomado de `c8863db` na branch `sf-o10-offline`.
**Zero backtests iniciados e zero despachos reservados.** A integração foi
verificada offline; o lote real permanece bloqueado pela revisão dos recibos.

## Trabalho preservado e integração

Os três pacotes da interrupção foram validados contra os hashes originais e
preservados. Cada um foi compilado uma vez no MetaEditor dedicado 6363, em destino
novo da SF-O10. Fontes, EX5, dependências, logs, invocações e recibos estão
arquivados localmente. Os artefatos históricos da SF-O09 permanecem intactos.

`prepare_profile` reconhece três vínculos finitos de pacote, fonte, recibo,
EX5 e cenário em `config/tester/sf_o10.profiles.json`. O vínculo histórico continua
válido. A escolha do destino dedicado mantém a verificação de caminho no backend.
Cada autorização continua vinculada ao run ID e aos hashes individuais; revisão
do recibo e confirmação do cenário continuam separadas.

`NativeExperimentWorker` reutiliza o manifesto, ledger SQLite com sincronização
FULL, lock de worker, cotas e cancelamento do `BatchController`. Usa o contrato
da etapa 2 para gerar um run ID por tarefa e chama o mesmo `NativeSFO09Backend`
e `RestrictedSFO09Executor`. Não duplica o lançador nem a reserva do MT5.
Registra a tentativa antes de construir o backend e impede replay após consumo.
Estados nativos `executing`/`completed` distinguem-se dos estados simulados.
Demo recente, identidade, integridade, reserva individual, timeout e captura
selada continuam obrigatórios.

O coletor existente verifica a captura e o recibo externo independente. O worker
confere candidato, recibo, run ID e estado antes de associar o resultado à tarefa,
salvando também o hash do manifesto da captura. Qualquer exceção interrompe o
lote conservadoramente e preserva os sucessos anteriores. Não há retry ou
recuperação automática de reservas.

## Testes

170 testes pertinentes ficaram aprovados: 169 na primeira rodada; um teste novo
teve sua entrada de fixture corrigida e a suíte nova de sete testes passou.
Os outros 163 testes válidos não foram repetidos. A correção removeu `spread=null`
da entrada da API `prepare`, que exige os campos documentados sem esse adicional.

Cobertura: regeneração dos três pacotes; despacho ordenado; revisão ausente na
terceira tarefa impedindo todos os despachos; falha intermediária; captura
incorreta; mutação de vínculos; cancelamento; recusa de replay; regressões de
perfil, captura, coletor, contratos financeiros e lotes. O despacho usa mocks nos
testes e não constitui homologação operacional dos novos perfis.

## Resultado consolidado

Cenário: EURUSD/M5, 01/11/2023 a 02/11/2023 exclusivo, M1 OHLC, USD 10.000,
alavancagem 1:1, volume previsto 0,01 lote e atraso zero. Limites congelados:
três tarefas, uma tentativa cada, 180 segundos por tarefa/540 no lote,
64 MiB por tarefa/192 MiB no lote e pelo menos 1 GiB livre.

| Candidato | EMA | Estado operacional | Operações | Lucro líquido | Retorno % | PF | DD monetário/% | Custos | Reconciliação | Comparável |
|---|---|---|---|---|---|---|---|---|---|---|
| `g1_7c8b8c987b584dbb` | 5/20 | Revisão pendente; não despachado | null | null | null | null | null / null | null | Sem execução | Não |
| `g1_3921eca6715ddfb7` | 8/21 | Revisão pendente; não despachado | null | null | null | null | null / null | null | Sem execução | Não |
| `g1_8065c5a6a62584ab` | 9/21 | Revisão pendente; não despachado | null | null | null | null | null / null | null | Sem execução | Não |

As três tarefas permanecem pendentes, sem falha de backtest registrada. Não há
resultado financeiro, comparação, ranking, vencedor ou inferência de robustez.

## Bloqueio e decisão necessária

As três compilações registraram zero erros e zero avisos, mas retornaram código
de processo 1. O validador manteve `review_required`. O gate real de preparação
retornou `compilation_receipt_still_pending_explicit_review` antes de construir
o backend, reservar despacho, consultar demo ou iniciar o terminal.

A exigência vem de `validate_launch_gate`, em
`strategy_factory/dedicated_sfo09.py`: cada recibo com código 1 exige a decisão
explícita `accept_this_receipt_divergence`, vinculada a seu SHA-256. A autorização
geral do lote não foi convertida nessas três decisões individuais.

| EMA | SHA-256 do recibo que precisa de revisão |
|---|---|
| 5/20 | `a6cea4c7bdc3ab89c1a399671520340c21c06c78da82adeae76a8b4aa65917ec` |
| 8/21 | `f807fdc84765ced02a3ae8369653d673fefa31eb10ac0386eb181ed23a859cae` |
| 9/21 | `c1369a4245e5610121e4d89bb05ee88a41b08a49beb3183ec1b0168670b73c15` |

Após a aprovação dos três recibos, retomar com os mesmos pacotes e manifesto
`config/batches/sf_o10.stage3.native.json`, obtendo demo recente e reconfirmando
os controles de runtime. Não é necessário recompilar pacotes intactos.
Nenhuma autorização de recuperação de reservas foi presumida.

## Ambiente e rastreabilidade

Git inicialmente limpo e sincronizado em `c8863db`. Terminal e MetaEditor dedicados
mantêm os hashes homologados da build 6363. Ao final, não há processo de Terminal,
MetaEditor ou Tester ativo, nem reserva `.sf_local_tester.lock`. O arquivo de guarda
histórico permanece intacto. O terminal não foi aberto nesta retomada; demo recente
ainda deverá ser obtida antes do lote.

MCPs permanecem desabilitados. Não houve subagentes, acesso à Rico, negociação real,
otimização, alteração da biblioteca de estratégias, GeraSet ou Uni.mql5.

Evidência pública: [SF_O10_STAGE3_INSPECTION.json](SF_O10_STAGE3_INSPECTION.json).
Evidências locais: `artifacts/sf_o10_stage3_20261201_173836/`, incluindo
`compilations.json`, `profiles.json`, `handoffs_pending_review.json`, `gate_result.json`,
`native_ledger_state.json` e `inspection_resume.json`. Ledger em `runs/sfo10_native/`.
Binários, logs brutos e arquivos privados permanecem excluídos do Git.

A Etapa 3 permanece pendente do lote real e de sua consolidação financeira.
A autorização máxima de três backtests segue sem consumo.
