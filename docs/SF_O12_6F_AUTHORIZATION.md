# MT5 Strategy Factory — SF-O12.6F
## Validação integrada, diagnóstico de escalabilidade e preparação operacional

SF-O12.6E aprovada tecnicamente offline.

### 1. Estado inicial esperado

- Projeto: `C:\estrategia`.
- Branch: `sf-o12-offline`.
- Commit aprovado: `3f662dc`.
- 1.007 testes distintos aprovados.
- 201 arquivos históricos protegidos.
- 53 indicadores públicos e 30 auxiliares privados.
- Git limpo e sincronizado.
- SF-O12.6F ainda não iniciada.
- SF-O12.7 não autorizada.

Conferir o estado real antes de implementar.

Registrar integralmente esta autorização em:

`docs/SF_O12_6F_AUTHORIZATION.md`

Preservar o documento para retomadas após interrupções ou compactações de contexto.

### 2. Documentação obrigatória

Consultar:

- `docs/SF_O12_6E_AUTHORIZATION.md`
- `docs/SF_O12_6E_SELECTIONS.md`
- `docs/SF_O12_6E_INVENTORY.json`
- `docs/SF_O12_6E_VALIDATION.json`
- `docs/SF_O12_6E_COST.json`
- `docs/SF_O12_6D_INTERACTIONS.md`
- `docs/SF_O12_6C_STRUCTURES.md`
- `docs/SF_O12_6B_SEQUENCES.md`
- `docs/SF_O12_6A_TEMPORAL.md`
- `docs/SF_O12_5F_3_CLOSURE.md`
- `docs/SF_O12_5F_2_RECURRENT.md`
- `docs/SF_O12_4_HISTORY.md`
- `docs/SF_SUCCESSOR_PLAN.md`

Inspecionar a fachada `indicator_library_v8.py` e os módulos pertinentes de planejamento, execução, orçamento, contexto, provas, indicadores e calendários.

Interromper diante de divergências relevantes.

### 3. Objetivo exclusivo

Consolidar as capacidades implementadas nas etapas A–E.

Avaliar:

- Integração funcional.
- Correção matemática.
- Causalidade.
- Compatibilidade de tipos.
- Retenção de históricos.
- Processamento incremental.
- Compartilhamento de cálculos.
- Custo de provas.
- Canonicalização.
- Escalabilidade.
- Preparação para memória operacional.

Não ampliar indiscriminadamente o catálogo de ferramentas.

Não iniciar refatoração geral do runtime.

Não iniciar SF-O12.7.

### 4. Inventário integrado

Consolidar inventário verificável das capacidades existentes:

- Aritmética e unidades.
- Expressões condicionais.
- Indicadores simples e compostos.
- Referências históricas.
- Calendários.
- Multitimeframe.
- Volume.
- Operadores temporais.
- Sequências booleanas.
- Estruturas de preço.
- Interações com níveis.
- Seleções temporais.
- Ichimoku causal.

Para cada capacidade, registrar:

- Contrato.
- Versão.
- Fórmula.
- Tipos.
- Dependências.
- Disponibilidade.
- Proveniência.
- Limites.
- Composições admissíveis.
- Restrições conhecidas.
- Situação da homologação.

Gerar inventário estruturado a partir das implementações quando possível.

Não manter inventários manuais divergentes do código.

### 5. Validação integrada

Demonstrar que ferramentas desenvolvidas separadamente funcionam em conjunto.

Priorizar combinações representativas de estratégias reais, sem criar EAs exclusivos.

Utilizar a fachada canônica mais recente.

Preservar contratos anteriores.

Não considerar suficiente a aprovação isolada de cada operador.

### 6. Casos integrados obrigatórios

Validar:

