# AUTORIZAÇÃO — SF-O12.6G.4

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 19e7314.
- 1.328 testes distintos aprovados.
- 201 arquivos históricos preservados.
- Catálogo 53 indicadores públicos e 30 componentes privados.
- G.1, G.2, G.2.1 e G.3 aprovadas experimentalmente offline.
- Runtime integral preservado.
- O12.7 não autorizada.

Consultar os relatórios, arquiteturas, inventários, matrizes, medições e validações da F e de todas as subetapas G.

Preservar esta autorização integral em documento próprio.

## 2. Objetivo

Realizar homologação progressiva e delimitada da arquitetura experimental de escalabilidade.

Estabelecer capacidade efetivamente demonstrada, limitações, custos, condições de utilização e critérios de escolha entre os runtimes disponíveis.

Preparar o encerramento técnico da O12.6, sem alegar homologação universal ou capacidade de produção não demonstrada.

## 3. Inventário de capacidades

Consolidar:

- Runtime integral.
- Retenção seletiva G.1.
- Segmentação G.2.
- Fluxo progressivo G.2.1.
- Processamento incremental G.3.

Identificar vantagens, desvantagens, compatibilidade, fallback e limitações de cada opção.

Distinguir indicadores integralmente incrementais, parcialmente incrementais, pointwise e integrais.

Não confundir estados matemáticos autônomos testados com operadores efetivamente integrados ao grafo.

## 4. Matriz progressiva de escala

Avaliar cenários representativos de:

- SMA.
- EMA.
- DEMA.
- OBV + EMA.
- ADX independente.
- Bollinger.
- Donchian.
- Ichimoku.
- Delta + SMA.
- Operadores temporais.
- Estruturas e interações históricas.
- Composições multitimeframe.
- Cadeias com fallback integral.

Utilizar níveis de:

- 600 observações.
- 2.000 observações.
- 5.000 observações.
- 10.000 observações, somente quando admissíveis.
- Tamanhos superiores somente diante de capacidade previamente demonstrada.

Não executar cenários cujo limite inferior comprovado já exceda as cotas.

Registrar separadamente bloqueios estáticos e bloqueios efetivamente observados.

Não repetir indiscriminadamente medições históricas.

## 5. Medições representativas

Selecionar um conjunto reduzido de cenários para medições repetidas, suficientes para identificar variabilidade básica.

Medir:

- Tempo de avaliação.
- Tempo de verificação.
- Tempo de replay.
- Pico modelado.
- Pico Python rastreado.
- RSS amostrado.
- Scratch.
- Vetores retidos.
- Estados matemáticos.
- Checkpoints.
- Evidências.
- Armazenamento.
- Trabalho acumulado.

Separar medições instrumentadas e não instrumentadas.

Não confundir ganhos matemáticos isolados com capacidade do runtime completo.

## 6. Gargalos prioritários

Investigar os limites restantes:

- Crescimento O(n) dos metadados e calendário.
- Retenção histórica.
- Evidências cumulativas de 1 MiB.
- Auditoria linear de checkpoints.
- Custos de cadeias compostas.
- Fallback integral.
- Limite de trabalho.
- Custos de resolução e replay.

Identificar quais gargalos impedem funcionalidades previstas na O12.7 e quais pertencem à futura escalabilidade de produção.

Não iniciar uma nova arquitetura apenas porque algum cenário maior permanece bloqueado.

## 7. Intervenções permitidas

Autorizar exclusivamente correções localizadas necessárias à homologação:

- Erros de contabilização.
- Falhas de integridade.
- Defeitos de fallback.
- Retenção indevida demonstrada.
- Trabalho comprovadamente redundante.
- Problemas de instrumentação.
- Falhas de compatibilidade.

Preservar contratos e evidências históricas.

Caso seja necessário redesenho estrutural, apresentar proposta separada antes de implementar.

Não ampliar cotas para produzir aprovação.

## 8. Equivalência e integridade

Preservar:

- Valores e tipos.
- Ordem matemática.
- Precisão.
- Seeds e warmup.
- Causalidade.
- Disponibilidade.
- Proveniência.
- Identidade de eventos.
- Integridade das evidências.
- Verificação e replay.
- Checkpoints verificáveis.
- Fallback integral.

Comparar com referências disponíveis.

Utilizar oráculos independentes quando necessário.

Não alegar equivalência com resultados inexistentes de runtimes bloqueados.

## 9. Capacidade futura da Factory

Produzir diagnóstico fundamentado sobre os requisitos para avaliação futura de:

- 10.000 candles.
- 50.000 candles.
- 100.000 candles.
- Múltiplas estratégias.
- Compartilhamento de indicadores entre candidatos.
- Processamento paralelo.
- Reutilização de estados matemáticos.

Distinguir capacidade medida, estimativa fundamentada e requisito arquitetural futuro.

Não implementar scheduler global, cache entre candidatos ou paralelização nesta autorização.

Registrar essas necessidades no roadmap apropriado.

## 10. Critérios de encerramento da O12.6

Demonstrar:

A. Preservação dos 28 casos integrados.

B. Equivalência nos componentes incrementais homologados.

C. Integridade e replay.

D. Fallback seguro.

E. Capacidade demonstrada em históricos representativos.

F. Limites e bloqueios explicitamente classificados.

G. Ausência de regressões nos contratos anteriores.

H. Condições suficientes para desenvolvimento offline da O12.7.

I. Roadmap das necessidades futuras de escalabilidade.

Não exigir que todos os indicadores concluam 10.000 ou 100.000 candles para encerrar esta etapa.

A aprovação deverá ser restrita ao que foi efetivamente demonstrado.

## 11. Preparação da O12.7

Documentar as interfaces e requisitos necessários para:

- Memória de eventos.
- Identidade e deduplicação de eventos multitimeframe.
- Memória do candle de sinal.
- Estados operacionais.
- Transições determinísticas.
- Persistência e restauração.
- Separação entre estado matemático e estado operacional.

Não implementar essas funcionalidades.

## 12. Restrições

- Não iniciar O12.7.
- Não alterar fórmulas aprovadas.
- Não modificar contratos históricos.
- Não ampliar arbitrariamente cotas.
- Não truncar históricos.
- Não descartar provas necessárias.
- Não modificar CAS.
- Não implementar cache global.
- Não implementar scheduler de produção.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests.
- Não realizar merge.

Utilizar testes direcionados e uma rodada consolidada final.

## 13. Entrega

Produzir:

- Relatório técnico G.4.
- Matriz de capacidade.
- Inventário consolidado de runtimes.
- Matriz de equivalência.
- Medições e limitações.
- Diagnóstico dos gargalos restantes.
- Proposta de encerramento da O12.6.
- Documento de preparação da O12.7.
- Roadmap atualizado.

Validar efetivamente UTF-8.

Preservar os 201 históricos, catálogo 53/30, 1.328 testes anteriores e todos os runtimes aprovados.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não declarar formalmente a O12.6 encerrada sem aprovação humana.

Priorizar qualidade, integridade matemática e avanço sustentável. Evitar otimização ilimitada e aprovação artificial.