# MT5 Strategy Factory

SF-O09: encerramento técnico com ressalvas aprovado em 01/12/2026. O sucesso
operacional da build 6363 está restrito ao cenário executado; a reconciliação global
continua limitada pelas fontes disponíveis. Consulte
[roadmap atualizado](docs/SF_SUCCESSOR_PLAN.md) e
[registro de encerramento](config/tester/sf_o09.closure.json).
A SF-O10 concluiu seu primeiro lote nativo sequencial em 02/12/2026: três tarefas,
uma tentativa cada, com sucesso operacional e ressalvas de reconciliação financeira.
Consulte o [relatório do lote](docs/SF_O10_STAGE3_EXECUTION.md).
Consolidação posterior: [preparação offline para escala](docs/SF_O10_SCALE_READINESS.md),
com política opt-in de compilação e reanálise de evidências; produção permanece
bloqueada para essa política e a SF-O11 não foi iniciada.
O [piloto do produtor autenticado](docs/SF_O10_PRODUCER_PILOT.md) validou uma
compilação e a decisão restrita da política; o worker bloqueou antes do backtest
por falta de margem no orçamento do lote. Não houve retry ou aprovação genérica.
O [canário sucessor](docs/SF_O10_FINAL_CANARY.md) concluiu a execução ponta a ponta,
com consumo único e sem recompilar. A SF-O10 está tecnicamente encerrada com
ressalvas; [registro formal](config/tester/sf_o10.closure.json). SF-O11 permanece
somente proposta, sem autorização de início.


## SF-O09 — Etapa 3D.4: fronteira dedicada restrita (preparação offline)

`dedicated_sfo09.RestrictedSFO09Executor` reutiliza `LocalTesterExecutor`, sua
reserva/guarda, os checks de identidade/conclusão e a captura bruta da 3D.3.
`NativeSFO09Backend` reutiliza inspeção, inventário de logs, lançamento e polling
do backend dedicado. O caminho SF-O09 é separado: `checked_profile` e os caminhos
SF-O07/SF-O08 continuam fechados. Não foi acrescentada CLI nativa ou opção observed.
Nenhum backend Windows real foi inicializado ou lançado nesta etapa.

`run_restricted` recebe pacote, recibo, cenário, perfil preparado e run_id explícito.
Revalida os pins da 3D.1 antes da preparação e imediatamente antes do lançamento,
sob guarda. Para o backend nativo, o EX5 deve estar exatamente em
`AEF1...\MQL5\Experts\MT5StrategyFactory\SFO09\Compile_g1_7c8b8c987b584dbb_001`;
saída e reserva são as dedicadas existentes. Simulação exige raiz e reserva em
temporários; recusa o caminho operacional antes de abri-lo.

São exigidos três registros explícitos, sem defaults permissivos:

1. `authorization`: authorized=true, run_id, candidate_id, package_manifest_sha256,
   receipt_sha256, ex5_sha256 e cenário completo, todos iguais ao escopo validado.
2. `review_decision`: receipt_sha256 exato, exit_code=1 e
   decision=accept_this_receipt_divergence. Não existe aceitação genérica de códigos
   não zero. Nenhuma decisão real desse tipo foi emitida nesta etapa.
3. `scenario_confirmation`: confirmed=true e cenário completo exato. A confirmação
   real depende dos dados do ambiente; não é inferida do JSON proposto.

O perfil e recibo originais permanecem review_required, exit code 1 e
divergence_accepted=false. Uma eventual decisão separada fica registrada na
invocation.json e não reescreve a compilação. Sem esses registros, a construção
do backend nativo e a fronteira do executor recusam a tentativa. O backend também
fica limitado ao run_id aprovado e a uma chamada, sem repetição.
O próprio método launch exige a guarda da instalação em posse do executor,
confere seu digest/run_id e cria backend_launch.json por escrita exclusiva antes
de iniciar o processo; uma segunda chamada no mesmo diretório não reutiliza o ticket.

Sob guarda, a rotina grava INI dedicado, inputs.set, cenário, perfil e
launch_inputs.json com hashes desses insumos. Reconfere os hashes antes de chamar
o backend. O SET é instalado futuramente como sf_o09_<id>.set, sem sobrescrita,
e o INI referencia esse nome. A reserva inclui o hash do SET; o formato antigo
permanece aceito. Reserva retida/guarda ocupada bloqueia sem lançar nem liberar.
Os testes dessa condição usam exclusivamente arquivos temporários.

O backend dedicado verifica novamente instalação/demo/build/EX5/fonte, ausência
de terminal e de MetaEditor dedicado ou identidade de processo desconhecida,
ausência do relatório nas duas raízes e inputs íntegros. Reutiliza offsets dos
logs anteriores ao lançamento e captura os intervalos novos, com fonte, offset,
tamanho e SHA-256. Arquiva cada intervalo em journal_range_<n>.bin, os journals
decodificados, HTML bruto, INI/SET e source_hashes.json. O coletor reconstrói os
journals a partir dos intervalos e confere a igualdade; não abre os caminhos de
logs declarados ao importar. Fonte, cenário e relatório são ligados pelo perfil,
INI, InpRunId, telemetria e contexto HTML, usando o coletor 3D.2.
execution_before.json e execution_after.json preservam somente os campos seguros
de identidade usados nos checks, sem login, servidor ou credenciais.

`observed` é emitido apenas após `NativeSFO09Backend.collect` devolver envelope
interno vinculado à chamada e ao run_id. Dicionário com evidence_kind=observed,
backend simulado ou mera mudança de campo não ganha essa procedência. O executor
força synthetic para qualquer backend simulado. A finalização compartilhada exige
o envelope dedicado para observed e grava recibo independente em
`<raiz>/receipts/<run_id>.sfo09.json`, ligando hash do manifesto e capture_origin.json.
O importador exige essa origem e o recibo independente para dados observed, além
de término do processo, relatório novo e intervalos íntegros. Alterar só o manifesto
sintético ou falsificar sua origem sem o recibo correspondente é rejeitado.
Esses hashes verificam coerência de evidências locais confiáveis; não são assinatura
digital contra substituição deliberada de todo o conjunto por quem controla os arquivos.

Conclusão exige Tester completo, modelo/cloud confirmados no journal, contexto
do relatório, telemetria 1.1.0 íntegra, compras/vendas/fechamentos positivos e sem
rejeições/erros/halt. Relatório reutilizado, ausente, incompleto ou de outro run
não publica attempt.json. Falhas preservam artefatos e tentativa de coleta parcial,
sem novo lançamento. Após lançamento inconclusivo a reserva fica retida; timeout
não encerra processos nem autoriza repetição. Sucesso finaliza manifesto/recibo
antes de liberar a reserva. O código não executa recuperação automática.

Reprodução desta etapa exclusivamente offline:

```powershell
python -m unittest discover -s tests -p test_dedicated_sfo09.py
python -m unittest discover -s tests -p test_local_tester.py
python -m unittest discover -s tests -p test_homologation_002_sfo08.py
python -m unittest discover -s tests -p test_capture_sfo09.py
python -m unittest discover -s tests -p test_results_sfo09.py
python -m unittest discover -s tests -p test_prepare_profile.py
python -m unittest discover -s tests -p test_results.py
python -m unittest discover -s tests -p test_generated_telemetry.py
python -m unittest discover -s tests -p test_compile_capture.py
python -m unittest discover -s tests -p test_validate_package.py
python -m unittest discover -s tests -p test_compile_receipt.py
```

Contagens: 23 + 40 + 33 + 11 + 12 + 9 + 9 + 14 + 10 + 13 + 18 = 192 aprovados.
O backend de teste fornece somente fixtures e usa reserva temporária. As decisões
de revisão/escopo dos casos positivos se referem ao recibo sintético da fixture,
nunca ao recibo real. Um teste do envelope substitui a coleta Windows por retorno
mockado e lê apenas relatório temporário. Outro exercita a finalização observed
com todas as fronteiras Windows e os caminhos de estado substituídos em memória;
também não comprova execução observada nem produz evidência real da máquina.

Roteiro para a primeira tentativa observada, com ações separadas:

- **Revisão do recibo:** conferir novamente a cadeia local e decidir explicitamente
  sobre `7ed77d46507885712f4f6ff3eeeb4cdc6d88cba554fb81fbe671d724ad2d7d39`;
  manter o recibo e seu review_required originais intactos.
- **Eventual recuperação da reserva:** somente em sessão autorizada, identificar
  hash/contexto atuais, verificar inputs/evidências e ausência de executor ativo,
  usando a guarda e o procedimento `recover_lock` existente com backend de identidade
  dedicado revisado. Recuperar reserva não autoriza uma tentativa. A reserva real
  não foi consultada nesta etapa.
- **Autorização da tentativa:** escolher run_id novo e confirmar no Windows raiz
  AEF1/origin, build/executáveis, hashes de fonte/EX5/recibo/pacote, conta demo recente,
  serviços/startup, processos/delegação, histórico/aquecimento EURUSD/M5 no período,
  modelo M1 OHLC, USD 10.000/1:1, volume mínimo, stops, margem/filling, diretório
  Profiles/Tester e ausência de SET/HTML novos. Autorizar somente esse run_id e
  cenário exato. Só então instanciar o adapter e chamar run_restricted uma vez.

Ainda dependem de confirmação real o formato/layout do HTML/InpRunId, os intervalos
e encoding dos logs desta execução, identidade demo/processos, transporte efetivo
do SET, metadados do símbolo/histórico e término sem delegação pendente. O cenário
continua proposto e a execução nativa continua sem autorização nesta entrega.

## SF-O09 — Etapa 3D.3: captura sintética até o catálogo

`python -m strategy_factory.capture_sfo09` executa uma captura exclusivamente
sintética e importa sua saída, sem ajustes manuais, por `collect_sfo09` e
`results.persist`. A API `capture_and_import(..., backend=...)` permite backend
de teste confiável com `simulated=True`; a CLI usa apenas `SyntheticAttemptBackend`.
Não há seleção de backend nativo, subprocesso ou modelo de preços/backtest.
O backend fornece journal/HTML brutos com valores fixos de fixture.

Comparação com a saída anterior do executor:

| Saída de LocalTesterExecutor | Adaptação SF-O09 sintética |
|---|---|
| attempt.json registra consumo da tentativa | Consumo em invocation.json; attempt.json vira marcador final do coletor |
| SET sf_o08_<id>.set | inputs.set, com InpRunId validado |
| request/result contêm campos do executor | Cenário e resultado no contrato estrito da 3D.2 |
| Journals sanitizados e report.json analisado | Preserva bytes dos journals e HTML, mantendo também report.json e hashes |
| Perfis fechados e avaliações SF-O07/SF-O08 | Preparação 3D.1 e seletor de telemetria 1.1.0 somente por simulação |

Reutiliza `LocalTesterExecutor._capture(..., preserve_raw=True)`, inicialmente
restrito a synthetic; a 3D.4 acrescenta somente o envelope dedicado descrito acima.
O padrão da captura anterior não muda.
`simulate_profile` ganhou callback opcional de captura antes da avaliação para
preservar evidência mesmo quando ela não passa na validação. Perfis, allowlist,
backend nativo e avaliação dos perfis anteriores não foram alterados.

O adaptador gera run_id, cria diretório local_<uuid> exclusivo e grava INI, SET,
cenário, perfil e consumo da chamada. O INI é configuração de simulação offline,
com expert vinculado ao perfil, Report=<run_id>.htm e ExpertParameters=inputs.set;
não é instalado no terminal. Grava exatamente os bytes retornados para
terminal.journal.txt, tester.journal.txt e <run_id>.htm (fixture usa UTF-16/BOM),
além de source_hashes.json, report.json, evaluation.json e result.json.
Confere que o journal bruto arquivado corresponde ao texto avaliado.

O manifesto inclui hashes de todos esses arquivos e vínculos de pacote, candidato,
spec, recibo e EX5. Primeiro grava `.attempt.pending.json`, valida pelo mesmo
coletor e somente então renomeia para `attempt.json`. Se faltar relatório/journal,
o relatório pertencer a outra tentativa ou houver interrupção, preserva os
artefatos disponíveis e capture_failure.json, sem marcador final nem importação.
Não há repetição automática. Um erro SQLite após captura válida pode deixar um
manifesto completo para reimportação posterior, sem chamar o backend novamente.

O coletor mantém compatibilidade com as cinco entradas da 3D.2 e aceita os
artefatos adicionais conhecidos. Todos são hashados; se houver tester.ini, exige
conteúdo idêntico ao INI esperado para o perfil/run. Reporta métricas do HTML e
telemetria separadamente, cada uma com hash de origem, e mantém synthetic,
review_required, exit code 1, divergence_accepted=false e bloqueio nativo.
SET/cenário/INI têm seus formatos próprios; a marca sintética fica no manifesto
e nos registros de captura, com avisos também no HTML e journal da fixture.

Reprodução local com pacote e recibo existentes; todos os resultados ficam em
temporários (a API também exige raiz e banco temporários):

