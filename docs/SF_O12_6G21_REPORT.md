# SF-O12.6G.2.1 — Relatório técnico

Entrega experimental offline de 05/12/2026, base `e6524e4`, branch `sf-o12-offline`.
Autorização integral: [SF_O12_6G21_AUTHORIZATION.md](SF_O12_6G21_AUTHORIZATION.md).
Contrato/API: [SF_O12_6G21_ARCHITECTURE.md](SF_O12_6G21_ARCHITECTURE.md).
Matriz e medições: [SF_O12_6G21_COST.json](SF_O12_6G21_COST.json).
IDs, hashes e resultados da rodada consolidada:
[SF_O12_6G21_VALIDATION.json](SF_O12_6G21_VALIDATION.json).

## Resultado e critérios prioritários

Foi implementada a opção `sf-evidence-stream-1`, com produção progressiva, confirmação
de segmentos, liberação de payloads, reutilização de identificações, índices compactos,
buffers limitados e resolução sob demanda. Foram mantidos o integral, a G.1 e a G.2
como referências independentes. Nenhum indicador passou a processamento incremental.

| Critério | Evidência obtida |
|---|---|
| A — Ichimoku/2.000 | Disponível, comparação exata com G.1 e replay; pico modelado 99.883, scratch máximo 27.986, arquivo 721.840 bytes |
| B — A/2.000 | Disponível, 2.000 provas, oráculo matemático independente do caminho temporal e replay; pico modelado 64.308, arquivo 793.515 bytes |
| C — Pico temporário/600 | Redução Python rastreada de 23,4%, 46,9% e 51,3% nos três perfis medidos, frente à G.2 |
| D — Identificação redundante | Redução de bytes Merkle de 51,5%, 61,9% e 78,8%; trabalho total não melhora uniformemente |
| E — Compactação/integridade | Arquivos menores nos casos comparáveis; limites cumulativos e falhas negativas preservados |
| F — 28 casos integrados | Igualdade exata de status, tipo, valor textual e 14 grupos de evidências contra integral, G.1 e G.2 |
| G — Regressões | Todos os 1.193 IDs anteriores incluídos junto aos 62 casos novos na rodada consolidada |

Esses resultados são evidência para avaliação humana, não homologação de produção.
Em A/2.000, integral, G.1 e G.2 bloqueiam; não há comparação final inexistente com
essas referências. O oráculo usa os fechamentos M5 do dataset, diferenças consecutivas
e o kernel SMA congelado na mesma ordem, além do replay completo da opção nova.
Ichimoku/2.000 é comparável com G.1; integral e G.2 continuam bloqueados nos seus
caminhos preservados. False disponível é um resultado legítimo, distinto de Missing.

## Diagnóstico e intervenção localizada

A G.2 conservava simultaneamente provas expandidas, linhas compactas na RAM e índices
Python por digest. Identificava criptograficamente cada visita antes de detectar
duplicação. Ao empacotar, somava a arena ao pico temporário de uma fase anterior.
O código e as medições confirmam essas causas; não são hipóteses de ganho futuro.

A nova opção sela/verifica segmentos durante a produção e libera seus payloads
da RAM, mantendo os bytes nos totais canônicos e de armazenamento. Provas de fonte
e de buffer são guardadas por referência, com a mesma chave e ordem. Provas temporais
compactas são referenciadas diretamente no resultado. Metadados tipados usam esquemas
compartilhados; hashes textuais e prefixos ISO têm representação exata mais compacta.

O índice usa ordinais em tabela fixa e blocos numéricos, sem duplicar chaves digest
e inteiros Python por registro. A contabilização reserva as alocações observáveis
por `sys.getsizeof`, caches limitados e staging, preservando a unidade de 512 bytes
estimados e a cota de 100.000. Isso decorre da troca física de estruturas, não de
um desconto fictício. Índices observados em 2.000 ocuparam 1.375.760 bytes em Ichimoku
e 1.653.864 em A; os demais componentes matemáticos do modelo não foram reduzidos.

Uma referência fraca do spool e a remoção dos callbacks e da referência recursiva
AST ao fim do executor encerram a vida do produtor sem aguardar coleta de lixo.
Há um teste específico dessa propriedade. O memo AST permanece conservadoramente
retido durante o cálculo: não foi implementada eviction genérica por falta de
necessidade neste escopo e devido às dependências históricas de acesso aleatório.

