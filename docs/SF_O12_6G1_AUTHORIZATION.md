# AUTORIZAÇÃO — SF-O12.6G.1

Retomar o desenvolvimento da MT5 Strategy Factory em `C:\estrategia`.

## 1. Base aprovada

- Branch: `sf-o12-offline`.
- Commit de encerramento: `7a54245`.
- 1.085 testes distintos aprovados.
- 28 casos integrados aprovados.
- 201 arquivos históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- SF-O12.6F encerrada tecnicamente offline.
- SF-O12.7 permanece bloqueada.

Consultar obrigatoriamente:

- `docs/SF_O12_RETOMADA_2026_12_05.md`
- `docs/SF_O12_6F_INTEGRATION.md`
- `docs/SF_O12_6F_SCALE_DIAGNOSTIC.md`
- `docs/SF_O12_6F_ARCHITECTURE_OPTIONS.md`
- Roadmap atualizado.

Preservar esta autorização integral em documento próprio antes de iniciar.

## 2. Objetivo

Implementar uma arquitetura experimental e opt-in de retenção por demanda, reduzindo o consumo de memória sem comprometer precisão matemática, causalidade, disponibilidade, integridade ou rastreabilidade.

O runtime integral aprovado deve permanecer disponível como referência e mecanismo de rollback.

## 3. Diagnóstico inicial

Identificar no código:

- Ciclo de vida dos vetores.
- Dependências entre indicadores e buffers.
- Último consumidor de cada componente.
- Retenção de intermediários após seu último uso.
- Duplicação de dados e metadados.
- Reservas temporárias de kernels.
- Influência das consultas históricas sobre a retenção.
- Dependências necessárias para verificação e replay.

Separar memória matematicamente necessária de memória necessária para auditoria.

## 4. Implementação autorizada

Desenvolver, em contrato experimental versionado:

- Grafo de dependências e consumidores.
- Análise determinística de ciclo de vida dos buffers.
- Liberação segura após o último consumidor, quando comprovadamente admissível.
- Retenção seletiva conforme demanda efetiva.
- Tratamento de aliases e dependências compartilhadas.
- Contabilização precisa de memória retida e temporária.
- Instrumentação para identificar picos de retenção.
- Política explícita para valores históricos ainda necessários.

Nenhum dado necessário à auditoria poderá ser descartado sem mecanismo verificável de resolução.

Não introduzir armazenamento segmentado permanente nesta etapa; essa responsabilidade pertence à G.2.

## 5. Orçamento de scratch

Investigar especialmente o bloqueio do Ichimoku em 2.000 observações, registrado na F:

- 101.966 entradas modeladas tentadas.
- Limite vigente de 100.000.
- Reserva temporária de 27.958 entradas no kernel seguinte.

Verificar se a reserva considera buffers não demandados e se existe oportunidade segura de redução.

Não reduzir contabilização apenas para obter aprovação.

Toda alteração deverá demonstrar correspondência com as alocações necessárias e preservar a proteção contra consumo excessivo.

## 6. Equivalência obrigatória

Comparar a arquitetura experimental com o runtime integral aprovado.

Preservar:

- Valores e tipos.
- Ordem das operações matemáticas.
- Precisão e arredondamentos.
- Seeds e warmup.
- Proveniência.
- Causalidade.
- Disponibilidade.
- Tratamento de lacunas.
- Identidade de eventos.
- Integridade e resolução das evidências.
- Capacidade de verificação e replay.

Identidades dependentes do novo formato deverão ser versionadas e reconciliáveis, sem falsificar igualdade com contratos anteriores.

Não substituir fórmulas Decimal por float.

Não aceitar tolerâncias arbitrárias para esconder divergências.

## 7. Casos prioritários

Avaliar representativamente:

1. SMA e EMA.
2. DEMA e TEMA.
3. MACD com buffers seletivos.
4. Bollinger.
5. Donchian.
6. Ichimoku.
7. ADX com períodos independentes.
8. OBV composto com EMA.
9. Supertrend.
10. Operadores temporais compostos.
11. Consultas multitimeframe.
12. Estruturas e interações históricas.
13. Seletores temporais.
14. Composições com múltiplos consumidores.
15. Consultas históricas após liberação de intermediários.

Incluir casos negativos de liberação prematura, dependências ausentes, aliases, lacunas, orçamento excedido e replay incompleto.

## 8. Medições

Realizar comparações controladas em:

- 600 observações.
- 2.000 observações.
- 5.000 observações, quando admissíveis.

Medir separadamente:

- Tempo de avaliação.
- Entradas modeladas.
- Memória efetivamente observável.
- Pico de retenção.
- Scratch.
- Quantidade de buffers retidos.
- Buffers liberados.
- Unidades de trabalho.
- Quantidade e tamanho de provas.
- Custo de verificação e replay.

Não confundir RSS amostrado, memória Python rastreada e orçamento modelado.

Não ampliar limites para produzir resultados positivos.

## 9. Critérios de aprovação

A G.1 deverá demonstrar:

- Equivalência funcional nos casos homologados.
- Redução mensurável de retenção em cenários representativos.
- Ausência de liberação prematura.
- Preservação das dependências históricas.
- Contabilização segura de memória.
- Integridade e replay preservados.
- Compatibilidade com os contratos anteriores.
- Runtime integral preservado.
- Regressões aprovadas.
- Limitações restantes explicitamente documentadas.

Tentar resolver o bloqueio do Ichimoku em 2.000 observações.

Caso a solução dependa necessariamente da G.2, demonstrar tecnicamente essa dependência. Não improvisar segmentação ou ampliar cotas.

O bloqueio de canonicalização identificado na O12.6A deverá permanecer registrado para a G.2.

## 10. Preparação das próximas etapas

Documentar interfaces necessárias para:

- G.2 — Segmentação e compartilhamento de provas.
- G.3 — Processamento incremental.
- G.4 — Validação progressiva de escala.

Considerar compartilhamento futuro de indicadores entre estratégias, sem implementar cache global nesta autorização.

## 11. Restrições

- Não iniciar G.2, G.3, G.4 ou O12.7.
- Não modificar contratos históricos.
- Não alterar fórmulas aprovadas.
- Não aumentar arbitrariamente orçamentos.
- Não truncar históricos para obter aprovação.
- Não modificar CAS.
- Não implementar estado operacional de negociação.
- Não realizar refatoração geral.
- Não utilizar subagentes de IA.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests.
- Não modificar GeraSet ou Uni.mql5.
- Não realizar merge.

Utilizar testes direcionados durante o desenvolvimento e uma rodada consolidada ao final, evitando consumo redundante de recursos.

## 12. Entrega

Produzir:

- Relatório técnico da G.1.
- Documento de arquitetura e contratos experimentais.
- Matriz de equivalência.
- Resultados de testes.
- Comparação quantitativa antes/depois.
- Diagnóstico dos bloqueios restantes.
- Relação de arquivos criados e modificados.
- Recomendação fundamentada para continuidade.

Documentação em UTF-8.

Confirmar preservação dos 201 arquivos históricos e do catálogo 53/30.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana, sem iniciar automaticamente outra etapa.

Priorizar qualidade, segurança matemática e eficiência real. Não buscar aprovação artificial por flexibilização dos critérios.