1. Distância entre mínima e média inferior a duas amplitudes anteriores.
2. Distância estrutural equivalente à amplitude de candle anterior.
3. Fechamento 2% abaixo da menor mínima de cinco candles anteriores, com exclusão explícita do candle analisado.
4. Projeção equivalente a 75% da amplitude de candle selecionado.
5. OBV acima de EMA do próprio OBV e inclinação positiva.
6. Toque em retração de 50% de amplitude diária anterior, fechamento acima do nível e filtro de duas médias.
7. Condição composta verdadeira durante três observações consecutivas.
8. Preço de referência 0,5% acima da máxima de candle identificado.
9. Distância percentual calculada sobre referência histórica.
10. Rompimento de máxima da sessão anterior.
11. Reteste de resistência estrutural confirmada.
12. Contagem de contatos independentes com suporte congelado.
13. Rejeição de banda de Bollinger conhecida previamente.
14. Cruzamento de médias filtrado por ADX.
15. ADX com períodos independentes e comparação em horários não consecutivos.
16. Amplitude mínima diferente conforme horário.
17. Rompimento da faixa dos primeiros três candles.
18. Volume relativo por horário e filtro de tendência.
19. Ichimoku H1 alinhado causalmente em decisão M5.
20. Referência mensal em condição M5.
21. Estrutura H1 confirmada e interação posterior M5.
22. Delta de indicador composto.
23. Rising/Falling sobre expressão matemática.
24. SlopeEndpoints e regressão linear, preservando a distinção.
25. BarsSince de evento de rompimento.
26. CountTrue de rejeições.
27. Condições booleanas com múltiplas proveniências.
28. Composição envolvendo calendário, volume, estrutura e seleção temporal.

Não declarar estratégias completas quando ainda dependerem de memória operacional, ordens, stops, targets, forming ou gerenciamento.

Os casos 2, 4, 8 e 9 representam exclusivamente cálculos de referência, não execução de ordens ou gerenciamento de posições.

### 7. Causalidade integrada

Verificar:

- Disponibilidade de candles fechados.
- Confirmação de pivôs e fractais.
- Conhecimento prévio dos níveis.
- Seleção histórica de indicadores.
- Alinhamento multitimeframe.
- Deslocamento gráfico do Ichimoku.
- Congelamento de referências.
- Identidade de eventos.
- Ausência de repetição artificial de eventos superiores.

Testar decisões imediatamente antes e depois da disponibilidade.

Adicionar dados futuros válidos e comprovar invariância dos resultados e provas anteriores.

Não utilizar dados futuros para reconstruir decisões históricas.

### 8. Disponibilidade e lacunas

Avaliar combinações envolvendo:

- Histórico insuficiente.
- Candle esperado ausente.
- Indicador indisponível.
- Volume indisponível.
- Ausência de estrutura.
- Ausência de evento.
- Sessão reduzida.
- Feriado.
- Pausa.
- Overnight.
- DST.
- Denominador zero.
- Limite computacional excedido.

Preservar distinção entre false, ausência e erro.

Não substituir Missing por zero.

Não pular lacunas silenciosamente.

Identificar quais indicadores de janela finita poderiam recuperar disponibilidade após uma janela íntegra e quais dependem de estado recursivo.

Não implementar recuperação genérica nesta autorização.

### 9. Diagnósticos históricos obrigatórios

Investigar os gargalos já registrados:

A. O12.5F.3: dez cenários bloqueados em 5.000 observações.

B. O12.6A: limite de canonicalização de 1 MiB atingido após 1.211 provas.

C. O12.6E: bloqueio de memória do Ichimoku em 2.000 observações.

D. Retenção de vetores completos.

E. Retenção de estados intermediários.

F. Repetição de provas e metadados.

G. Custo de avaliação histórica de expressões compostas.

H. Restrições de composição e demanda de buffers.

Utilizar evidências anteriores como referência.

Reproduzir seletivamente os gargalos relevantes.

Não repetir indiscriminadamente todas as medições históricas.

### 10. Separação dos custos

Identificar custos de:

- Leitura e validação de dados.
- Calendário.
- Contexto.
- Planejamento.
- Construção de indicadores.
- Vetores.
- Estados recursivos.
- Expressões.
- Consultas históricas.
- Provas.
- Hashes.
- Canonicalização.
- Verificação.
- Replay.

