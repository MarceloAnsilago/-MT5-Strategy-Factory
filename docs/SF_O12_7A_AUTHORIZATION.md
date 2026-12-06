# AUTORIZAÇÃO — SF-O12.7A — Identidade e consumo único de eventos

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit documental: e026a1e.
- Base técnica aprovada: bc1837a.
- 1.335 testes distintos aprovados.
- 201 arquivos históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.6 formalmente encerrada com ressalvas de capacidade.
- O12.7 ainda não iniciada.

Conferir Git, remoto, integridade e estado do workspace antes de implementar.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- docs/SF_O12_RETOMADA_2026_12_06.md
- docs/SF_O12_6_CLOSURE.md
- docs/SF_O12_6G4_O12_7_PREPARATION.md
- docs/SF_O12_6G4_REPORT.md
- docs/SF_O12_6F_INTEGRATION.md
- docs/SF_O12_6F_COST.json
- docs/SF_SUCCESSOR_PLAN.md

Consultar os contratos de origem das interfaces utilizadas.

## 2. Objetivo

Implementar contrato experimental versionado e opt-in para identidade, admissão, ordenação e consumo único de eventos de estratégia.

Estabelecer a fundação da memória operacional, sem implementar ordens, posições, gerenciamento financeiro ou máquina operacional completa.

Preservar integralmente os contratos matemáticos existentes.

## 3. Contrato de evento

Definir representação imutável e verificável contendo, conforme aplicável:

- Versão do contrato.
- Identidade da estratégia.
- Versão e identidade da instância da estratégia.
- Identidade da regra ou condição produtora.
- Tipo de evento.
- Instrumento.
- Timeframe nativo.
- Identidade da consulta.
- Âncora temporal nativa.
- Instante de origem.
- Instante de confirmação.
- Instante de disponibilidade.
- Instante da decisão consumidora.
- Dataset e revisão.
- Calendário e versão.
- Proveniência.
- Identidade da evidência resolvível.
- Identidade determinística do evento.

Distinguir identidade estável do acontecimento de identidade da consulta consumidora.

O horário de uma nova consulta não deverá, isoladamente, produzir nova identidade de evento.

Não utilizar igualdade numérica como prova de identidade.

## 4. Eventos versus condições persistentes

Distinguir explicitamente:

- Condição verdadeira persistente.
- Transição de falso para verdadeiro.
- Cruzamento confirmado.
- Evento estrutural confirmado.
- Evento de interação com nível.
- Evento temporal discreto.
- Ausência de evento.
- Indisponibilidade de dados.

Uma condição verdadeira não constitui automaticamente um novo evento.

Não transformar todas as condições persistentes em eventos de borda.

Preservar a possibilidade futura de estratégias com reentrada por condição persistente, mediante política operacional explícita.

Não implementar essa política de negociação nesta etapa.

## 5. Deduplicação multitimeframe

Reproduzir o diagnóstico registrado na O12.6F:

- Evento confirmado no H1.
- Consulta consumidora no M5 às 10:00.
- Nova consulta às 10:05.
- Mesma identidade nativa.

Demonstrar:

- Primeiro consumo válido.
- Consultas posteriores reconhecidas como o mesmo evento.
- Ausência de consumo duplicado.
- Novo evento nativo reconhecido independentemente.
- Separação entre instrumentos.
- Separação entre estratégias e instâncias.
- Separação entre regras consumidoras quando explicitamente prevista no contrato.

Não deduplicar eventos distintos apenas porque compartilham horário, valor ou direção.

Definir claramente o namespace de consumo.

## 6. Admissão e causalidade

Aceitar somente eventos derivados de resultados disponíveis, auditados e verificáveis.

Rejeitar:

- Resultado bloqueado por capacidade.
- Resultado indisponível.
- Evidência ausente.
- Evidência adulterada.
- Evento ainda não confirmado.
- Disponibilidade posterior à decisão.
- Origem incompatível.
- Instrumento ou timeframe incompatível.
- Revisão de dataset incompatível.
- Identidade inconsistente.
- Evento sem vínculo com a condição produtora.

Não interpretar Missing como False.

Não interpretar resultado bloqueado como ausência legítima de evento.

Preservar distinção entre rejeição, indisponibilidade, duplicação e consumo aceito.

## 7. Registro mínimo de consumo

Implementar registro experimental limitado em memória.

Definir:

- Identidade do evento.
- Namespace consumidor.
- Estado do consumo.
- Ordem determinística.
- Resultado da tentativa.
- Referência à evidência.
- Invariantes de unicidade.

Uma repetição da mesma operação deverá ser idempotente.

Falha de admissão não poderá marcar evento como consumido.

Falha por orçamento não poderá produzir consumo parcial.

