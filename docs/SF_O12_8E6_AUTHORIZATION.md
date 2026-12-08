# AUTORIZAÇÃO — SF-O12.8E.6 — Segmentação física e índices autenticados

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: aa7b146.
- 1.884 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–E aprovadas funcionalmente no escopo experimental offline.
- E.6, F–H/O12.9 não iniciadas.

Autorizar exclusivamente a E.6.

Registrar formalmente a aprovação E.5, incluindo todas as ressalvas.

Preservar esta autorização integral em documento próprio.

Conferir Git, remoto e integridade.

Consultar obrigatoriamente:

- SF_O12_8E5_REPORT.md.
- SF_O12_8E5_CONTRACT.md.
- SF_O12_8E5_NEXT.md.
- SF_O12_8E5_CAPACITY.json.
- SF_O12_8E5_SUMMARY.json.
- SF_O12_8E4_NEXT.md.
- Contratos e relatórios E.1, E.3 e E.4.
- Mecanismos de segmentação da O12.6G.
- Persistência operacional O12.7D.
- Roadmap atualizado.

## 2. Objetivo

Implementar infraestrutura experimental versionada e opt-in de segmentação física das evidências e índices autenticados.

Reduzir a dependência de manter todo o histórico operacional em residência quente.

Preservar integralmente a capacidade de reconstrução, verificação e auditoria.

Não implementar novas funcionalidades financeiras.

Não modificar runtimes históricos.

## 3. Segmentação física

Implementar representação de payloads probatórios imutáveis por segmentos, contemplando:

- Identidade determinística.
- Hash de conteúdo.
- Manifestos encadeados.
- Ordem causal.
- Origem e versão.
- Referências verificáveis.
- Isolamento entre experimentos.
- Resolução integral.
- Selagem incremental.

Utilizar armazenamento experimental isolado.

Reutilizar fontes imutáveis verificadas quando tecnicamente compatível.

Não modificar CAS.

Não confundir armazenamento físico de evidências com persistência transacional do estado operacional.

## 4. Índices autenticados

Implementar índices verificáveis para os elementos necessários:

- Identidades de ordens.
- Eventos.
- Ativações.
- Fills.
- Cancelamentos.
- Revisões.
- Solicitações.
- Substituições.
- Consumo de liquidez.
- Segmentos e referências.

Vincular os índices à identidade do experimento e às raízes probatórias correspondentes.

Rejeitar índices adulterados, obsoletos, incompletos ou pertencentes a outro experimento.

Contabilizar integralmente os custos de construção, manutenção, leitura e verificação.

Não alegar autenticação contra adulteração coordenada de todo o armazenamento sem âncora externa confiável.

## 5. Residência quente e arquivo

Separar explicitamente:

- Estado operacional atual.
- Estado candidato.
- Evidências em residência quente.
- Evidências arquivadas.
- Índices.
- Referências.
- Scratch.
- Auditoria.
- Replay.

Somente liberar evidências da residência quente após comprovar que sua representação arquivada permanece íntegra, disponível e resolvível.

Não descartar evidências.

Não reduzir artificialmente custos modelados.

Não confundir redução de residência quente com redução do volume histórico acumulado.

## 6. Limites estruturais

Avaliar os limites remanescentes:

- JSON/hash individual de 1 MiB.
- Tape/Fixture de 128.
- 4.096 referências.
- Limites de codecs.
- Limites de fontes matemáticas.
- Reconstruções cumulativas.

Avaliar segmentação de Tape/Fixture sem modificar silenciosamente os contratos históricos.

Não ampliar fontes matemáticas.

Não remover guardas estruturais sem fundamentação.

Caso alguma fronteira exija alteração contratual mais abrangente, documentar e interromper para avaliação humana.

## 7. Perfis e contabilização

Preservar o perfil balanceado E.4:

- 1.024 registros.
- 200.000 entradas modeladas.
- 4 MiB de orçamento combinado.
- 4 milhões de unidades de trabalho por operação.
- 64 milhões de trabalho cumulativo.

Preservar também o perfil de referência histórico.

Separar contabilização de residência, arquivo, leitura, escrita, scratch, auditoria e replay.

Não zerar orçamentos cumulativos.

Não utilizar segmentação para contornar limites.

Caso a nova representação exija uma unidade adicional de contabilização, documentar sua fundamentação e manter comparabilidade com os custos anteriores.

## 8. Atomicidade

Demonstrar tratamento seguro de:

- Falha durante escrita de segmento.
- Segmento incompleto.
- Falha durante selagem.
- Falha durante atualização de índice.
- Falha antes da publicação.
- Referência inexistente.
- Segmento adulterado.
- Índice adulterado.
- Falha de capacidade.
- Identidade divergente.

Preservar integralmente o head anterior.

Não permitir publicação parcial indevida de estados, eventos, fills, revisões, consumos ou manifestos.

Distinguir atomicidade experimental de durabilidade transacional após interrupção do processo.

A segunda pertence à F.

## 9. Equivalência semântica

Preservar os cinco cenários de referência E.4/E.5:

1. Duas IOC Market.
2. Duas Limit IOC.
3. Market/Buy Stop.
4. Cancelamento conjunto recuperado pela E.1.
5. Rejeição e nova solicitação de cancelamento de duas Stop Limit.

Acrescentar cenários representativos da E.5:

- Expiração por candles.
- Fill durante cancelamento.
- Revisão de preço.
- Revisão de quantidade.
- Substituição de ordem.
- Validades independentes.

Preservar preços, quantidades, identidades, ativações, fills, causalidade e consumo de liquidez.

Manter B como única autoridade financeira.

Não criar máquina de estados paralela.

## 10. Crescimento e desempenho

Realizar medições direcionadas, preferencialmente em:

- 32 operações.
- 64 operações.
- 128 operações.

Avaliar sequências maiores somente quando admitidas pelos contratos e cotas vigentes.

Comparar:

- Residência quente.
- Volume físico arquivado.
- Bytes combinados.
- Entradas modeladas.
- Trabalho individual.
- Trabalho cumulativo.
- Custo de manutenção dos índices.
- Custo de resolução.
- Custo de auditoria.
- Custo de replay.
- Memória física observada.
- Tempo de processamento.

Utilizar a curva E.4 como referência histórica.

Não repetir benchmarks desnecessariamente.

Não declarar ganho de velocidade sem medição.

Não declarar complexidade O(delta) sem implementação e comprovação.

Registrar o primeiro gargalo efetivamente encontrado.

## 11. Replay e integridade

Demonstrar:

- Resolução de segmentos históricos.
- Reconstrução integral do experimento.
- Verificação dos índices.
- Encadeamento das raízes.
- Replay determinístico.
- Invariância causal de prefixo.
- Preservação de identidades.
- Rejeição de adulterações.

O replay deverá preservar a capacidade de auditoria integral, mesmo quando parte das evidências não estiver em residência quente.

Não implementar checkpoints semânticos definitivos.

## 12. Preparação da O12.8F

Documentar interfaces futuras para:

- Persistência transacional.
- Recuperação após interrupção.
- Checkpoints operacionais.
- Verificação incremental de extensões.
- Âncoras confiáveis.
- Proteção contra rollback.
- Recuperação de solicitações pendentes.
- Recuperação de revisões.
- Recuperação de ordens e fills.
- Preservação do livro cumulativo.
- Recuperação sem duplicação de efeitos.

Não implementar antecipadamente essas funcionalidades.

## 13. Critérios de aprovação

A E.6 deverá demonstrar:

- Segmentação física efetiva.
- Índices verificáveis.
- Evidências integralmente resolvíveis.
- Redução mensurável da residência quente nos cenários aplicáveis.
- Contabilização conservadora.
- Equivalência semântica.
- Atomicidade.
- Replay.
- Preservação dos contratos históricos.

Não estabelecer metas artificiais de redução percentual.

Caso os benefícios não sejam demonstrados ou surjam bloqueios fundamentais, entregar diagnóstico parcial e interromper para avaliação humana.

## 14. Restrições

- Não iniciar F–H/O12.9.
- Não implementar persistência transacional definitiva.
- Não implementar checkpoints semânticos definitivos.
- Não ampliar cotas.
- Não modificar CAS.
- Não truncar evidências.
- Não modificar runtimes históricos.
- Não implementar scheduler ou cache global.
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

- SF_O12_8E6_REPORT.md.
- Contrato versionado.
- Arquitetura de segmentação física.
- Contrato dos índices autenticados.
- Política de residência e arquivo.
- Matriz de equivalência.
- Evidências de atomicidade.
- Evidências de integridade.
- Evidências de replay.
- Medições comparativas.
- Inventário dos gargalos remanescentes.
- Preparação documental da O12.8F.

Preservar os 1.884 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a F.

Priorizar qualidade, integridade, escalabilidade fundamentada e ausência de perfeccionismo desnecessário.