Separar:

- Tempo de processamento.
- Memória modelada.
- Memória efetivamente observada, quando mensurável.
- Volume de evidências.
- Trabalho computacional.

Não apresentar memória modelada como RSS.

### 11. Retenção de históricos

Investigar quais componentes realmente precisam manter:

- Histórico completo.
- Janela móvel.
- Últimas N observações.
- Estado recursivo.
- Checkpoints.
- Referências congeladas.
- Estruturas confirmadas.
- Provas históricas.

Identificar retenções desnecessárias.

Distinguir dependência matemática de exigência de auditoria.

Não truncar estados recursivos.

Não descartar referências necessárias.

Não reduzir histórico arbitrariamente para fazer testes passarem.

### 12. Processamento incremental

Avaliar arquitetura capaz de atualizar resultados a cada nova observação.

Investigar:

- SMA e somas móveis.
- EMA.
- SMMA.
- RSI.
- ATR.
- ADX.
- MACD.
- Bollinger.
- Donchian.
- OBV.
- VWAP.
- SAR.
- Supertrend.
- HiLo.
- Ichimoku.
- Sequências booleanas.
- Pivôs confirmados.
- Interações.
- Seleções temporais.

Distinguir:

- Indicadores com atualização incremental simples.
- Indicadores que exigem estruturas auxiliares.
- Indicadores recursivos.
- Indicadores dependentes de origem explícita.
- Operadores que exigem retenção histórica específica.

Não alterar fórmulas aprovadas.

Não presumir equivalência entre processamento incremental e processamento integral.

### 13. Provas de conceito limitadas

Autoriza-se criar protótipos offline isolados exclusivamente para avaliar alternativas arquiteturais.

Priorizar:

- Média móvel com janela limitada.
- EMA com estado incremental.
- Extremos móveis.
- Sequências booleanas incrementais.
- Compartilhamento de registros de prova.

Comparar resultados com a implementação integral aprovada.

Registrar diferenças de precisão, disponibilidade, identidade e custo.

Não integrar protótipos ao runtime canônico.

Não substituir contratos existentes.

Não criar infraestrutura paralela permanente.

Se o protótipo exigir mudanças amplas, interromper e apresentar proposta.

### 14. Precisão e equivalência

Avaliar:

- Decimal e float.
- Arredondamentos.
- Ordem das operações.
- Erros acumulados.
- Warmup.
- Sementes recursivas.
- Checkpoints.
- Reinicialização.
- Lacunas.
- Continuidade entre sessões.

Não introduzir tolerâncias arbitrárias para esconder divergências.

Classificar equivalência como:

- Exata.
- Numericamente equivalente dentro de critério previamente fundamentado.
- Divergente.
- Inconclusiva.

Preservar fórmulas e convenções congeladas.

### 15. Compactação das provas

Investigar alternativas para reduzir:

- Duplicação de observações.
- Duplicação de expressões.
- Duplicação de calendários.
- Duplicação de metadados.
- Duplicação de dependências.
- Repetição de canonicalização.

Avaliar:

- Registros imutáveis compartilhados.
- Referências por identidade.
- Grafos de dependências.
- Segmentação de evidências.
- Provas resolvíveis por demanda.
- Checkpoints verificáveis.

Não substituir provas completas por hashes isolados.

Não enfraquecer verificação de integridade.

Não confundir compactação com descarte de evidências.

Não alterar CAS nesta etapa.

### 16. Compartilhamento entre estratégias

Avaliar possibilidade futura de compartilhar:

- Dados OHLC.
- Calendários.
- Volume.
- Indicadores equivalentes.
- Buffers.
- Expressões.
- Resultados intermediários.
- Estados incrementais.

Considerar chaves incluindo:

- Instrumento.
- Timeframe.
- Dataset.
- Calendário.
- Fórmula.
- Versão.
- Parâmetros.
- Proveniência.
- Política de disponibilidade.
- Origem e warmup.

