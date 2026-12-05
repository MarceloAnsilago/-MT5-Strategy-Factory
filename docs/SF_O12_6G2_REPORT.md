# SF-O12.6G.2 — Relatório técnico experimental

Entrega offline de 05/12/2026, base `1cfe86b`, branch `sf-o12-offline`.
Autorização integral em [SF_O12_6G2_AUTHORIZATION.md](SF_O12_6G2_AUTHORIZATION.md).
Contrato/API/limites em [SF_O12_6G2_ARCHITECTURE.md](SF_O12_6G2_ARCHITECTURE.md).
Matriz de 28 casos e medições em [SF_O12_6G2_COST.json](SF_O12_6G2_COST.json).
IDs, hashes e resultado consolidado em [SF_O12_6G2_VALIDATION.json](SF_O12_6G2_VALIDATION.json).

## Resultado e diagnóstico

Foi implementado `sf-evidence-segments-1`, opt-in, com registros tipados imutáveis,
identidades Merkle, dicionários de metadados compartilhados, referências resolvíveis,
segmentos limitados e transação com manifesto confirmado por último. O caminho
integrado compõe a G.1 sem editar suas fontes. A API isolada também arquiva resultados
do integral. Nenhum dado de auditoria necessário é descartado, e não há dependência
dos runtimes anteriores nesse arquivo experimental.

O diagnóstico encontrou repetição de nomes de campos, fórmulas, calendário, decisão,
identidades de consulta, hashes de prefixo e listas de observações entre provas.
Aliases e consumidores históricos já estavam tratados conservadoramente pela G.1.
Provas distintas frequentemente não são duplicadas por inteiro: compartilham folhas,
esquemas e subestruturas. O JSON registra tanto provas declaradas/únicas quanto registros
internos declarados/únicos; essas contagens não são intercambiáveis.

São indispensáveis à auditoria os valores tipados, origem/revisão, calendário,
disponibilidade, dependências, payloads completos e vínculo com o dataset. A G.2
compartilha a representação desses elementos, sem substituí-los por hashes isolados.
As referências locais entre segmentos são verificadas e reconstruídas em ordem.
O memo AST, caches do contexto e grande parte das provas de fontes/buffers continuam
quentes durante a avaliação; o arquivo compacto só é confirmado ao final.

## Equivalência e integridade

Os 28 casos da F coincidiram com integral e G.1 em status, tipo, valor textual e 14
grupos completos de evidência, com reconstrução, verificação e replay G.2. Incluem
volume/OBV composto, médias, ADX independente, indicadores seletivos, estruturas,
interações, multitimeframe, seleção e temporais compostos. Há testes adicionais de
lacunas/warmup e arquivamento isolado do resultado integral. Nenhuma fórmula ou
contexto Decimal foi alterado. O executor novo difere da G.1 no orçamento/organização
de provas e no empacotamento, mantendo a sequência matemática dos kernels.

Os testes negativos cobrem adulteração, referências inexistentes, futuras e
circulares, segmentos ausentes/incompletos, dependências transfronteiras, duplicação,
escopo/raiz incompatíveis, revisão de dataset, origem/fórmula/disponibilidade distintas,
limites cumulativos, interrupção de gravação, recuperação confirmada e falha de leitura.
Uma transação incompleta é rejeitada; não há resultado parcialmente resolvido silencioso.

Um teste com identidade de prova recalculada mostrou que o verificador legado não
rejeitava por si só a alteração do instante de decisão de uma prova de sequência.
A G.2 acrescenta vínculos explícitos de decisão/calendário com o escopo e limites
temporais para decisão, disponibilidade, âncora, confirmação e observação. Também
exige disponibilidade não posterior à âncora. Os verificadores históricos ficaram
inalterados. O teste negativo usa hash recalculado para distinguir erro causal de
simples corrupção do hash. Isso não representa alteração da matemática dos runtimes.

