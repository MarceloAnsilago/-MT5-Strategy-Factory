# SF-O11.3B — Preparação interrompida antes da compilação

Autorização condicionada recebida em 02/12/2026, origem `f38b406`, branch
`sf-o11-offline`. **Homologação nativa não concluída.** A operação parou no
preflight, sem compilação, renovação demo, reserva de compilação ou backtest.
Não há proposta de encerramento técnico da SF-O11, pois seus critérios nativos
não foram demonstrados. SF-O12 não iniciada.

## Implementação preparada

`cas_native_canary.py` cria um namespace Python isolado que carrega os mesmos
arquivos oficiais de produtor, política, perfis, backend, executor, worker e
coletor. Seus bytes originais não são alterados. Os arquivos e hashes efetivos
foram copiados para `artifacts/sf_o11_3b_20261202/verifiers/` antes da operação.
Instâncias isoladas permitem configurar um domínio novo sem modificar globals
dos módulos históricos ou o registro `sf_o10.profiles.json`.

O domínio finito `sf-o11-3b-cas-canary-1` usa uma raiz protegida nova,
`SFO11CASCanaryV1`, com ACL User/SYSTEM, chave DPAPI e transações/MAC da
implementação oficial `PilotTrust`. O ledger novo mantém captura original,
envelope CAS, pins, vínculo de tarefa e consumo único separados dos ledgers SF-O10.
Nenhum token consumido da SF-O10 é aceito ou resetado.

A admissão de perfil é limitada à identidade autenticada de uma compilação do
candidato conhecido. O gate adaptado verifica MAC/pins/cenário/recibo/plano,
depois chama o gate oficial, traduzindo a decisão autenticada para a forma de
revisão por recibo apenas dentro dessa chamada. Não há fallback para decisão
manual fornecida pelo chamador. Os outros gates, instalação, demo, hashes,
reservas, captura selada e limites 1/1/180/300 permanecem obrigatórios.

O consumo é acrescentado antes da inicialização do backend pelo worker oficial,
depois de sua reserva de tentativa. Uma segunda construção/despacho é recusada.
Verificação posterior de captura pode usar uma materialização CAS somente para
leitura, com o caminho lógico autenticado original. Isso não reabre runtime
fechado: consumo e fechamento duráveis impedem nova execução.

`run_cas_native_canary.py` exige flag explícita, aprovação offline com mesmos
hashes de código e namespace nova. Controla preparação, invocação, renovação,
worker e validação sob teto global de 900 s. A prova demo usa o autenticador
existente e exige idade + envelope completo do worker (300 s) + margem (60 s)
dentro do TTL de 900 s. Os temporários do verificador são observados antes da
remoção; falhas preservam evidência. O inventário cobre raízes da operação,
trust/CAS/worker, instalação dedicada, data folder e agente dedicado, com cota
de 512 MiB novos e reserva livre de 2 GiB.

Esses caminhos foram exercitados com fixtures/mocks. A ligação real entre
compilação CAS e captura nativa pelo worker **ainda não foi demonstrada**.

## Testes antes da operação

126 testes passaram em 28,933 s antes de qualquer operação nativa de compilação.
Incluem 15 casos novos do adaptador e regressões de recibo, política, produtor,
sucessor, perfis, executor dedicado, captura/coletor e worker. Cobrem:

- Isolamento dos globals/fontes oficiais e preservação do código 1/`review_required`.
- MAC/pins, envelope/log/EX5/CAS adulterados e tentativa de reancorar hashes.
- Tokens antigos, decisão manual, candidato/cenário/orçamento diferentes.
- Emissão, vínculo e consumo repetidos; autoridade sintética antes do SO.
- Worker e ledger oficiais com backend/executor mockados, uma tentativa e replay recusado.
- Contrato de ACL e reutilização da implementação DPAPI; compatibilidade real é
  checada por roundtrip na preparação antes de invocar compilador.
- Pior caso de duração, cota de streams e TTL 900 s com 300+60 s de folga.

O marcador original de testes e seus pins foram preservados, sem substituição.

## Execução e erro de preparação

O código executado era o commit `b971eac`. A preparação:

1. Preservou os verificadores e verificou ambiente/compilador/terminal dedicado,
   configuração demo e ausência de reserva operacional.
2. Criou a raiz protegida nova, verificou ACL e roundtrip DPAPI e inicializou o CAS.
3. Conferiu 201 arquivos históricos contra os hashes preexistentes.
4. Parou ao tentar validar o pacote para semear o CAS:
   `ValueError: required artifact missing: manifest.json`.