Não compartilhar resultados incompatíveis.

Não implementar cache global de produção.

Não compartilhar estados operacionais entre estratégias.

### 17. Experimento de compartilhamento

Criar conjunto sintético limitado de expressões ou candidatos com dependências parcialmente repetidas.

Avaliar tamanhos:

- 1.
- 10.
- 32.
- 100.

Medir:

- Dependências declaradas.
- Dependências únicas.
- Cálculos potencialmente reutilizáveis.
- Taxa de compartilhamento.
- Economia potencial de memória.
- Custo de identificação.

Utilizar 1.000 candidatos apenas para projeção estrutural ou diagnóstico estático, se permitido pelos limites.

Não executar lote nativo.

Não alegar capacidade real de 1.000 estratégias com base em projeções.

### 18. Escala de históricos

Avaliar níveis progressivos:

- 600 observações.
- 2.000 observações.
- 5.000 observações.
- 10.000 observações.
- 50.000 observações.
- 100.000 observações.

Os níveis superiores destinam-se a diagnósticos estáticos ou protótipos isolados quando o runtime canônico não os admitir.

Não elevar cotas para alcançar tamanhos maiores.

Não insistir em execuções cuja inviabilidade já esteja demonstrada.

Separar resultados efetivamente medidos de projeções.

Considerar cenários futuros de centenas de milhares de candles e múltiplos anos.

Não declarar esses cenários homologados.

### 19. Cenários de desempenho

Selecionar conjunto representativo:

- Indicador simples.
- Indicador recursivo.
- Indicador composto.
- Múltiplos buffers.
- Volume.
- Ichimoku.
- Sequências.
- Estruturas.
- Interações.
- Seleção temporal.
- Multitimeframe.
- Composição complexa.

Registrar:

- Tamanho do histórico.
- Quantidade de dependências.
- Trabalho.
- Entradas modeladas.
- Provas.
- Bytes canonicalizados.
- Tempo.
- Resultado.
- Motivo de bloqueio.

Utilizar repetições limitadas para medições críticas.

Não consumir recursos com benchmarks redundantes.

### 20. Preservação dos orçamentos

Manter:

- 2.000.000 unidades de trabalho.
- 100.000 entradas modeladas.
- 512 bytes estimados por entrada.
- 4.096 registros temporais combinados.
- 4.096 unidades de expansão conjunta.
- 1 MiB de canonicalização temporal.
- 128 KiB por valor canonicalizado.

Preservar demais limites dos perfis existentes.

Não criar mecanismos para contornar cotas.

Qualquer proposta de alteração futura deverá apresentar justificativa, riscos, medições e critérios de segurança.

### 21. Avaliação arquitetural

Comparar alternativas:

A. Manutenção do processamento integral atual.

B. Retenção seletiva orientada pela demanda.

C. Processamento incremental com estados.

D. Processamento segmentado com checkpoints.

E. Compartilhamento entre estratégias.

F. Arquitetura híbrida combinando alternativas anteriores.

Para cada alternativa, apresentar:

- Benefícios.
- Complexidade.
- Riscos.
- Compatibilidade.
- Precisão.
- Rastreabilidade.
- Memória.
- Tempo.
- Custo de implementação.
- Dependências.
- Estratégia de migração.
- Possibilidade de rollback.

Não selecionar arquitetura exclusivamente pela velocidade.

### 22. Preparação para SF-O12.7

Avaliar como as ferramentas atuais poderão ser consumidas por:

- Memória de sinal.
- Candle de sinal.
- Preço de entrada.
- Stop inicial.
- Risco inicial.
- Estado da posição.
- Lucro da posição.
- Barras desde entrada.
- Eventos operacionais.
- Contadores.
- Referências congeladas.
- Estados independentes por estratégia.

Distinguir estado matemático de indicador e estado operacional de negociação.

Identificar interfaces e dependências necessárias.

Não implementar memória operacional.

Não criar máquina de estados de negociação.

