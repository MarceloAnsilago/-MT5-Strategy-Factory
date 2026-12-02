# SF-O11.3B — Proposta condicionada de canário integrado

**Não autorizada nem executada nesta etapa.** SF-O11.3A prepara a evidência offline.
Aprovação explícita posterior precisa abranger implementação/revisão do adaptador
nativo e o escopo exato abaixo. Não reutilizar o consentimento ou consumo da SF-O10.

## Pré-condições obrigatórias

1. Aceitar a revisão, testes e medições da SF-O11.3A e as limitações de confiança.
2. Revisar e congelar o domínio de MAC/pins do envelope CAS e a namespace finita
   de uma compilação nova. Reutilizar ACL/DPAPI/chave existentes somente quando
   compatíveis, com sub-raiz protegida nova. Não resetar/migrar os ledgers antigos.
   O produtor piloto tem `SCOPE` único já usado e não pode ser chamado novamente
   com o token antigo. A ponte 3A recusa autoridade nativa, propositalmente.
3. Preparar e testar offline um adaptador versionado entre envelope autenticado e
   os gates oficiais. Não remover `validate_launch_gate`, revisão de divergência,
   identidade demo, guardas/reservas, captura selada ou consumo único. O worker e
   executor oficiais devem continuar fazendo o despacho; não criar outro executor.
4. Preservar versões exatas dos verificadores históricos antes de qualquer novo
   pin; não atualizar âncoras antigas para fazer evidência diferente passar.
5. Revalidar compilador pinado, código/candidato, pacote, dependências, quotas e
   estado inativo da instalação dedicada; nenhuma tentativa em Rico ou conta real.

Sem essas condições o canário fica bloqueado. Não há fallback para pular autenticação
ou manter duplicação persistente de snapshots como se a integração CAS funcionasse.

## Escopo proposto

- Uma compilação fresca, autenticada, em quarentena exclusiva; MetaEditor build
  6363 e SHA-256 já pinado na allowlist, ou parada por drift. Fonte/log/EX5
  ausentes antes da invocação, entrada/compilador/dependências antes/depois,
  resultado completo zero erros/avisos e tratamento explícito do código 1.
- Um candidato conhecido: EMA 5/20, `g1_7c8b8c987b584dbb`, pacote revalidado.
- Um backtest sequencial pelo `NativeExperimentWorker`, `NativeSFO09Backend` e
  `RestrictedSFO09Executor`; uma tentativa, zero retries e zero paralelismo.
- Cenário já limitado: EURUSD/M5, 01/11/2023 a 02/11/2023 exclusivo, M1 OHLC,
  USD 10.000, alavancagem 1:1, lote 0,01, atraso solicitado zero. Não se estende
  homologação financeira/histórico/custos pelo mero sucesso operacional.
- Apenas a instalação dedicada e conta demo verificada, sem EA/Script durante
  renovação. MCPs permanecem desabilitados; nenhum limite nativo é ampliado.

## Orçamento proposto, sem concessão de autorização

| Componente sequencial | Teto proposto |
|---|---:|
| Preflight, preparação CAS e verificação de snapshots | 120 s |
| Invocação de compilador | 60 s, mantendo o timeout existente |
| Renovação demo e verificação de identidade/freshness | 60 s |
| Worker/backtest, incluindo controle e captura | 300 s de lote / 180 s individual |
| Validação independente de outputs/armazenamento | 120 s |
| Reserva global de investigação/encerramento sem retry | 240 s |
| Total de parede da operação | 900 s |

Renovar demo imediatamente antes do worker, depois da compilação/verificação
pesada. Preservar TTL 900 s e reavaliar idade da autenticação + pior caso da
tentativa/captura + margem de 60 s. Não usar horário de leitura/fechamento como
novo timestamp de autenticação e não persistir `demo_verified=True` como licença.
Se o orçamento não couber, parar antes de reservar/despachar a tentativa.

Armazenamento proposto: limite CAS novo 256 MiB, reserva livre de 2 GiB, saída
local de fonte/log/EX5/captura até os limites atuais do produtor (128 MiB total,
32 MiB log/EX5), captura de backtest com cotas atuais por run/lote (até 64 MiB).
Registrar separadamente bootstrap do CAS, uso transitório e uso persistente;
reservar até 512 MiB de streams novos na operação, além da folga livre. Se uma
falha exigir preservar visões temporárias, elas entram no inventário e no consumo.

## Evidências positivas e negativas

Positivas: uma invocação nova autenticada e consumida uma vez; envelope ligado a
captura/recibo/candidato/política; bytes efetivos CAS verificados; EX5/log frescos;
demo com identidade e TTL válidos em cada gate; saída normal e relatório/captura
selada aceitos; worker ledger atribuído à mesma tentativa e hashes íntegros.
Conservar classificação financeira e motivos de comparabilidade existentes.

Negativas antes de executar o canário: envelopes/artefatos rehasheados sem MAC;
troca de candidato/compilador/dependências/código; token consumido/copied ledger;
diretório redirecionado, corrupção, falta de espaço, timeout, captura parcial,
saída anterior, identidade demo divergente, prova expirada, orçamento sem folga.
Exercitar esses negativos com mocks; não multiplicar compilações/backtests reais.

## Economia real e condições de parada

O CAS pode ser semeado por cópia somente leitura de snapshots históricos
previamente pinados, sob autorização do canário. Registrar custo de bootstrap
separadamente. Para a compilação fresca, medir antes/depois a alocação de arquivos,
objetos únicos, referências, diário e outputs; exigir ausência de snapshots
persistentes repetidos na nova saída e validação após encerramento da visão
temporária de sucesso. Não apagar snapshots históricos para produzir economia.

Comparar o incremento real do store semeado com a alocação observada dos snapshots
legados equivalentes, identificando claramente qualquer projeção. Um canário
único não prova amortização global de um CAS frio, nem throughput em escala.
Conservar a visão completa em caso de falha antes de garantir CAS/âncora.

Parada global por corrupção, drift, cota/tempo, erro/ambiguidade de notificação ou
recuperação, hash/MAC inválido, replay, identidade/TTL demo, saída incompleta ou
consumo desconhecido. Sem reset de reserva, nova tentativa, recompilação automática,
process kill improvisado ou substituição de âncora. Se um processo não terminar,
preservar guarda/evidências e exigir o procedimento de revisão existente.

Depois de eventual execução autorizada: conferir inventários históricos, ledgers,
consumo único, ausência de reserva operacional pendente e código sincronizado;
publicar relatório com restrições e aguardar avaliação. Nenhuma aprovação
genérica de produção ou início SF-O12 decorre desta proposta.
