# AUTORIZAÇÃO — SF-O12.8F.2 — Integração dos checkpoints, segmentação física e auditoria progressiva

## 1. Base

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 22a8003.
- 1.910 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–E aprovadas funcionalmente no escopo experimental offline.
- E.6 e F.1 parcialmente aprovadas.
- F.2, F.3, G, H e O12.9 não iniciadas.

Autorizar exclusivamente a F.2.

Registrar formalmente a aprovação parcial da F.1, preservando suas ressalvas.

Preservar esta autorização integral em documento próprio.

Conferir Git, remoto e integridade.

Consultar obrigatoriamente:

- SF_O12_8F1_REPORT.md.
- SF_O12_8F1_CONTRACT.md.
- SF_O12_8F1_INCREMENTAL_ARCHITECTURE.md.
- SF_O12_8F1_PREPARATION_FOR_F2.md.
- SF_O12_8F1_GROWTH.json.
- SF_O12_8F1_EQUIVALENCE.json.
- SF_O12_8F1_CONTINUITY.json.
- SF_O12_8F1_INTEGRITY.json.
- SF_O12_8F1_ATOMICITY.json.
- Contratos e relatórios E.4, E.5 e E.6.
- Mecanismos de segmentação O12.6G.
- Persistência operacional O12.7D.
- Roadmap atualizado.

## 2. Objetivo estratégico

Integrar os checkpoints semânticos da F.1 com a segmentação física e os índices verificáveis da E.6.

Eliminar a necessidade de manter toda a arena histórica em RAM e preservar a continuidade sem reexecutar integralmente os eventos anteriores.

Restabelecer a capacidade de auditoria integral mediante processamento progressivo verificável.

Tratar conjuntamente os gargalos de registros, residência e trabalho de auditoria.

Criar fachada experimental versionada e opt-in.

## 3. Referências históricas obrigatórias

Preservar:

- E.4: 128 operações admitidas.
- E.6: 34 operações admitidas.
- E.6: operação 35 bloqueada por 4.000.657 unidades de trabalho.
- F.1: operação 35 admitida com 396.385 unidades em apply.
- F.1: 66 operações admitidas.
- F.1: operação 67 bloqueada por 1.026 registros diante do teto de 1.024.
- F.1: auditoria integral do prefixo 66 bloqueada por 4.000.158 unidades de trabalho.
- F.1: arena final de 828.161 bytes.
- F.1: grafo Python alcançável de 911.509 bytes.

Não modificar os resultados ou runtimes históricos.

## 4. Integração física e semântica

Integrar:

- Checkpoint canônico.
- Referências Step/Core.
- Step.previous.
- Store.raw/decode/chain.
- Certificados semânticos.
- index_root.
- Manifestos segmentados.
- Âncoras explícitas.
- Contadores monotônicos.
- Candidato privado.
- Publicação após verificação.

Preservar a validade do certificado, completude, origem, orçamento, cadeia anterior e nova extensão.

Não limitar a integração à substituição de uma função de leitura.

Manter B como única autoridade das transições financeiras.

## 5. Residência e arquivo

Separar:

- Estado operacional atual.
- Estado candidato.
- Checkpoint.
- Índices residentes.
- Registros operacionais residentes.
- Evidências arquivadas.
- Referências históricas.
- Scratch.
- Material de auditoria.

Liberar estruturas históricas da residência quente somente após comprovação de integridade e resolubilidade no arquivo.

Não manter Model/Book completos como checkpoint.

Não conservar toda a arena histórica em RAM.

Não descartar evidências.

Não utilizar igualdade de hash como justificativa automática para descontar recursos.

## 6. Pressão de registros

Investigar a composição dos 1.026 registros tentados na operação 67.

Distinguir registros financeiros, operacionais, probatórios, índices e metadados.

Avaliar retenção e resolução segmentada, evitando duplicações estruturais desnecessárias.

Preservar integralmente a contabilização exigida pelos contratos vigentes.

Não redefinir registros históricos como inexistentes por terem sido arquivados.

Não transformar unilateralmente o teto de registros acumulados em teto de registros residentes.

Se a recuperação exigir mudança contratual na unidade de contabilização, documentar a proposta, seus riscos e interromper para avaliação humana.

## 7. Auditoria progressiva

Implementar auditoria integral por segmentos ou extensões verificáveis, com cursor canônico vinculado a:

- Identidade do experimento.
- Perfil de capacidade.
- Raiz inicial.
- Raiz corrente.
- Fronteira causal.
- Segmentos já verificados.
- Estado semântico reconstruído.
- Contadores de auditoria.
- Identidades consumidas.
- Trabalho acumulado.

Demonstrar que a auditoria progressiva verifica integralmente o prefixo, sem omitir eventos ou referências.

Cada avanço deverá respeitar o orçamento individual.

Todo o trabalho deverá permanecer contabilizado cumulativamente.

Não utilizar fragmentação para contornar cotas.

Não reiniciar artificialmente orçamentos.

Não declarar auditoria concluída enquanto existirem segmentos pendentes.

O resultado final deverá ser equivalente ao replay integral de referência nos cenários em que ambos forem admitidos.

