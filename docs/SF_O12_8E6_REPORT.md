# SF-O12.8E.6 — arquivo físico e índices autenticados, entrega parcial

08/12/2026, America/Sao_Paulo. Base `aa7b146`, branch `sf-o12-offline`.
[Autorização integral](SF_O12_8E6_AUTHORIZATION.md) preservada byte a byte.
[Aprovação humana E.5](SF_O12_8E5_APPROVAL.md),
[fontes consultadas](SF_O12_8E6_CONSULTED.json). Git inicial limpo, HEAD/remoto
iguais após fetch e fsck sem erro. Somente E.6 autorizada.

## Resultado e parecer

**E.6 parcial, para avaliação humana.** Implementados arquivo físico opt-in,
segmentos imutáveis, manifestos encadeados, fontes resolvíveis e índices autenticados
por compromisso e reconstrução. Há redução mensurável de residência entre operações,
mas a arquitetura ainda recompõe integralmente o motor antes de operar.

A curva admitiu **34 operações** e bloqueou a **35ª por trabalho por operação**.
O head de 34, seus estados, evidências e índices foram preservados; o replay integral
desse prefixo foi verificado. Não se ampliaram cotas, não se continuou além do bloqueio
e não se implementou outra correção arquitetural. F–H/O12.9 não iniciadas.

[Contrato, arquitetura, índices e política de residência](SF_O12_8E6_CONTRACT.md).
O novo modo não substitui E.4/E.5 nem altera runtimes históricos. É uma experiência
de arquivo frio entre chamadas, não um motor incremental mais rápido ou checkpoint.

## Segmentação física e resolução

Diretório novo e isolado; payloads tipados completos em partes de até 128 KiB,
cada qual com tamanho/hash/identidade vinculados ao escopo e ordinal. O manifesto
fixa versão/origem, fonte, payload completo, ordem causal, root anterior e índice.
Hash de conteúdo sozinho não autentica origem; a raiz confiada precisa vir de
fora de um arquivo sujeito a adulteração coordenada.

O Codec seguro O12.7D é reutilizado, sem seu Store SQLite. A fonte é reconstruída
por seus dados originais e reconciliada antes de liberar a referência quente.
Somente métricas não causais já normalizadas pelo Codec aprovado são normalizadas;
nenhum evento, fill, comando, política, revisão ou prova financeira é truncado.
Os princípios de segmentos/selagem O12.6G são reutilizados sem alterar seus runtimes,
o CAS ou os limites de matemática.

Antes da publicação, lê-se e verifica-se a nova cadeia/índice. A sessão libera seu
motor materializado e mantém apenas Current, referências, admissão, contadores e
última telemetria. Evidência arquivada continua íntegra e integralmente resolvível.
A alteração posterior de um arquivo é detectada na próxima resolução/auditoria;
não há monitoramento contínuo do filesystem.

Índices cobrem ordens locais/operacionais e intenções, eventos, ativações, fills,
cancelamentos, revisões, solicitações/propostas, substituições, consumo de liquidez,
segmentos e referências de payload/fontes. Sua completude e conteúdo são comparados
com linhas reconstruídas dos payloads. Não são apenas hashes de um índice recebido.
Snapshot antigo, incompleto, adulterado ou estrangeiro é rejeitado. A manutenção
atual faz varreduras e grava snapshots integrais; seus custos permanecem explícitos.

## Equivalência, falhas e replay

[Matriz e medições dos ensaios](SF_O12_8E6_EQUIVALENCE.json) cobrem os cinco cenários
E.4/E.5: duas IOC Market, duas Limit IOC, Market/Buy Stop, cancelamento conjunto E.1
e rejeição/nova solicitação/confirmação das duas Stop Limit. Acrescentam os seis
casos E.5: candles, fill durante cancelamento, revisão de preço, revisão de quantidade,
substituição e validades independentes. Também se exercita o perfil de referência.

Resultados completos sem custo são comparados exatamente, preservando preços,
quantidades, identidades, ativações, fills, causalidade e pools. B aplica todas as
transições; a camada E.6 não possui outra máquina financeira. Propostas/revisões e
pedidos não confirmados são evidências resolvíveis, não confirmações presumidas.

[Evidências de atomicidade](SF_O12_8E6_ATOMICITY.json): falhas de escrita, selagem,
índice e antes da publicação preservam o head antigo. Um caso com fill=4 e restante=6
continua assim após a falha de confirmação candidata; o consumo anterior não muda.
Arquivos órfãos preparados ficam isolados, não são adotados e continuam contabilizados.
Não se promete transação durável do estado operacional após interrupção.

[Integridade](SF_O12_8E6_INTEGRITY.json) cobre segmento truncado/adulterado, referência
inexistente, identidade divergente, índice adulterado e índices incompleto/obsoleto/
estrangeiro mesmo com novo checksum local. O codec recusa classe dirigida pelo payload.
[Replay](SF_O12_8E6_REPLAY.json) registra reconstrução integral, roots de prefixo,
resolução por categoria e auditoria read-only sem Session operacional restaurada.

## Contabilização e primeiro gargalo

Perfil balanceado preservado: 1.024 registros, 200.000 entradas, 4 MiB combinados,
4 M por operação e 64 M cumulativos. Perfil histórico preservado no caminho compatível.
Fonte/matemática, JSON individual, Tape/Fixture, referências e codecs não foram ampliados.