```powershell
$raiz = Join-Path $env:TEMP ("sf-o09-capture-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $raiz | Out-Null
$banco = Join-Path $raiz 'catalog.sqlite'
$pacote = 'C:\Users\User\AppData\Local\Temp\sf-o09-3c1-0o718uhj\package'
$recibo = 'C:\Users\User\AppData\Roaming\MetaQuotes\Terminal\AEF1E6F57078EAB3775179FCBD94D671\MQL5\Experts\MT5StrategyFactory\SFO09\Compile_g1_7c8b8c987b584dbb_001\receipt.json'
$cenario = 'C:\Users\User\AppData\Local\Temp\sf-o09-3c1-0o718uhj\proposed_scenario.json'
$captura = python -m strategy_factory.capture_sfo09 --package $pacote --receipt $recibo --scenario $cenario --output-root $raiz --database $banco | ConvertFrom-Json
python -m strategy_factory.results_sfo09 --run $captura.run_directory --package $pacote --receipt $recibo --database $banco
```

A execução da CLI importou uma tentativa e a reimportação retornou already_imported.
Consulta ao SQLite temporário confirmou uma única tentativa, 2 operações,
4 negócios e líquido -2,82 (valores sintéticos), fonte report com hash do HTML,
fonte telemetry com hash do journal e EX5 vinculado
`d2b277d3107b9f87ee96fa1eeef4eab82a33cfb3e067d50b4c0ed5a83c7230e1`.

Testes: `python -m unittest discover -s tests -p <arquivo>` com
test_capture_sfo09.py (11), test_results_sfo09.py (12), test_prepare_profile.py (9),
test_local_tester.py (40), test_homologation_002_sfo08.py (33), test_results.py (9),
test_generated_telemetry.py (14), test_compile_capture.py (10),
test_validate_package.py (13) e test_compile_receipt.py (18): 169 aprovados.
Incluem entrada CLI, preservação byte a byte, INI trocado mesmo rehashado, ausência
de relatório/journal, relatório de outro run, interrupção antes/depois da captura
bruta, diretório existente, bloqueio de backend nativo e idempotência do catálogo.

Para a primeira tentativa observada ainda faltam: decisão explícita referente ao
recibo review_required, confirmação do cenário/ambiente, admissão fechada do perfil
e rota nativa específica para INI/SET e captura bruta observada (o modo novo recusa
observed), preflight e controle de tentativa/término/delegação, tratamento autorizado
do bloqueio operacional existente e autorização separada para uma tentativa.
Nada disso é concedido pelo fluxo sintético. Não houve consulta ou acesso à reserva.

## SF-O09 — Etapa 3D.2: importar tentativa com telemetria 1.1.0

Entrada independente da importação histórica:
`strategy_factory.results_sfo09.collect_sfo09(run, package=..., receipt=...)`.
Valida primeiro todos os arquivos da tentativa, depois o pacote e o recibo pelo
perfil fixado da 3D.1. Não exige audit_sha256.json nem reanalysis.json da SF-O08.
O coletor histórico `results.collect()` e sua CLI continuam inalterados.

O diretório da tentativa deve chamar-se `local_<32 hexadecimais minúsculos>`.
Seu `attempt.json` tem contrato 1.0 com os campos exatos abaixo (placeholders
devem ser substituídos pelos valores reais):

```json
{
  "schema_version": "1.0",
  "artifact_type": "sfo09_attempt",
  "run_id": "<ID igual ao diretório>",
  "evidence_kind": "synthetic",
  "package_manifest_sha256": "<hash do pacote fixado>",
  "receipt_sha256": "<hash do recibo de compilação fixado>",
  "ex5_sha256": "<hash do EX5 fixado>",
  "candidate_id": "g1_7c8b8c987b584dbb",
  "spec_sha256": "<hash da especificação validada>",
  "artifact_sha256": {
    "inputs.set": "<hash dos bytes>",
    "tester.journal.txt": "<hash dos bytes>",
    "request.json": "<hash dos bytes>",
    "result.json": "<hash dos bytes>",
    "<run_id>.htm": "<hash dos bytes>"
  }
}
```

Não há caminhos livres nos nomes dos cinco artefatos: o contrato é plano e a
leitura rejeita links/redirecionamentos pelos validadores existentes. `request.json`
é o cenário completo fixado da 3D.1, sem expert (spread=null pode estar presente).
`result.json` contém exatamente run_id, status, reason e evidence_kind. Estados
originais aceitos: completed, failed, inconclusive e simulated; evidence_kind deve
ser synthetic ou observed e concordar com o manifesto. Esses dados são preservados,
sem converter inconclusive para unknown ou atribuir aprovação automaticamente.

Vínculos exigidos antes de abrir o banco:

- SET estrito com somente `InpRunId=<run_id>\n`.
- Journal completo 1.1.0, com INIT/STAT/END e todas as identidades e contagens
  conferidas pelo leitor existente.
- HTML com expert correspondente ao fonte, símbolo/timeframe/período corretos e
  exatamente uma célula de tabela `InpRunId=<run_id>`. ID em comentário ou apenas
  no nome do arquivo não substitui essa evidência.
- Trades, deals e net_profit explícitos tanto no relatório quanto na telemetria,
  sem divergência (contagens exatas; líquido com tolerância de US$ 0,01).

Hash recalculado após trocar SET, journal ou relatório não dispensa esses vínculos.
O manifesto verifica coerência do conteúdo fornecido; não é assinatura nem prova
independente de execução. `observed` é declaração de origem, não autorização
nativa. O importador não abre terminal, realiza backtest ou cria uma tentativa.

Reprodução com uma tentativa e evidências já disponíveis:

```powershell
$catalogo = Join-Path $env:TEMP ("sf-o09-results-" + [guid]::NewGuid().ToString('N') + '.sqlite')
python -m strategy_factory.results_sfo09 `
  --run C:\evidencias\local_<id> `
  --package C:\evidencias\pacote `
  --receipt C:\evidencias\compilacao\receipt.json `
  --database $catalogo
```

Reutiliza parser, summarize_run/validação financeira/rastreabilidade e a transação
SQLite de `results.persist()`, em catálogo explicitamente separado do gerador.
Relatório, estatísticas e contagens do journal permanecem em fontes distintas
com hash de origem; métrica ausente não recebe valor de referência. Reanálise fica
`not_performed`, payload reanalysis=null, classificação proposta `not_assessed`.
Compilação mantém exit code 1 e `review_required`, divergence_accepted=false,
recibo específico e admissão bloqueada. Qualidade financeira pode permanecer
inconclusive por campos ausentes. Zero explícito é distinto de métrica ausente.

Reimportação retorna already_imported, sem duplicação. Outra evidência para o
mesmo ID gera conflito sem sobrescrita; outro ID pode usar a mesma estratégia e
cenário. Falha de gravação reverte tentativa e métricas. Nenhuma evidência inválida
abre/cria catálogo pela CLI.

Testes: `python -m unittest discover -s tests -p <arquivo>` com
`test_results_sfo09.py` (12), `test_results.py` (9), `test_prepare_profile.py` (9),
`test_generated_telemetry.py` (14), `test_validate_package.py` (13),
`test_compile_receipt.py` (18), `test_local_tester.py` (40) e
`test_homologation_002_sfo08.py` (33): 148 aprovados, sem skips locais.
Consulta ao catálogo temporário da fixture confirma 2 operações, 4 negócios e
-2,82 no relatório; são valores sintéticos, não resultado nativo SF-O09.
As fixtures cobrem trocas mesmo com hashes recalculados, duplicidade de ID no
HTML, métricas ausentes/divergentes, idempotência, conflito, outro ID e rollback.
A integração histórica SF-O08 também foi executada sem alteração dos originais.

## SF-O09 — Etapa 3D.1: preparação offline de um perfil compilado

`strategy_factory.prepare_profile.prepare_profile(package, receipt, scenario)`
prepara somente `g1_7c8b8c987b584dbb`, com hashes fixados de manifesto, fonte,
recibo e EX5 e cenário exato EURUSD/M5 proposto na 3C.1. Reutiliza os validadores
de pacote e recibo e `BacktestConfig`. Troca de pacote, recibo, EX5 ou cenário é
rejeitada. Retorna registro `offline_profile_preparation`, sem criar arquivos,
com caminho local do EX5, vínculos por hash e seletor `sfo09_telemetry_1_1`.

O recibo específico é
`7ed77d46507885712f4f6ff3eeeb4cdc6d88cba554fb81fbe671d724ad2d7d39`;
o EX5 é `d2b277d3107b9f87ee96fa1eeef4eab82a33cfb3e067d50b4c0ed5a83c7230e1`.
Preserva `compilation_exit_code=1`, `compilation_status=review_required` e
`divergence_accepted=false`. `review_scope_receipt_sha256` identifica o único
recibo ao qual eventual decisão futura deverá se referir. Não existe parâmetro
para aceitar genericamente exit codes não zero, nem decisão de aceitação nesta
etapa. O cenário continua `proposed`.

Reprodução local, com evidências existentes (não versionadas):

```powershell
$pacote = 'C:\Users\User\AppData\Local\Temp\sf-o09-3c1-0o718uhj\package'
$recibo = 'C:\Users\User\AppData\Roaming\MetaQuotes\Terminal\AEF1E6F57078EAB3775179FCBD94D671\MQL5\Experts\MT5StrategyFactory\SFO09\Compile_g1_7c8b8c987b584dbb_001\receipt.json'
$cenario = 'C:\Users\User\AppData\Local\Temp\sf-o09-3c1-0o718uhj\proposed_scenario.json'
python -m strategy_factory.prepare_profile --package $pacote --receipt $recibo --scenario $cenario
```

A revisão local conferiu pacote, invocation.json, process_result.json,
preflight.json, validation.json, log, EX5 e recibo, incluindo concordância de PID,
término, uma invocação, exit code 1 e includes dedicados registrados no log.
Esses arquivos da máquina permanecem fora do GitHub. O validador de recibo continua
com seu escopo de coerência; esta preparação não transforma suas limitações em
prova independente de invocação.

`simulate_profile(profile, package=..., receipt=..., scenario=..., run_id=...,
backend=...)` revalida os vínculos e exige backend `simulated=True`. Passa bytes
ASCII do SET com somente InpRunId, valida o SET devolvido pelo backend e seleciona
explicitamente `read_telemetry` 1.1.0 com candidato/spec/run esperados. Faz uma
chamada, sem repetição. O backend recebe apenas SET, ID e registro serializado;
o teste produz journal sintético, sem simular preços ou executar um backtest.

O registro não é um `ExecutionProfile` admitido: `checked_profile` o rejeita.
`local_profiles.py`, `local_tester.py` e `local_process.py` não foram alterados;
os perfis SF-O07/SF-O08 e seus avaliadores permanecem fechados e independentes.
Mesmo com telemetria consistente, a resposta mantém execução nativa bloqueada e
o estado de revisão da compilação. A preparação não instala SET ou binário.

Testes: `python -m unittest discover -s tests -p <arquivo>` com
`test_prepare_profile.py` (9), `test_local_tester.py` (40),
`test_homologation_002_sfo08.py` (33), `test_compile_receipt.py` (18),
`test_generated_telemetry.py` (14), `test_validate_package.py` (13),
`test_prepare.py` (7) e `test_results.py` (9): 143 aprovados, sem skips locais.
As fixtures de preparação usam pacote determinístico e captura sintética em
temporários; somente os pins privados de recibo/binário são substituídos nos
testes, sem parâmetro público para alterar a vinculação de produção.

Situação histórica na 3D.1 (resolvida pela entrada separada da 3D.2 acima):
`results.collect()` ainda exige audit_sha256.json e
reanalysis.json históricos, `receipt_verification`, avaliação SF-O08 e comparação
com a reanálise preservada; retorna candidate_id=None. Portanto, ainda não ingere
uma tentativa nova 1.1.0. O próximo incremento deverá adicionar coletor separado
que valide perfil/pacote/compilação/tentativa/relatório/telemetria, preserve o estado
original e a ausência de reanálise e reutilize a transação de `persist()`. Não se
deve fabricar reanálise SF-O08 ou atribuir aprovação funcional automaticamente.
Também permanecem pendentes revisão explícita do recibo, confirmação do cenário
dedicado e autorização separada para qualquer execução nativa futura.

## SF-O09 — Etapa 3C.2: log nativo e destino dedicado proposto

`compile_receipt` mantém o recibo schema 1.0: o campo existente
`expected_source_path` já registra o caminho absoluto do fonte da invocação.
Além de `compiling 'nome.mq5'`, aceita agora `compiling C:\diretorio\nome.mq5`,
observado no log histórico dedicado SF-O08. Nos dois formatos, o caminho à
esquerda da linha deve coincidir com o caminho esperado; no formato nativo, o
caminho à direita também deve coincidir integralmente. Usa `PureWindowsPath`,
com equivalência de maiúsculas/minúsculas e separadores Windows; nunca abre
esses caminhos extraídos do log. Mesmo nome em outro diretório, caminho relativo,
travessia, stream NTFS, linha incompleta ou mais de uma compilação são rejeitados.
As exigências de resumo único, zero erros e zero avisos permanecem.

