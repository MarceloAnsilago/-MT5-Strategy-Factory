# SF-O12.7B — memória e estados operacionais

Entrega experimental offline de 06/12/2026, America/Sao_Paulo, sobre `e20ca21`,
branch `sf-o12-offline`. Autorização integral preservada em
[SF_O12_7B_AUTHORIZATION.md](SF_O12_7B_AUTHORIZATION.md).
Git inicial limpo, remoto coincidente e fsck sem corrupção; somente objetos
dangling preexistentes. Aprovação da A e regularização formalizadas em
[SF_O12_7A_APPROVAL.md](SF_O12_7A_APPROVAL.md), sem reescrever evidências anteriores.

## Entrega

Contrato opt-in `sf-operational-memory-1`: Signal com candles de origem,
confirmação e decisão separados, OHLC/derivados congelados, memória genérica tipada
de observações verificáveis, leitura causal, referências resolvíveis e representação
de estados operacionais. A interface matemática fechada `sf-memory-math-1` reutiliza
sf-types-9. Consumo A e memória são publicados juntos; falhas não deixam consumo
ou registros parciais. Não se alterou nenhum arquivo da base aprovada.

Arquitetura, API, invariantes, ciclo de vida, quotas e preparação C/D/8/9 estão no
[contrato](SF_O12_7B_CONTRACT.md). Tipos e registros constam do
[inventário](SF_O12_7B_INVENTORY.json).

Dois cuidados adicionais de causalidade: disponibilidade da fonte não antecipa a
publicação operacional; e a referência de memória inclui compromisso do prefixo
completo da fonte, pois true num gate temporal não atesta sozinho o OHLC capturado.
Índices OHLC e calendários adulterados são rejeitados antes de capturar.

## Validação e matriz

Métodos A–V de `tests/test_operational_memory.py` correspondem diretamente aos
22 critérios mínimos da autorização. W–AN ampliam indicador histórico, breakout/retest,
Elapsed, integridade de fonte/calendário, tipos básicos, falsa/zero disponíveis,
limites de consulta, prova genérica, simultaneidade, publicação tardia e reinício.
Oráculos usam OHLC/horários/vetores manuais e resultados teóricos conhecidos,
sem copiar a função de captura como implementação do esperado.

Direcionados: 40 testes aprovados, positivos e negativos. Exemplos matemáticos A–H
concluídos nas fixtures pequenas. Sem mock para promover evento/OHLC arbitrário.
Consolidado final: 1414/1414 aprovados; falhas/erros 0, skips 0; sucesso True.

Detalhes, 1.374 IDs anteriores preservados, matriz, hashes e UTF-8:
[SF_O12_7B_VALIDATION.json](SF_O12_7B_VALIDATION.json).
Comandos: `python -m unittest discover -s tests -p test_operational_memory.py -q`,
`python tests/measure_operational_memory.py`, `python tests/validate_operational_memory.py`.
Log final: `artifacts/SF_O12_7B_FINAL_TESTS.log`. Os 201 históricos, catálogo 53/30,
testes e runtimes anteriores são conferidos separadamente na auditoria da base.

## Custos e limites

[Medição combinada](SF_O12_7B_COST.json): uma captura pequena utilizou 102.656 unidades
de trabalho, 1.625 entradas modeladas e 48.407 bytes combinados, com 1 evento e 14
registros. Duplicata manteve quantidades; cálculo de 75% da amplitude retornou 1.875.
Bloqueios reduzidos de registros, memória, trabalho e evidência não publicaram estado.
Pico Python/tempo com tracing estão separados do modelo. Amostras únicas pequenas,
sem repetição de benchmark de escala ou promessa de desempenho geral.

Persistem consumo em memória, nenhuma garantia pós-reinício, ausência de política
de expiração/substituição/reentrada, estados de execução reservados e nenhuma ordem,
posição, stop, target ou trailing efetivo. Restauração definitiva não implementada.
PETR4 é o único ativo real de admissão; multiativo não homologado. Runtimes
experimentais continuam sem adaptador operacional aprovado. Limites de escala O12.6
e ausência de autenticação de mercado permanecem. O chamador deve reter as fontes
probatórias originais; hashes/referências não são persistência ou autenticação.

Zero subagentes, MT5/Rico, MCP MT5, compilação, backtest, merge, alteração de
fórmula/cota/CAS/GeraSet/Uni.mql5, cache global ou scheduler. O12.7C/D, O12.8 e
posteriores não iniciadas. Encerrar após commit/push e Git limpo, para avaliação humana.
