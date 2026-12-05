# SF-O12.6G.3 — relatório técnico

Implementação experimental offline sobre `6e76f21`, branch `sf-o12-offline`.
Autorização integral preservada em [SF_O12_6G3_AUTHORIZATION.md](SF_O12_6G3_AUTHORIZATION.md).
A entrega reduz scratch matemático e acrescenta checkpoints auditáveis. Não
constitui homologação universal dos indicadores ou de escala de produção.

## Resultado e classificação

O caminho opt-in novo processa SMA, EMA, SMMA, SUM, CUMSUM e SF_SIGNED_VOLUME
com estados limitados; SF_DONCHIAN e SF_PRICE_MIDPOINT são processados por linha.
Os algoritmos selecionados preservam ordem, precisão e representação Decimal.
A SMA continua somando cronologicamente a janela, inclusive no contraexemplo F.
O ATR legado permanece integral, com seu contrato float/Wilder original.

O [inventário](SF_O12_6G3_INVENTORY.json) classifica todos os 83 componentes,
com seeds, histórico mínimo, precisão, dependências e memória local. Receitas
parciais indicam dependências potencialmente selecionadas, conforme parâmetros
e demanda; não significam homologação individual de cada receita. DEMA/TEMA
usam EMA nas cadeias, OBV usa signed-volume/CUMSUM, Donchian/Ichimoku usam kernels
pointwise novos com extremos congelados. RSI, ADX legado, ATR e demais kernels
não selecionados mantêm fallback explícito e custos integrais.

Highest/Lowest e quatro operadores booleanos possuem estados autônomos exatos
testados. Seus despachos no grafo continuam congelados. Não se afirma conversão
dos 53 indicadores públicos nem do grafo inteiro para execução incremental.

## Evidência, retomada e integridade

O contrato vincula versão/fórmula, instrumento, timeframe, dataset/revisão,
calendário, proveniência, contexto Decimal, seed, warmup, origem, dependências,
última observação, janela e acumuladores. A restauração reexecuta o prefixo
completo autenticado e compara o estado inteiro; não confia em hashes isolados.
O custo dessa auditoria é linear no prefixo. A continuação matemática após
auditoria usa os estados limitados, sem reseed ou preenchimento de lacunas.

As páginas de inputs são resolvíveis no armazenamento progressivo G.2.1.
`verify` valida bundle e consistência dos checkpoints; `replay` recalcula também
a derivação dos inputs a partir do dataset. A arquitetura e limites exatos estão
em [SF_O12_6G3_ARCHITECTURE.md](SF_O12_6G3_ARCHITECTURE.md).

Os testes cobrem posições antes/durante/depois do seed, retomada de cauda,
extensão válida, prefixo alterado, estado adulterado com hash recalculado,
incompatibilidades, duplicação, reordenação, disponibilidade futura, lacuna
esperada, sessões e histórico insuficiente. Os testes históricos mantêm a
cobertura de feriados, calendários, causalidade, publicação e corrupção dos
segmentos que esta versão reutiliza sem alteração.

## Medições e seus limites

O [arquivo de custos](SF_O12_6G3_COST.json) registra amostras controladas de
600 e 2.000 observações, uma sonda SMA de 5.000, matriz exata dos 28 casos e
ensaios matemáticos isolados. Inclui tempo de avaliação/atualização/verificação/
replay, pico Python, RSS amostrado, scratch, vetores, estados, checkpoints,
provas, armazenamento e trabalho. RSS amostrado não é pico RSS; uma amostra
por braço não sustenta alegações estatísticas de velocidade.

| Cenário | Pico modelado G.2.1 → G.3 | Scratch G.2.1 → G.3 |
|---|---:|---:|
| SMA/600 | 16.316 → 12.460 | 4.228 → 78 |
| EMA/600 | 16.316 → 12.460 | 4.228 → 78 |
| DEMA/600 | 16.582 → 17.215 | 4.228 → 78 |
| Delta→SMA/600 | 20.451 → 16.602 | 4.205 → 70 |
| OBV→EMA/600 | 18.773 → 13.140 | 6.000 → 70 |
| SMA/2.000 | 50.527 → 37.242 | 14.028 → 78 |
| EMA/2.000 | 50.527 → 37.242 | 14.028 → 78 |
| Delta→SMA/2.000 | 64.308 → 51.030 | 14.005 → 70 |

SMA/2.000: avaliação rastreada 8,120 s, pico Python 3.940.902 bytes,
verificação 0,770 s e replay 2,381 s; checkpoint 1.181 bytes mais 82.125 bytes
de inputs canônicos. Delta→SMA/2.000: 26,031 s, pico Python 7.860.777 bytes,
verificação 9,083 s e replay 21,720 s. A auditoria completa de seus checkpoints
consome 1.837.746 unidades. A referência integral desse último cenário permanece
bloqueada; a comparação exata dos 14 campos foi realizada com G.2.1 em uma
operação de leitura independente, também limitada.