Fixture `tests/fixtures/compile_receipt/native_absolute.utf16.txt`: recriada com
caminhos fictícios `C:\SANITIZED Factory`, UTF-16 LE com BOM e CRLF. Preserva a
estrutura compilação/includes/geração/resumo, sem copiar o log original. A regra
específica em `.gitattributes` impede conversão dos bytes da fixture.
Testes executados:

```powershell
python -m unittest discover -s tests -p test_compile_receipt.py
python -m unittest discover -s tests -p test_compile_capture.py
python -m unittest discover -s tests -p test_validate_package.py
```

Resultados: 18 + 10 + 13 = 41 aprovados. Incluem regressão do formato anterior,
formato absoluto UTF-16, equivalência Windows, diretório divergente em cada lado,
logs mistos/duplicados/incompletos, erros/avisos e exit code 1 em review_required.

O pacote da 3C.1 permaneceu disponível em
`C:\Users\User\AppData\Local\Temp\sf-o09-3c1-0o718uhj\package` e foi revalidado,
sem mudança nos quatro arquivos:

- Candidato: `g1_7c8b8c987b584dbb`, gerador `1.1.0`.
- Manifesto: `d33acf79c29d5bde5483b28f32494875742e78e157419dcd658d9c7afc169c35`.
- Fonte: `1d2c22a8232b4fcd245c73fd0c1ea49fee2d2b635a1807f6d69a6b0b51564c67`.

O cenário EURUSD/M5 continua proposto. O log histórico
`AEF1...\MQL5\Experts\MT5StrategyFactory\SFO08\Homologacao_002\MT5SF_Homologacao_002.log`
foi somente lido: comprova compilação dentro de Experts/MT5StrategyFactory e
includes da árvore AEF1 dedicada. `origin.txt` aponta para
`C:\estrategia\infra\mt5-factory`. O novo destino abaixo está dentro da mesma
árvore, sem redirecionamento detectado nos ancestrais; não existia na inspeção
e não foi criado. Esta disposição evita a incerteza do fonte fora da MQL5.

**Proposta para autorização futura; não executada nesta etapa:**