Auditoria retorna diagnóstico e não uma sessão operacional restaurada.

## 8. Perfis e contabilização

Preservar o perfil balanceado:

- 1.024 registros.
- 200.000 entradas modeladas.
- 4 MiB de orçamento combinado.
- 4 milhões de unidades de trabalho por operação.
- 64 milhões de trabalho cumulativo.

Preservar o perfil histórico.

Contabilizar integralmente:

- Construção e atualização dos checkpoints.
- Escrita e leitura de segmentos.
- Índices.
- Resolução de referências.
- Verificação incremental.
- Materialização.
- Estados simultâneos.
- Auditoria progressiva.
- Tentativas rejeitadas.
- Órfãos.
- Trabalho cumulativo.

Não ampliar cotas.

Não reduzir artificialmente coeficientes.

## 9. Equivalência semântica

Preservar os dez cenários da F.1:

1. Duas IOC Market.
2. Duas Limit IOC.
3. Market/Buy Stop.
4. Cancelamento conjunto E.1.
5. Rejeição e nova solicitação de duas Stop Limit.
6. Fill durante cancelamento.
7. Revisão de preço.
8. Revisão de quantidade.
9. Expiração por candles.
10. Substituição de ordem.

Demonstrar equivalência de preços, quantidades, estados, identidades, causalidade, revisões, prioridades, ativações, fills, cancelamentos e consumo de liquidez.

Preservar ausência de efeitos duplicados.

Utilizar oráculos independentes.

## 10. Integridade e atomicidade

Testar:

- Segmento ausente ou adulterado.
- Índice adulterado ou obsoleto.
- Checkpoint incompatível.
- Certificado de outro experimento.
- Referência inexistente.
- Raiz divergente.
- Cursor de auditoria adulterado.
- Segmento omitido, duplicado ou fora de ordem.
- Contadores reduzidos.
- Extensão duplicada.
- Falha de capacidade.
- Falha antes da publicação.
- Falha durante selagem.
- Falha durante atualização do índice.

Preservar integralmente o head anterior.

Não publicar efeitos parciais.

Distinguir atomicidade local experimental de durabilidade transacional.

Não alegar proteção contra adulteração coordenada ou rollback sem âncora externa confiável.

## 11. Medições de crescimento

Utilizar a mesma sequência sintética histórica de monitoramento de uma Stop sem ativação.

Avaliar preferencialmente:

- 32 operações.
- 35 operações.
- 64 operações.
- 66 operações.
- 67 operações.
- 128 operações, se admitidas.

Executar uma única curva dirigida, evitando benchmarks redundantes.

Medir:

- Trabalho individual.
- Trabalho cumulativo.
- Registros.
- Entradas modeladas.
- Bytes combinados.
- Residência quente.
- Volume físico arquivado.
- Custo de leitura.
- Custo dos índices.
- Custo de checkpoint.
- Custo de auditoria.
- Memória física observada.
- Tempo de processamento.

Comparar com E.4, E.6 e F.1.

Não declarar ganho de velocidade ou complexidade O(delta) sem comprovação.

Interromper ao atingir qualquer limite vigente.

## 12. Critérios fundamentais

Demonstrar:

A. Integração efetiva entre checkpoints e arquivo físico.

B. Continuidade sem reconstrução financeira integral a cada operação.

C. Redução mensurável da residência histórica.

D. Auditoria integral progressiva do prefixo de 66 operações, caso admitido dentro das cotas.

E. Tratamento fundamentado da pressão de registros.

F. Equivalência nos dez cenários funcionais.

G. Integridade e atomicidade.

H. Preservação dos runtimes históricos.

Não declarar conclusão integral se algum requisito fundamental permanecer bloqueado.

A admissão de 128 operações é objetivo experimental, não autorização para contornar limites.

## 13. Preparação da F.3

Documentar interfaces para:

- Transação durável de estado, head e contadores.
- Recuperação após interrupção abrupta.
- Recuperação de solicitações incertas.
- Tratamento de arquivos órfãos.
- Âncora externa confiável.
- Proteção contra rollback.
- Recuperação sem duplicação de efeitos.
- Continuidade após reinicialização.

Não implementar antecipadamente a F.3.

## 14. Restrições

- Não iniciar F.3, G, H ou O12.9.
- Não ampliar cotas.
- Não modificar CAS.
- Não modificar runtimes ou testes históricos.
- Não truncar evidências.
- Não reiniciar artificialmente contadores.
- Não implementar persistência transacional definitiva.
- Não implementar scheduler ou cache global.
- Não criar autoridade financeira paralela.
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

- SF_O12_8F2_REPORT.md.
- Contrato versionado.
- Arquitetura de integração física e semântica.
- Contrato de auditoria progressiva.
- Matriz de equivalência.
- Evidências de continuidade.
- Evidências de integridade e atomicidade.
- Medições comparativas.
- Curva de crescimento.
- Diagnóstico da pressão de registros.
- Inventário de limitações.
- Parecer sobre recuperação da E.6 e conclusão da F.1/F.2.
- Preparação documental da F.3.

Preservar os 1.910 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente outra etapa.

Priorizar uma solução estrutural, verificável e proporcional, evitando perfeccionismo desnecessário.