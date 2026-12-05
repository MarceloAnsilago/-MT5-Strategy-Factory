# Errata documental da SF-O12.6G.1 — 05/12/2026

Foram confirmados caracteres perdidos nos arquivos originais
`SF_O12_6G1_REPORT.md` e `SF_O12_6G1_ARCHITECTURE.md`, assim como no acréscimo G.1
do roadmap. Os arquivos são decodificáveis como UTF-8, mas contêm o caractere ASCII
`?` no lugar de letras acentuadas e símbolos. Validar apenas a decodificação ou a
ausência de U+FFFD não detecta essa perda. A escrita pela passagem de texto Unicode
em uma entrada padrão do PowerShell é compatível com o defeito observado; essa é
uma inferência sobre a causa, não uma recuperação dos caracteres originais.

Os documentos originais e suas evidências foram preservados sem alteração. Esta
errata apresenta uma leitura corrigida dos fatos técnicos, reconciliada com os
JSONs e fontes da entrega `1cfe86b`. Não substitui hashes nem reescreve a entrega.

## Leitura corrigida dos resultados

A G.1 criou a opção experimental offline `sf-retention-1`, isolada do runtime
integral v8. A implementação mantém fórmulas, precisão Decimal, ordem matemática,
seeds, warmup, disponibilidade, causalidade e políticas de lacunas. O integral
continua disponível como referência e mecanismo de rollback.

O plano identifica consumidores e última leitura por identidade de nó. Reserva
vetores antes de sua alocação e libera intermediários após o último consumidor.
Referências históricas da expressão raiz e das expressões de fontes permanecem
fixadas até o fim. Todos os buffers de um proprietário são liberados juntos;
não há liberação individual por slot ou buffer. Aliases conservam seus próprios
dicionários, e identidades iguais unem seus consumidores.

Provas, hashes de fontes, calendários, dados resolvíveis, memo AST e caches do
contexto permanecem retidos. A política não elimina toda duplicação nem implementa
processamento incremental. O replay exige o dataset completo, sem substituí-lo
por um hash isolado. Os campos probatórios mantêm o formato aprovado da v8; a
política nova é identificada explicitamente nos metadados de retenção.

| Cenário | Pico modelado integral → G.1 | Células finais integral → G.1 |
|---|---:|---:|
| DEMA / 600 | 15.629 → 14.474 | 2.400 → 1.800 |
| Ichimoku / 600 | 32.986 → 28.960 | 8.400 → 2.400 |
| ADX independente / 600 | 21.487 → 17.988 | 6.000 → 600 |
| Supertrend / 600 | 27.373 → 25.653 | 4.200 → 600 |
| SMA / 2.000 | 48.031 → 48.052 | 4.000 → 2.000 |
| Bollinger seletivo / 2.000 | 71.919 → 65.982 | 14.000 → 4.000 |
| Ichimoku / 2.000 | 101.966 bloqueado → 96.162 disponível | sem conclusão → 8.000 |

Ichimoku/600 conservou 4 de 14 buffers, liberando 6.000 células. Em 2.000, liberou
20.000 células e conservou 8.000, com pico vetorial de 14.000. A primeira reserva
de scratch continuou sendo 27.958; um kernel posterior chegou a 27.986. Nenhuma
cota foi ampliada. Como o integral bloqueia em 2.000, não existe comparação
integral ponta a ponta nesse tamanho: há equivalência em 600 e replay experimental
completo em 2.000. Os quatro perfis avaliados em 5.000 continuaram bloqueados.

O pico Python rastreado de ADX/600 e SMA/2.000 caiu aproximadamente 16% nas amostras
da G.1. EMA/600 e Donchian/600 tiveram pequeno aumento; a liberação final não
garante redução de todo pico. Tempos com tracemalloc, RSS amostrado e orçamento
modelado são medidas distintas. Uma amostra por braço não comprova aceleração
estatística.

A regressão consolidada da G.1 aprovou 1.135 testes distintos, preservou os 201
arquivos históricos e o catálogo 53 públicos/30 privados. Os 28 casos integrados
compararam status, tipo, valor e 14 grupos completos de evidências. A aprovação
foi exclusivamente experimental offline.

## Pendências que continuam válidas

O bloqueio A após 1.211 provas e 1 MiB de canonicalização permaneceu aberto ao fim
da G.1. Também permaneceram limites de memória em 5.000. As interfaces para provas
resolvíveis, estados matemáticos e validação progressiva foram preparadas, sem
implementar G.2, G.3, G.4 ou O12.7 naquela entrega. Esta errata não modifica esse
registro histórico. A autorização atual permite somente a G.2.

Novos documentos desta entrega são escritos diretamente em UTF-8. A validação
confere também palavras acentuadas esperadas, ausência de U+FFFD e ausência de
sequências de corrupção conhecidas. Os hashes dos originais preservados constam
no relatório de validação G.2.
