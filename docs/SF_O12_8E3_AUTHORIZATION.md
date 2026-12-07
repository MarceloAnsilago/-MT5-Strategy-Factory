# AUTORIZAÇÃO — SF-O12.8E.3 — Revisão integrada da capacidade operacional

## 1. Base

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: e766fec.
- 1.812 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–D/D.1 e E.1 aprovadas no escopo experimental offline.
- E.2 parcialmente implementada e bloqueada por capacidade.
- F–H/O12.9 não iniciadas.

Autorizar exclusivamente a revisão integrada de capacidade.

Preservar esta autorização integral em documento próprio.

Conferir Git, remoto e integridade.

Consultar os relatórios, contratos e medições da O12.6G, O12.7D, O12.8D.1, E.1 e E.2.

## 2. Objetivo estratégico

Interromper o ciclo de correções isoladas de capacidade.

Estabelecer uma arquitetura de recursos tecnicamente fundamentada, capaz de sustentar o crescimento operacional da Factory.

Não tratar os limites experimentais atuais como necessariamente definitivos.

Não aumentar limites arbitrariamente.

## 3. Diagnóstico integrado

Investigar conjuntamente:

- Limite de 256 registros.
- Limite de 100.000 entradas modeladas.
- Limite de 1.048.576 bytes.
- Limite de 2.000.000 unidades de trabalho.
- Reconstruções cumulativas.
- Retenção de estados.
- Repetição de evidências.
- Revisões operacionais.
- Custos de verificação.
- Custos de replay.
- Limites adicionais encontrados no código.

Identificar a origem, finalidade e fundamentação de cada limite.

Distinguir limites de segurança, limites estruturais, limites experimentais e restrições físicas.

## 4. Cenários históricos obrigatórios

Preservar e analisar:

- Duas IOC Market: bloqueio original de 106.132 entradas.
- Duas Limit IOC: bloqueio original de 103.134 entradas.
- Market/Buy Stop: bloqueio original de 100.027 entradas.
- Cancelamento conjunto de duas Stop Limit: bloqueio original de 1.052.835 bytes.
- Recuperação E.1: 611.954 bytes.
- Operação 25 bloqueada por trabalho cumulativo.
- E.2: confirmação após rejeição e nova solicitação exigindo 263 registros.

Preservar os runtimes e testes históricos.

## 5. Dimensionamento físico

Medir, quando tecnicamente disponível:

- RAM física disponível no ambiente.
- Memória Python alocada.
- Pico de memória do processo.
- Volume lógico das evidências.
- Volume físico retido.
- Material temporário.
- Tempo de processamento.
- Trabalho cumulativo.
- Custo de replay.

Distinguir claramente medições físicas de estimativas e unidades modeladas.

Não executar testes que comprometam a estabilidade do computador.

## 6. Revisão arquitetural

Estudar:

- Orçamento por operação.
- Orçamento por experimento.
- Orçamento por histórico acumulado.
- Orçamento de estruturas temporárias.
- Limites de retenção.
- Limites de registros.
- Checkpoints operacionais incrementais.
- Verificação incremental.
- Compartilhamento de evidências.
- Segmentação de históricos.
- Perfis configuráveis de capacidade.

Avaliar quais mecanismos precisam permanecer limitados por operação e quais necessitam de tratamento cumulativo distinto.

Não permitir que checkpoints sejam utilizados para apagar evidências ou contornar contabilização.

## 7. Perfis de capacidade

Propor perfis versionados para:

- Desenvolvimento e testes.
- Experimentos individuais.
- Backtests prolongados.
- Descoberta de estratégias em lote.

Para cada perfil, apresentar:

- Limites propostos.
- Fundamentação.
- Consumo estimado.
- Riscos.
- Proteções.
- Critérios de interrupção.
- Compatibilidade com os contratos existentes.

Não ativar novos limites nos runtimes aprovados.

Não declarar capacidade de produção sem validação.

## 8. Provas de conceito

Autorizar protótipos offline isolados para avaliar as alternativas arquiteturais.

Permitir experimentação com limites alternativos exclusivamente em ambientes de teste explicitamente identificados, sem alterar os limites vigentes.

Avaliar sequências progressivas de:

- 1 operação.
- 2 operações.
- 4 operações.
- 8 operações.
- 16 operações.
- 32 operações.
- 64 operações.
- 128 operações, quando seguro e tecnicamente justificável.

Interromper ao atingir os limites de segurança.

Utilizar operações existentes, sem implementar antecipadamente funcionalidades da E, F ou G.

Evitar benchmarks redundantes.

## 9. Checkpoints e verificação incremental

Estudar a viabilidade de checkpoints que preservem:

- Estado operacional.
- Raiz probatória.
- Identidades.
- Revisões.
- Ativações.
- Fills.
- Cancelamentos.
- Consumo de liquidez.
- Referências históricas.
- Integridade causal.

Demonstrar, em protótipo isolado, quando viável:

- Continuidade determinística.
- Verificação das extensões.
- Equivalência com replay integral.
- Rejeição de adulterações.
- Ausência de duplicação de efeitos.

Não implementar persistência definitiva da O12.8F.

## 10. Recuperação do cenário E.2

Utilizar o cenário de duas Stop Limit com cancelamento rejeitado e nova solicitação como referência fundamental.

Avaliar alternativas capazes de concluir esse cenário com margem operacional adequada.

Não considerar suficiente elevar o limite de 256 para 263 registros.

Demonstrar a tendência de crescimento das soluções propostas.

Preservar atomicidade, causalidade e integridade.

## 11. Critérios de decisão

Apresentar comparação entre:

A. Manutenção dos limites atuais com otimizações adicionais.

B. Limites configuráveis e fundamentados por perfil.

C. Checkpoints e verificação incremental.

D. Solução híbrida.

Para cada alternativa, avaliar:

- Complexidade.
- Escalabilidade.
- Segurança.
- Integridade.
- Desempenho.
- Compatibilidade.
- Custo de implementação.
- Risco de novos gargalos.

Recomendar uma arquitetura com justificativa técnica.

Não implementar definitivamente a alternativa recomendada sem avaliação humana.

## 12. Restrições

- Não retomar a implementação funcional da E.
- Não iniciar F–H/O12.9.
- Não modificar limites dos runtimes aprovados.
- Não alterar testes históricos.
- Não truncar evidências.
- Não modificar CAS.
- Não implementar persistência definitiva.
- Não implementar scheduler ou cache global.
- Não criar máquina de estados financeiros paralela.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

Priorizar diagnóstico, medições e protótipos isolados.

Executar testes direcionados. Realizar uma consolidação final caso existam alterações executáveis que a justifiquem.

## 13. Entrega

Produzir:

- SF_O12_8E3_REPORT.md.
- Inventário fundamentado dos limites.
- Diagnóstico integrado de capacidade.
- Medições físicas e modeladas.
- Curvas de crescimento.
- Resultados dos protótipos.
- Proposta de perfis de capacidade.
- Estudo de checkpoints.
- Matriz comparativa de alternativas.
- Recomendação arquitetural.
- Plano de implementação subsequente.
- Riscos e limitações.

Preservar os 1.812 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente outra etapa.

Priorizar uma solução duradoura, tecnicamente fundamentada e proporcional às necessidades reais da Strategy Factory.