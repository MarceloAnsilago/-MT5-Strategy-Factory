# SF-O12.7C — transições determinísticas offline

Entrega experimental offline de 06/12/2026, America/Sao_Paulo, sobre `43b1b34`,
branch `sf-o12-offline`. Autorização integral preservada em
[SF_O12_7C_AUTHORIZATION.md](SF_O12_7C_AUTHORIZATION.md).
Conferidos Git inicial limpo, remoto coincidente e fsck sem corrupção; somente
objetos dangling preexistentes. Aprovação técnica offline da B registrada em
[SF_O12_7B_APPROVAL.md](SF_O12_7B_APPROVAL.md), sem reescrever documentos históricos.

## Resultado técnico

Contrato `sf-operational-transitions-1` reutiliza admissão/consumo A, memória B,
sf-memory-math-1 e tipos aprovados. Definições declarativas limitadas permitem
registrar, preservar, substituir, invalidar, expirar e reinicializar aliases de sinais.
Não impõem uma sequência única de estados. Estados/efeitos financeiros são reservados.

A preparação é pura sobre o head anterior: candidatos têm cópias privadas, e só a
transição escolhida publica estado, memória, consumo e auditoria em conjunto.
False, indisponibilidade, integridade, conflito e capacidade não deixam efeitos
parciais. H1 consultado no M5 e reconsultado após reset conserva consumo único.
Condições persistentes exigem once_per_decision, sem native_event fictício.

Simultaneidade exige candidato único ou maior prioridade explicitamente única;
empates/conflitos sem política são rejeitados. Não se escolhe buy/sell por ordem
lexical. Uma transição por decisão é o limite inicial explícito; não há encadeamento
automático. A disponibilidade do sinal e o instante de decisão são preservados.

Arquitetura, estados/transições, políticas de memória/conflito, limitações e requisitos
da D estão no [contrato](SF_O12_7C_CONTRACT.md). A/B e todos os arquivos anteriores
permanecem intactos. Não houve refatoração de escala ou mudança de AST/fórmulas.

## Validação e replay

Os métodos A–Z em `tests/test_operational_transitions.py` correspondem aos 26 casos
mínimos da autorização. AA–AV ampliam pureza de preview, matemática tipada,
parâmetros, observação atual, lógica estrita, auditoria adulterada, expiração não
contornável, prioridades multitimeframe, limites compartilhados, reentrada conceitual,
rejeição de fontes fora de ordem e ausência de efeitos financeiros.

48 testes direcionados aprovados. Oráculos: horários/OHLC conhecidos, fases esperadas
da sequência e contagens explícitas, além dos contratos matemáticos congelados.
Consolidado final: 1462/1462 aprovados; falhas/erros 0, skips 0; sucesso True.
Detalhes/IDs/matriz/integridade/UTF-8 em
[SF_O12_7C_VALIDATION.json](SF_O12_7C_VALIDATION.json).

Sequência reproduzida independentemente: captura → substituição → invalidação →
retorno ao estado inicial. State, Receipt, memória e identidades coincidem.
[SF_O12_7C_REPLAY.json](SF_O12_7C_REPLAY.json) conserva material e referências da
auditoria, com fixture reproduzível; não é contrato de restauração persistente.
Extensão válida do dataset mantém o prefixo anterior; revisão incompatível e prova
ausente/adulterada são rejeitadas. Replay sem provas completas não é marcado verificado.

Comandos: `python -m unittest discover -s tests -p test_operational_transitions.py -q`,
`python tests/measure_operational_transitions.py` e `python tests/validate_operational_transitions.py`.
Log consolidado: `artifacts/SF_O12_7C_FINAL_TESTS.log`.

## Custos combinados e limitações

[SF_O12_7C_COST.json](SF_O12_7C_COST.json) distingue custo por decisão, soma da
sequência e replay cumulativo com verificação final. Na captura pequena, C usou
107.808 unidades de trabalho, 1.942 entradas modeladas e 88.664 bytes combinados.
O custo histórico B de 102.656 permanece referenciado por hash, sem repetir benchmark.
A sequência de quatro decisões usou 817.702 unidades; o replay completo, 1.080.589.
Todas as decisões e o replay qualificado cabem nas cotas originais.

Dois candidatos sob limite conjunto reduzido bloquearam sem consumir ou publicar,
demonstrando que ramos não recebem orçamentos independentes. Tempos/picos com tracing
são amostras únicas separadas do modelo. Não há extrapolação de throughput ou escala;
custos de metadados, auditoria e conservação de sinais limitam sequências maiores.

Persistem retenção exclusivamente em memória, sem garantia após reinício, uma
transição por decisão, um produtor por predicado matemático, PETR4-only, referência
operacional integral e ausência de autenticação de mercado. Expirar/invalidar não
exclui dados/provas. Chamador deve reter os Requests originais, inclusive dos
candidatos não escolhidos. Restauração definitiva, execução e risco não implementados.

Zero subagentes, MT5/Rico/MCP MT5, compilação, backtest, merge, ordens, posições,
stops/targets/trailing efetivos, alteração de fórmula/cota/CAS/GeraSet/Uni.mql5,
cache global ou scheduler. O12.7D e O12.8+ não iniciadas. Encerrar após commit/push
e Git limpo para avaliação humana.
