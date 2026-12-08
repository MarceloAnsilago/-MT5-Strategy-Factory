# AUTORIZAÇÃO — SF-O12.8F.1 — Checkpoints semânticos e verificação incremental

## 1. Base

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 521aa8a.
- 1.897 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–E aprovadas funcionalmente no escopo experimental offline.
- E.6 parcialmente concluída.
- F–H/O12.9 não iniciadas.

Autorizar exclusivamente a F.1.

Registrar a avaliação humana da E.6 como entrega parcial, preservando suas contribuições e limitações.

Preservar esta autorização integral em documento próprio.

Conferir Git, remoto e integridade.

Consultar obrigatoriamente:

- SF_O12_8E6_REPORT.md.
- SF_O12_8E6_CONTRACT.md.
- SF_O12_8E6_PREPARATION_FOR_F.md.
- SF_O12_8E6_GROWTH.json.
- SF_O12_8E6_EQUIVALENCE.json.
- SF_O12_8E6_ATOMICITY.json.
- SF_O12_8E6_INTEGRITY.json.
- SF_O12_8E6_REPLAY.json.
- Contratos E.1–E.5 pertinentes.
- Checkpoints e segmentação O12.6G.
- Persistência operacional O12.7D.
- Roadmap atualizado.

## 2. Objetivo estratégico

Eliminar a necessidade de reconstrução integral do motor antes de cada operação.

Implementar checkpoints operacionais semânticos e verificação incremental de extensões, em arquitetura experimental versionada e opt-in.

Preservar a possibilidade de auditoria e replay integral independentes.

Não confundir checkpoint com simples serialização de objetos ou armazenamento de hashes.

## 3. Diagnóstico de referência

Preservar os resultados históricos:

- E.4: 128 operações admitidas.
- E.6: 34 operações admitidas.
- Operação 35 bloqueada.
- Trabalho tentado: 4.000.657.
- Reconstrução integral: 3.377.139.
- Avanço financeiro: 150.345.
- Residência do motor materializado: 279.041 bytes.
- Residência da sessão fria: 30.041 bytes.

Identificar quais reconstruções podem ser substituídas por continuidade semântica verificável.

Não simplesmente manter todo o motor anterior em memória e denominar isso checkpoint.

## 4. Contrato do checkpoint

Definir representação canônica, versionada e verificável, contendo ou referenciando integralmente:

- Identidade do experimento.
- Perfil de capacidade.
- Fonte, calendário e revisão.
- Estado operacional.
- Head e raiz probatória.
- Ordens e intenções.
- Revisões e propostas.
- Políticas de validade.
- Solicitações e tentativas.
- Ativações.
- Fills.
- Cancelamentos.
- Substituições.
- Consumo de liquidez.
- Identidades já consumidas.
- Índices necessários.
- Contadores cumulativos.
- Última fronteira causal admitida.

Vincular o checkpoint ao prefixo exato que representa.

Não permitir substituição silenciosa de fonte, perfil, calendário ou estado.

## 5. Continuidade semântica

Demonstrar que a execução a partir de checkpoint produz resultados equivalentes ao replay integral do mesmo prefixo.

Preservar:

- Preços.
- Quantidades.
- Estados.
- Identidades.
- Ordenação causal.
- Prioridades.
- Revisões.
- Ativações.
- Fills.
- Cancelamentos.
- Expirações.
- Consumo de liquidez.
- Contadores.
- Efeitos operacionais.

Manter B como única autoridade das transições financeiras.

Não criar máquina de estados paralela.

Não permitir duplicação de efeitos ao retomar um checkpoint.

## 6. Verificação incremental

Implementar mecanismo verificável para admitir extensões de um prefixo previamente validado.

Demonstrar:

- Continuidade da raiz anterior.
- Integridade dos novos eventos.
- Identidade do estado anterior.
- Integridade das alterações.
- Resolução das referências necessárias.
- Preservação das identidades históricas.
- Verificação das extensões.
- Rejeição de prefixos divergentes.

Distinguir confiança em checkpoint produzido por caminho validado de confiança em checkpoint recebido de origem não verificada.

Não aceitar hash fornecido isoladamente como prova de autenticidade.

Documentar a necessidade de âncora externa confiável contra adulteração coordenada e rollback.

Não declarar proteção durável ou transacional nesta etapa.

## 7. Contabilização

Preservar o perfil balanceado:

- 1.024 registros.
- 200.000 entradas modeladas.
- 4 MiB de orçamento combinado.
- 4 milhões de unidades de trabalho por operação.
- 64 milhões de trabalho cumulativo.

Contabilizar:

- Construção do checkpoint.
- Validação.
- Materialização.
- Estado anterior e candidato.
- Referências.
- Índices.
- Scratch.
- Trabalho incremental.
- Histórico acumulado.
- Auditoria integral.
- Tentativas bloqueadas.