**Causa: erro no adaptador.** `PACKAGE` apontava para
`config/generator/sf_o10_stage3/package_ema_5_20`, que contém `spec.json` e
`scenario.json`, não um pacote preparado. Isso não é corrupção dos artefatos
históricos nem falha do compilador. O pacote histórico preparado existe, mas
não foi alterado ou usado como saída mutável.

Preparação durou 4,5 s, abaixo de 120 s e do teto global. A fase de compilação
não foi alcançada. Os contadores e consultas independentes por SQLite somente
leitura confirmaram:

| Evidência | Resultado |
|---|---:|
| Invocações de compilação / backtests / retries | 0 / 0 / 0 |
| Renovações demo | 0 |
| Reservas de compilação no novo `pilot` | 0 |
| Autorizações CAS emitidas / eventos de compilação | 0 / 0 |
| Objetos CAS / referências CAS | 0 / 0 |
| Namespace do worker criado | Não |
| Reserva operacional `.sf_local_tester.lock` | Ausente |
| Processos dedicados terminal/editor/tester no inventário final | Nenhum |
| Arquivos históricos conferidos e intactos | 201 |

Não houve EX5/log novo, envelope CAS nativo emitido, consumo de tentativa,
captura selada nova ou métricas financeiras novas. Não se compara um backtest
inexistente com a SF-O10 e não se alega economia nativa demonstrada.

## Correção offline após a parada

O adaptador foi corrigido para preparar um pacote novo por `prepare` e validá-lo
**antes** de inicializar chaves/trust ou avançar para compilação. O destino é a
namespace da operação. Manifesto, fonte, cenário, gerador e candidato devem
coincidir com a identidade conhecida. A preparação usa os componentes existentes,
sem duplicar gerador/validador e sem modificar o pacote histórico.

Os 16 testes finais do adaptador passaram em 13,014 s, incluindo um teste que
materializa a especificação em diretório temporário e confere o manifesto exato.
Total pertinente: **127 casos distintos**, sem somar reruns. Regressões históricas
inalteradas após a rodada inicial não foram repetidas.

**Não se repetiu a operação nativa.** A raiz inicializada e os ledgers vazios
permanecem preservados; não houve reset, remoção nem rotação automática para
outro domínio. O marcador original não coincide com o código corrigido, e a raiz
já existe: as barreiras atuais impedem retomar silenciosamente o comando nativo.
O relatório dos testes após a parada é separado do marcador original.

## Armazenamento observado e limites

Auditoria por leitura após a parada, antes dos documentos finais:

| Raiz | Bytes lógicos | Alocação de streams |
|---|---:|---:|
| Artefatos da operação, incluindo cópias dos verificadores | 822.122 | 983.968 |
| Trust novo, incluindo CAS | 25.239 | 25.256 |
| CAS, subconjunto do trust | 401 | 416 |

O CAS contém apenas configuração/guarda/diário inicial; bootstrap de objetos não
foi concluído. Não houve visão de compilação nem visão de verificação temporária.
O pico transitório contínuo não foi medido porque a parada antecedeu o primeiro
checkpoint de bootstrap. A reserva livre observada supera 2 GiB; streams criados
ficaram muito abaixo de 512 MiB. `AllocationSize` exclui diretórios/MFT.

Chave DPAPI e bancos privados não são publicados. Evidências e hashes do fluxo
estão em [SF_O11_3B_EXECUTION.json](SF_O11_3B_EXECUTION.json); os artefatos completos
ficam em `artifacts/sf_o11_3b_20261202/` e na raiz protegida nova. As fixtures de
limpeza anteriormente bloqueada não foram tocadas.

## Pendências e próxima avaliação

SF-O11.3B permanece **não homologada**. Falta demonstrar a compilação fresca,
envelope autenticado nativo, despacho único, renovação demo, worker/executor,
captura selada, armazenamento transitório/persistente e comparação financeira.
O modelo de confiança continua local a código revisado, Windows/ACL/DPAPI,
usuário e compilador pinados; não cobre comprometimento administrativo/kernel
ou execução hostil arbitrária pelo mesmo usuário.

Qualquer retomada precisa de avaliação explícita da parada e do estado preservado,
novo congelamento/testes do código corrigido e decisão sobre a namespace finita,
sem resetar ou contornar os ledgers existentes. Não há autorização genérica de
produção, encerramento técnico da SF-O11 ou início SF-O12 nesta entrega.