O replay verifica semanticamente original e repetição. Em seguida, compara subraízes
tipadas desses mesmos conteúdos, evitando reconstruí-los novamente. Isso resolveu
um excesso de trabalho de resolução detectado na implementação inicial, sem elevar
o limite. Não se usa apenas hash para substituir verificação ou conteúdo resolvível.

## Medições quantitativas

Uma amostra final por braço pertinente, nos mesmos datasets sintéticos de 600 e
2.000 observações e sob as mesmas cotas. As referências concluídas foram preservadas
ao atualizar apenas o braço novo após correções de ciclo de vida/replay. O script
registra essa distinção. Não se repetiram indiscriminadamente benchmarks históricos.

| Perfil / 600 | Pico Python G.2 → G.2.1, bytes | Arquivo G.2 → G.2.1, bytes | Bytes Merkle G.2 → G.2.1 |
|---|---:|---:|---:|
| SMA | 2.380.039 → 1.823.549 | 195.051 → 75.663 | 1.084.255 → 525.759 |
| Ichimoku | 5.844.480 → 3.106.168 | 516.166 → 220.967 | 5.751.977 → 2.189.193 |
| Temporal alimentando SMA | 5.508.136 → 2.683.075 | 529.078 → 239.203 | 12.077.099 → 2.564.202 |

Trabalho total em 600: SMA 49.158 → 51.167, Ichimoku 397.664 → 357.531 e consumidor
temporal 400.914 → 234.898. Assim, reduzir identificação não garante reduzir todo o
trabalho: há I/O e confirmação de armazenamento. A compactação foi preservada e
ampliada nesses perfis, sem descartar campos ou provas necessários.

| Perfil / 2.000 — opção nova | Pico modelado | Pico Python rastreado, bytes | Canônico acumulado / arquivo, bytes | Trabalho total |
|---|---:|---:|---:|---:|
| SMA | 50.527 | 4.857.244 | 233.088 / 233.674 | 167.511 |
| Ichimoku | 99.883 | 8.557.948 | 720.712 / 721.840 | 1.198.223 |
| Temporal alimentando SMA | 64.308 | 7.327.434 | 800.236 / 793.515 | 801.805 |

Em ambos os cenários prioritários, cinco segmentos já estavam selados antes do
empacotamento final. Foram produzidos 24.514 registros únicos em Ichimoku/2.000 e
30.566 em A/2.000, ainda sob o teto de 32.768. A margem de Ichimoku no modelo é estreita:
117 entradas. Outra composição, dataset ou calendário pode bloquear legitimamente.

A G.2 parava A/2.000 após produzir as 2.000 provas, em 102.989 entradas modeladas,
arena de 42.945 e scratch de 14.005. A nova opção conclui mantendo esse scratch.
Os 20.112.121 bytes Merkle da G.2 eram uma medição parcial de execução bloqueada;
os 8.476.102 da opção nova incluem sua execução completa. A comparação funcional
nesse tamanho é apenas com o oráculo e o replay, sem inventar equivalência integral.

Tempo com tracemalloc em 600, G.2 → nova opção: SMA 1,98 → 2,22 s, Ichimoku
5,20 → 5,66 s e consumidor temporal 7,47 → 7,37 s. Não há ganho uniforme de velocidade
nem base estatística para afirmar aceleração. A resolução completa de provas ficou
mais cara por depender de leituras autenticadas localizadas: em 600, aproximadamente
0,03 → 0,18 s em SMA, 0,09 → 0,79 s em Ichimoku e 0,10 → 0,70 s no consumidor temporal.
Verificação/replay também ficaram mais caros; todos os tempos estão discriminados
no JSON. Esse é um trade-off observado de RAM por armazenamento e reconstrução.

Em 2.000, a opção nova levou aproximadamente 18,40 s para avaliar Ichimoku e 25,14 s
para avaliar A, com tracing; replay levou 8,69 s e 21,19 s sem tracing nessa fase.
Não comparar tempos de fases com e sem instrumentação como se fossem equivalentes.
Não foram estabelecidas metas artificiais de velocidade.

O grafo de objetos Python retido no retorno é parcial e não equivale à memória do
processo. O JSON mede separadamente esse grafo antes da verificação, tracemalloc
atual/pico durante a avaliação, RSS amostrado antes/depois das fases e entradas
modeladas. O tamanho da arena no disco não é retirado do custo cumulativo porque
saiu da RAM. Diagnósticos de serialização JSON para comparação ficam fora do tracing
e do tempo de avaliação. Tempos de resolução completa percorrem todas as provas;
também é informado o tempo de resolução inicial dos metadados.

