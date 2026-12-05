# AUTORIZAÇÃO — SF-O12.6G.2

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 1cfe86b.
- 1.135 testes distintos aprovados.
- 201 arquivos históricos preservados.
- Catálogo 53 públicos/30 privados.
- G.1 aprovada exclusivamente como opção experimental offline.
- Runtime integral preservado.

Consultar os relatórios, arquitetura, validação e medições da G.1, além dos diagnósticos e alternativas arquiteturais da F.

Preservar esta autorização integral em documento próprio.

## 2. Objetivo

Implementar uma arquitetura experimental versionada de organização, segmentação e compartilhamento de provas e metadados, reduzindo retenção e redundância sem comprometer integridade, causalidade, disponibilidade, rastreabilidade ou replay.

Preservar o runtime integral e a G.1 como referências independentes.

## 3. Correção documental

Investigar os caracteres corrompidos no relatório SF_O12_6G1_REPORT.md.

Se confirmada corrupção no arquivo original, produzir errata ou versão documental corrigida, preservando o original e suas evidências históricas.

Validar efetivamente a codificação UTF-8 dos novos documentos.

## 4. Diagnóstico

Identificar:

- Provas repetidas.
- Metadados repetidos.
- Payloads compartilháveis.
- Dependências entre provas.
- Custos de canonicalização.
- Retenção de memo AST.
- Identidades de origem e disponibilidade.
- Referências necessárias ao replay.
- Dependências entre segmentos.
- Custos de resolução e reconstrução.

Distinguir redundância eliminável de informação indispensável à auditoria.

## 5. Implementação autorizada

Criar contrato experimental opt-in para:

- Registros de prova imutáveis.
- Identificação determinística por conteúdo.
- Deduplicação segura.
- Referências resolvíveis.
- Organização segmentada de evidências.
- Compartilhamento de metadados compatíveis.
- Canonicalização incremental ou segmentada.
- Verificação de integridade.
- Reconstrução e replay.
- Contabilização de memória quente, armazenamento e custos de resolução.

Utilizar estrutura isolada e versionada.

Não modificar o CAS existente. Caso necessário, utilizar armazenamento experimental separado, limitado e explicitamente identificado.

Não introduzir dependência permanente sem autorização.

## 6. Identidades

As identidades deverão considerar, conforme aplicável:

- Instrumento e timeframe.
- Dataset e revisão.
- Calendário e versão.
- Fórmula e versão.
- Parâmetros.
- Origem.
- Proveniência.
- Precisão.
- Warmup.
- Instante de disponibilidade.
- Dependências causais.

Não compartilhar registros apenas porque apresentam valores numericamente iguais.

## 7. Bloqueio prioritário

Investigar e tentar resolver o bloqueio identificado na O12.6A:

- Histórico de 2.000 observações.
- 1.211 provas concluídas.
- Consulta 1.212 bloqueada.
- 1.047.916 bytes canonicalizados.
- Limite de 1 MiB.
- Bloqueio anterior à execução do kernel SMA.

Demonstrar que a solução reduz redundância ou altera justificadamente a organização da evidência, sem simplesmente multiplicar cotas, fragmentar artificialmente limites ou ocultar custos cumulativos.

Preservar limites por registro, segmento, avaliação e armazenamento total.

## 8. Segurança e integridade

Testar:

- Adulteração de payload.
- Referência inexistente.
- Referência circular.
- Segmento ausente.
- Segmento incompleto.
- Ordem causal inválida.
- Identidade incompatível.
- Revisão de dataset.
- Proveniência incompatível.
- Duplicação indevida.
- Limites de armazenamento.
- Interrupção durante gravação.
- Recuperação e replay.
- Falha durante resolução.

Falhas devem produzir estados explícitos, nunca resultados silenciosamente incompletos.

## 9. Equivalência

Comparar com o runtime integral e a G.1, conforme disponibilidade.

Preservar:

- Valores e tipos.
- Fórmulas e precisão.
- Seeds e warmup.
- Disponibilidade.
- Lacunas.
- Causalidade.
- Identidades de eventos.
- Conteúdo semântico das evidências.
- Capacidade de verificação e replay.

Formatos novos devem possuir identidades próprias e reconciliação verificável.

Não exigir hashes idênticos entre formatos diferentes nem alegar equivalência quando o runtime de referência não consegue concluir o cenário.

## 10. Medições

Avaliar cenários representativos em:

- 600 observações.
- 2.000 observações.
- 5.000 observações, quando admissíveis.
- 10.000 somente se houver capacidade demonstrada sem flexibilização artificial.

Medir:

- Provas declaradas e únicas.
- Referências.
- Bytes antes e depois.
- Memória retida.
- Memória temporária.
- Armazenamento experimental.
- Custo de identificação.
- Tempo de canonicalização.
- Tempo de resolução.
- Tempo de verificação.
- Tempo de replay.
- Unidades de trabalho.
- Sobrecarga em cenários sem redundância.

Distinguir ganhos observados de projeções.

Não perseguir 100.000 candles nesta etapa se a arquitetura ainda não estiver preparada.

## 11. Integração experimental

Demonstrar composição da G.2 com a retenção seletiva da G.1.

Preservar possibilidade de execução isolada e rollback.

Preparar interfaces para:

- G.3: estados matemáticos incrementais e checkpoints.
- G.4: homologação progressiva de escala.
- Compartilhamento futuro entre candidatos.

Não implementar cache global de estratégias nem processamento incremental de indicadores nesta autorização.

## 12. Critérios de aprovação

- Integridade e replay preservados.
- Deduplicação segura demonstrada.
- Redução mensurável em cenários representativos.
- Custos cumulativos controlados.
- Equivalência demonstrada nos casos comparáveis.
- Regressões aprovadas.
- Runtime integral e G.1 preservados.
- Limitações restantes documentadas.
- Diagnóstico fundamentado dos bloqueios de 2.000 e 5.000 observações.

Caso algum bloqueio dependa necessariamente da G.3, demonstrar essa dependência sem antecipar sua implementação.

## 13. Restrições

- Não iniciar G.3, G.4 ou O12.7.
- Não alterar fórmulas ou precisão.
- Não alterar contratos históricos.
- Não modificar CAS existente.
- Não ampliar arbitrariamente cotas.
- Não descartar provas necessárias.
- Não truncar históricos.
- Não implementar estado operacional de negociação.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests.
- Não modificar GeraSet ou Uni.mql5.
- Não realizar merge.

Utilizar testes direcionados durante o desenvolvimento e uma rodada consolidada final.

## 14. Entrega

Produzir relatório técnico, arquitetura, contrato experimental, matriz de equivalência, resultados de testes, medições quantitativas, diagnóstico de bloqueios restantes e recomendação de continuidade.

Confirmar preservação dos 201 históricos, catálogo 53/30, runtime integral e G.1.

Realizar commit, push e confirmação de Git limpo.

Encerrar para avaliação humana, sem iniciar automaticamente outra etapa.

Priorizar eficiência real, integridade matemática e rastreabilidade. Não buscar aprovação artificial por flexibilização de critérios.