Não reiniciar contadores após checkpoint.

Não omitir evidências históricas da contabilização aplicável.

Não ampliar cotas ou reduzir artificialmente coeficientes.

## 8. Cenários obrigatórios

Demonstrar continuidade a partir de checkpoints em cenários representativos:

1. Duas IOC Market.
2. Duas Limit IOC.
3. Market/Buy Stop.
4. Cancelamento conjunto E.1.
5. Rejeição e nova solicitação de cancelamento de duas Stop Limit.
6. Fill durante cancelamento.
7. Revisão de preço.
8. Revisão de quantidade.
9. Expiração por candles.
10. Substituição de ordem.

Utilizar fixtures pequenas e oráculos independentes.

Comparar com os resultados dos runtimes aprovados.

## 9. Integridade e falhas

Testar rejeição de:

- Checkpoint adulterado.
- Checkpoint de outro experimento.
- Perfil divergente.
- Fonte divergente.
- Raiz incompatível.
- Estado inconsistente.
- Contadores reduzidos indevidamente.
- Identidades omitidas.
- Referências inexistentes.
- Extensão duplicada.
- Evento fora da ordem causal.
- Checkpoint obsoleto perante uma âncora confiável.
- Falha de capacidade.

Preservar integralmente o estado anterior quando uma extensão for rejeitada.

Não publicar efeitos parciais.

## 10. Medições de desempenho

Utilizar a sequência sintética histórica de monitoramento de uma Stop sem ativação.

Medir preferencialmente:

- 32 operações.
- 35 operações.
- 64 operações.
- 128 operações, quando admitidas.

Comparar:

- Trabalho por operação.
- Trabalho cumulativo.
- Custo de construção do checkpoint.
- Custo de validação incremental.
- Custo de auditoria integral.
- Entradas modeladas.
- Bytes combinados.
- Residência quente.
- Memória física observada.
- Tempo de execução.

Demonstrar se a reconstrução integral deixou de ser necessária a cada operação.

Não estabelecer ganho artificial obrigatório.

Não declarar complexidade O(delta) sem comprovação.

Interromper ao atingir qualquer limite vigente.

Não repetir benchmarks históricos desnecessariamente.

## 11. Fronteira com a E.6

A F.1 deverá estabelecer o mecanismo semântico de continuidade.

A integração completa com arquivo físico, índices segmentados e política de residência da E.6 será objeto da F.2.

Não declarar recuperado o cenário E.6 de ponta a ponta enquanto essa integração não for efetivamente demonstrada.

Preservar integralmente a E.6 histórica, incluindo seu bloqueio na operação 35.

## 12. Fronteira com a persistência

A F.1 não deverá implementar:

- Persistência transacional definitiva.
- Recuperação após interrupção abrupta.
- Transação durável de estado, head e contadores.
- Adoção de arquivos órfãos.
- Recuperação automática de solicitações incertas.
- Infraestrutura definitiva de âncoras externas.

Esses mecanismos pertencem à F.3.

Preparar interfaces explícitas para sua futura implementação.

Não transformar audit_archive em sessão operacional restaurada.

## 13. Critérios de aprovação

Exigir:

- Checkpoint semântico efetivo.
- Continuidade determinística.
- Equivalência com replay integral.
- Verificação incremental efetiva.
- Preservação dos contadores.
- Ausência de duplicação de efeitos.
- Rejeição de adulterações.
- Atomicidade.
- Redução mensurável da reconstrução repetitiva.
- Preservação dos runtimes históricos.

Caso um requisito fundamental não seja atendido, entregar diagnóstico parcial e interromper para avaliação humana.

## 14. Restrições

- Não iniciar F.2, F.3, G, H ou O12.9.
- Não ampliar cotas.
- Não modificar CAS.
- Não modificar runtimes ou testes históricos.
- Não truncar evidências.
- Não implementar persistência definitiva.
- Não implementar scheduler ou cache global.
- Não implementar novas funcionalidades financeiras.
- Não implementar posições, risco, PnL, netting ou hedging.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

Utilizar testes direcionados durante o desenvolvimento e uma única consolidação final após revisão.

## 15. Entrega

Produzir:

- SF_O12_8F1_REPORT.md.
- Contrato versionado de checkpoints.
- Arquitetura de verificação incremental.
- Matriz de equivalência.
- Evidências de integridade.
- Evidências de atomicidade.
- Evidências de continuidade.
- Medições comparativas.
- Curva de crescimento.
- Inventário de limitações.
- Preparação documental da F.2.

Preservar os 1.897 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Priorizar uma solução estrutural, proporcional e verificável, sem perfeccionismo desnecessário.