O ganho é de scratch/temporários matemáticos; os históricos finais necessários
continuam retidos. Checkpoints e feeds aumentam o custo total de persistência e
auditoria: DEMA/600 tem pico total maior apesar do scratch menor. As amostras
G.3 também têm avaliação mais lenta que G.2.1 nesses cenários. Não se atribui
ganho geral de velocidade à entrega. Os ensaios math-only comparam vetor completo
com estado que retém apenas a última saída e excluem dataset/calendário/evidência;
seus ganhos não representam capacidade do runtime completo.

Referências integrais e G.2.1 são executadas com as mesmas fixtures nesta rodada.
G.1/G.2 permanecem preservadas e cobertas pelos testes; suas medições anteriores
constam dos relatórios congelados. Não se misturam seus tempos históricos com
as amostras atuais como se fossem um ensaio simultâneo. Quando uma referência
é bloqueada, o arquivo registra o bloqueio e não inventa equivalência observada.

## Escala e próximos limites

A sonda SMA/5.000 foi justificada pela substituição do scratch de 35.028 por 78
e estimativa conservadora inferior a 94.000 entradas incluindo contexto, vetores,
memo, provas, índice e metadados. O teste real foi admitido pelas mesmas guardas,
com pico modelado 90.330, e passou verificação. A observação não autoriza
extrapolação para outros grafos. Não houve sonda de 10.000: somente o limite
inferior de dados/horários/hashes do fixture M1 já alcança 100.000 entradas.

Na amostra SMA/5.000, a avaliação rastreada levou 20,290 s, com pico Python
10.911.225 bytes e armazenamento total 837.378 bytes. Verificação e replay
levaram 2,077 s e 6,326 s. O kernel congelado foi usado como oráculo matemático
independente para todas as saídas da sonda; não se declara execução bem-sucedida
do runtime integral completo em 5.000. O bundle e replay exemplares estão fora
do CAS, em `artifacts/SF_O12_6G3_EXAMPLE_SMA5000*`.

A coleta foi retomada após uma leitura redundante para estatísticas atingir a
cota do leitor. Avaliação, verificação e replay já haviam concluído; a coleta
agora usa contagens e tamanhos nativos sem repetir integralmente as provas.
Os braços concluídos foram preservados e somente os faltantes medidos. Essa
limitação e campos não medidos constam explicitamente do arquivo de custos.

Permanecem limites de retenção histórica e calendário O(n), feeds de checkpoint
O(n), evidência cumulativa de 1 MiB e trabalho de auditoria/replay. A/2.000 já
opera perto da cota de trabalho de verificação; reutilizar o leitor autenticado
evita contagem/leitura duplicada, sem retirar a verificação de qualquer prova.
Não há redução de histórico, aumento de cotas ou liberação prematura de dados.

Recomenda-se considerar G.4 direcionada após avaliação humana e autorização
própria, começando por margens de armazenamento/trabalho, custos de checkpoints
em cadeias, medições repetidas e fallback. Scheduler entre avaliações e novos
kernels precisam de escopo e prova específicos. G.4 e O12.7 não foram iniciadas.

## Fechamento

A rodada consolidada e os hashes finais constam de
[SF_O12_6G3_VALIDATION.json](SF_O12_6G3_VALIDATION.json). A validação exige os
1.255 IDs anteriores, todos os testes novos, 201 arquivos históricos intactos,
catálogo 53/30, fontes F/G.1/G.2/G.2.1 congeladas, UTF-8 efetivo e alterações
aditivas apenas em gitignore/roadmap entre arquivos existentes.
O recibo local de entrega registra commit, push, igualdade com o remoto e Git
limpo. Encerramento para avaliação humana, sem avanço automático.

## Retomada após limite de utilização — 05/12/2026

A inspeção encontrou 14 arquivos já preparados no índice sobre `6e76f21`, sem
alterações adicionais fora do índice. Implementação, arquitetura, autorização,
inventário dos 83 componentes, matriz dos 28 casos e medições estavam concluídos.
O log direcionado registra 73 testes aprovados em 9,339 s. O arquivo de custos
estava completo, incluindo a comparação adicional A/2.000 e o oráculo SMA/5.000;
os bundles exemplares e seus logs locais foram preservados.

A rodada consolidada anterior foi iniciada, mas seu log não contém resultado
terminal e não havia `SF_O12_6G3_VALIDATION.json` nem processo Python ativo.
Permaneciam pendentes a conclusão dessa rodada, o registro final de integridade,
commit, push e confirmação de sincronização/Git limpo. Executou-se o validador
consolidado para concluir essa pendência; benchmarks e a rodada direcionada não
foram executados separadamente outra vez. O JSON de validação registra o resultado
efetivo desta retomada. Nenhuma implementação foi reiniciada ou descartada.

A aprovação técnica é experimental e restrita aos critérios e limites descritos
neste relatório. A avaliação humana permanece pendente. G.4 e O12.7 não iniciadas.
