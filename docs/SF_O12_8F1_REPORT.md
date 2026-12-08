# SF-O12.8F.1 — checkpoints semânticos: entrega parcial

08/12/2026, branch `sf-o12-offline`, base `521aa8a`. Somente F.1 executada,
conforme [autorização integral](SF_O12_8F1_AUTHORIZATION.md). A
[avaliação humana E.6](SF_O12_8E6_ASSESSMENT.md) registra sua entrega parcial.
O mecanismo semântico funciona nos dez cenários delimitados; a curva maior
encontrou limite de registros e a auditoria integral desse prefixo encontrou
limite de trabalho. **Não se declara F.1 integralmente concluída.** Encerrar
para avaliação humana, sem iniciar nova correção arquitetural.

## Implementação e comprovação

Novo runtime `sf-semantic-checkpoint-1`, opt-in com perfil balanceado explícito,
usa certificados de estado/prefixo e dados tipados imutáveis. O motor transitório
é montado a partir do estado certificado; não reexecuta os comandos financeiros
anteriores antes da operação nova. B continua como única autoridade, tanto no
produtor aprovado como na conferência independente de cada novo evento B.
Testes verificam a liberação do motor por weakref e a ausência de Model/Book
retidos como checkpoint. A arena histórica permanece integralmente em RAM.

[Contrato versionado](SF_O12_8F1_CONTRACT.md),
[arquitetura incremental](SF_O12_8F1_INCREMENTAL_ARCHITECTURE.md) e
[documentos consultados](SF_O12_8F1_CONSULTED.json) descrevem cobertura, confiança
e limites. A continuidade preserva estados, preços, quantidades, identidades,
prioridades, revisões, ativações, fills, cancelamentos, validade e pools. Nenhuma
solicitação é tratada como confirmação implícita. A fonte matemática original
continua sendo validada por A; não há autoridade financeira paralela.

## Matriz dos cenários obrigatórios

Todos retomam checkpoint antes de cada operação e comparam resultados completos
sem custo, estados e pools com o produtor aprovado; cada cenário tem ainda
replay integral independente. Oráculos históricos manuais de quantidade/preço e
invariantes B permanecem no conjunto preservado de testes.

| Cenário | Evidência nominal | Resultado delimitado |
|---|---|---|
| Duas IOC Market | two_market_IOC | Aprovado, inclusive repetição idempotente |
| Duas Limit IOC | two_limit_IOC | Aprovado |
| Market / Buy Stop | market_buy_stop | Aprovado |
| Cancelamento conjunto E.1 | E1_joint_cancel | Aprovado |
| Rejeição / nova solicitação de duas Stop Limit | E2_rejection_retry | Aprovado |
| Fill durante cancelamento | fill_during_cancel | Aprovado |
| Revisão de preço | price_revision | Aprovado |
| Revisão de quantidade | quantity_revision | Aprovado |
| Expiração por candles | candle_expiry | Aprovado |
| Substituição | replacement | Aprovado |

[Equivalência detalhada](SF_O12_8F1_EQUIVALENCE.json),
[continuidade e contadores](SF_O12_8F1_CONTINUITY.json),
[integridade](SF_O12_8F1_INTEGRITY.json),
[atomicidade](SF_O12_8F1_ATOMICITY.json) e
[medições funcionais](SF_O12_8F1_MEASUREMENTS.json) são produzidas pela consolidação.

Negativos cobrem certificado adulterado, experimento/perfil/fonte/versão divergentes,
prefixo/estado incompatíveis, contadores reduzidos, identidades/quotes omitidos,
referência ausente/adulterada, origem desconhecida com hashes consistentes,
extensão obsoleta/duplicada, causalidade inválida, capacidade e falha antes da
publicação. Preservam checkpoint e índice anteriores; tentativas/trabalho e
órfãos voláteis permanecem cobrados. A prova é sequencial em memória, sem durabilidade.

## Curva dirigida e comparação histórica

Uma única sequência Stop sem ativação, mesma fixture histórica; admissão é a
operação 1. Uma execução dirigida, sem repetir benchmarks históricos ou alterar
cotas. Retomada em cada operação; auditoria integral tentada uma vez ao final.
Fonte: [curva completa](SF_O12_8F1_GROWTH.json), incluindo fases, RAM e tempos.

