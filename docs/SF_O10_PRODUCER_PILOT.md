# SF-O10 — Homologação do produtor e da política: piloto restrito

Estado em 02/12/2026, a partir de `acb1a4693b378ae1787a2ad1318e44cadb8c4b5d`,
branch `sf-o10-offline`. A consolidação offline foi aprovada pelo usuário.

**Resultado: uma compilação nativa autenticada e política aceita no escopo do
piloto; zero backtests iniciados.** O worker bloqueou antes de reservar/despachar
a tarefa porque o orçamento de lote foi configurado sem margem para o controle.
Não houve retry ou alteração do ledger bloqueado. A homologação ponta a ponta
da decisão automatizada com backtest continua pendente.

## Produtor e modelo de confiança

`strategy_factory/compile_producer.py` reutiliza `validate_package`,
`validate_compile_receipt`, referências do capturador existente, `assess_code1`
e a guarda de instalação `InstallationLock`. Não foi criado outro lançador do Tester,
agendador ou mecanismo de aprovação genérica.

O produtor nativo:

1. Confere hash, versão 6363, assinatura Authenticode válida do MetaEditor dedicado,
   origem da pasta de dados, ausência de processos conflitantes e MCPs desabilitados.
2. Reserva duravelmente o escopo único antes de qualquer invocação, sob a guarda
   exclusiva da instalação; recusa uma reserva operativa preexistente do Tester.
3. Cria diretório exclusivo `SFO10Pilot/Compile_<UUID>`; valida o pacote determinístico
   EMA 5/20, copia fonte e snapshots, comprova ausência de log/EX5 e registra hashes
   antes/depois do compilador, fonte e sete dependências.
4. Faz uma invocação explícita do compilador, aguarda seu processo, confere novamente
   identidade/ociosidade, pacote e dependências, preserva o log completo e o EX5 novo.
   Timeout/interrupção não mata processo nem permite retry ou nova reserva do escopo.
5. Produz recibo 1.0 e contrato de captura já existentes; a política precisa aceitar
   a gramática completa, hashes, tempos, ausência prévia, saída única e zero erros/avisos.
6. Publica a captura autenticada no registro independente. Uma falha conserva os
   artefatos e o consumo reservado, sem emitir captura autenticada de sucesso.

A âncora fica fora do workspace/pacotes: diretório local exclusivo da Factory,
com herança de ACL removida e acesso somente ao atual usuário Windows e SYSTEM.
Uma chave aleatória de MAC HMAC-SHA256 fica cifrada pelo DPAPI no escopo do usuário.
Chave, blob DPAPI e ledger bruto não são publicados nem colocados no diretório
controlado pelo candidato. O ledger usa SQLite com `synchronous=FULL`, transações
imediatas, escopo único e eventos de consumo. Não há reset automático.

O payload emitido pelo produtor liga candidato, manifesto, recibo, fonte, EX5,
dependências, processo observado, compilador e captura aos hashes da implementação
do produtor, versão/configuração/código da política. A atestação do diretório do
candidato precisa coincidir com o payload do ledger independente e seu MAC.
Rehash de arquivos/atestação do candidato não substitui essa âncora.

**O que essa autenticação significa:** o produtor local revisado observou uma
invocação e vinculou seu resultado, em um host/usuário confiável. Não é apenas
uma alegação de mtime ou hash fornecida pelo candidato. Candidatos entram como
dados MQL validados pelo gerador; nenhum Python do candidato é executado no host.

**Limitações explícitas:** não é atestação remota/hardware, assinatura do fornecedor
sobre o EX5 ou isolamento contra código arbitrário executado como o mesmo usuário.
Confia no usuário Windows, SO/DPAPI/ACL, produtor/verificador revisados, compilador
pinado e controles existentes. Comprometimento administrativo/kernel, furto da
identidade do usuário, produtor malicioso e exploração do compilador ficam fora
do modelo. Uma implantação com agentes não confiáveis sob o mesmo usuário exigirá
serviço/principal Windows separado, antes de alegar essa fronteira mais forte.