Não implementar persistência definitiva ou restauração operacional, pertencentes à O12.7D.

Não prometer consumo exatamente uma vez após reinício nesta etapa.

## 8. Ordenação e simultaneidade

Definir política determinística para:

- Eventos simultâneos.
- Eventos de diferentes timeframes.
- Eventos de compra e venda simultâneos.
- Eventos provenientes de regras distintas.
- Eventos recebidos fora de ordem.
- Eventos antigos consultados posteriormente.

A ordenação não deverá antecipar disponibilidade.

Não resolver conflitos financeiros ou escolher automaticamente direção de negociação.

A prioridade operacional de ordens pertence às etapas futuras.

## 9. Revisão de histórico

Definir política explícita para:

- Extensão válida do histórico.
- Revisão de candles anteriores.
- Alteração de calendário.
- Alteração de proveniência.
- Alteração de versão da estratégia.
- Alteração da expressão produtora.

Uma extensão futura válida não deverá criar nova identidade para um acontecimento causal anterior inalterado.

Revisões incompatíveis deverão ser rejeitadas ou isoladas em novo namespace, conforme contrato documentado.

Não invalidar silenciosamente consumos anteriores.

## 10. Integração com a O12.6

Reutilizar os mecanismos existentes de identidade, disponibilidade e evidência.

Avaliar especialmente:

- CrossAbove e CrossBelow.
- Pivôs e fractais confirmados.
- Breakout.
- Rejection.
- Retest.
- Touch e episódios.
- TimeGate e SessionGate.
- Eventos multitimeframe.

Não alterar a semântica dos operadores aprovados.

Selecionar explicitamente o runtime integral como referência inicial, com fixtures pequenas.

Avaliar compatibilidade com as opções experimentais somente nos casos pertinentes, sem reabrir a otimização da O12.6.

## 11. Orçamento combinado

Definir limites explícitos para:

- Quantidade de eventos.
- Registros de consumo.
- Tamanho das identidades.
- Evidências referenciadas.
- Trabalho de admissão e ordenação.
- Memória operacional adicional.

Contabilizar conjuntamente cálculo, provas e novo estado.

Preservar os limites existentes de 100.000 entradas modeladas, 2.000.000 unidades de trabalho por operação e cotas probatórias aplicáveis.

Não criar orçamento independente que permita contornar os limites existentes.

Utilizar fixtures pequenas e representativas.

Não repetir benchmarks de escala já homologados.

## 12. Casos mínimos de aceitação

A. Evento único H1 consultado repetidamente no M5.

B. Dois cruzamentos distintos no mesmo instrumento.

C. Mesma condição verdadeira em vários candles.

D. Eventos simultâneos de regras distintas.

E. Evento consultado por estratégias independentes.

F. Eventos de instrumentos diferentes.

G. Evento antes da confirmação.

H. Evento após confirmação e disponibilidade.

I. Evidência ausente ou adulterada.

J. Resultado indisponível ou bloqueado.

K. Tentativa repetida de consumo.

L. Falha de admissão sem consumo parcial.

M. Eventos fora de ordem.

N. Extensão válida de histórico.

O. Revisão incompatível de histórico.

P. Pivô confirmado sem antecipação.

Q. Breakout e retest como acontecimentos distintos.

R. Evento discreto por horário ou sessão.

S. Limite de memória e trabalho excedido.

T. Reprodução determinística da sequência de admissões e consumos.

Utilizar oráculos independentes quando aplicáveis.

## 13. Preparação das próximas etapas

Documentar interfaces necessárias para:

- O12.7B: memória do candle de sinal e estados operacionais.
- O12.7C: transições determinísticas.
- O12.7D: persistência, restauração e integração.

Distinguir estado matemático de estado operacional.

Não implementar antecipadamente essas etapas.

## 14. Restrições

- Não iniciar O12.7B, C ou D.
- Não iniciar O12.8 ou etapas posteriores.
- Não implementar ordens ou posições.
- Não implementar stops, targets ou gerenciamento financeiro.
- Não alterar fórmulas aprovadas.
- Não modificar contratos históricos.
- Não ampliar cotas.
- Não modificar CAS.
- Não implementar cache global ou scheduler.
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

- Relatório técnico O12.7A.
- Arquitetura e contrato versionado.
- Política de identidade e consumo.
- Política de ordenação e revisão.
- Matriz de aceitação.
- Testes positivos e negativos.
- Medição do orçamento combinado.
- Diagnóstico de limitações.
- Preparação documental da O12.7B.

Validar efetivamente UTF-8.

Preservar os 1.335 testes anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana, sem iniciar automaticamente a próxima etapa.

Priorizar causalidade, determinismo, integridade e extensibilidade, evitando tanto aprovação artificial quanto complexidade desnecessária.