| Operação | Situação | Trabalho apply | Cumulativo antes da auditoria | Registros | Entradas | Bytes combinados |
|---|---|---:|---:|---:|---:|---:|
| 32 | Admitida | 379.765 | 9.669.912 | 536 | 67.527 | 1.373.482 |
| 35 | Admitida | 396.385 | 10.846.543 | 578 | 71.292 | 1.472.749 |
| 64 | Admitida | 557.025 | 24.790.912 | 984 | 107.674 | 2.432.330 |
| 66 | Admitida | 568.105 | 25.924.313 | 1.012 | 110.183 | 2.498.508 |
| 67 | Bloqueada | 573.645 | 26.499.323 | 1.026 | 111.437 | 2.531.597 |
| 128 | Não executada | — | — | — | — | — |

Trabalho da tentativa 67 incluindo retomada: 575.010. A guarda de registros
impediu publicar o candidato; checkpoint 66 permaneceu corrente. Após a tentativa,
a auditoria integral desse prefixo consumiu 4.000.158 unidades e foi bloqueada
pelo teto 4M/chamada. Não se afirma replay integral aprovado para 66. Total
operacional + auditoria tentada: 30.499.481, abaixo de 64M. Não houve novo
experimento ou fragmentação para ultrapassar esses gates.

Na operação 35, E.6 histórica tentou 4.000.657, com reconstrução 3.377.139 e
avanço 150.345. F.1 consumiu 396.385 em apply: fonte A 154.375, leitura 36.680,
codec 17.710, residência semântica 34.051, avanço 150.345, folha 942,
índice 746 e selagem 1.536. Não reexecutou eventos operacionais históricos.
Isso demonstra redução do replay repetitivo, sem alegar custo total O(delta).
Ainda se monta o motor transitório completo e se percorre evidência histórica.

Arena final 828.161 bytes, grafo Python alcançável da sessão 911.509 bytes;
o grafo inclui arena e metadados, não é uma sessão fria como E.6. As medidas
históricas E.6 de 279.041/30.041 bytes são preservadas, sem alegar ganho de RAM
F.1 sobre elas. Execução dirigida aproximadamente 30,39 s, incluindo auditoria;
amostras físicas são observacionais, não benchmark controlado de velocidade.

## Parecer e limitações

| Requisito de aprovação | Avaliação |
|---|---|
| Checkpoint semântico efetivo e continuidade determinística | Aprovado nos dez cenários |
| Equivalência com replay integral | Aprovado nos dez; bloqueado no prefixo 66 |
| Verificação de novas extensões B | Aprovada, sem reaplicar eventos anteriores |
| Contadores e ausência de efeitos duplicados | Aprovados nos cenários testados |
| Integridade e atomicidade | Aprovadas no modelo local sequencial testado |
| Redução da reconstrução repetitiva | Demonstrada na operação 35 |
| Preservação histórica | Verificada pela consolidação e comparação congelada |
| Crescimento até 128 | Bloqueado em 67 por registros; 128 não executado |
| Integração física completa E.6 | Não executada; pertence à F.2 |
| Persistência durável e âncora externa | Não executadas; pertencem à F.3 |

Riscos remanescentes: arena residente, materialização e scans históricos crescentes,
auditoria integral limitada, dependência de certificado/âncora local confiáveis,
ausência de proteção contra adulteração coordenada/rollback sem âncora externa,
sem concorrência/transação durável/recuperação abrupta. Não homologa backtests
prolongados. [Preparação F.2 apenas documental](SF_O12_8F1_PREPARATION_FOR_F2.md).

Validação final única após revisão: [registro executável](SF_O12_8F1_VALIDATION.json),
1.910 testes previstos, preservando individualmente os 1.897 IDs anteriores,
201 históricos, catálogo 53/30 e runtimes aprovados. UTF-8 estrito e autorização
byte a byte conferidos; roadmap/tracker recebem somente apêndices. O resultado
efetivo, falhas/erros/skips, hashes e tempo ficam no JSON. Commit/push e Git limpo
concluem a entrega para avaliação humana. F.2/F.3/G/H/O12.9 não iniciadas.