IDs da DAG nova são próprios da G.2. O conteúdo reconstruído conserva os hashes
legados e as identidades de eventos. A matriz compara semântica e payloads, sem
declarar que raiz Merkle e hash de JSON são a mesma identidade.

## Medições controladas

Uma amostra por braço, com dataset pronto e tracemalloc ligado na avaliação. O JSON
discrimina identificação, canonicalização, bytes expandidos de hash, resolução,
verificação, replay, trabalho, armazenamento, memória Python atual/pico e RSS amostrado.
As amostras do integral/G.1 foram preservadas ao atualizar somente o braço G.2 após
reforços de contabilização e verificação. Não há inferência estatística de velocidade.

| Cenário | Snapshot expandido → arquivo G.2, bytes | Grafo Python retido G.1 → G.2, bytes |
|---|---:|---:|
| SMA / 600 | 203.307 → 195.052 | 370.909 → 5.595 |
| Ichimoku / 600 | 1.002.407 → 516.168 | 1.129.655 → 8.777 |
| Temporal alimentando SMA / 600 | 1.069.721 → 529.079 | 1.368.540 → 6.179 |
| Seleção / 600 | 7.064 → 8.734 | 21.563 → 5.990 |
| SMA / 2.000 | 675.452 → 643.466 | 1.221.077 → 5.515 |
| Bollinger seletivo / 2.000 | 677.162 → 648.983 | 1.223.967 → 6.169 |

O arquivo de Ichimoku/600 reduziu aproximadamente 48,5% dos bytes expandidos; o
consumidor temporal/600 reduziu aproximadamente 50,5%. A referência quente retornada
fica pequena porque os registros passam a arquivos, não porque a auditoria desaparece.
O tamanho do grafo Python soma objetos alcançáveis pelo resultado, com compartilhamento
contado uma vez. É uma medida parcial de objetos CPython, anterior à verificação;
não equivale ao heap total, RSS ou memória total de processo. Objetos temporários e
ciclos do avaliador podem permanecer até a coleta de lixo, e a resolução reconstrói
objetos temporariamente. Nenhuma redução imediata do RSS é prometida.

O custo temporário aumentou: Ichimoku/600 teve pico Python rastreado de 3.392.784
bytes na G.1 para 5.846.364 na G.2; o consumidor temporal/600 passou de 2.893.861
para 5.508.809. Tempos de avaliação foram aproximadamente 2,76 → 5,14 segundos
e 2,35 → 7,41 segundos, respectivamente, com tracing. Há custo real de identificação,
reconstrução e índices; a G.2 não é uma otimização uniforme de pico ou velocidade.

No perfil sintético com repetição, 42.601 bytes viraram 1.832 bytes. No perfil sem
redundância, 40.201 bytes viraram 46.575 bytes, uma sobrecarga observada de cerca de
16%. Esses perfis são diagnósticos de representação, não capacidade de candles.
Não se extrapolou para 100.000 observações. 10.000 não foi tentado porque os cenários
prioritários em 5.000 não demonstraram admissão sob as cotas originais.

## Bloqueio A e limites restantes

Foi reproduzida a referência histórica A/2.000 pela fachada congelada: 1.211 provas,
consulta 1.212 bloqueada, 1.047.916 bytes canônicos, zero passes de kernel. Na composição
experimental migrada para v8, a G.2 produziu as 2.000 provas temporais usando 868.822
bytes de representação canônica cumulativa, dentro de 1 MiB. Não houve nova cota por
consulta, indicador ou segmento. Foram expostos 1.730.552 bytes de hash legado
expandido e 20.112.121 bytes de identificação Merkle; repetição ainda custa trabalho.