## Integração da política com o piloto

O resultado original permanece `exit_code=1` e `review_required`. A política offline
continua sem autorização de produção. O novo caminho aceita somente a decisão
`accept_authenticated_pilot_policy`, após verificar a âncora independente e refazer
a validação dos bytes/política. A revisão manual `accept_this_receipt_divergence`
continua válida e inalterada.

O novo perfil é um pin finito do EX5 em quarentena. Não se aceita um diretório
arbitrário ou outro candidato. O vínculo de execução é único: um manifesto/tarefa,
recibo/EX5, cenário e run ID, no escopo fixo deste piloto. O worker oficial consome
duravelmente esse despacho antes de construir o backend nativo; consumo repetido
é recusado. A decisão é revalidada também nos gates do executor. Nenhuma aprovação
automática genérica, outro compilador, build, cenário ou lote foi habilitado.

## Resultado nativo

| Item | Resultado |
|---|---|
| Candidato | `g1_7c8b8c987b584dbb`, EMA 5/20, pacote existente preservado |
| Compilador | MetaEditor dedicado 5.0.0.6363, hash homologado e assinatura válida |
| Invocações nativas de compilação | 1, sem retry |
| Diretório exclusivo | `Compile_90a3cf9d481146f39ca0e1745939d404` |
| Log | Completo, zero erros e zero avisos |
| Saída original | Código 1, `review_required` preservado |
| Recibo SHA-256 | `1482f2008193b8d77194e568acc641dca033f07f261ebeff0f1f16fc13abb1dc` |
| Procedência | Captura autenticada pelo registro independente; dependências coincidem com a baseline da Etapa 3 |
| Política | `eligible_offline`, aceita pelo bridge somente para este piloto autenticado |
| Run ID vinculado | `local_1dbc756cb231453db38e1878c96f97c1` |
| Backtests iniciados / tentativas reservadas | **0 / 0** |
| Dispatch autenticado consumido | **0** |
| Estado do worker | `blocked`, antes de construir o backend do despacho |

O cenário vinculado é EURUSD/M5, 01/11/2023 a 02/11/2023 exclusivo, M1 OHLC,
USD 10.000, alavancagem 1:1, 0,01 lote e atraso zero. Foi obtida demo recente
por startup sem EA/Script/Tester, seguida de fechamento normal e gate existente.
A renovação levou cerca de 11,4 s e terminou com código 0. A pré-execução do
perfil confirmou identidade, hashes e demo antes da chamada única ao worker.
Isso não comprova um backtest: o executor nunca foi chamado para lançar o teste.

### Bloqueio de orçamento e correção offline

O manifesto do piloto reservou **180 s para o lote**, iguais ao teto de **180 s
da tarefa**. O worker preservou sua regra conservadora: tempo já gasto no controle
(aproximadamente 0,5 s) mais o pior caso da tarefa excedia o restante do lote.
Retornou `native batch timeout envelope exhausted` antes de reservar a tentativa.

Essa configuração foi uma escolha inadequada do manifesto, não uma falha da
autenticação ou execução do EA. A guarda não foi relaxada para fazê-lo passar.
Foi acrescentada validação precoce `native_batch_requires_control_time_headroom`:
um lote cujo teto não supera o teto individual é recusado antes do planejamento.
O teste verifica que nenhum diretório de lote ou backend é criado nesse caso.

O manifesto, vínculo único e ledger bloqueados foram preservados; não houve reset,
rebind, segunda chamada ao worker ou retry automático. Uma futura readmissão precisa
de avaliação e autorização explícita para um vínculo sucessor auditável, usando a
compilação já autenticada e um orçamento com folga. O limite anterior de até 540 s
de lote não foi usado retroativamente para alterar este manifesto selado.

## Validação offline

**86 casos distintos aprovados.** Rodada integrada: 83 casos. Suítes finais:
20 casos, substituindo os dez casos anteriores do produtor e sete do worker e
acrescentando três. Os outros 66 casos válidos não foram repetidos.

