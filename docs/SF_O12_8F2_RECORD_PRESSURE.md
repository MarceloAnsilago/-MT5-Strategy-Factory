# F.2 — diagnóstico da pressão de registros

## Base histórica F.1

A tentativa 67 de F.1 exige 1.026 registros, não 1.026 ordens. Composição derivada
do contrato `_record_count` aprovado e dos arquivos históricos, sem repetir sua curva:

| Parcela | Registros |
|---|---:|
| Fonte A, material causal, intenções e estados iniciais | 22 |
| Estados/fixtures/auditorias/extensões B, sem novos fills | 24 |
| Head operacional: 67 records, uma ordem e metadados fixos | 70 |
| Evidências dos resultados e observações | 72 |
| Motor aprovado, subtotal | 188 |
| 140 identidades de índice × cinco reservas | 700 |
| 70 nós tipados acumulados, incluindo candidato | 70 |
| 67 certificados anteriores e um candidato | 68 |
| Total tentado F.1 | **1.026** |

Fills não crescem nessa sequência Stop sem ativação. O gargalo maior é a
reserva conservadora dos índices, seguida de registros do motor e envelopes
probatórios/metadados acumulados. São dimensões distintas, não intercambiáveis.

## Implementação F.2

Mantém o teto acumulado e as cinco reservas. O índice físico usa deltas de novas
entradas, eliminando snapshots completos repetidos; isso reduz duplicação física,
sem apagar identidades antigas ou baixar a reserva do índice lógico.
Todos os nós/certificados arquivados continuam cobrados como na F.1. Chunks,
manifestos e referências não desaparecem: há bytes físicos e contagem de vínculos.

A tentativa 67 F.2 bloqueia com **1.025 registros já reservados**: motor 188,
índices 700 e 137 nós/certificados existentes. A guarda dispara antes de reservar
o próximo certificado; o candidato completo exigiria os mesmos 1.026 da F.1.
Não se interpreta essa diferença de momento da guarda como ganho de capacidade.
66 continuam admitidas; 128 não foi executado. Nenhuma cota ou coeficiente mudou.

Na auditoria, atual/candidato do cursor e suas referências são cobrados. Ainda
há leitura/materialização crescente do prefixo e revalidação A. A sequência de
operações/tentativa consumiu 36.849.942 unidades; auditoria tentou mais 27.150.063.
O primeiro excesso registrou 64.000.005 e bloqueou o avanço 55, preservando cursor
de 54 extensões verificadas, com 12 pendentes. Não existe saldo para completá-las.

## Propostas não autorizadas nem implementadas

Uma mudança que separe teto acumulado de registros lógicos e reservas simultâneas
precisa de contrato novo, definições e aprovação explícita. Deve manter um teto
cumulativo independente e provar que não esconde arquivos/provas/órfãos. Tratar
arquivamento como inexistência dos registros ou como mero teto residente violaria
a autorização atual. **Não foi aplicado.**

Também seria possível estudar, em etapa novamente autorizada, uma implementação
de índice cuja coexistência efetiva justifique menos cópias, com prova de completude,
origem e resolubilidade. Reduzir o número cinco sem essa prova seria desconto
artificial; a presente entrega conserva cinco. Não se afirma impossibilidade
matemática de outra arquitetura sob as mesmas cotas.

Auditoria futura poderia evitar percursos repetidos por evidência independente
mais forte do cursor/fonte, preservando replay completo. Isso exige nova decisão
arquitetural, não foi iniciado após o gate. Não se amplia o saldo nem se divide o
experimento em sessões novas para obter os resultados faltantes.

[Dados verificáveis](SF_O12_8F2_RECORD_PRESSURE.json). Encerrar como entrega parcial
para avaliação humana; não corrigir arquitetura automaticamente.