```powershell
$editor = 'C:\estrategia\infra\mt5-factory\MetaEditor64.exe'
$build = 'C:\Users\User\AppData\Roaming\MetaQuotes\Terminal\AEF1E6F57078EAB3775179FCBD94D671\MQL5\Experts\MT5StrategyFactory\SFO09\Compile_g1_7c8b8c987b584dbb_001'
$fonte = Join-Path $build 'MT5SF_G_7c8b8c987b584dbb.mq5'
$log = Join-Path $build 'MT5SF_G_7c8b8c987b584dbb.log'
$ex5 = Join-Path $build 'MT5SF_G_7c8b8c987b584dbb.ex5'
$processo = Start-Process -FilePath $editor `
  -ArgumentList @("/compile:`"$fonte`"", '/log') `
  -WorkingDirectory $build -WindowStyle Hidden -PassThru
```

Antes dessa chamada futura: autorização específica, diretório novo, cópia byte a
byte do fonte validado, ausência de log/EX5 e conferência de identidade/hashes do
compilador e dependências. Não se acrescenta `/inc` sem evidência de necessidade.
O log novo deverá confirmar os includes efetivamente usados na raiz dedicada
`AEF1...\MQL5\Include`; discrepância suspende a aprovação, sem fallback Rico.
Consulta de processos e análise de eventual delegação a uma instância ativa ficam
para a sessão autorizada. Encerramento do launcher sozinho não prova término se
houver delegação. Timeout com término incerto preserva tudo e impede nova tentativa.
EX5 novo/não vazio, log completo sem erros/avisos e recibo coerente são necessários;
exit code real divergente mantém review_required. Nenhuma compilação ocorreu.

## SF-O09 — Etapa 3B.4: captura com backend simulado

`strategy_factory.compile_capture.capture_compilation(package, output, backend=..., timeout=30)`
valida o pacote, exige diretório de saída novo com pai existente e copia o fonte
byte a byte, conferindo o hash. Saída dentro do pacote é rejeitada. O backend deve
declarar `simulated=True`; não existe backend nativo, comando de compilador,
seleção dinâmica de backend pela CLI ou rota para abrir MetaEditor.

Contrato injetável: `backend.invoke(directory, source_name=..., log_name=...,
ex5_name=..., expected_source_path=..., timeout=...)`. Recebe diretório exclusivo,
fonte copiado e nomes fixados. Escreve snapshots sintéticos e retorna `exit_code`,
`compiler` e `dependencies` no formato do recibo 1.0 da Etapa 3B.3. O backend é
código de teste confiável, não um sandbox. Timeout é cooperativo: o backend deve
respeitar o orçamento ou lançar `TimeoutError`; não há thread, processo ou
interrupção forçada para executar backends arbitrários.

Antes da chamada, a rotina verifica ausência de log, EX5 e recibos, e grava
`invocation.json` com limite de uma chamada, consumo registrado, hashes, timeout
e ausência inicial dos dois artefatos. Não há repetição automática. Após retorno,
grava `backend_result.json`, confere novamente fonte e pacote, calcula hashes das
saídas e valida `.receipt.pending.json` por `validate_compile_receipt`.
Somente após validação grava `capture_result.json` e renomeia o recibo pendente
para `receipt.json`. Exit code não zero com evidência coerente mantém
`review_required`; não é convertido em sucesso sem ressalvas.

Falhas preservam fonte, resultados e artefatos parciais disponíveis, incluindo
eventual recibo pendente, e registram `capture_failure.json` com tipo de erro e
contagem de chamadas. Nenhum recibo final é publicado pela rotina para captura
inválida. Não há limpeza ou reaproveitamento de destino; uma nova tentativa exige
outro diretório. Falhas de disco podem impedir até o diagnóstico adicional.

Reprodução totalmente offline (arquivos gerados somente em temporários):

```powershell
Set-Location C:\estrategia
$idCaptura = [guid]::NewGuid().ToString('N')
$pacote = Join-Path $env:TEMP ("sf-o09-package-" + $idCaptura)
$captura = Join-Path $env:TEMP ("sf-o09-capture-" + $idCaptura)
python -m strategy_factory.prepare `
  --spec .\MQL5\Experts\MT5StrategyFactory\Generated\g1_ff2190c4549a31aa\spec.json `
  --scenario .\config\generator\offline_scenario.example.json `
  --generator-version 1.1.0 --output $pacote
python -m strategy_factory.compile_capture --package $pacote --output $captura
python -m strategy_factory.compile_receipt --package $pacote --receipt (Join-Path $captura 'receipt.json')
```

A CLI usa exclusivamente `SimulatedCompilerBackend`, produzindo arquivos marcados
como sintéticos, sem executar o snapshot de compilador. A identidade de caminho
no log é lógica (`C:\SIMULATED_CAPTURE\...`), não uma instalação acessada.
Retorna `simulation=true`, `invocation_count=1`, `invocation_proven=false` e
admissão bloqueada. O recibo continua no formato 1.0; a natureza simulada também
fica nos registros da captura e na identidade do compilador. Não use esses
artefatos como prova de compilação real ou binário utilizável.

Comandos de teste executados:

```powershell
python -m unittest discover -s tests -p test_compile_capture.py
python -m unittest discover -s tests -p test_compile_receipt.py
python -m unittest discover -s tests -p test_validate_package.py
python -m unittest discover -s tests -p test_prepare.py
```

Resultados: 10 + 12 + 13 + 7 = 42 aprovados. Os testes verificam cópia intacta,
uma chamada, destino existente, falha/timeout, log/EX5 ausentes, EX5 vazio,
log incompatível, alteração do fonte e preservação de `review_required`.
Arquivos do pacote são comparados antes/depois, inclusive nos casos de falha.

Pendências para qualquer implementação futura com MetaEditor real: confirmar
formato/codificação do log, identificar e conferir compilador/build e dependências
realmente usadas, capturar invocação e término, e comprovar frescor do EX5 em
diretório exclusivo inicialmente sem log/EX5. A simulação exercita esse protocolo,
mas não comprova origem ou validade de um EX5 real. Nenhuma admissão nativa,
compilação real, backtest ou recuperação de reserva faz parte desta etapa.

## SF-O09 — Etapa 3B.3: recibo de compilação offline

API: `strategy_factory.compile_receipt.validate_compile_receipt(package, receipt)`.
Não compila nem executa arquivos. Primeiro reutiliza `validate_package`, depois
valida o recibo schema `1.0`, tipo `offline_compilation_receipt`. Todos os campos
do exemplo abaixo são obrigatórios, sem campos adicionais. `candidate` é o objeto
completo do manifesto validado. Hashes são SHA-256 minúsculos dos bytes exatos.

```json
{
  "schema_version": "1.0",
  "artifact_type": "offline_compilation_receipt",
  "package_manifest_sha256": "<hash do manifesto>",
  "candidate": {
    "candidate_id": "<id>",
    "generator_version": "1.1.0",
    "spec_sha256": "<hash>",
    "source_sha256": "<hash>",
    "template_sha256": "<hash>",
    "source_file": "MT5SF_G_<id-curto>.mq5"
  },
  "expected_source_path": "C:\\exclusive-build\\MT5SF_G_<id-curto>.mq5",
  "source": {"path": "MT5SF_G_<id-curto>.mq5", "sha256": "<hash>"},
  "compiler": {
    "name": "MetaEditor",
    "version": "<versão/build capturado>",
    "executable": {"path": "compiler.snapshot", "sha256": "<hash>"}
  },
  "dependencies": [
    {"name": "Trade/Trade.mqh", "artifact": {"path": "trade.snapshot", "sha256": "<hash>"}}
  ],
  "exit_code": 0,
  "log": {"path": "compile.log", "sha256": "<hash>"},
  "ex5": {"path": "MT5SF_G_<id-curto>.ex5", "sha256": "<hash>"}
}
```

O exemplo é um esquema ilustrativo; substitua todos os placeholders pelos valores
capturados. Os artefatos devem estar junto ao recibo, em arquivos distintos e com
nomes planos; subdiretórios, caminhos externos, streams, links e redirecionamentos
são rejeitados pelas rotinas de caminho reutilizadas do validador de pacote.
`expected_source_path` é identidade Windows absoluta para confronto com o log,
nunca um caminho aberto pelo validador. O fonte local deve ter o mesmo nome e
hash do pacote; o EX5 deve ter o nome correspondente e conteúdo não vazio.
Compilador e dependências também exigem snapshots não vazios com hash conferido.
A captura futura deve enumerar a cadeia completa de includes; este validador
confere as referências fornecidas, sem descobrir dependências implicitamente.
Nome/versão do compilador são declarações registradas, não extraídos do binário.

Os formatos de log suportados são UTF-8 ou UTF-16 com BOM, com exatamente uma
linha de compilação e um resultado final como:

```text
C:\exclusive-build\MT5SF_G_<id-curto>.mq5 : information: compiling 'MT5SF_G_<id-curto>.mq5'
Result: 0 errors, 0 warnings, 123 msec elapsed
```

Também é aceita a forma nativa `caminho-absoluto : information: compiling
caminho-absoluto`, com os dois caminhos integralmente vinculados ao
`expected_source_path` usando semântica Windows (extensão da Etapa 3C.2).

O caminho e nome devem coincidir exatamente com o recibo. Outros fontes, múltiplas
compilações/resultados, erros, avisos ou resumo ausente são rejeitados. Formatos
localizados/desconhecidos exigem futura extensão com fixtures; não são presumidos
equivalentes. Os testes atuais usam log e EX5 sintéticos, sem certificação nativa.

Reprodução para um pacote e snapshots locais já existentes:

```powershell
Set-Location C:\estrategia
python -m strategy_factory.compile_receipt `
  --package C:\caminho\pacote-preparado `
  --receipt C:\caminho\snapshots\receipt.json
```

Sucesso coerente retorna `coherent_offline`. Exit code diferente de zero, inclusive
o caso 1, com demais evidências coerentes retorna `review_required`, preserva
`exit_code` e marca `exit_code_divergence=true`. Ambos retornam JSON e saída CLI 0;
o consumidor deve inspecionar o estado. Recibo inválido retorna diagnóstico e
saída 2. A resposta inclui hash do recibo, pacote, candidato e referências aos
artefatos, sempre com `invocation_proven=false`, admissão bloqueada e sem
autorização de compilação ou execução nativa.

Hashes verificam coerência dos arquivos, não provam que o EX5 foi criado naquela
invocação. Um binário antigo com hash declarado coerente não pode ser distinguido
por esta etapa. Essa prova dependerá de captura futura em diretório exclusivo,
inicialmente sem log nem EX5, registrando invocação, entradas, dependências e
saídas. Não há admissão nativa, validação estrutural do EX5 ou assinatura de autoria.

Testes offline: `python -m unittest discover -s tests -p <arquivo>` para
`test_compile_receipt.py` (12), `test_generator.py` (19), `test_prepare.py` (7)
e `test_validate_package.py` (13): 51 testes aprovados. Fixtures temporárias
cobrem pacote/fonte/log/EX5 trocados, artefatos ausentes/vazios, erros, avisos,
hashes de compilador/dependências, caminhos externos, schema incompleto e exit
code divergente. Nenhum binário, log ou pacote de fixture integra o repositório.

## SF-O09 — Etapa 3B.2: telemetria vinculada à tentativa

A preparação aceita `--generator-version 1.1.0`, variante de homologação
`candidate_v1_1.mq5.in`. O padrão continua `1.0.0`, com template anterior intacto.
`render(spec, version=...)` e a validação selecionam a versão declarada;
o manifesto mantém schema 1.0. Candidato/especificação podem ser iguais entre
variantes: vincule também versão, hash do template, fonte e manifesto.

```powershell
$pacote = Join-Path $env:TEMP ("sf-o09-telemetry-" + [guid]::NewGuid().ToString('N'))
python -m strategy_factory.prepare `
  --spec .\MQL5\Experts\MT5StrategyFactory\Generated\g1_ff2190c4549a31aa\spec.json `
  --scenario .\config\generator\offline_scenario.example.json `
  --generator-version 1.1.0 --output $pacote
python -m strategy_factory.validate_package --package $pacote
```

Nenhum fonte é editado depois de preparado. A variante exige a entrada exata
`input string InpRunId="";`, com `local_` seguido de 32 hexadecimais minúsculos.
`TesterOnly()` exige ID válido, Tester e ausência de otimização. OnInit e cada
função que pode operar mantêm suas guardas. A auditoria permite somente essa
entrada na versão nova, rejeitando outras entradas e `sinput`; a reprodução
determinística continua obrigatória. A versão antiga não passa a aceitar inputs.

`strategy_factory.telemetry.render_run_set(run_id)` retorna bytes ASCII
`InpRunId=<run_id>\n`. `validate_run_set(text, run_id=...)` reutiliza `parse_set`
e exige somente esse conteúdo, sem ranges, duplicatas ou outros inputs.
O SET será artefato da tentativa, fora do pacote imutável. Nenhum perfil admitido
ou `stage_inputs` nativo foi alterado; nenhum SET é instalado por esta API.

Contrato SFO09, sempre com `candidate`, `run` e `spec`:

| Marcador | Significado |
|---|---|
| INIT | Uma inicialização bem-sucedida após guardas e indicadores |
| ORDER | Uma chamada Buy/Sell/PositionClose: action, sent, retcode, deal, order, confirmed |
| HALT | Interrupção conservadora; não equivale a encerramento completo |
| STAT | net_profit, trades e deals de TesterStatistics; falhas são UNAVAILABLE |
| END | Um encerramento em OnTester, com contagens observadas pelo EA |

`requests` conta chamadas do EA; `close_requests` conta chamadas de fechamento.
`rejected` conta respostas não confirmadas por sent/DONE, incluindo parcial;
não equivale necessariamente a rejeição formal pelo servidor. `errors` conta
sent/DONE sem confirmação do estado/IDs exigidos. `buys`, `sells` e `closes`
contam somente solicitações confirmadas. Falhas interrompem sem repetição.
Essas contagens não substituem STAT_TRADES/STAT_DEALS nem contam SL/TP ou
liquidação final como solicitações do EA. Liquidações finais ficam desconhecidas;
não se infere sua quantidade pela diferença entre requisições e negócios.

Exemplo ilustrativo (C, R e S representam identidades completas):

```text
SFO09 INIT candidate=C run=R spec=S
SFO09 ORDER candidate=C run=R spec=S action=buy sent=1 retcode=10009 deal=1 order=2 confirmed=1
SFO09 STAT candidate=C run=R spec=S name=net_profit value=-2.8200000000
SFO09 STAT candidate=C run=R spec=S name=trades value=1.0000000000
SFO09 STAT candidate=C run=R spec=S name=deals value=2.0000000000
SFO09 END candidate=C run=R spec=S requests=1 rejected=0 errors=0 buys=1 sells=0 close_requests=0 closes=0 halted=0
```

`read_telemetry(journal, run_id=..., candidate_id=..., spec_sha256=...)` verifica
identidade, sequência INIT/STAT/END única, resultados e contagens. Aceita prefixos
de journal; arquivos podem ser lidos por `read_text_artifact`. O avaliador SF-O08
permanece inalterado: seus marcadores e exigência positiva são específicos.
Zero operações exige sequência completa, requests=0 e trades=0/deals=0 explícitos;
ausência ou UNAVAILABLE nunca vira zero. O leitor não aprova execução nativa.

Testes: `python -m unittest discover -s tests -p <arquivo>` com
`test_generator.py` (19), `test_prepare.py` (7), `test_validate_package.py` (13),
`test_generated_telemetry.py` (14), `test_homologation_002_sfo08.py` (33),
`test_traceability.py` (21) e `test_results.py` (9): 116 aprovados.
Compatibilidade fixa hashes do pacote 1.0.0 da Etapa 1 e compara bytes antes/depois;
a variante nova é preparada em temporário e validada pela API da Etapa 3B.1.
Fixtures cobrem IDs divergentes, END ausente/duplicado, rejeições/parciais,
erro de estado e zero versus ausência. São verificações Python e estáticas MQL.
Compilação, semântica nativa, transporte real do SET, retcodes, estatísticas e
callbacks ainda dependem de homologação nativa separadamente autorizada.

## SF-O09 — Etapa 3B.1: validar pacote preparado

A API reutilizável `strategy_factory.validate_package.validate_package(directory)`
e a CLI abaixo validam, somente por leitura, o manifesto existente de schema 1.0.
O pacote deve ter `status=prepared_offline`, `native_admission=blocked`, os três
artefatos obrigatórios e todos os hashes declarados corretos. A identidade completa
do candidato é conferida contra `validate_spec` e `render`; o fonte é regenerado
em memória e comparado byte a byte, inclusive quando seu hash declarado foi
recalculado após uma alteração. Versão incompatível do gerador gera diagnóstico
explícito. O cenário é validado por `BacktestConfig`, com símbolo/timeframe iguais
aos da especificação e `spread=null`, conforme o pacote da Etapa 1.

```powershell
Set-Location C:\estrategia
$pacote = Join-Path $env:TEMP ("sf-o09-validate-" + [guid]::NewGuid().ToString('N'))
python -m strategy_factory.prepare `
  --spec .\MQL5\Experts\MT5StrategyFactory\Generated\g1_ff2190c4549a31aa\spec.json `
  --scenario .\config\generator\offline_scenario.example.json `
  --output $pacote
python -m strategy_factory.validate_package --package $pacote
```

Sucesso imprime JSON com `status=validated_offline`, candidato, cenário validado
e `manifest_sha256`, calculado sobre os bytes exatos de `manifest.json`.
Não modifica o pacote nem concede admissão, compilação ou execução nativa.
Falhas retornam saída 2 e diagnóstico. São suportadas `1.0.0` (padrão) e
`1.1.0` (telemetria opt-in); não se tenta reinterpretar outra versão.
Os nomes de artefatos seguem o formato plano existente: caminhos absolutos,
subdiretórios, travessias, streams NTFS e redirecionamentos são rejeitados.
Arquivos adicionais não declarados não são lidos nem certificados. O hash do
manifesto identifica conteúdo; não comprova autoria nem impede substituição
integral por outro pacote válido. Nenhum perfil nativo ou template é alterado.

Validação deste incremento:

```powershell
python -m unittest discover -s tests -p test_validate_package.py
python -m unittest discover -s tests -p test_prepare.py
python -m unittest discover -s tests -p test_results.py
git diff --check
```

Resultados: 13 + 7 + 9 = 29 testes aprovados, sem skips locais. Incluem artefato
ausente, hash divergente, caminho externo, versão incompatível, identidade trocada,
fonte adulterado com hashes recalculados e cenário/especificação inválidos.
As CLIs de preparação e validação também foram executadas sobre pacote temporário;
os quatro arquivos mantiveram os mesmos hashes antes e depois da validação.

## SF-O09 — Etapa 2: resultados offline

Importação da tentativa histórica, com catálogo explicitamente separado do gerador:

```powershell
Set-Location C:\estrategia
$catalogo = Join-Path $env:TEMP ("sf-o09-" + [guid]::NewGuid().ToString('N') + ".sqlite")
python -m strategy_factory.results `
  --run .\runs\local_2fbcf19e8dd240fcbb248ac2090258c5 `
  --audit .\artifacts\sf_o08_offline_audit_a9cb3428822246b799398cedf9b91d46 `
  --report C:\Users\User\AppData\Roaming\MetaQuotes\Terminal\AEF1E6F57078EAB3775179FCBD94D671\local_2fbcf19e8dd240fcbb248ac2090258c5.htm `
  --database $catalogo
```

Todos os argumentos são obrigatórios. `--report` é somente leitura e pode apontar
para uma cópia offline byte a byte do HTML original. Nenhum caminho da instalação
é descoberto implicitamente. Não use `runs/candidate_registry.sqlite`.
Verifica recibo independente, manifesto original, hashes publicados pela reanálise
dos artefatos locais usados, hash do HTML e hash do texto normalizado com LF.
Reutiliza parser, avaliação SF-O08, validação financeira e rastreabilidade.
Evidência ausente, hash divergente ou vínculo insuficiente gera diagnóstico e
saída 2 antes de abrir o banco. Reserva e logs brutos da instalação não são abertos;
suas referências históricas ficam separadas. Hashes não são assinaturas digitais.

`offline_attempts` registra identidade real, estados, motivo, classificação,
validação financeira e `payload_json` com especificação, cenário solicitado,
rastreabilidade por campo, checks e hashes. `candidate_id` é NULL: não há vínculo
com o pacote de preparação da Etapa 1. A especificação histórica é vinculada pelo
marcador INIT validado pela avaliação; a rastreabilidade do cenário é parcial.
`offline_metrics` guarda `run_id, source, name, value, availability, artifact_sha256`.
Fontes `report`, `telemetry` e `journal_counts` permanecem separadas.
Zero comprovado é `0/available`; ausência é `NULL/unavailable`.
`period_results` permanece NULL no relatório em `payload_json`.

Consulta reproduzível após a importação:

```powershell
@'
import sqlite3, sys
from contextlib import closing
with closing(sqlite3.connect(sys.argv[1])) as db:
    print(db.execute("SELECT original_status, original_reason, reanalysis_status, proposed_classification, financial_status FROM offline_attempts").fetchall())
    for row in db.execute("SELECT source,name,value,availability,artifact_sha256 FROM offline_metrics WHERE (source='report' AND name IN ('trades','deals','net_profit','orders','positions','expected_payoff','final_balance')) OR (source='journal_counts' AND name IN ('buys','sells','rejected')) ORDER BY source,name"):
        print(row)
'@ | python - $catalogo
```

Resultado validado: 15 operações completas, 30 negócios, líquido -2,82 USD;
journal com 8 compras, 7 vendas e 0 rejeições. Origem HTML SHA-256
`f70a7abfcb8da971ca75b9e0524b2b899f58a5eb07f43d9d1a68fa1d7f52706b`;
journal `36e2cc79c75968886e178f65e5aa254b14624c74535dcc60c10a0100a33bef6f`.
`orders`, `positions`, `expected_payoff`, `final_balance` continuam indisponíveis
no relatório. A telemetria registra 29 requisições em `orders`, separadamente.
Preservados `inconclusive`, motivo `sf_o08_acceptance_not_met` e issue
`balance_drawdown_relative_report_unavailable`; reanálise
`offline_evidence_consistent`, proposta `APROVADO COM RESSALVAS`, financeiro
`inconclusive`. Nenhuma conclusão de lucratividade é adicionada.

A transação usa a identidade da tentativa como chave. Reimportação retorna
`already_imported`; evidência diferente para a mesma identidade gera conflito sem
sobrescrever. Outra identidade pode usar a mesma estratégia/cenário. Falhas de
escrita revertem tentativa e métricas. Os testes usam bancos temporários e incluem
rollback por trigger, conflito, reimportação, nova identidade, evidência ausente,
hash divergente, vínculo ausente e zero versus ausência. A integração privada
é explicitamente ignorada quando as evidências locais não estão disponíveis.

Validação executada: `python -m unittest discover -s tests -p <arquivo>`, para
`test_results.py` (9), `test_prepare.py` (7), `test_analysis.py` (25),
`test_traceability.py` (21), `test_financial.py` (29), `test_report_contract.py`
(11), `test_homologation_002_sfo08.py` (33), `test_local_tester.py` (40).
Total: 175 aprovados, sem skips locais. `git diff --check` sem erros.

## SF-O09 — preparação offline de uma estratégia

Entrada independente do CLI MCP legado, usando somente Python 3.11+:

```powershell
Set-Location C:\estrategia
python -m strategy_factory.prepare `
  --spec .\MQL5\Experts\MT5StrategyFactory\Generated\g1_ff2190c4549a31aa\spec.json `
  --scenario .\config\generator\offline_scenario.example.json `
  --output .\artifacts\sf_o09_prepared_001
```

O diretório de saída deve ser novo, com pai já existente. `--spec` recebe
exatamente um objeto de especificação, não uma lista. O cenário exige todos os
campos do exemplo e deve coincidir com símbolo/timeframe da especificação.
Datas usam o contrato de `BacktestConfig`; a data final delimita o fim do teste.
O exemplo PETR4 é apenas preparação de dados, sem admissão ou teste autorizado.

O pacote contém `spec.json` normalizado, `MT5SF_G_<hash>.mq5`, `scenario.json`
e `manifest.json` (schema 1.0, tipo `offline_strategy_package`). O manifesto
registra `prepared_offline`, `native_admission=blocked`, identidade do candidato,
versão do gerador e hashes de especificação, fonte, template e arquivos do pacote.
Os caminhos do pacote são relativos. Os hashes dos arquivos cobrem seus bytes;
o manifesto não inclui hash de si próprio. `spec_sha256` mantém a semântica
canônica do gerador. O cenário reutiliza `asdict(BacktestConfig)` sem `expert`,
incluindo `spread=null`; o caminho EX5 exigido internamente para validação é
somente um placeholder e não integra o pacote. Não há INI executável, EX5,
compilação, tentativa de backtest ou resultado declarado.

Todas as entradas são validadas e serializadas antes da criação da saída.
`manifest.json` é publicado por renomeação somente após os demais arquivos e
a escrita completa de `.manifest.pending`. Sem esse manifesto final, o pacote
é incompleto. Falhas podem deixar um diretório parcial para inspeção; ele não
é concluído, retomado, apagado ou sobrescrito automaticamente. Use outro destino.
Preparações equivalentes em diretórios distintos produzem os mesmos bytes e
identidades, sem SQLite, MCP, preflight ou backend nativo. O cenário solicitado
não comprova configuração efetiva. INI e admissão nativa ficam para outra etapa;
os perfis homologados existentes permanecem fechados.

Verificação offline direcionada:

```powershell
python -m unittest discover -s tests -p test_prepare.py -v
python -m unittest discover -s tests -p test_generator.py -v
python -m unittest discover -s tests -p test_tester.py -v
```

Projeto experimental de estratégias MQL5 para o Strategy Tester do MetaTrader 5. O backup inicial e o dossiê histórico já foram publicados. A revisão v1.23 melhora exclusivamente os relatórios finais e teve sua validação controlada concluída.

O fonte principal é [MT5SF_Estrategia_001.mq5](MQL5/Experts/MT5StrategyFactory/Estrategia_001/MT5SF_Estrategia_001.mq5), atualmente na revisão **1.23**, dedicada aos relatórios finais, compilada sem erros ou avisos e validada no cenário comparativo documentado. A v1.22 foi preservada byte a byte como `MT5SF_Estrategia_001.v1.22_pre_v1.23_001.mq5.bak`; quatro revisões anteriores também permanecem preservadas. Consulte [REVISAO_001_V123.md](REVISAO_001_V123.md) para escopo, verificações e pendências. A compilação da v1.23 requer o header `FinalReportTotals.mqh` ao lado do fonte.

Pela leitura do fonte, a Estratégia 001 usa cruzamento de EMAs em candles fechados, PETR4/M5 como padrão, volume de 100 ações, SL nominal de 1% e TP nominal de 2%. Possui controles de propriedade da exposição e limites de recuperação, e exige execução no Tester. Esses recursos encontrados no código não equivalem a homologação comportamental ou garantia de perda máxima.

O repositório também preserva o fonte de homologação sem negociação, configurações do Tester revisadas e provas de conceito anteriores EURUSD/M15 e PETR4/M15, com documentação e relatórios HTML/PNG. Os resultados dessas provas de conceito não são resultados da Estratégia 001 v1.22.

Consulte [ESTADO_DO_PROJETO.md](ESTADO_DO_PROJETO.md) para resultados, limitações e pendências, e [REVISAO_DO_BACKUP.md](REVISAO_DO_BACKUP.md) para o escopo exato proposto.

O ambiente completo do MT5, executáveis, credenciais, configuração ativa do Codex, bases da corretora, caches e logs não integram o backup. O arquivo `config/mt5-codex.config.example.toml` é somente exemplo inativo, com nomes de variáveis, sem tokens. A biblioteca padrão `Trade/Trade.mqh` deve ser fornecida pela instalação do MT5; não foi duplicada neste snapshot.

A validação da v1.23 inclui 11 testes Python aprovados, script MQL5 com `failures=0` e um backtest comparativo local. Consulte [VALIDACAO_001_V123.md](VALIDACAO_001_V123.md) para configuração, resultados e limites. Não há instrução de execução em conta real.

## Fase 2.1 — executor Python do Strategy Tester

Implementado em Python 3.11+, sem dependências adicionais. A Estratégia 001,
GeraSet e Uni.mql5 não foram modificados. Nesta fase foram executados apenas
testes offline e uma simulação da CLI; nenhum backtest, compilação ou ordem.

### Arquitetura e método

- `strategy_factory/tester.py`: configuração validada, plano offline, orquestração,
  deadline, parada por `run_id`, isolamento e bloqueios exclusivos.
- `strategy_factory/mcp.py`: cliente Streamable HTTP JSON-RPC com inicialização MCP,
  bearer somente em memória, sessão, respostas JSON/SSE e lista fechada de ferramentas.
- `strategy_factory/reports.py`: análise conservadora de HTML MT5 e JSON normalizado.
- `strategy_factory/__main__.py`: CLI com simulação por padrão.
- `tests/test_tester.py`: testes offline, transporte e Tester substituídos por fakes.

O caminho escolhido usa `rico_terminal`: `get_workspace_info` →
`tester_prepare_config` → `tester_run_backtest(wait=false)` →
`tester_get_status` → `tester_get_report(run_id, file_format=json)`.
Em timeout/falha, tenta `tester_stop` somente para o identificador desta execução.
O schema das ferramentas foi inspecionado no catálogo desta sessão; não houve
chamada de início para comprovar a execução completa. MetaEditor permanece fora
do executor; compilação será uma etapa separada futura.

Também foi investigado `/config:arquivo.ini`, documentado oficialmente pela
[MetaQuotes](https://www.metatrader5.com/en/terminal/help/start_advanced/start).
A POC histórica deste projeto confirmou execução pela interface, não sucesso
automático por linha de comando. Não foi implementado fallback que abra outro
terminal ou altere configurações de conta. As ferramentas nativas escolhidas são
documentadas em [MCP capabilities](https://www.metatrader5.com/en/terminal/help/mcp_and_ai/capabilities).

### Uso offline e testes

```powershell
python -m unittest discover -s tests -v
python -m strategy_factory config/tester/factory.example.json
```

O exemplo contém um caminho fictício `C:\MT5-LAB`, não credenciais. A simulação
não lê tokens, não conecta ao MCP e não escreve no MT5. Cada chamada cria
`runs/<dataUTC>_<uuid>/` com `request.json`, `plan.json` e `result.json`.
Os arquivos são criados exclusivamente, sem sobrescrever arquivos anteriores.
`runs/` e seus relatórios ficam fora do Git.

O JSON permite escolher EA compilado absoluto `.ex5`, símbolo, timeframe, datas
ISO com granularidade diária, depósito, moeda, modelo de ticks, alavancagem e
atraso de execução. Spread fixo é rejeitado explicitamente: o schema Rico não
expõe esse parâmetro. Otimização, genética e forward ficam desabilitados.

### Primeiro backtest, somente após autorização específica

1. Autorizar um único cenário curto, confirmando EA compilado de homologação,
   caminho permitido, ativo, datas, depósito, modelo e orçamento de tempo.
2. Criar uma cópia local do JSON em `runs/` com o caminho real permitido pelo
   workspace Rico; não alterar a Estratégia 001 validada.
3. No processo Python, fornecer `MT5_TERMINAL_TOKEN` pelo ambiente seguro já
   utilizado no laboratório. A autenticação da extensão não é automaticamente
   herdada pelo Python. O cliente não lê nem descriptografa DPAPI.
4. Somente então executar, por exemplo:

```powershell
python -m strategy_factory runs/cenario-autorizado.json --execute --authorize-backtest --timeout 120
```

O endpoint padrão é `http://127.0.0.1:22346/mcp`; `--endpoint` aceita somente
HTTP loopback, sem credenciais na URL ou redirecionamentos. O token não é gravado
nos diagnósticos. O adaptador também aceita um callable autenticado
`call_tool(nome, argumentos)` via `TesterRunner` para integração futura.

### Relatórios, falhas e limitações

Em execução autorizada, preserva `prepare.json`, `remote_run.json`, snapshots
`status_*.json`, `report.json` e `analysis.json` no diretório exclusivo. O relatório
JSON é retornado inline pelo MCP e arquivado localmente; não procura arquivos de
outros testes nem consulta o último relatório sem identificar a execução.
O `.ini` remoto recebe nome UUID exclusivo em `MQL5\Profiles\Tester`; não altera
configuração de negociação do terminal. Não há exportação de HTML/XML/XLSX nesta
versão, nem cópia de imagens auxiliares.

O analisador separa drawdown de saldo e de patrimônio, absoluto em dinheiro e
relativo em porcentagem. Extrai lucro líquido, Profit Factor, operações, taxa de
acerto e retorno esperado quando explicitamente reconhecidos. Valores ausentes,
duplicados ou inválidos ficam `null`, com diagnóstico. JSON normalizado aceita
`statistics` com chaves `net_profit`, `profit_factor`,
`balance_drawdown_absolute`, `balance_drawdown_relative`,
`equity_drawdown_absolute`, `equity_drawdown_relative`, `trades`, `win_rate`,
`expected_payoff`. Percentuais JSON usam escala 0–100. Resultados por período
requerem `period_results: [{"period":"2026-11", "net_profit":85, "trades":4}]`;
não são reconstruídos de negócios sem atribuição confiável. HTML suporta rótulos
reconhecidos em português/inglês; outras variantes permanecem inconclusivas.

Os formatos nativos de status/relatório ainda precisam de um teste autorizado.
O executor rejeita status desconhecido e mantém os dados brutos para ajustar o
adaptador. JSON nativo sem campos reconhecidos gera análise inconclusiva, nunca
zeros inventados. `stopped` indica que o processo parou; não comprova sozinho
sucesso econômico ou integridade do histórico. O relatório precisa ser revisado.

O timeout limita a espera de polling; cada requisição HTTP tem timeout de socket
de 15 segundos. Chamadas de rede e confirmação de parada podem exceder o deadline.
Se a parada não for confirmada, o lock permanece e exige reconciliação manual.
Em crash ou início ambíguo sem `run_id`, nunca remove automaticamente o lock.
Há um lock no diretório de execuções e outro por pasta MQL5 em
`%TEMP%\mt5-strategy-factory-locks`, compartilhado por processos do mesmo usuário,
mesmo usando diretórios de execução diferentes. Esses locks não bloqueiam testes
iniciados pela interface, outros usuários ou clientes externos; reservar o Tester
exclusivamente para a Factory durante a execução autorizada.

Diagnósticos de exceções armazenam somente tipo, identificador e estado do lock,
sem mensagens potencialmente sensíveis do transporte. Os retornos brutos de
relatórios podem conter informações da conta de teste; permanecem locais e
ignorados pelo Git. Não existe chamada de trading, alteração de conta, leitura
de credenciais DPAPI, compilação ou otimização no executor.

Validação local desta fase: **33 testes Python aprovados**, incluindo os 11
existentes; extração do HTML histórico confirmada sem executar o MT5.

### Fase 2.2 — compatibilidade observada com o MCP Rico

Uma única homologação autorizada confirmou o fluxo nativo por meio do callable
autenticado da extensão, sem copiar tokens para Python. O EA de homologação
existente recusa execução fora do Tester e tem `OnTick` vazio. A Estratégia 001
foi preservada. Configuração, retornos, histórico e journal permanecem em `runs/`,
fora do Git; nenhuma repetição automática foi realizada.

O status nativo usa `tester_status`, e pode retornar `run_id="0"` quando o Tester
está ocioso. O executor aceita esse campo, preserva o retorno original e não para
um job ativo que pertença a outro identificador. Relatórios com um `run_id`
explícito diferente do solicitado são preservados e rejeitados para análise.

O relatório JSON mínimo observado contém `run_id`, `generated_bars`,
`generated_ticks`, `symbol`, `initial_deposit`, `withdrawal`, `profit`, `deals` e
`trades`. Nesse formato identificado, `profit` alimenta `net_profit`. A ausência
de Profit Factor, drawdown, acerto, expectativa ou períodos continua produzindo
`null`, inclusive em homologação com zero operações. Não deduzir essas métricas
de um saldo inalterado. Tempos do journal do agente e tempo de orquestração têm
escopos distintos; o resultado do executor agora registra também tempos de
orquestração/observação e o timeout configurado.

Validação após as correções: **37 testes Python aprovados**. Os testes continuam
offline; a execução controlada usa os resultados reais preservados localmente,
sem publicar logs ou relatórios da conta de teste.

### Fase 2.3 — EA com operações, preparado para autorização

O [EA Homologacao_002](MQL5/Experts/MT5StrategyFactory/Homologacao_002/MT5SF_Homologacao_002.mq5)
foi compilado com 0 erros e 0 avisos, sem iniciar backtest. Implementa cruzamento
EMA 9/21 comprador, volume mínimo, SL/TP e bloqueio fora do Tester e de otimização.
A análise financeira ganhou métricas adicionais, comparação com evidências nativas
e journal e uma CLI offline. **66 testes aprovados**, com fixtures identificadas
como sintéticas. A Estratégia 001 foi preservada.

Consulte [HOMOLOGACAO_002.md](HOMOLOGACAO_002.md) para cenário exato, configurações
de agentes locais, compilação, uso da análise e limitações. Após autorização
explícita, uma única execução com operações foi concluída e reconciliada; os
relatórios e resultados detalhados permanecem locais, fora do Git.

O adaptador agora trata a convenção nativa de perda bruta como magnitude,
os nomes de operações vencedoras/perdedoras e drawdown relativo. Cálculos de
drawdown absoluto e acerto têm proveniência separada dos campos publicados.
**69 testes aprovados** após as correções; não houve repetição do backtest.
Campos ausentes continuam indisponíveis e validação parcial não é promovida
a completa. Não há conclusão sobre rentabilidade comercial.

### Fase 2.4 — análise automatizada e comparação offline

`strategy_factory.analysis` gera resumos versionados por execução, com parâmetros,
métricas e proveniência, avisos, qualidade dos dados e integridade da reconciliação.
As classificações não avaliam rentabilidade. O executor existente passa a gravar
o resumo automaticamente em futuras execuções autorizadas e em simulações/falhas
tratadas; a CLI também analisa arquivos já existentes sem tocar no MT5.

Coleções comparam resumos e sinalizam cenários, contextos ou evidências incompatíveis.
Não há executor de lote, ranking, geração de estratégias ou otimização.
Consulte [ANALISE_AUTOMATIZADA.md](ANALISE_AUTOMATIZADA.md) para comandos, schema,
classificações e limitações, e `examples/analyze_synthetic.py` para um exemplo
inteiramente sintético. **94 testes aprovados**; nenhum backtest nesta etapa.

### Fase 2.5 — rastreabilidade e enriquecimento

`strategy_factory.traceability` acrescenta evidências por campo ao resumo **1.1**:
solicitado, confirmado pelo MT5, divergente ou não verificável. Inputs efetivos
podem ser extraídos do journal vinculado; INI/SET e snapshots de ativo/histórico
continuam separados como observações/valores solicitados. Custos ausentes não
viram zero. Comparações aceitam resumos 1.0 e 1.1 e exigem confirmações adicionais
antes de habilitar deltas; hashes opacos de contexto não comprovam dados efetivos.

Consulte [RASTREABILIDADE.md](RASTREABILIDADE.md) para contrato de evidências,
comandos, limitações e requisitos que ainda faltam para lotes. **115 testes
aprovados**; evidências históricas preservadas. Nenhum backtest, otimização,
ordem ou alteração de configuração de negociação foi realizado nesta fase.

### Fase 2.6 — manifesto e controle de lotes

Manifesto JSON 1.0, orçamento conservador de tentativas/tempo/armazenamento,
registros de aprovação vinculados ao SHA256 e controle persistente SQLite.
Simulações têm estados, cancelamento, preservação de parciais e retomada explícita,
sem retry automático ou duplicação de tentativas. Os resumos reutilizam o schema
1.1 e preservam custos/evidências desconhecidos como não verificáveis.

O backend real permanece desabilitado mesmo com registro de autorização válido.
Consulte [LOTES.md](LOTES.md) para módulos, comandos, limites e procedimento de
aprovação futura. **139 testes aprovados**; somente testes offline e simulações.
Nenhum EA, credencial ou configuração de negociação foi alterado.

### Fase 3.1 — gerador de estratégias MQL5

`strategy_factory.generator` gera candidatos independentes a partir de JSON
validado, combinando MA, RSI e ADX, entradas long/short, saídas e risco limitado.
Identidades/hashes determinísticos, registro SQLite e criação exclusiva preservam
histórico e bloqueiam duplicações. O template usa candles fechados, volume mínimo
e bloqueios fora do Tester e durante otimização.

Três demos foram produzidos em `MQL5/Experts/MT5StrategyFactory/Generated/` e
compilados pelo MCP Rico: **0 erros e 0 avisos em cada um**. **158 testes aprovados**.
Nenhum backtest ou ordem foi iniciado. Consulte [GERADOR.md](GERADOR.md) para regras,
limites, arquivos, compilação e integração com manifesto/resumo. O backend real
continua desabilitado; a Fase 3.2 depende de nova autorização.

### Fase 3.3A — orquestração segura offline

`strategy_factory.batch_offline` estende o controlador existente com contrato
de cenário/hash, períodos independentes, simulação de falhas e reconciliação
explícita. Consolida resumos auditados 1.1 sem ranking ou soma de carteira.
**225 testes offline aprovados**; execução real permanece bloqueada.
Consulte [FASE_33A_ORQUESTRADOR_LOTES.txt](FASE_33A_ORQUESTRADOR_LOTES.txt)
para contratos, transições, comandos, limitações e critérios da Fase 3.3B.

### Fase 3.3B — integração simulada com o runner individual

`IntegrationBatchController` delega ao `TesterRunner` existente usando apenas
`FakeTesterAdapter`, com autorizações sintéticas individuais, reserva isolada,
parada cooperativa, reconciliação verificável e diagnóstico de aceitação.
**256 testes offline aprovados**; adaptador operacional permanece bloqueado.
Consulte [FASE_33B_INTEGRACAO_SEGURA.txt](FASE_33B_INTEGRACAO_SEGURA.txt).

### Fase 3.3C — transporte de consulta e recuperação persistente

Consultas reais confirmaram MCPs, Rico-DEMO/build 6230 e Tester parado.
`HomologationTransport` restringe chamadas a consultas; a recuperação inspeciona
ledgers sem escrita, e a prontidão distingue evidência efetiva de metadados.
**289 testes offline aprovados**. A proposta supervisionada preserva os três
EAs, sem datas definitivas ou autorização; execução operacional segue bloqueada.
Consulte [FASE_33C_HOMOLOGACAO_TRANSPORTE.txt](FASE_33C_HOMOLOGACAO_TRANSPORTE.txt).

### Fase 3.3D — prontidão e contrato de consentimento offline

Cobertura local sustenta candidatos de desenvolvimento e validação; teste final
permanece pendente. O laboratório de consentimento testa vínculo individual,
consumo atômico, revogação e recuperação sem emitir autorização executável.
**320 testes offline aprovados**. Checklist: **BLOCKED_MISSING_EVIDENCE**;
executor bloqueado, sem backtests ou reservas reais.
Consulte [FASE_33D_PRONTIDAO_OPERACIONAL.txt](FASE_33D_PRONTIDAO_OPERACIONAL.txt).

### Fase 3.3E — auditoria offline de histórico

`history_audit` verifica snapshots locais sem preencher lacunas ou certificar
cobertura. `dataset_policy` vincula fontes, exposição prévia e condições da
corretora a versões imutáveis, com revalidação e revisão retrospectiva 1.1.
Foram observadas 1.252 barras M5 distintas, sete M1 e nenhum registro de ticks
nos snapshots examinados. **354 testes aprovados**, incluindo os 320 anteriores.
Desenvolvimento e validação continuam candidatos; teste final pendente e execução
bloqueada por evidências insuficientes. Consulte
[FASE_33E_AUDITORIA_HISTORICO.txt](FASE_33E_AUDITORIA_HISTORICO.txt).

### Fase 3.3F — plano de aquisição e laboratório offline

`history_acquisition` prepara cobertura M1/M5 de janeiro/2024 a setembro/2026,
com janelas diárias, consentimento vinculado ao hash, orçamento e persistência
verificável. A proposta não afirma disponibilidade e aguarda aprovação humana.
O laboratório aceita somente fontes sintéticas; o adaptador real permanece
bloqueado. **388 testes aprovados**, preservando os 354 anteriores.
Consulte [FASE_33F_PLANO_AQUISICAO_HISTORICO.txt](FASE_33F_PLANO_AQUISICAO_HISTORICO.txt)
e [a proposta sanitizada](config/history/phase33f.proposal.json).

### Fase 3.3G — transporte autorizado, aguardando vigência

`history_transport` implementa a fronteira de aquisição exclusiva M1/M5, com
janela temporal, identidade recente, piloto obrigatório, limites e recibos
persistentes sem repetição automática. O plano original permanece intacto.
A autorização vale em **24/11/2026, das 08:00 às 18:00 UTC−03:00**; a preparação
foi realizada em 23/11, com **zero consultas de histórico**. São **412 testes
offline aprovados**; execução de estratégias continua bloqueada.
Consulte [FASE_33G_AQUISICAO_HISTORICO.txt](FASE_33G_AQUISICAO_HISTORICO.txt).

### Alternativa Python — adaptador exclusivamente offline

`python_history_adapter` mantém o backend real desabilitado e aceita somente
fixtures sintéticas finitas em um laboratório privado separado. Valida identidade
Rico-DEMO/build 6230, UTC, barras, lacunas e consistência M1/M5, com orçamento,
intenção durável, hashes e recibos. Não importa `MetaTrader5`, não conecta ao
terminal e não reaproveita a autorização ou a sessão MCP bloqueada.

A [proposta de homologação](config/history/python_mt5.homologation.proposal.json)
está **não aprovada**, sem conta vinculada, janela de autorização ou calendário
confirmado. Veja [o relatório técnico](FASE_33G_ADAPTADOR_PYTHON_OFFLINE.txt).

Revisão offline de 24/11: interrupção cooperativa com preservação de evidência,
contratos estritos de tipo e rejeição de caminhos por links/reparse points.
**450 testes aprovados**, sem importar `MetaTrader5`; backend real desabilitado.
Veja [a revisão técnica](FASE_33G_REVISAO_ADAPTADOR_PYTHON_OFFLINE.txt).

### Ponte Python — arquitetura preparada, sem ativação

`python_connection_bridge` mantém a ponte nativa incondicionalmente bloqueada.
Fixtures verificam EXE/processo/diretório de dados, identidade demo, ciclo de
conexão, erros imediatos e desligamento com orçamento reservado. Um índice
transacional modela tentativas compartilhadas MCP/Python, sem alterar a sessão
3.3G. **470 testes offline aprovados**, sem importar `MetaTrader5`.
Veja [o relatório](FASE_33G_PREPARACAO_PONTE_PYTHON.txt) e a
[proposta de diagnóstico sem histórico](config/history/python_mt5.connection-diagnostic.proposal.json),
ainda não aprovada.

### Fase 3.3H — decisão de isolamento

Recomendada uma instalação MT5 dedicada à Factory, em modo padrão, com EXE,
processo, data_path e conta demo vinculados a um novo plano. A instalação atual
e a sessão 3.3G permanecem intactas; nenhuma instalação ou conexão foi realizada.
**470 testes offline aprovados**. Leia
[FASE_33H_ANALISE_ISOLAMENTO_MT5.txt](FASE_33H_ANALISE_ISOLAMENTO_MT5.txt)
para evidências, limitações e o primeiro diagnóstico proposto, somente de metadados.

### Fase 3.3I — preparação local do MT5 dedicado

Inspeção local identificou oito diretórios de terminal e uma cópia antiga da POC,
sem comprovar uma instalação já disponível para dedicação exclusiva. Recomendado
destino novo e vazio, com confirmações humanas separadas para instalar e iniciar.
Inventários privados preparados; **470 testes offline aprovados**.
Nenhum instalador ou terminal foi iniciado. Consulte
[FASE_33I_PREPARACAO_MT5_DEDICADO.txt](FASE_33I_PREPARACAO_MT5_DEDICADO.txt).

### Fase 3.3J-H1 — instalador preparado, sem execução

Instalador oficial MetaQuotes baixado em pasta privada, com SHA256 registrado,
assinatura Authenticode válida e cadeia de certificados validada online.
Destino futuro criado vazio: `C:\estrategia\infra\mt5-factory`.
Integridade dos conjuntos protegidos preservada; **470 testes offline aprovados**.
Compatibilidade com Rico-DEMO pendente. H2 aguarda nova autorização humana.
Consulte [FASE_33J_H1_PREPARACAO_INSTALADOR.txt](FASE_33J_H1_PREPARACAO_INSTALADOR.txt).

### Fase 3.3J-H2 — abertura e inspeção limitada

Instalador revalidado e aberto uma única vez, sem iniciar instalação.
Tela inicial observada; opções de diretório e primeira abertura não homologadas
por ausência de resposta visível à interação automatizada. Solicitado cancelamento
manual; processo posteriormente ausente e destino dedicado vazio.
Inventários protegidos sem diferenças; **470 testes offline aprovados**.
H3 permanece bloqueada, aguardando autorização e resolução dessas pendências.
Consulte [FASE_33J_H2_INSPECAO_INSTALADOR.txt](FASE_33J_H2_INSPECAO_INSTALADOR.txt).

### Fase 3.3J-H2B — inspeção manual e cancelamento confirmados

Campos de pasta e grupo observados; o destino padrão corresponde a uma
instalação existente e deve ser evitado. Instalador cancelado manualmente,
processo ausente e destino Factory vazio. Binários, MQL5 e arquivos anteriores
da Factory preservados; diferença em `terminal.ini` da Rico registrada para
revisão humana, sem restauração ou atribuição de causa.
**470 testes offline aprovados**. H3 não autorizada; controle da primeira
abertura do terminal permanece pendente.
Consulte [FASE_33J_H2B_INSPECAO_MANUAL.txt](FASE_33J_H2B_INSPECAO_MANUAL.txt).

### Fase 3.3J-H3 — instalação dedicada com ocorrências

MT5 build 6328 instalado na pasta exclusiva. A primeira abertura automática
recebeu autorização humana adicional; nenhuma conta foi configurada pelo agente.
Binários e MQL5 anteriores preservados. Dois atalhos públicos foram substituídos,
o MetaEditor dedicado também iniciou e houve conflito de porta MCP: ocorrências
registradas para revisão humana, sem correção automática.
**470 testes offline aprovados**. Não avançar para conta, API ou histórico.
Consulte [FASE_33J_H3_INSTALACAO_SUPERVISIONADA.txt](FASE_33J_H3_INSTALACAO_SUPERVISIONADA.txt).

### Fase 3.3J-H4 — diagnóstico e atalhos pendentes

Conflito confirmado na porta **22346**, ocupada pelo terminal Rico; o número
122346 transcrito na H3 foi corrigido pelo log original. Logs registram 131
compilações na área dedicada; MQL5 anterior preservado. A restauração dos dois
atalhos públicos foi bloqueada pela permissão Windows, sem alteração parcial.
Terminal dedicado segue aberto; nenhum processo encerrado ou MCP modificado.
**470 testes offline aprovados**. Aguardar orientação humana.
Consulte [FASE_33J_H4_DIAGNOSTICO_E_ATALHOS.txt](FASE_33J_H4_DIAGNOSTICO_E_ATALHOS.txt).

### Fase 3.3J-H5A — fechamento manual confirmado

Terminal dedicado fechado manualmente pelo responsável; PID e caminho ausentes
na conferência posterior. MetaEditor dedicado permanece fechado. Terminal e
MetaEditor Rico mantêm as identidades e respondem ao Windows, sem reinicialização
observada. Alterações de configuração/log dedicados registradas sem restauração.
**470 testes offline aprovados**. MCP e atalhos permanecem pendentes; aguardar
nova autorização.
Consulte [FASE_33J_H5A_FECHAMENTO_TERMINAL.txt](FASE_33J_H5A_FECHAMENTO_TERMINAL.txt).

### Fase 3.3J-H5B — plano offline MCP, edição bloqueada

Arquivo Factory identificado e backup privado verificado. Portas candidatas
22356/22355 sem ocupação ou reserva nos escopos consultados. Nenhum endpoint
alterado: a documentação oficial encontrada não especifica a edição offline
do INI para build 6328, condição de parada exigida nesta fase.
**470 testes offline aprovados**; Rico, clientes, atalhos e arquivos protegidos
sem diferenças observadas. Isolamento ainda pendente; aguardar nova orientação.
Consulte [FASE_33J_H5B_ISOLAMENTO_MCP.txt](FASE_33J_H5B_ISOLAMENTO_MCP.txt).

### Fase 3.3J-H5C — endpoint Terminal persistido pela interface

Terminal Factory salvo em `http://127.0.0.1:22356/mcp`, sem alterar outros
campos MCP. Endpoint MetaEditor continua em 22345, pendente de inspeção separada.
Terminal fechado manualmente e processos dedicados ausentes; Rico e arquivos
protegidos anteriores preservados. **470 testes offline aprovados**.
Nenhuma conexão MCP realizada; funcionamento do novo endpoint não homologado.
Consulte [FASE_33J_H5C_CONFIGURACAO_MCP_INTERFACE.txt](FASE_33J_H5C_CONFIGURACAO_MCP_INTERFACE.txt).

Retomada em 25/11/2026: persistência Terminal em 22356 confirmada; editor
permanece em 22345. Processos dedicados ausentes; 470 testes offline aprovados.
MCP Rico intacto; diferenças históricas em outros arquivos discriminadas no
[relatório de retomada](FASE_33J_H5C_RETOMADA_VERIFICACAO.txt).
Aguardar autorização humana para configurar o editor pela interface oficial.

### Fase 3.3J-H5D — MetaEditor configurado manualmente

Após interrupção por falta de resposta da interface, o usuário configurou o
MetaEditor Factory em `http://127.0.0.1:22355/mcp` e o fechou normalmente.
Persistência confirmada por leitura; Terminal Factory mantido em 22356.
Processos dedicados ausentes; Rico e demais arquivos protegidos preservados
no baseline H5D. **470 testes offline aprovados**. MCP não homologado.
Consulte [FASE_33J_H5D_METAEDITOR_MCP.txt](FASE_33J_H5D_METAEDITOR_MCP.txt).

### Fase 3.3J-H5E — homologação interrompida em erro HTTP

Chave MetaEditor Factory regenerada pelo humano; quatro listeners identificados.
Clientes exclusivos preparados com helper sem segredo no TOML e allowlist de
workspace, mas **desativados** após erro HTTP na primeira requisição initialize
do MetaEditor. Nenhuma ferramenta de workspace executada; Terminal não sondado.
Aplicativos dedicados fechados; Rico preservada; **470 testes offline aprovados**.
Homologação pendente de diagnóstico autorizado, sem nova tentativa automática.
Consulte [FASE_33J_H5E_HOMOLOGACAO_MCP.txt](FASE_33J_H5E_HOMOLOGACAO_MCP.txt).

### Fase 3.3J-H5F — diagnóstico HTTP 401

Uma única requisição `initialize` autorizada ao MetaEditor Factory retornou
**HTTP 401**, sem repetição ou outras chamadas MCP. A categoria de rejeição
de autenticação foi identificada; o motivo específico permanece pendente.
MetaEditor fechado manualmente; Terminal Factory não iniciado. Rico preservada
no baseline H5F; clientes Factory permanecem desativados. **470 testes offline
aprovados**. Nenhuma configuração ou credencial alterada nesta fase.
Consulte [FASE_33J_H5F_DIAGNOSTICO_HTTP_MCP.txt](FASE_33J_H5F_DIAGNOSTICO_HTTP_MCP.txt).

### Fase 3.3J-H5G — investigação offline da autenticação

Hipótese principal, com confiança moderada: representação de `ApiKey` do INI
enviada diretamente como token sem equivalência comprovada com a origem oficial
da interface. Montagem Bearer e caracteres conferidos sem defeito demonstrado;
causa definitiva ainda não confirmada. **8 verificações fictícias e 470 testes
offline aprovados**. Nenhuma conexão, abertura ou correção; integridade preservada.
Consulte [FASE_33J_H5G_DIAGNOSTICO_AUTENTICACAO.txt](FASE_33J_H5G_DIAGNOSTICO_AUTENTICACAO.txt).

### Fase 3.3J-H5H — credenciais comparadas: DIFERENTES

Comparação local em memória confirmou diferença entre a credencial atual obtida
por Copiar na interface Factory e o campo do INI usado pelo helper H5E.
Sem correção ou conexão MCP; a causa definitiva do HTTP 401 não foi demonstrada.
Factory fechada, Rico preservada e clientes Factory desativados. **9 verificações
fictícias e 470 testes offline aprovados**.
Consulte [FASE_33J_H5H_COMPARACAO_CREDENCIAIS.txt](FASE_33J_H5H_COMPARACAO_CREDENCIAIS.txt).

### Fase 3.3J-H5I-A — protótipo privado de credencial protegida

Protótipo isolado com Gerenciador de Credenciais Windows e helper via pipe,
validado somente com dados fictícios: **32 verificações e 470 testes offline
aprovados**. Entradas de teste removidas; configurações e helper H5E intactos.
Factory fechada, clientes desativados e Rico preservada. Aplicação real e
sondagem única ficam propostas para H5I-B, sob nova autorização.
Consulte [FASE_33J_H5I_A_PREPARACAO_AUTENTICACAO.txt](FASE_33J_H5I_A_PREPARACAO_AUTENTICACAO.txt).

### Fase 3.3J-H5I-B — initialize HTTP 200 com credencial oficial

Credencial oficial do MetaEditor Factory armazenada no cofre Windows da sessão;
novo helper configurado somente em `factory_metaeditor`, mantido **desativado**.
Único POST `initialize`: **HTTP 200 e resposta válida**, sem outras chamadas MCP.
Integração operacional ainda não homologada. Factory fechada; Rico preservada.
Testes fictícios aprovados e **470 testes offline do produto aprovados**.
Consulte [FASE_33J_H5I_B_AUTENTICACAO_MCP.txt](FASE_33J_H5I_B_AUTENTICACAO_MCP.txt).

### Fase 3.3J-H5J-A — ferramentas MCP: preparação offline

Verificador privado com sessão/versão, catálogo paginado, revisão humana e teto
proposto de 6 POSTs para futura H5J-B. **51 testes simulados e 470 testes offline
aprovados**. Nenhuma conexão, abertura, acesso ao cofre ou mudança de clientes.
Rico e arquivos protegidos preservados; catálogo/workspace reais não homologados.
Consulte [FASE_33J_H5J_A_PREPARACAO_FERRAMENTAS_MCP.txt](FASE_33J_H5J_A_PREPARACAO_FERRAMENTAS_MCP.txt).

### Fase 3.3J-H5J-B — parada por versão negociada

Único POST `initialize` retornou HTTP 200 e versão **2025-06-18**, fora do suporte
2025-03-26 do verificador. Tentativa interrompida sem notificação, catálogo ou
ferramenta; guarda consumida preservada. Factory fechada, Rico preservada e
clientes desativados. **51 testes simulados e 470 testes offline aprovados**.
Descoberta permanece pendente de revisão offline e nova autorização.
Consulte [FASE_33J_H5J_B_HOMOLOGACAO_DESCOBERTA_MCP.txt](FASE_33J_H5J_B_HOMOLOGACAO_DESCOBERTA_MCP.txt).

### Fase 3.3J-H5J-C — compatibilidade MCP atualizada offline

Verificador privado atualizado para `2025-06-18` e legado `2025-03-26`, com
validação da versão negociada, headers, sessão e saída estruturada limitada.
**81 testes simulados e 470 testes offline aprovados**. Sem conexão, acesso ao
cofre ou mudança de clientes. Guarda futura H5J-D preparada sem consumo;
guardas anteriores, Rico e arquivos protegidos não envolvidos preservados.
Consulte [FASE_33J_H5J_C_COMPATIBILIDADE_MCP_2025_06_18.txt](FASE_33J_H5J_C_COMPATIBILIDADE_MCP_2025_06_18.txt).
### Fase 3.3J-H5J-D — catálogo recebido, workspace bloqueado

Descoberta real de **23 ferramentas em uma página**, MCP `2025-06-18`, com
**3 POSTs** (200/202/200) e nenhum `tools/call`. A definição real de
`get_workspace_info` diverge da política preparada, incluindo esquema aninhado
e metadados Community; tentativa encerrada sem relaxar validações ou repetir.
Factory fechada, Rico preservada, clientes desativados e guarda consumida mantida.
**81 testes simulados e 470 testes offline aprovados**. Revisão offline futura
exige nova autorização; workspace não homologado.
Consulte [FASE_33J_H5J_D_DESCOBERTA_MCP.txt](FASE_33J_H5J_D_DESCOBERTA_MCP.txt).

## SF-O07 — executor local do Tester (homologação do adaptador pendente)

`strategy_factory.local_tester` reutiliza `BacktestConfig`, `analyze_report` e
`summarize_run`. `LocalTesterExecutor` cria uma pasta exclusiva, INI sem
credenciais, resultados, métricas, journals sanitizados e hashes. Os estados são
`completed`, `failed`, `blocked` e `inconclusive`; simulações ficam marcadas
`simulation: true`. Não grava resultados no catálogo SQLite de candidatos, que
não oferece um contrato para esse tipo de execução. Cada pasta contém seu
`run_summary.json`, compatível com a análise existente.

O backend Windows `NativeLocalBackend` está separado e exige autorização explícita
na construção e na execução (`simulate=False`, `authorized=True`). Importar os
módulos não acessa o terminal. Não há CLI que habilite execução real por padrão.
O adaptador não encerra processos: uma instância dedicada aberta bloqueia o início.
Ele usa somente a dedicada `AEF1E6F57078EAB3775179FCBD94D671`, exige a origem
correta, a identidade demo MetaQuotes verificada internamente e o EA sem negociação
homologado, com fonte e EX5 fixados por SHA-256. Novos EAs exigem revisão própria.

Uma única reserva de início é persistida antes da chamada nativa. O lock exclusivo
da instalação fica em `runs/.sf_local_tester.lock`, independentemente da pasta da
execução. Falha ambígua, timeout, relatório ausente ou mudança de build retêm o lock
para reconciliação humana. Não se deve apagá-lo automaticamente nem tentar de novo.
O lock coordena este executor; não bloqueia aplicações ou operadores externos.

O registro de reserva inclui ID, token aleatório e hashes do pedido/INI. Um arquivo
`.guard` permanente usa bloqueio não bloqueante do sistema operacional durante a
execução e a recuperação; não é removido nem trocado por idade ou PID presumido.
Após interrupção, `recover_lock(backend, directory,
expected_lock_sha256=..., authorized=True)` permite abandonar explicitamente a
reserva somente com revisão do hash, mesma execução, integridade dos artefatos e
duas verificações seguras do ambiente. Se outro executor detém o guard, se o
terminal está ativo ou se instalação/conta/build/hashes divergem, a recuperação
recusa liberar o lock. Ela não encerra processos, não repete testes e não muda
resultados antigos. Produz `recovery_<uuid>.json`; uma interrupção antes do resultado
final pode ser abandonada sem inventar conclusão ou aprovação. Formatos antigos
de lock desconhecidos exigem revisão própria e não são apagados automaticamente.

Cada execução produz ainda um recibo exclusivo em `runs/receipts/<id>.json`,
separado da pasta de artefatos, com hashes do resultado e do manifesto.
O guard e a reserva permanecem ativos até a gravação desse recibo; erro de
gravação conserva a reserva para recuperação explícita.
`verify_run_artifacts(directory)` confere essa referência e todos os arquivos,
sem consultar MT5. Journals e relatório continuam sendo fontes distintas de
conclusão; o recibo não substitui essas evidências. Esses hashes detectam
inconsistências, mas não são assinatura digital nem autenticação externa contra
quem possa substituir todo o conjunto de arquivos.

A referência nativa é a execução `controlled_tester_9c4fa87c3c0b46d8a082b8ef69013bf3`.
Nela, LiveUpdate mudou o build 6328 para 6361. O novo adaptador fixa o build 6361 e
o SHA-256 observado depois da atualização; mudanças posteriores bloqueiam ou tornam
o resultado inconclusivo. O término do launcher não basta: são exigidos identidade
nos journals, cenário no relatório, conclusão e zero negociações/ofertas. LiveUpdate
não é desabilitado. Metadados de conta são usados apenas em memória; somente
estatísticas numéricas do relatório são preservadas, além dos hashes de origem.

Validação offline, sem iniciar processos MT5:

```console
python -B -m unittest discover -s tests -p test_local_tester.py -v
```

O backend nativo ainda precisa de segunda homologação real sob nova autorização.
O preflight exige evidência demo recente (15 minutos), mesma identidade salva e
terminal fechado manualmente. Serviços compilados na dedicada bloqueiam o início;
é necessário revisar automatismos antes dessa homologação, sem removê-los para
contornar o bloqueio. Nesta entrega não houve chamada nativa,
compilação, backtest, acesso à Rico ou mudança de instalação/credenciais/MCP.
SF-MCP-RESTRICT permanece bloqueada. A aprovação da primeira POC não aprova este
adaptador reutilizável nem autoriza execuções futuras.

O plano versionado da segunda homologação está em
`config/tester/sf_o07_homologation.plan.json`, com autorização pendente e limite de
uma tentativa. O backend recusa relatório preexistente com o novo ID. A coleta
registra offsets, comprimentos e hashes dos trechos novos dos journals; arquivos
truncados são recusados. Um relatório antigo ou journal de outra execução não
constitui aprovação, mesmo quando o cenário solicitado é igual.

## SF-O08 — Homologacao_002 com operações no Tester (compilacao aprovada)

O fonte novo fica em `src/mql5/Experts/SFO08/MT5SF_Homologacao_002.mq5`.
Ele não substitui o Homologacao_001 nem o Homologacao_002 histórico long-only
EMA 9/21 em `MQL5/Experts/MT5StrategyFactory/Homologacao_002/`.

Esta versão usa EMA 5/20 de fechamento, EURUSD/M5 e lote fixo 0,01. Compra no
cruzamento para cima e vende no cruzamento para baixo, lendo somente shifts 2 e 1.
Cada candle é consumido antes de qualquer requisição. No sinal contrário, fecha
a posição própria pelo ticket e só agenda a direção oposta se o fechamento estiver
integralmente confirmado. A reversão pode abrir no próximo candle, se a nova
média fechada ainda confirmar aquela direção; caso contrário, é cancelada.
Nunca fecha e reabre no mesmo candle. Não há progressão, grid ou martingale.
O lote não é arredondado para cima: símbolo incompatível bloqueia a inicialização.
Não foram adicionados SL/TP não solicitados; a saída é pelo sinal contrário ou
pela liquidação final do Tester. Isso limita o escopo à homologação simulada,
sem qualquer alegação de proteção financeira ou resultado comercial.

`MQL_TESTER`, conta demo, símbolo/timeframe e ID de execução são obrigatórios.
Gráfico operacional, conta real/contest, otimização e forward são recusados antes
dos indicadores. Cada requisição revalida o Tester e a propriedade da exposição;
retorno falso, retcode diferente de DONE, preenchimento parcial ou estado inesperado
interrompem novas requisições. Não há negociação em OnDeinit.

`strategy_factory.homologation_002` reutiliza identidade canônica do gerador,
`BacktestConfig`, o renderizador dedicado de INI e os parsers/validação financeira
existentes. O gerador geral continua exigindo volume mínimo e SL/TP; seu contrato
e template não foram alterados. A versão SF-O08 tem um template próprio, determinístico.
`prepare_offline(output_root)` escreve um pacote exclusivo sob `artifacts/`,
incluindo fonte, INI, SET com InpRunId, manifesto e hashes. O SET deve ser revisado
e instalado futuramente em MQL5/Profiles/Tester, exclusivamente na dedicada.

Os markers `SFO08 INIT/ORDER/STAT/END` vinculam estratégia, especificação e execução.
O avaliador offline exige compras/vendas/fechamentos confirmados, contagens positivas,
ausência de rejeições/erros e consistência entre relatório e telemetria. Ofertas,
negociações, ordens e contadores de requisições são campos distintos. Dados ausentes
continuam indisponíveis; profit factor sem perdas não é inventado. Nenhum resultado
de referência Python é apresentado como backtest nativo.

```console
python -B -m unittest discover -s tests -p test_homologation_002_sfo08.py -v
```

Os testes exercitam um modelo de referência independente e contratos estáticos do
fonte. Não compilam nem executam MQL5; paridade com iMA, regras da corretora,
preenchimentos e eventos do Tester precisam de homologação nativa posterior.
A compilacao nativa de MT5SF_Homologacao_002 foi concluida e aprovada com
**0 erros e 0 avisos**, conforme confirmacao do responsavel pelo projeto.
SHA-256 do EX5: `b97c50a3a04f679dbadabd32ceaee19cb232f8ffd342761300094a32b7ce5b6d`.
O binario nao e versionado. O estado da tentativa nativa e da reanalise offline
esta registrado abaixo; nenhuma execucao futura esta autorizada por este documento.

O plano `config/tester/sf_o08_homologation.plan.json` mantem a execucao nativa
nao autorizada. A allowlist aceita Homologacao_001 por padrao e SF-O08 apenas por
selecao explicita do perfil com hashes e cenario fixos. Selecionar um perfil ou
preparar INI/SET nao autoriza execucao: backend nativo e executor exigem autorizacao
humana explicita, alem das verificacoes de instalacao dedicada, conta demo, hashes,
exclusividade e evidencia. A aceitacao de zero operacoes do Homologacao_001 permanece
separada dos criterios positivos da SF-O08.

O intervalo unico e **01/11/2023 inclusivo a 02/11/2023 exclusivo**, EURUSD/M5,
M1 OHLC. As fixtures sanitizadas da SF-O07 comprovam historico anterior para
aquecimento e 288 barras geradas nesse intervalo. A data 15/11 apareceu na
preparacao posterior do perfil/pacote, sem evidencia registrada de cobertura ou
justificativa. A escolha usa cobertura historica comprovada e o objetivo funcional,
sem selecao por lucro. Compras, vendas e fechamentos positivos continuam
obrigatorios; cobertura insuficiente torna a tentativa inconclusiva, sem ampliacao
automatica do periodo. A homologacao real exige autorizacao separada.
SF-MCP-RESTRICT permanece bloqueada.

Checkpoint anterior a tentativa nativa: 29 testes especificos, 40 regressoes SF-O07 e
609 testes da suite completa aprovados. A revisao inclui perfil, pacote e SET
com bytes LF, bloqueio sem autorizacao humana, identidade dedicada/demo e hashes.
Nenhum backtest nativo foi executado nesta revisao; o EX5 nao foi acessado ou alterado.

### SF-O08 - encerramento da correcao offline do parser

A unica tentativa nativa autorizada, `local_2fbcf19e8dd240fcbb248ac2090258c5`,
concluiu o Tester. Seu `result.json` e recibo permanecem **inconclusive**, sem
reescrita retroativa. O bloqueio foi `balance_drawdown_relative_report_unavailable`.
O HTML original e os artefatos locais foram conferidos pelos hashes registrados.

O MT5 apresentou `Rebaixamento Relativo do Saldo :`, com espaco antes de `:`.
A normalizacao retirava os dois-pontos, mas mantinha o espaco final. A correcao
adiciona `rstrip()` apos remover `:`, para todos os rotulos, sem condicao por EA,
execucao, idioma ou valores. Duplicidades e campos ausentes continuam inconclusivos.
Os testes incluem somente linhas numericas sanitizadas do HTML, com hash de origem,
variacoes de espaco/tab/NBSP, decimal com virgula, ambiguidades e arredondamento.

A reanalise exclusivamente offline retornou **offline_evidence_consistent**,
sem issues nos criterios especificos SF-O08. Classificacao proposta:
**APROVADO COM RESSALVAS**, limitada a homologacao funcional deste cenario:
EURUSD/M5, 01/11/2023 a 02/11/2023 exclusivo, M1 OHLC e lote 0,01.
Foram reconciliadas 15 entradas (8 compras e 7 vendas), 14 fechamentos pelo EA,
um fechamento final pelo Tester, 15 operacoes completas e 30 negocios.
Houve 29 requisicoes do EA com retcode 10009, nenhuma rejeicao/erro e 14 reversoes
em candle posterior. O HTML lista 30 ordens de mercado, incluindo a liquidacao
final do Tester; ordens, negocios e operacoes completas nao sao intercambiaveis.

O resultado liquido foi -US$ 2,82. O drawdown absoluto e US$ 5,23 para saldo e
US$ 5,59 para patrimonio. O relativo no HTML e 0,06% (US$ 6,47) para saldo e
0,08% (US$ 8,47) para patrimonio. A telemetria registra 0,0646919782% e
0,0846756134%, respectivamente, compativeis com o arredondamento do HTML e com a
tolerancia existente de 0,01 ponto percentual, sem alteracao de tolerancias.
Os montantes entre parenteses do drawdown relativo nao substituem o absoluto.
Nenhuma metrica ausente foi preenchida com telemetria ou calculos de outra origem.

A validacao financeira geral permanece **inconclusive**, sem comparacoes
divergentes: faltam pares completos de relatorio/referencia para `win_rate`,
`expected_payoff`, `initial_balance`, `final_balance`, `gross_profit`, `gross_loss`,
`orders`, `positions`, `winning_trades`, `losing_trades` e `history_quality`.
Isso nao significa que todos esses campos estejam ausentes do HTML: alguns estao
presentes somente em uma origem. O parser tambem mantem indisponiveis no relatorio
`expected_payoff`, `final_balance`, `orders`, `positions` e `period_results`.
A proposta funcional nao equivale a validacao financeira integral, certificacao de
lucratividade, autorizacao para conta real ou aprovacao de outros periodos/estrategias.

A trilha local fica em
`artifacts/sf_o08_offline_audit_a9cb3428822246b799398cedf9b91d46/reanalysis.json`,
com manifesto `audit_sha256.json`; esses arquivos privados nao sao versionados.
Os originais em `runs/`, o relatorio nativo, o recibo e a reserva de seguranca
permanecem intactos. A reserva continua retida: nenhuma recuperacao, liberacao ou
nova tentativa e autorizada por este encerramento. SF-MCP-RESTRICT segue bloqueada.

Validacao da correcao: **613 testes completos aprovados**, incluindo 33 SF-O08,
29 financeiros e 40 SF-O07. Nenhum backtest foi repetido para esta reanalise.