### 23. Preparação para geração MQL5

Realizar avaliação conceitual de viabilidade de tradução das capacidades A–E.

Classificar:

- Tradução direta.
- Tradução mediante funções auxiliares.
- Tradução mediante buffers.
- Tradução mediante estado incremental.
- Tradução dependente de calendário.
- Tradução dependente de dados específicos.
- Tradução ainda não demonstrada.

Identificar incompatibilidades potenciais.

Não gerar código MQL5.

Não compilar.

Não executar backtests.

Não declarar equivalência com MT5, Profit ou TradingView.

### 24. Setup019 e referências anteriores

Preservar integralmente a matriz Setup019.

Consolidar a cobertura das referências de estratégias anteriores.

Classificar requisitos como:

- Implementados.
- Disponíveis por composição.
- Parcialmente atendidos.
- Dependentes de O12.7.
- Dependentes de O12.8.
- Dependentes de O12.9.
- Dependentes de homologação nativa.
- Dependentes de esclarecimento da fórmula original.

Não inventar regras.

Não implementar EAs exclusivos.

Não declarar setups completos prematuramente.

### 25. Critérios de aceite

A. Inventário integrado consistente com o código.

B. Preservação dos 53 indicadores públicos.

C. Preservação dos 30 auxiliares privados.

D. Preservação dos contratos congelados.

E. Validação dos 28 casos integrados.

F. Causalidade multitimeframe.

G. Conhecimento prévio de níveis.

H. Confirmação causal de estruturas.

I. Disponibilidade de seleções temporais.

J. Ichimoku sem lookahead.

K. Preservação de tipos e unidades.

L. Proveniência preservada.

M. Tratamento explícito de lacunas.

N. Invariância diante de futuro válido.

O. Verificação de integridade.

P. Replay causal.

Q. Diagnóstico dos bloqueios em 5.000 observações.

R. Diagnóstico da canonicalização após 1.211 provas.

S. Diagnóstico do bloqueio Ichimoku.

T. Separação dos custos computacionais.

U. Inventário de retenção histórica.

V. Avaliação de estados recursivos.

W. Avaliação de processamento incremental.

X. Comparação com processamento integral.

Y. Diagnóstico de precisão.

Z. Avaliação de compactação de provas.

AA. Compartilhamento potencial entre estratégias.

AB. Experimento estrutural de candidatos.

AC. Medições progressivas de históricos.

AD. Separação entre medições e projeções.

AE. Preservação dos orçamentos.

AF. Avaliação de alternativas arquiteturais.

AG. Proposta fundamentada de evolução.

AH. Preparação para memória operacional.

AI. Avaliação conceitual de tradução MQL5.

AJ. Preservação da matriz Setup019.

AK. Preservação dos 1.007 testes anteriores.

AL. Integridade dos 201 arquivos históricos.

AM. Preservação de CAS e templates.

AN. Ausência de execução nativa.

AO. Autorização integral preservada.

AP. Roadmap atualizado.

AQ. Commit e push confirmados.

AR. SF-O12.7 não iniciada.

Classificar cada item como:

- Funcional aprovado.
- Diagnóstico concluído.
- Bloqueio de capacidade.
- Funcionalidade adiada.
- Não aplicável.

Não confundir diagnóstico concluído com gargalo resolvido.

### 26. Correções permitidas

Autoriza-se corrigir defeitos localizados identificados pela validação integrada, desde que:

- Não alterem contratos congelados.
- Não modifiquem fórmulas aprovadas.
- Não exijam migração.
- Não ampliem cotas.
- Não introduzam refatoração ampla.
- Possuam testes específicos.
- Preservem compatibilidade.

Caso a correção exija mudança estrutural, apresentar diagnóstico e aguardar autorização.

### 27. Recomendação obrigatória de continuidade

Ao final, recomendar fundamentadamente uma das opções:

1. Encerrar O12.6 e avançar para O12.7, mantendo pendências de escala com plano e marco obrigatório de resolução.

