# SF-O12.7A — regularização dos testes históricos

Base `095b8fe`, branch `sf-o12-offline`. Autorização preservada em
[SF_O12_7A_TEST_REGULARIZATION_AUTHORIZATION.md](SF_O12_7A_TEST_REGULARIZATION_AUTHORIZATION.md).

As duas falhas eram fronteiras documentais desatualizadas: comparações contra
`fe26305` e `3f662dc` acusavam o acréscimo autorizado de `RESEARCH_STATUS.md` em
`e026a1e`. A aprovação consta do encerramento formal e seu manifesto de integridade.
Esse commit mudou somente seis arquivos documentais/de controle, sem runtimes ou contratos.

A exceção agora exige o commit completo `e026a1e1455232de6a33ddf930fca6523d484c71` e SHA-256 LF `b95d35f1c53c8abf1903990f4f9b3529250f6a694b735502ebe44c1c95e55ca2`.
Somente esse conteúdo exato é excluído da lista de mudanças; as assertions e listas
originais de proteção continuam ativas. Não há permissão para revisão futura.

Arquivos existentes alterados: `tests/test_selections.py` (apenas CF) e
`tests/test_factory_integration.py` (guarda de runtime e guarda AST dependente).
Esta última precisa reconhecer a correção CF, além da exceção histórica CJ já
aprovada; exige também hash exato do arquivo de testes corrigido. Nenhum ID mudou.
Arquivos novos: helper `tests/historical_document_boundary.py`, cinco testes negativos/positivos,
validador dedicado e esta documentação/autorização/validação. Nenhuma implementação funcional mudou.

Direcionados: 11/11 aprovados. Os negativos demonstram rejeição de acréscimo não
autorizado no documento por ambos os testes originais, exclusão do documento,
alteração de outro documento/runtime e futura alteração no arquivo de testes.
As mutações são injetadas nas leituras, sem adulterar o workspace real.

Consolidado final único: **1374/1374 aprovados: True**;
falhas 0, erros 0, skips 0.
Todos os 1.369 IDs anteriores preservados, mais 5 novos.
Evidência detalhada em [SF_O12_7A_TEST_REGULARIZATION_VALIDATION.json](SF_O12_7A_TEST_REGULARIZATION_VALIDATION.json).
Comando: `python tests/validate_historical_document_boundary.py`.

Preservados 201 históricos, catálogo 53/30 e 608 arquivos da base;
as únicas exceções são os dois arquivos de testes e seus três métodos delimitados.
Validação UTF-8 estrita, sem BOM/caractere de substituição. Relatórios, validação,
diagnóstico e logs originais das falhas continuam preservados, sem reescrita.

O12.7A foi aprovada funcionalmente pelo responsável; a regularização é entregue
para avaliação humana. Permanecem consumo em memória e sem garantia após reinício,
PETR4 como único ativo de admissão real, multiativo não homologado, ausência de
adaptador operacional para runtimes experimentais, limites de escala O12.6 e
ausência de autenticação de origem de mercado. Não houve benchmark, alteração de
fórmula/runtime/cota/CAS, subagente, MT5/Rico, compilação, backtest ou merge.
O12.7B/C/D não iniciadas.