Cobertura inclui produtor → recibo → política → atestação; opt-in; replay; escopo,
chave ou código alterados; troca de artefatos; rehash de captura adulterada; segunda
compilação/escritor concorrente; interrupção; logs truncados; erros/avisos; drift
de compilador/dependências; recusa de raiz sintética no caminho nativo; vínculo
único ao backtest; consumo duplicado; decisão pilotada antes da construção do
backend; fallback manual; rejeição de orçamento sem folga. As regressões de perfil,
captura selada, coletor, política e executor dedicado também passaram.

Os testes usam fixtures sintéticas e mocks para condições adversariais; não
produzem compilações ou backtests nativos adicionais. O único teste nativo de
compilação comprovou a integração no host dedicado; o teste ponta a ponta com
backtest permanece pendente pelo bloqueio descrito.

## Evidência financeira e dívida técnica

Sem backtest novo, operações, ordens, negócios, lucro, retorno, PF e drawdown deste
piloto são **nulos**, e reconciliação/comparabilidade não foram avaliadas. Os números
da Etapa 3 não foram reapresentados como resultado deste piloto.

Foi registrado o hash do cache fonte disponível de 2023, com a classificação
explícita de que não comprova o histórico efetivamente consumido. Não há journal
novo de Tester ou histórico de negócios do piloto para extrair outros campos.
Não houve compilação diagnóstica adicional ou investigação ilimitada.

Continuam como dívida: fingerprint autenticado das barras/ticks consumidos,
configuração efetiva/delay, modelos de custos, confirmação completa de agentes,
posições, margem monetária por ordem e referências independentes de equity e
reconciliação. Os resultados anteriores continuam `conditional`/`inconclusive`,
sem enfraquecimento de critérios.

Também é necessário preservar as versões/cópias revisadas do produtor e política
para futura verificação histórica: mudança de código bloqueia nova admissão.
Não se deve atualizar silenciosamente hashes, chave, atestação ou ledger para
revalidar um resultado antigo. A raiz de confiança é local ao usuário/máquina;
portabilidade e separação de principal são requisitos futuros, não capacidades
já homologadas.

## Estado final, encerramento e roadmap

Nenhum processo dedicado ativo, nenhuma reserva operativa pendente. A reserva
única de compilação terminou em captura emitida (`issued`); o vínculo do piloto
permanece registrado, mas nenhum despacho de backtest foi consumido. O arquivo
de guarda da instalação permanece preservado. Não houve recuperação de reserva.

150 arquivos históricos protegidos permaneceram intactos. A nova compilação tem
inventário próprio. MCPs permaneceram desabilitados; sem subagentes, paralelismo,
negociação real ou alterações em Rico, GeraSet e Uni.mql5.

Evidência pública: [SF_O10_PRODUCER_PILOT.json](SF_O10_PRODUCER_PILOT.json).
Originais e auditoria: `artifacts/sf_o10_producer_pilot_20261202/`, quarentena dedicada
e raiz de confiança independente. Chave DPAPI, ledger bruto e dados de conta
permanecem privados. Não houve merge automático.

**Recomendação: não declarar encerramento integral da SF-O10 ainda.** O produtor
e a política passaram no escopo da compilação autenticada; falta o canário ponta
a ponta com consumo da decisão pelo executor e captura de um backtest. Avaliar
separadamente uma readmissão controlada da compilação preservada, sem recompilar,
com vínculo e orçamento revisados por autorização explícita. Nenhuma ação dessa
readmissão foi iniciada aqui.

O roadmap não possuía escopo fechado/aprovado de SF-O11. Foi registrado para
avaliação futura o backlog solicitado: armazenamento imutável por conteúdo,
deduplicação segura de compilador/dependências, ampliação gradual de limites,
renovação automática de demo e agrupamento eficiente de resultados comparáveis.
Esses itens não foram implementados; **SF-O11 não iniciada**.
