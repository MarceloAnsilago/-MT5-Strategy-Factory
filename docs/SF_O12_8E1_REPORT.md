# SF-O12.8E.1 — serialização probatória progressiva

07/12/2026, America/Sao_Paulo. Base `fd6d12a`, branch `sf-o12-offline`.
[Autorização integral](SF_O12_8E1_AUTHORIZATION.md) preservada byte a byte.
Git inicial limpo, remoto na mesma revisão e `git fsck --no-dangling` sem erro.
Consultas registradas em [hashes](SF_O12_8E1_CONSULTED.json).

## Resultado e escopo

Implementada a versão nova opt-in `sf-operational-evidence-1`, sem modificar
A/B/C/D/D.1, CAS, fórmulas ou testes anteriores. B continua como única autoridade
de transições financeiras. A E funcional permanece incompleta e não foi retomada.

O cenário histórico da E continua bloqueando, sem publicação parcial, em
1.052.835 bytes, 82.839 entradas e 171.158 unidades de trabalho. Sua sonda original
foi mantida byte a byte. Com a arquitetura nova, o mesmo conjunto sintético de
declarações B conclui admissão, ativação e cancelamentos conjuntos, sem fills ou
consumo de liquidez, em **611.954 bytes**, **84.870 entradas**, **200.046 unidades
de trabalho** na operação final. Margem de **436.622 bytes, 41,64%**, superior à
meta de 25%. Todos os estágios medidos ficam abaixo de 786.432 bytes.

| Estágio novo | Bytes combinados | Entradas | Trabalho |
|---|---:|---:|---:|
| Construção | 372.126 | 11.730 | 174.898 |
| Admissão de duas Stop Limit | 299.254 | 61.772 | 145.151 |
| Ativação sem fill | 438.210 | 33.607 | 96.402 |
| Cancelamento conjunto | 611.954 | 84.870 | 200.046 |

O ganho não é uma recuperação pontual de 4.259 bytes. O serializador de selagem
serve todo o material operacional, sem regra exclusiva para cancelar Stop Limit.
Há aumento de trabalho/entradas por verificar a nova cadeia e contabilizar fontes
e descritores. Não se alega ganho geral de tempo.

## Diagnóstico e arquitetura

O modelo anterior acumulava reservas de retenção de fontes e heads, buffers
integrais de verificação da fonte, selos dos livros B, envelopes D.1 e selos do
proprietário. Evidências reaparecem em eventos, fixtures cumulativas, deltas,
auditorias, resultados e estados. Os hashes exigiam um JSON canônico integral
adicional mesmo quando o material original já estava retido e cobrado.

A nova versão mantém integralmente essas fontes, estados, provas e referências,
inclusive a cobrança conservadora D.1 de residência velha/candidata. Substitui
os buffers integrais de selagem por fluxo JSON/SHA-256 com reserva de token e
fragmento. Trabalho e entradas são debitados integralmente, durante o percurso,
com os coeficientes anteriores. Os demais envelopes continuam cobrados por inteiro.
Não há desconto de evidências retidas, cota por segmento ou mudança do limite
para bytes comprimidos/únicos. [Contrato completo](SF_O12_8E1_CONTRACT.md).

Os segmentos lógicos referenciam os registros operacionais originais imutáveis.
Escopo, ordinal, comprimento, conteúdo e raiz anterior formam uma cadeia vinculada
ao selo versionado do proprietário. A resolução exige material histórico, fonte
e head íntegros. Não existe um arquivo probatório duplicado ou um cache global.
Descritores/manifestações são reconstruídos e cobrados; não são considerados
gratuitos. A publicação continua sendo a única troca conjunta de head/selo D.

Reutilizam-se os princípios de referências verificáveis e buffers sequenciais
G.2/G.2.1 e as fontes únicas/extensões D.1. Não se importou a persistência em disco
G.2.1 para ordens nem seu critério de cota por representação única. Os limites e
a natureza combinada da contabilização operacional permanecem os existentes.

As [medições](SF_O12_8E1_COST.json) discriminam fontes, material A, fixtures,
envelopes incrementais, auditorias, estados, índices e referências. Esses grupos
se sobrepõem: não são parcelas aditivas de uma mesma soma. As contribuições das
serializações são agrupadas por função, distinguindo budgets B e proprietário;
somá-las entre budgets não representa o pico combinado. Tráfego lógico acumulado,
reserva canônica combinada, grafo Python alcançável e pico tracemalloc são medidas
distintas. O pico inclui fixtures e instrumentação; não é RSS nem comparação de
velocidade. Não há extrapolação para milhares de estratégias.

No head novo: fonte original 26.497 bytes canônicos, material A 43.705,
head lógico 114.528, fixtures 21.057, envelopes incrementais 22.509,
auditorias 28.657 e estados 2.269, com uma referência de fonte e 18 referências
no índice de eventos. São grupos sobrepostos. A execução instrumentada inteira
trafegou 3.694.127 bytes nas 87 selagens progressivas, com scratch máximo
token+fragmento de 7.172 bytes. O grafo Python alcançável é medido separadamente
no JSON, excluindo código e buffers nativos; não deve ser somado ao orçamento
canônico ou usado como equivalência de RSS.

## Validação, equivalência e replay