A execução então bloqueou antes do kernel SMA com tentativa de 102.989 entradas,
incluindo scratch de 14.005 e arena de 42.945 entradas modeladas. Portanto foi removida
a primeira barreira de canonicalização, mas o cenário não concluiu. Não há resultado
final nem alegação de equivalência ponta a ponta em A/2.000. As provas compactas,
índices, contexto, memo e vetores ainda excedem o teto combinado. Tampouco se afirma
que o empacotamento integral desse cenário caberia no armazenamento de 1 MiB.

Ichimoku/2.000, admitido pela G.1, bloqueou na G.2 durante o empacotamento conservador
da arena. Esse é um custo adicional da opção experimental e motivo para preservar
o rollback. SMA e Bollinger/2.000 concluíram com equivalência comparável. Em 5.000,
SMA, Ichimoku e consumidor temporal continuaram bloqueados por memória; detalhes
numéricos e fases estão no JSON. Não foram ampliadas cotas, reduzido scratch aprovado,
truncadas séries ou descartadas provas para obter admissão.

Não foi demonstrada dependência necessária da G.3 para esses bloqueios. Índices,
metadados e memo ainda podem exigir uma evolução de organização/retenção, sem alterar
indicadores. Processamento incremental só poderá ser avaliado sob autorização própria,
com equivalência matemática por fórmula; não é pressuposto como solução automática.

## Documentos, preservação e reprodução

A corrupção documental da G.1 foi confirmada, inclusive no original UTF-8 válido.
A [errata UTF-8](SF_O12_6G1_ERRATA_UTF8.md) preserva os originais e fornece leitura
corrigida dos fatos. A validação nova confere palavras acentuadas e caracteres
esperados, além da decodificação, e registra hashes dos originais preservados.

Criados quatro módulos de runtime: `evidence_segments_v1.py`, `evidence_runtime_v1.py`,
`evidence_executor_v1.py`, `evidence_v1.py`; três utilitários de teste/medição/validação;
autorização G.2, errata G.1, arquitetura, este relatório, custo/matriz e validação G.2.
Modificados somente `.gitignore` e roadmap, aditivamente. Catálogo 53/30, 201 históricos,
runtime integral, G.1, kernels, fontes de evidências anteriores, CAS, GeraSet e Uni.mql5
permanecem preservados. O validador fixa todos os IDs anteriores e novos e seus hashes.

Comandos: `python -m unittest discover -s tests -p test_evidence_segments.py -q`,
`python tests/measure_evidence_segments.py`, `python tests/validate_evidence_segments.py`.
O modo `--refresh-g2` reutiliza amostras imutáveis dos braços de referência e atualiza
somente a G.2 após mudanças relevantes; não continua uma avaliação bloqueada nem abre
orçamentos adicionais. A rodada consolidada final está no JSON de validação.

Um exemplo completo do caso 19 foi preservado fora do CAS em
`artifacts/SF_O12_6G2_EXAMPLE_019`, com raiz/manifesto vinculados no recibo de entrega.
Os benchmarks usam diretórios temporários e testam replay antes de removê-los.
O recibo pós-publicação `artifacts/SF_O12_6G2_DELIVERY.json` informa commit, remoto,
Git limpo e a raiz do exemplo, sem inserir hash circular no próprio commit.

## Recomendação de continuidade

Submeter a G.2 como arquitetura experimental com ganhos de representação e retenção
final e com sobrecarga de pico/tempo explicitamente demonstrada. Não homologar escala
geral nem substituir a G.1 por padrão. Antes de ampliar escopo ou iniciar G.3, avaliar
os limites dos índices, da retenção de memo e do empacotamento, escolhendo se uma nova
autorização deve aprofundar a organização de evidências. As interfaces de checkpoints,
compartilhamento futuro e validação progressiva estão documentadas, sem implementação.

G.3, G.4 e O12.7 não iniciadas. Zero subagentes, MT5/Rico, MCPs MT5, compilação MQL5,
backtests, merge, estado operacional, cache global ou alteração do CAS existente.
Encerrar após commit/push e confirmação de Git limpo, para avaliação humana.
