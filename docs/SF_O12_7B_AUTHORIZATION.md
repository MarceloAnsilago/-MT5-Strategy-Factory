# AUTORIZAÇÃO — SF-O12.7B — Memória e estados operacionais

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: e20ca21.
- 1.374 testes distintos aprovados.
- 201 arquivos históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.6 formalmente encerrada.
- O12.7A aprovada, incluindo regularização dos testes históricos.
- O12.7B/C/D ainda não iniciadas.

Conferir Git, remoto e integridade antes de implementar.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- SF_O12_RETOMADA_2026_12_06.md
- SF_O12_7A_REPORT.md
- SF_O12_7A_CONTRACT.md
- SF_O12_7A_TEST_REGULARIZATION_REPORT.md
- SF_O12_6_CLOSURE.md
- SF_O12_6G4_O12_7_PREPARATION.md
- Roadmap atualizado.

## 2. Objetivo

Implementar contrato experimental versionado e opt-in para memória operacional tipada de estratégias.

Permitir armazenamento e consulta causal de informações provenientes de eventos admitidos e observações verificáveis.

Estabelecer a representação dos estados operacionais, sem implementar antecipadamente a máquina completa de transições, ordens ou posições.

Separar rigorosamente memória matemática de memória operacional.

## 3. Memória do candle de sinal

Implementar representação imutável do candle associado a um evento admitido.

Considerar:

- Instrumento.
- Timeframe nativo.
- Identidade do candle.
- Horário de abertura e fechamento.
- Abertura.
- Máxima.
- Mínima.
- Fechamento.
- Amplitude.
- Corpo.
- Pavios.
- Direção.
- Identidade do evento.
- Identidade da regra produtora.
- Origem, confirmação e disponibilidade.
- Dataset, calendário e proveniência.
- Evidência resolvível.

Distinguir candle de origem, candle de confirmação e candle da decisão consumidora.

Não presumir que sejam sempre o mesmo candle.

Congelar os valores disponíveis no momento causalmente admissível.

Não substituir o candle de sinal por candles posteriores.

Não aceitar OHLC fornecido arbitrariamente pelo chamador sem vínculo verificável.

## 4. Memória genérica tipada

Implementar estrutura limitada de registros operacionais capaz de armazenar:

- Preços.
- Distâncias.
- Pontos e ticks, conforme contratos existentes.
- Percentuais.
- Escalares.
- Inteiros.
- Booleanos.
- Instantes temporais.
- Identidades de eventos.
- Referências a candles.
- Referências probatórias.

Reutilizar os tipos matemáticos existentes quando compatíveis.

Preservar unidades, propriedade do instrumento e proveniência.

Não permitir conversões implícitas incompatíveis.

Não criar linguagem arbitrária de execução ou armazenamento irrestrito.

## 5. Variáveis operacionais futuras

Preparar representação extensível para conceitos como:

- SignalCandle.
- SignalPrice.
- SignalHigh.
- SignalLow.
- SignalRange.
- SignalTime.
- EntryPrice.
- EntryTime.
- InitialStop.
- InitialRisk.
- PositionProfit.
- BarsInPosition.
- LastExitReason.
- LastExitTime.

Nesta etapa, implementar somente valores cuja origem já possa ser comprovada pelos contratos disponíveis.

Variáveis dependentes de ordens, posições, execução ou resultado financeiro deverão permanecer explicitamente não disponíveis.

Não simular preenchimento de ordens nem inventar dados financeiros.

## 6. Escopos e ciclo de vida

Definir namespaces explícitos para:

- Estratégia.
- Instância da estratégia.
- Instrumento.
- Regra.
- Evento.
- Registro de memória.

Impedir vazamento de memória entre instâncias independentes.

Distinguir registros:

- Não inicializados.
- Disponíveis.
- Indisponíveis.
- Expirados ou invalidados, quando aplicável.

Definir política de substituição, retenção e descarte.

Não permitir sobrescrita silenciosa de registros congelados.

Preparar interfaces para futuras políticas de atualização pela O12.7C.

## 7. Representação de estados operacionais

Definir contrato mínimo para estados operacionais e seus invariantes.

A representação deverá permitir futura extensão para situações como:

- Aguardando sinal.
- Sinal registrado.
- Aguardando decisão.
- Aguardando execução.
- Operação ativa.
- Operação encerrada.
- Estado bloqueado.

Os estados dependentes de execução deverão permanecer conceituais ou reservados enquanto não existirem contratos correspondentes.

Não implementar transições financeiras ou simulação de ordens.

A máquina determinística completa pertence à O12.7C.

## 8. Integração com eventos

Reutilizar sf-strategy-events-1.

A memória deverá manter vínculo verificável com o evento admitido e seu namespace consumidor.

Testar:

- Evento H1 consultado repetidamente no M5.
- Preservação do candle nativo H1.
- Duplicata sem nova gravação indevida.
- Eventos distintos com valores iguais.
- Eventos de regras independentes.
- Pivô com origem anterior à confirmação.
- Breakout e retest como acontecimentos distintos.
- Tentativa de captura antes da disponibilidade.

Definir fronteira de atomicidade entre consumo e registro de memória.

Não permitir estado parcialmente atualizado em caso de falha.

Não prometer atomicidade persistente após reinício nesta etapa.

## 9. Consultas matemáticas

Demonstrar que valores congelados podem alimentar operações tipadas e condições matemáticas, por interface experimental explícita.

Exemplos:

A. Máxima do candle de sinal mais distância.

B. Mínima do candle de sinal menos distância.

C. Alvo teórico igual a 75% da amplitude do candle de sinal.

D. Distância equivalente a duas vezes a amplitude do candle de sinal.

E. Comparação do preço atual com máxima congelada.

F. Comparação do preço atual com mínima congelada.

G. Comparação entre indicador atual e valor histórico registrado.

H. Quantidade de candles esperados decorridos desde o evento, quando causalmente verificável.

Esses exemplos representam cálculos e condições, não ordens efetivas.

Não alterar a AST histórica.

Se necessária extensão de linguagem, utilizar contrato opt-in versionado e limitado.

Não antecipar o contrato completo de estratégias da O12.10.

## 10. Causalidade e disponibilidade

Rejeitar:

- Evento não admitido.
- Evidência ausente ou adulterada.
- Candle ainda não disponível.
- Identidade incompatível.
- Revisão histórica incompatível.
- Instrumento incorreto.
- Unidade incompatível.
- Consulta anterior à disponibilidade.
- Registro inexistente.
- Registro pertencente a outra instância.

Não interpretar memória ausente como zero ou False.

Não substituir valores indisponíveis por valores atuais.

Preservar distinção entre indisponibilidade, rejeição, ausência e bloqueio por capacidade.

## 11. Orçamento combinado

Contabilizar:

- Eventos.
- Registros operacionais.
- Identidades.
- Evidências.
- Metadados.
- Memória temporária.
- Consultas.
- Trabalho acumulado.

Preservar as cotas combinadas existentes.

Definir limites explícitos para quantidade e tamanho dos registros.

Não criar orçamento paralelo que contorne os limites da O12.6 e O12.7A.

Utilizar fixtures pequenas e representativas.

Não repetir benchmarks de escala.

## 12. Casos mínimos de aceitação

A. Captura verificável do candle de sinal.

B. Preservação de OHLC após novos candles.

C. Amplitude e corpo congelados corretamente.

D. Origem distinta da confirmação.

E. Candle H1 preservado em consumidor M5.

F. Duplicata sem alteração indevida da memória.

G. Eventos distintos com valores iguais.

H. Isolamento entre estratégias e instâncias.

I. Consulta anterior à disponibilidade.

J. Evidência adulterada ou ausente.

K. Registro não inicializado.

L. Incompatibilidade de tipos e unidades.

M. Cálculo baseado em amplitude congelada.

N. Comparação de preço atual com nível histórico.

O. Variável financeira ainda indisponível.

P. Extensão válida do histórico.

Q. Revisão incompatível.

R. Falha sem atualização parcial.

S. Limites de memória e trabalho.

T. Reprodução determinística da memória resultante.

U. Separação entre estado matemático e operacional.

V. Preservação das evidências necessárias à futura restauração.

Utilizar oráculos independentes quando aplicável.

## 13. Preparação das próximas etapas

Documentar interfaces para:

- O12.7C: transições puras e determinísticas.
- O12.7D: persistência e restauração.
- O12.8: ordens e execução.
- O12.9: gerenciamento e risco.

Considerar futuras estratégias com reentrada persistente, múltiplos sinais, substituição explícita de memória e eventos simultâneos.

Não implementar essas políticas antecipadamente.

## 14. Restrições

- Não iniciar O12.7C ou D.
- Não iniciar O12.8 ou etapas posteriores.
- Não implementar ordens, posições ou execução financeira.
- Não implementar stops, targets ou trailing efetivos.
- Não implementar persistência definitiva.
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

Utilizar testes direcionados durante o desenvolvimento e uma rodada consolidada final.

## 15. Entrega

Produzir:

- Relatório técnico O12.7B.
- Arquitetura e contrato versionado.
- Inventário de tipos e registros.
- Política de captura, consulta e ciclo de vida.
- Matriz de aceitação.
- Testes positivos e negativos.
- Medição do orçamento combinado.
- Diagnóstico das limitações.
- Preparação documental da O12.7C.

Registrar formalmente a aprovação da O12.7A e sua regularização.

Preservar os 1.374 testes anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana, sem iniciar automaticamente a próxima etapa.

Priorizar causalidade, determinismo, integridade e extensibilidade, evitando complexidade desnecessária.