2. Criar subetapa específica de escalabilidade antes da O12.7.

3. Executar correções arquiteturais limitadas antes do encerramento da O12.6.

4. Suspender avanço diante de bloqueio estrutural relevante.

Apresentar evidências e consequências de cada opção.

Não iniciar automaticamente a alternativa recomendada.

### 28. Fora do escopo

Não implementar:

- Refatoração geral do runtime.
- Novo motor de execução.
- Cache global de produção.
- Migração de contratos.
- Memória operacional.
- Ordens.
- Stops.
- Targets operacionais.
- Gerenciamento de risco.
- Motor criativo.
- Algoritmos genéticos.
- Interface gráfica.
- Geração MQL5.
- Renko.
- Tick replay.
- Novas capacidades de forming.

### 29. Restrições

Preservar:

- Os 1.007 testes anteriores.
- Os 201 arquivos históricos.
- O catálogo 53/30.
- Contratos.
- Fórmulas.
- Calendários.
- Datasets.
- Identidades.
- CAS.
- Templates MQL5.
- Evidências anteriores.

Não utilizar:

- Subagentes de IA.
- MCPs do MT5.
- Instalação Rico.
- Compilações nativas.
- Backtests nativos.
- Paralelismo nativo.

Não modificar GeraSet ou Uni.mql5.

Não alterar branches protegidas.

Não realizar merge automático.

### 30. Economia de recursos

Priorizar inspeção dirigida, testes específicos e experimentos representativos.

Não repetir a suíte integral a cada alteração.

Não repetir benchmarks sem justificativa.

Realizar rodada consolidada final das regressões pertinentes.

Não perseguir perfeição arquitetural.

O objetivo é identificar decisões que realmente afetarão a capacidade futura da Factory.

### 31. Documentação

Produzir:

- `docs/SF_O12_6F_AUTHORIZATION.md`
- `docs/SF_O12_6F_INTEGRATION.md`
- `docs/SF_O12_6F_VALIDATION.json`
- `docs/SF_O12_6F_SCALE_DIAGNOSTIC.md`
- `docs/SF_O12_6F_COST.json`
- `docs/SF_O12_6F_ARCHITECTURE_OPTIONS.md`

Documentar protótipos e evidências adicionais quando necessários.

Utilizar UTF-8.

Atualizar roadmap de forma aditiva.

### 32. GitHub

Após validação satisfatória:

- Revisar diff.
- Conferir whitespace.
- Conferir hashes históricos.
- Criar commit específico.
- Enviar para `sf-o12-offline`.
- Confirmar sincronização.
- Preservar Git limpo.
- Não realizar merge.

### 33. Relatório final

Apresentar:

1. Estado inicial.
2. Inventário integrado.
3. Resultados dos 28 casos.
4. Cobertura funcional.
5. Causalidade.
6. Disponibilidade.
7. Tipagem.
8. Proveniência.
9. Correções localizadas.
10. Gargalos reproduzidos.
11. Causas identificadas.
12. Retenção histórica.
13. Estados recursivos.
14. Processamento incremental.
15. Protótipos realizados.
16. Precisão e equivalência.
17. Compactação de provas.
18. Compartilhamento entre estratégias.
19. Medições.
20. Projeções identificadas separadamente.
21. Limites e bloqueios.
22. Alternativas arquiteturais.
23. Arquitetura recomendada.
24. Estimativa relativa de esforço.
25. Riscos de adiar a escalabilidade.
26. Preparação para O12.7.
27. Viabilidade conceitual MQL5.
28. Cobertura Setup019.
29. Resultados A–AR.
30. Total de testes distintos.
31. Integridade histórica.
32. Arquivos criados e modificados.
33. Autorização preservada.
34. Commit e push.
35. Estado final do Git.
36. Recomendação fundamentada de continuidade.

Encerrar após SF-O12.6F.

Aguardar avaliação humana.

Não iniciar automaticamente SF-O12.7 nem qualquer refatoração recomendada.