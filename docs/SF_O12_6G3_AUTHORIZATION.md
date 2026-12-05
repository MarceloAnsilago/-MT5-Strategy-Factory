# AUTORIZAÇÃO — SF-O12.6G.3

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 6e76f21.
- 1.255 testes distintos aprovados.
- 201 arquivos históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- G.1, G.2 e G.2.1 aprovadas experimentalmente offline.
- Runtime integral preservado.
- G.4 e O12.7 não autorizadas.

Consultar obrigatoriamente os relatórios, contratos, diagnósticos, medições e validações da F, G.1, G.2 e G.2.1.

Preservar esta autorização integral em documento próprio.

## 2. Objetivo

Implementar arquitetura experimental, versionada e opt-in de processamento matemático incremental para indicadores e operadores selecionados.

Reduzir retenção de vetores, recomputação e scratch, preservando equivalência matemática, causalidade, disponibilidade, integridade e replay.

O runtime integral continuará sendo referência e mecanismo de rollback.

Integrar a arquitetura experimental ao fluxo de evidências da G.2.1 sem alterar os contratos anteriores.

## 3. Diagnóstico inicial

Classificar os indicadores e operadores existentes conforme sua possibilidade de processamento incremental:

- Estados recorrentes.
- Janelas deslizantes.
- Extremos móveis.
- Acumuladores.
- Indicadores compostos.
- Operadores temporais.
- Indicadores que exigem histórico adicional.
- Indicadores cuja ordem matemática impede substituição direta por recorrência.

Identificar dependências, memória mínima necessária, seeds, warmup, precisão e custo de atualização.

Não assumir que uma fórmula matematicamente equivalente em aritmética exata produzirá o mesmo resultado sob Decimal de precisão finita.

## 4. Implementação prioritária

Selecionar um conjunto representativo de componentes com viabilidade demonstrável, priorizando:

- EMA.
- SMMA.
- SMA.
- SUM.
- CUMSUM.
- Highest e Lowest.
- Donchian.
- CountTrue.
- ConsecutiveTrue.
- AllTrue e AnyTrue.
- OBV.
- Indicadores compostos dependentes dos componentes homologados.

A lista é uma prioridade de investigação, não obrigação de converter todos os componentes.

Avaliar RSI, ADX, ATR, DEMA, TEMA e outros indicadores recorrentes somente quando houver demonstração de equivalência e viabilidade dentro do escopo.

Manter fallback integral explícito para componentes não homologados.

Não converter indiscriminadamente os 53 indicadores.

## 5. Precisão matemática obrigatória

Reproduzir e considerar o contraexemplo SMA registrado na F:

- Valores: 1e25, 1e-20, -1e25, 7.
- Período: 3.
- Divergência entre soma deslizante e cálculo congelado.

Não aceitar a soma deslizante como substituição automaticamente equivalente.

Quando a recorrência alterar resultados:

- Preservar a ordem matemática original.
- Utilizar janela limitada com recomputação exata, quando vantajoso.
- Manter fallback integral quando necessário.
- Documentar limitações.

Não introduzir tolerâncias arbitrárias.

Não converter Decimal para float.

Preservar o ATR legado conforme seu contrato atual, sem mudança silenciosa de precisão.

## 6. Estados e checkpoints

Desenvolver contrato explícito para estados matemáticos incrementais.

Considerar:

- Identidade do indicador e versão da fórmula.
- Instrumento e timeframe.
- Parâmetros.
- Dataset e revisão.
- Calendário.
- Proveniência.
- Contexto Decimal.
- Seed.
- Warmup.
- Origem da série.
- Última observação processada.
- Estado acumulado.
- Janela histórica necessária.
- Dependências compostas.
- Disponibilidade.
- Identidade e integridade do checkpoint.

Permitir retomada verificável a partir de checkpoint compatível.

Não aceitar checkpoints incompatíveis, adulterados, incompletos ou causalmente inválidos.

Não introduzir estado operacional de ordens ou posições, pertencente à O12.7.

## 7. Lacunas e continuidade

Preservar a política atual de indisponibilidade.

Testar:

- Histórico insuficiente.
- Candle esperado ausente.
- Lacunas reais.
- Sessões e feriados.
- Revisão de histórico.
- Observações duplicadas.
- Observações fora de ordem.
- Retomada de checkpoint.
- Alteração de prefixo.
- Extensão válida de histórico.

Não implementar recuperação silenciosa, preenchimento artificial ou reseed não autorizado.

## 8. Composição e demanda

Demonstrar processamento incremental em cadeias representativas.

Exemplos:

- EMA de EMA.
- OBV seguido de EMA.
- Delta seguido de SMA.
- Extremos móveis alimentando condições estruturais.
- Sequências booleanas.
- Composição multitimeframe quando causalmente admissível.

Preservar consultas históricas necessárias e identidade de eventos.

Não liberar estados ou observações ainda exigidos por consumidores posteriores.

Quando houver fallback integral em uma cadeia, contabilizar integralmente seus custos.

## 9. Integração com evidências

Utilizar a arquitetura G.2.1 quando tecnicamente compatível.

Preservar:

- Produção progressiva.
- Referências resolvíveis.
- Integridade dos segmentos.
- Limites cumulativos.
- Verificação.
- Replay.
- Atomicidade da publicação.

Não substituir provas por hashes isolados.

Checkpoints devem possuir evidência verificável de origem e continuidade.

Não modificar CAS existente.

## 10. Equivalência

Comparar com o runtime integral e demais opções experimentais nos cenários em que forem disponíveis.

Exigir igualdade de:

- Valores.
- Tipos.
- Precisão.
- Disponibilidade.
- Warmup.
- Causalidade.
- Identidade de eventos.
- Proveniência.
- Semântica das evidências.

Testar séries:

- Crescentes.
- Decrescentes.
- Constantes.
- Alternadas.
- Com valores extremos.
- Com cancelamento numérico.
- Com diferentes períodos.
- Com lacunas.
- Com checkpoints em diferentes posições.

Utilizar oráculos independentes quando a referência integral não conseguir concluir.

Não alegar equivalência universal baseada apenas em fixtures.

## 11. Medições

Realizar comparações pertinentes em:

- 600 observações.
- 2.000 observações.
- 5.000 observações, quando admissíveis.
- 10.000 observações somente em sondas direcionadas justificadas.

A homologação ampla de escala pertence à G.4.

Medir:

- Tempo de atualização.
- Tempo total de avaliação.
- Memória modelada.
- Pico Python rastreado.
- RSS amostrado.
- Scratch.
- Vetores retidos.
- Tamanho dos estados.
- Tamanho dos checkpoints.
- Trabalho acumulado.
- Evidências produzidas.
- Custo de verificação e replay.

Distinguir ganhos matemáticos, ganhos de retenção e custos de armazenamento.

Não extrapolar benchmarks isolados para capacidade de produção.

## 12. Critérios de aprovação

Demonstrar:

A. Equivalência exata nos componentes selecionados.

B. Redução mensurável de memória ou recomputação.

C. Checkpoints verificáveis e retomada determinística.

D. Preservação de causalidade e disponibilidade.

E. Tratamento explícito de lacunas e incompatibilidades.

F. Integração com o fluxo de evidências.

G. Fallback integral seguro.

H. Preservação dos 28 casos integrados.

I. Regressões aprovadas.

J. Diagnóstico atualizado dos bloqueios em 5.000 observações.

K. Relação explícita de indicadores homologados, não homologados e parcialmente incrementais.

Não considerar obrigatório resolver todos os limites de escala nesta etapa.

## 13. Limites de escopo

Não transformar a G.3 em reimplementação completa da biblioteca.

Priorizar uma arquitetura extensível e componentes representativos com ganhos demonstráveis.

Não implementar cache global entre estratégias.

Preparar interfaces para compartilhamento futuro, considerando identidade matemática, dataset, parâmetros, calendário, precisão e proveniência.

Caso surja impedimento estrutural, apresentar diagnóstico antes de ampliar o escopo.

Evitar otimização ilimitada.

## 14. Restrições

- Não iniciar G.4 ou O12.7.
- Não modificar contratos históricos.
- Não alterar fórmulas silenciosamente.
- Não ampliar arbitrariamente cotas.
- Não truncar históricos.
- Não descartar evidências necessárias.
- Não modificar CAS existente.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests.
- Não realizar merge.

Utilizar testes direcionados durante desenvolvimento e uma rodada consolidada final.

## 15. Entrega

Produzir:

- Relatório técnico.
- Arquitetura e contrato incremental.
- Inventário de componentes homologados.
- Matriz de equivalência.
- Testes de checkpoints.
- Medições comparativas.
- Diagnóstico de bloqueios restantes.
- Recomendação fundamentada para G.4.

Validar efetivamente UTF-8.

Preservar os 201 históricos, catálogo 53/30, 1.255 testes anteriores e runtimes integral/G.1/G.2/G.2.1.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana, sem iniciar automaticamente a próxima etapa.

Priorizar precisão matemática, escalabilidade real e qualidade, evitando aprovação artificial e perfeccionismo desnecessário.