E.4/E.5/B são cobradas integralmente. Acrescentam-se arquivo físico acumulado,
residência atual/candidata, tráfego de leitura/escrita, codec, referências, índices,
scratch e todas as reconstruções necessárias a cada operação. Cinco cópias de índice
reservam conservadoramente as estruturas coexistentes; leituras/scratch sequenciais
reutilizam somente seus máximos, mantendo trabalho cumulativo. A contabilidade nova
não redefine nem reduz os coeficientes financeiros históricos.

| Ponto balanceado | Entradas | Bytes combinados | Trabalho individual | Trabalho acumulado |
|---|---:|---:|---:|---:|
| E.4 histórica, 32 | 28.925 | 470.628 | 140.684 | 3.086.109 |
| E.6, 32 admitida | 84.907 | 1.712.067 | 3.564.058 | 51.625.859 |
| E.6, 35 bloqueada | 90.500 | 1.919.301 | 4.000.657 | 63.262.009 |

O saldo antes da tentativa 35 era 4.738.648 de trabalho cumulativo, maior que o teto
individual de 4 M. Portanto o primeiro limitante é **trabalho por operação**, não o
teto cumulativo, bytes, RAM ou Tape. A tentativa é debitada e não troca o head.
No trabalho dessa tentativa: 3.377.139 de reconstrução e 150.345 de avanço financeiro;
codec, leituras, resolução, manutenção e escrita completam o custo. A curva monitora
uma Stop sem ativação, não 128 fills ou ordens independentes. Não se executaram 64/128
depois desse bloqueio, nem sequências maiores ou fontes ampliadas.

[Curva e inventário físico](SF_O12_8E6_GROWTH.json): o arquivo total ocupa 1.255.349
bytes em 109 arquivos, incluindo material preparado não publicado da tentativa 35.
O prefixo de 34 foi reconstruído e auditado em 3.784.070 de trabalho (cerca de 5,42 s
nesta execução), com origem/índices e estado iguais. Auditoria tem livro separado;
não apaga os 63.262.009 consumidos pela sessão operacional.

Grafo Python alcançável: **279.041 bytes** no motor transitório materializado e
**30.041 bytes** na sessão fria correspondente, diferença medida de 249.000 bytes.
Fonte/head canônicos do motor: 25.907/109.128 bytes; Current canônico: 5.629.
Essas são medidas de representação/residência por raiz, não prova de liberação
instantânea de toda RAM do processo. Excluem código e buffers nativos; o chamador
continua mantendo seus próprios inputs. WorkingSet final foi 56.311.808 bytes,
PeakWorkingSet 57.753.600 e compromisso privado 46.747.648. São amostras distintas
de entradas, bytes canônicos e arquivo; não se converte uma grandeza na outra.

Não se declara ganho de velocidade. As medições históricas têm protocolo/instante
próprios; E.6 repete o replay do prefixo para reduzir retenção entre chamadas, elevando
trabalho total e bytes combinados. Houve um ensaio de desenvolvimento e uma atualização
dirigida após tornar a reserva de índices mais conservadora; ambos pararam no mesmo
ponto, sem continuar experimento bloqueado ou buscar cotas maiores. Não se repetiu
a curva histórica E.4 ou benchmarks matemáticos de escala.

O arquivo experimental final permanece em
`artifacts/SF_O12_8E6_GROWTH_FINAL_ARCHIVE`, isolado e não versionado no Git.
O JSON da curva versiona âncora e hashes/tamanhos de todos os arquivos para verificação;
o script de medição exige diretório novo. Os testes também geram arquivos físicos
isolados em diretórios temporários. audit_archive permite auditar o arquivo local
com âncora confiada e perfil original, sem reabrir uma sessão operacional.

## Validação, limitações e encerramento

Testes direcionados durante desenvolvimento; uma consolidação final após revisão,
com os 1.884 IDs anteriores e 13 novos (1.897), 201 históricos e catálogo 53/30.
[Resultados efetivos e integridade](SF_O12_8E6_VALIDATION.json). Autorização byte-exata,
UTF-8 estrito e preservação LF dos arquivos anteriores são verificados. Somente
roadmap e tracker antigos recebem sufixos. Runtimes/testes históricos ficam intactos.

Tape/Fixture 128 e hash/JSON individual 1 MiB continuam fronteiras lógicas: dividir
bytes físicos não as remove. O arquivo total cresce e inclui snapshots cumulativos;
índices/verificação e replays não são O(delta). A redução de residência quente não
representa menor histórico ou capacidade suficiente para backtest prolongado.

Há fundamentos de segmentação e benefícios de residência, mas o bloqueio fundamental
impede considerar a infraestrutura geral concluída/homologada. Submeter E.6 parcial
à avaliação humana antes de outro desenho. [Preparação documental F](SF_O12_8E6_PREPARATION_FOR_F.md):
ledger transacional, recuperação, checkpoints semânticos, verificação incremental,
âncoras externas/rollback e retomada sem duplicação permanecem não implementados.
Sem subagentes, CAS, scheduler/cache global, GeraSet/Uni.mql5, novas finanças,
posições/risco/PnL/netting/hedging, MT5/Rico/MCP MT5, compilação MQL5, backtest nativo
ou merge. Encerrar após commit/push e Git limpo, para avaliação humana; não iniciar F.