## Segurança e limitações restantes

Testes cobrem interrupção antes da confirmação de segmento/manifesto, adulteração
após selagem ou durante resolução, referências ausentes/futuras/circulares, segmentos
incompletos, duplicação, namespaces incompatíveis, revisão, orçamento, publicação
imutável e recuperação confirmada. Um resultado incompleto não recebe manifesto
válido. Handles de leitura são fechados ao terminar cada objeto, inclusive em erro.
O limite de trabalho é conferido após a última folha, além das verificações durante
o percurso. Os tipos e hashes legados reconstruídos permanecem verificáveis.

Não se tentou 5.000. Há um limite inferior suficiente para negar admissibilidade
do SMA em lote: pelo menos 60.002 entradas de tempos/hashes/slots/fechamentos,
10.000 células simultâneas e 35.028 de scratch = 105.030, ignorando bar cache,
memo, provas e índices. Esse cálculo é estático, não benchmark executado. Não se
realizaram ensaios de 10.000/100.000 nem se iniciou a homologação progressiva G.4.

Esses limites do cálculo integral em tamanhos maiores pertencem à futura avaliação
matemática da G.3 e à validação de capacidade G.4; não demonstram um impedimento
estrutural que exija outra infraestrutura agora. Não se afirma que G.3 sozinha
resolverá todos os limites de evidências/armazenamento. O contraexemplo SMA anterior
continua exigindo prova de ordem Decimal antes de qualquer recorrência nova.

## Testes, arquivos e entrega

Foram incluídos 62 testes novos: 28 comparações integradas com replay, 27 testes
de integridade/limites/representação, cinco de segurança/ciclo de vida do runtime
e dois prioritários em 2.000. Todos os 1.193 IDs anteriores são preservados na rodada
consolidada final, com resultado efetivo no JSON de validação. O teste de A usa
oráculo de kernel congelado; o de Ichimoku compara todos os grupos com G.1.

Arquivos criados: três módulos (`evidence_stream_store.py`, `evidence_stream_executor.py`,
`evidence_stream.py`), três utilitários (`test_evidence_stream.py`,
`measure_evidence_stream.py`, `validate_evidence_stream.py`) e cinco documentos/evidências
G.2.1 (autorização, arquitetura, relatório, custo/matriz, validação). Modificados somente
`.gitignore` e roadmap, ambos aditivamente. Os 201 históricos, catálogo 53/30, fontes
do integral/G.1/G.2, evidências anteriores, CAS, GeraSet e Uni.mql5 permanecem preservados.
Os novos documentos são validados por decodificação UTF-8 e palavras acentuadas esperadas.

Reprodução: testes direcionados com `python -m unittest discover -s tests -p
test_evidence_stream.py -q`; medições com `python tests/measure_evidence_stream.py`;
uma rodada consolidada final com `python tests/validate_evidence_stream.py`.
O modo `--refresh-new` atualiza só o braço novo e completa referências que faltarem,
sem usar uma nova cota para continuar uma execução bloqueada.

Um exemplo completo de A/2.000 é preservado fora do CAS em
`artifacts/SF_O12_6G21_EXAMPLE_A2000`, com escopo/raiz/manifesto vinculados no recibo.
O recibo posterior `artifacts/SF_O12_6G21_DELIVERY.json` confirma commit, remoto e
Git limpo. Não há hash circular do próprio commit nos documentos versionados.

## Recomendação fundamentada

**Opção 1 — avançar para G.3**, após avaliação humana desta entrega e autorização
própria. Foram removidos os bloqueios prioritários em 2.000 sem alterar fórmulas,
precisão ou cotas, com redução real do pico/identificação e equivalência comparável.
Permanecem custos maiores de resolução, margens estreitas e limites para tamanhos
maiores, a serem considerados na G.3 e homologados progressivamente na G.4. Não há
impedimento estrutural demonstrado que justifique solicitar intervenção adicional
neste momento. Não se recomenda otimização ilimitada desta camada antes de continuar.

G.3, G.4 e O12.7 não iniciadas. Zero subagentes, MT5/Rico, MCPs MT5, compilação nativa,
backtests, merge, mudança de fórmulas, truncamento, estado operacional ou cache global.
Encerrar após commit/push e Git limpo, para avaliação humana.
