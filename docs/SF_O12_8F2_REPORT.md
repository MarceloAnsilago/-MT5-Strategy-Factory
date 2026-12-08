# SF-O12.8F.2 — integração física e auditoria progressiva, entrega parcial

08/12/2026, America/Sao_Paulo. Base `22a8003`, branch `sf-o12-offline`.
[Autorização integral](SF_O12_8F2_AUTHORIZATION.md) preservada byte a byte;
[aprovação parcial F.1](SF_O12_8F1_PARTIAL_APPROVAL.md) registrada com ressalvas.
Git inicial limpo, remoto igual após fetch e fsck sem erros. Somente F.2 executada.

**Parecer: entrega parcial, para avaliação humana.** A integração física/semântica
e a menor residência foram demonstradas; dez cenários pequenos têm continuidade
e auditoria progressiva equivalentes ao replay integral. O crescimento continua
limitado por registros na tentativa 67. A auditoria do prefixo 66 confirmou 54
extensões e esgotou o saldo cumulativo antes de terminar: 12 ficaram pendentes.
Não se declara auditoria integral de 66 nem conclusão integral da F.1/F.2.
Resultados válidos preservados; nenhuma correção arquitetural foi iniciada após
os bloqueios, nem F.3/G/H/O12.9.

## Implementação e contrato

Nova fachada opt-in `sf-archived-checkpoint-1`, em
`strategy_factory/archived_checkpoint_v1.py`, com perfil balanceado explícito.
Reutiliza Checkpoint/Step/Core e verificador incremental F.1, chunks/leitores E.6,
codec limitado O12.7D e as autoridades E.5/E.4/E.1/D.1/B. Não modifica ou adota
automaticamente os arquivos/runtimes históricos. B permanece a única autoridade
financeira, inclusive no replay independente do auditor.

[Contrato](SF_O12_8F2_CONTRACT.md), [arquitetura](SF_O12_8F2_ARCHITECTURE.md),
[auditoria progressiva](SF_O12_8F2_AUDIT_CONTRACT.md),
[fontes consultadas](SF_O12_8F2_CONSULTED.json).

Fonte, datasets, Steps e certificados ficam em envelopes físicos imutáveis.
Step.previous e a cadeia de certificados ligam origem e prefixo exatos. Índices
físicos guardam novas entradas por certificado; cada prefixo recomposto confere
index_root, contadores, manifestos e referências. Não são snapshots completos
repetidos. As cinco reservas históricas do índice lógico continuam cobradas.

Entre operações não há arena de payloads, índice expandido ou Model/Book retido.
Durante a chamada ainda se monta o motor completo transitório exigido pelos
validadores legados, lendo sequencialmente os Steps e liberando Cores antigos.
Não se reexecutam os comandos financeiros anteriores para continuar. Há leitura,
hashing, materialização e scans históricos crescentes; não se alega O(delta).

## Matriz de equivalência funcional

Cada cenário retoma antes de cada operação, compara resultados completos sem
custo com o produtor aprovado, conclui auditoria progressiva e a compara com
replay integral independente E.5. Estados, pools, preços, quantidades, IDs,
revisões, prioridades, ativações, fills, validade e cancelamentos são preservados.
Repetição final é idempotente, sem duplicar efeitos.

| Cenário | Identificador da evidência | Resultado delimitado |
|---|---|---|
| Duas IOC Market | two_market_IOC | Aprovado |
| Duas Limit IOC | two_limit_IOC | Aprovado |
| Market / Buy Stop | market_buy_stop | Aprovado |
| Cancelamento conjunto E.1 | E1_joint_cancel | Aprovado |
| Rejeição / nova solicitação de duas Stop Limit | E2_rejection_retry | Aprovado |
| Fill durante cancelamento | fill_during_cancel | Aprovado |
| Revisão de preço | price_revision | Aprovado |
| Revisão de quantidade | quantity_revision | Aprovado |
| Expiração por candles | candle_expiry | Aprovado |
| Substituição | replacement | Aprovado |

[Resultados completos](SF_O12_8F2_EQUIVALENCE.json),
[continuidade](SF_O12_8F2_CONTINUITY.json), [auditoria](SF_O12_8F2_AUDIT.json).
Os oráculos manuais históricos de preço/quantidade e invariantes B continuam
no conjunto preservado. O teste instrumentado de revisão observa somente o evento
novo pelo produtor e sua conferência independente, sem reaplicar eventos anteriores.

## Integridade e atomicidade

Negativos cobrem segmento ausente/adulterado, índices atuais/antigos adulterados
ou obsoletos, checkpoint/perfil/fonte/raiz incompatíveis, escopo estrangeiro,
referência inexistente, Steps omitidos/duplicados/fora de ordem, contadores
reduzidos, extensão repetida, cursor adulterado/obsoleto, falso resultado semântico,
capacidade, escrita, selagem, índice e falha antes de publicar.

Head e índice publicados permanecem anteriores em falhas; cursor de auditoria só
avança depois da comparação semântica e guardas. Tentativas, trabalho e órfãos são
cobrados. Retomada do mesmo Store preserva cursor e livros, sem resetar relógios.
[Integridade](SF_O12_8F2_INTEGRITY.json), [atomicidade](SF_O12_8F2_ATOMICITY.json).
São provas locais sequenciais; não são transação durável, recuperação abrupta ou
defesa contra adulteração coordenada/rollback sem âncora externa confiável.

## Curva única dirigida

Mesma sequência sintética Stop sem ativação das referências; admissão é operação
1 e há retomada antes de cada operação. Não foram repetidos benchmarks históricos.
[Dados completos](SF_O12_8F2_GROWTH.json) incluem custos por fase, leituras/escritas,
índices, checkpoint, RAM observada, tempo, arquivos e hashes.