17 testes dirigidos com valores manuais e casos negativos; [matriz](SF_O12_8E1_ACCEPTANCE.md).
Preservadas quantidades 0/10/0 por ordem cancelada e zero fills/pools. No diagnóstico
antigo, estados candidatos são cancelled, enquanto o head retido continua activated;
no novo, ambos são publicados cancelled conjuntamente. Sequências B posteriores
à ativação ordenam solicitação, processamento e confirmação; não há atomicidade
externa presumida ou API pública de cancelamento E.

Nos cenários D.1 admitidos, resultados completos, eventos, ativações, fills,
prioridades, políticas, tempos, preços, quantidades e consumo coincidem exatamente,
excluindo somente custo. Os IDs desses resultados são preservados. O novo selo
do proprietário é versionado e não é apresentado como igual ao selo D.1.
[Equivalência](SF_O12_8E1_EQUIVALENCE.json), [replay](SF_O12_8E1_REPLAY.json).

Replay recria fontes, livros, eventos, raízes, segmentos e resultados. Seu teto
cumulativo inclui construção, operações e montagem final dos descritores; não
há orçamento renovado por segmento. No diagnóstico de cancelamento, compara-se
o material completo de duas reconstruções, não apenas um checksum alegado.
As adulterações de escopo, raiz, ordinal, digest, auditoria e resultados são
rejeitadas. Segmentos de prefixo permanecem resolvíveis após operações posteriores.

Falhas deliberadas no manifesto candidato, na publicação e no orçamento real
preservam head/selo anteriores e suas provas. Não há publicação parcial de
eventos, fills, consumo, ativações, cancelamentos ou identidades. A representação
continua em memória, sem promessa de idempotência após reinício.

Consolidação final única em [validação](SF_O12_8E1_VALIDATION.json): 1.781 IDs
anteriores preservados, 17 novos, 201 históricos e catálogo 53/30; integridade LF
dos arquivos anteriores e UTF-8 estrito das entregas. Roadmap/rastreador recebem
somente acréscimos. O log local registra resultados efetivos, sem repetição automática.

## Crescimento e gargalos remanescentes

A [curva](SF_O12_8E1_GROWTH.json) mede sequências pequenas de monitoramento Stop
sem ativação, usando apenas transições e observações já suportadas. Cada ponto
registra trabalho individual/cumulativo, bytes, entradas, fonte única, referências,
segmentos, tamanho lógico retido, pico Python e replay. Checkpoints 1/2/4/8/16/32
distinguem executado de não executado após bloqueio. A sequência para no primeiro
bloqueio operacional ou cumulativo de replay; não reinicia para contorná-lo.

| Operações | Bytes da operação | Entradas | Trabalho cumulativo | Trabalho de replay completo |
|---:|---:|---:|---:|---:|
| 1 | 190.771 | 22.680 | 218.671 | 226.381 |
| 2 | 168.019 | 10.130 | 260.259 | 268.833 |
| 4 | 188.375 | 11.362 | 353.363 | 363.572 |
| 8 | 226.139 | 13.818 | 578.182 | 591.661 |
| 16 | 301.847 | 18.737 | 1.182.306 | 1.202.328 |
| 32 | Não executado após bloqueio | — | — | — |

Foram admitidas 24 operações. Antes da operação 25, havia 1.992.518 unidades
de trabalho acumuladas; a reserva seguinte tentou 10.019, total diagnóstico
2.002.537, e bloqueou em `combined admission work`. O head permaneceu com 24
segmentos; esse excesso tentado não foi admitido. O perfil Python cobre as
operações; os replays dos checkpoints são execuções separadas e não integram
aquele pico. O custo de construção e finalização é incluído no trabalho de replay.

A solução elimina buffers integrais nas selagens selecionadas, mas não toda
repetição estrutural. Permanecem `events.plain` integral, fixtures cumulativas,
verificação completa dos envelopes, reconstrução dos descritores e travessia
do histórico. O tráfego e o trabalho crescem; entradas ou replay podem limitar
antes dos bytes. O grafo Python original permanece retido. Não se homologa
escala ilimitada, checkpoints operacionais ou ganho geral de desempenho.

## Preparação documental para retomada E

A futura E poderá usar a mesma fonte única, segmentos por registro e manifesto
versionado para políticas, revisões e comandos. Cada delta novo deverá passar
pela autoridade B, ter identidade/causalidade próprias, evidências resolvíveis e
reserva conjunta antes da publicação. Será necessária autorização específica para
retomar validade, cancelamento público, alterações e substituição; nada disso
foi implementado para obter esta medição.

F deverá definir sua própria transação persistente e âncora de confiança, com
fonte/calendário/revisões/solicitações/fills/consumos e preservação de identidades.
Uma cadeia em RAM não autentica corretora nem impede rollback coordenado.
Não se implementou persistência, recuperação após reinício ou funcionalidades F.

Parecer: o bloqueio delimitado da E foi recuperado com margem superior à meta,
mantendo cotas e sem alterar runtimes históricos. Submeter a arquitetura e suas
limitações à avaliação humana antes de qualquer retomada funcional.

Sem subagentes, ordens reais, MT5/Rico/MCP MT5, MQL5, backtest nativo, merge,
CAS, posições, risco, scheduler ou cache global. F–H/O12.9 não iniciadas.