| Operação | Situação | Trabalho apply | Cumulativo operacional | Registros | Entradas | Bytes combinados |
|---|---|---:|---:|---:|---:|---:|
| 32 | Admitida | 483.943 | 12.270.629 | 536 | 67.527 | 1.215.109 |
| 35 | Admitida | 509.384 | 13.910.398 | 578 | 71.292 | 1.296.994 |
| 64 | Admitida | 755.297 | 34.278.669 | 984 | 107.674 | 2.088.549 |
| 66 | Admitida | 772.258 | 35.985.169 | 1.012 | 110.183 | 2.143.139 |
| 67 | Bloqueada | 777.658 | 36.849.942 | 1.025 | 111.437 | 2.168.802 |
| 128 | Não executada | — | — | — | — | — |

O primeiro excesso F.2 dispara antes de reservar o novo certificado: 188 do motor,
700 de índice e 137 de nós/certificados já criados somam 1.025. O candidato completo
exigiria os mesmos 1.026 da F.1, não houve melhora de capacidade de registros.
Head 66 preservado. [Diagnóstico e propostas não implementadas](SF_O12_8F2_RECORD_PRESSURE.md).

Auditoria progressiva teve gênese mais 54 avanços financeiros confirmados. Cada
avanço confirmado ficou abaixo de 4M; máximo observado 679.455. O avanço 55
recebeu somente 516.125 de saldo e tentou 516.130, registrando o primeiro excesso
de cinco unidades: **64.000.005 cumulativas**, sem publicar candidato/cursor.
Último cursor válido: 54 de 66 extensões; **12 pendentes**, verified=false.
O trabalho de auditoria tentado foi 27.150.063, somado ao operacional 36.849.942.
Não se começou outro experimento nem se renovou orçamento para concluir o alvo.

O arquivo final contém 933.991 bytes, inclusive um nó selado não publicado. Grafo
Python alcançável da sessão final: **79.493 bytes**, incluindo referências finas,
cursor e telemetria. Frente aos 911.509 da F.1, redução observada de cerca de
**91,3%**; arena histórica de 828.161 da F.1 não fica residente na F.2. Não é
comparação de RSS nem promessa de residência constante. A sessão na operação 66,
antes do cursor, media 75.661 bytes. Curva mais auditoria: cerca de 83,89 s;
auditoria cerca de 27,17 s. Amostras físicas são observacionais.

## Comparação histórica e recuperação

| Versão | Referência preservada | Interpretação |
|---|---|---|
| E.4 | 128 admitidas | Motor quente, sem arquitetura física F.2 |
| E.6 | 34; tentativa 35 = 4.000.657 trabalho | Arquivo físico, replay operacional integral |
| F.1 | 35 apply = 396.385; 66 admitidas; tentativa 67 = 1.026 registros | Continuidade sem replay, arena residente |
| F.1 auditoria 66 | Bloqueada em 4.000.158 por chamada | Não terminou prefixo integral |
| F.2 | 35 apply = 509.384; 66 admitidas; tentativa 67 bloqueada | Arquivo físico e continuidade sem replay anterior |
| F.2 auditoria 66 | 54 verificadas, 12 pendentes, saldo cumulativo esgotado | Progressão efetiva, alvo integral não concluído |

A nova fachada recupera parcialmente o uso físico/semântico além da operação 35;
não altera nem reabre o experimento histórico E.6, cujo bloqueio permanece.
O apply 35 F.2 custa mais que F.1 por escrita/leitura/verificação física adicional.
Não se declara ganho de velocidade, recuperação completa E.6 ou conclusão F.1.
O limite por chamada de auditoria foi substituído por avanços verificáveis, mas
o custo cumulativo ainda impede completar o prefixo 66 neste experimento.

## Critérios fundamentais A–H

| Critério | Avaliação |
|---|---|
| A. Integração efetiva físico/semântica | Demonstrada no escopo novo opt-in |
| B. Continuidade sem replay financeiro anterior | Demonstrada |
| C. Redução mensurável de residência histórica | Demonstrada |
| D. Auditoria progressiva integral de 66 | **Bloqueada** pelo saldo cumulativo; 12 pendentes |
| E. Pressão de registros | Parcial: composição e duplicações físicas tratadas; teto 67 permanece |
| F. Dez cenários funcionais equivalentes | Demonstrados com ambos os replays |
| G. Integridade e atomicidade | Demonstradas no modelo local sequencial |
| H. Preservação histórica | Conferida na consolidação e comparação congelada |

## Limitações e encerramento

Permanecem: limite acumulado de registros; custo crescente de leitura e fonte;
montagem transitória do motor legado; auditoria dependente de saldo cumulativo;
um alvo por Store; confiança local/externa explícita; cursor volátil; ausência
de transação durável, concorrência, reabertura operacional e recuperação de
solicitações incertas. Índice expandido só existe na chamada, mas suas cinco
reservas históricas não foram reduzidas. Não homologa backtests prolongados.

Alterar unidade de registros ou substituir as cinco reservas exige contrato e
provas aprovados; nada disso foi aplicado. Não se amplia cota nem se fragmenta
experimento. [Preparação F.3 exclusivamente documental](SF_O12_8F2_PREPARATION_FOR_F3.md).

Validação final única após revisão: [registro executável](SF_O12_8F2_VALIDATION.json),
1.927 testes previstos, preservando individualmente 1.910 IDs anteriores,
201 históricos, catálogo 53/30 e runtimes aprovados. UTF-8 estrito, autorização
byte a byte, arquivos físicos ancorados e roadmap/tracker somente por apêndice
conferidos. O JSON contém o resultado efetivo, falhas/erros/skips e hashes.
Commit/push e Git limpo concluem a entrega **parcial para avaliação humana**.
