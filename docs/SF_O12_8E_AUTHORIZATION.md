# AUTORIZAÇÃO — SF-O12.8E — Validade, cancelamento e alterações de ordens

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: ce59724.
- 1.779 testes aprovados, sem falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.8A/B/C/D/D.1 aprovadas tecnicamente no escopo experimental offline.
- O12.8E–H e O12.9 não iniciadas.

Fica autorizada exclusivamente a O12.8E.

Registrar formalmente a aprovação D/D.1, incluindo suas ressalvas de capacidade, equivalência e escopo.

Preservar esta autorização integral em documento próprio.

Conferir Git, remoto e integridade antes de implementar.

Consultar obrigatoriamente:

- SF_O12_8D_PREPARATION_FOR_E.md
- SF_O12_8D_REPORT.md
- SF_O12_8D_CONTRACT.md
- SF_O12_8D1_REPORT.md
- SF_O12_8D1_CONTRACT.md
- SF_O12_8D1_COST.json
- SF_O12_8D1_EQUIVALENCE.json
- SF_O12_8D1_REPLAY.json
- SF_O12_8D1_VALIDATION.json
- SF_O12_8_SUBSTAGES_PROPOSAL.md
- Contratos A/B/C.
- Contratos operacionais O12.7.
- Contratos de calendário O12.4.
- Roadmap atualizado.

## 2. Objetivo

Implementar modelo experimental versionado e opt-in de validade, expiração, cancelamento, alteração e substituição de ordens.

Reutilizar a ponte incremental sf-pending-incremental-1 da D.1.

Preservar B como única autoridade das transições financeiras.

Não criar máquina de estados financeira paralela.

Preservar integralmente os contratos e runtimes históricos.

## 3. Políticas de validade

Implementar políticas explícitas para:

- GTC — até cancelamento.
- Até encerramento de sessão.
- Até timestamp determinado.
- Até quantidade determinada de candles.

A validade deverá possuir identidade, versão, origem, parâmetros, calendário e evidências aplicáveis.

Não presumir validade infinita de ordens externas.

Não interpretar ausência de informação como GTC.

Não alegar equivalência automática com as políticas de validade do MT5 ou de corretoras.

## 4. Validade por sessão

Reutilizar os calendários versionados e causais da O12.4.

Considerar:

- Identidade e revisão do calendário.
- Fuso horário.
- Sessão de negociação.
- Segmentos e intervalos.
- Feriados.
- Exceções.
- Sessões noturnas.
- Encerramentos antecipados.
- Disponibilidade da informação.

Distinguir pausa intrassessão de encerramento efetivo.

Não inventar horários ou assumir calendário universal.

## 5. Validade por horário

Permitir timestamp exato e verificável.

Definir explicitamente:

- Instante inicial.
- Instante limite.
- Inclusão ou exclusão da fronteira.
- Relógio de referência.
- Instante de ocorrência.
- Instante de disponibilidade.
- Ordenação causal.

Não utilizar relógio de parede implícito nos testes determinísticos.

Não retroagir expiração para modificar fills válidos anteriores.

## 6. Validade por candles

Permitir validade por quantidade de candles elegíveis.

Definir:

- Instrumento.
- Timeframe.
- Calendário.
- Candle de referência.
- Instante inicial de contagem.
- Quantidade.
- Fronteira de expiração.
- Tratamento de lacunas.
- Sessões e períodos sem negociação.

Demonstrar especificamente:

- Ordem válida somente durante o candle seguinte ao sinal.
- Ordem válida durante três candles.
- Ordem válida durante cinco candles.
- Ordem originada em M15 e monitorada por observações mais finas.

Não contar candles inexistentes como observações válidas.

Não confundir candles esperados, candles observados e tempo corrido.

## 7. Expiração

Representar expiração como evento explícito, causal e auditável.

Preservar:

- Identidade da ordem.
- Revisão.
- Motivo.
- Política de validade.
- Evidência temporal.
- Quantidade executada anteriormente.
- Quantidade restante.
- Estado anterior e resultante.

Expiração não poderá apagar fills anteriores.

Ordens parcialmente preenchidas deverão preservar quantidade e preço médio executado.

Não permitir preenchimento posterior à expiração efetiva, salvo fato tardio causalmente anterior, tratado conforme regras B.

Não presumir que ausência de cotação comprova expiração externa.

## 8. Cancelamento

Separar:

- Intenção de cancelamento.
- Solicitação.
- Aceite.
- Confirmação.
- Rejeição.
- Estado desconhecido.

Não considerar uma ordem cancelada apenas porque houve solicitação.

Preservar a possibilidade de execução entre solicitação e confirmação.

Distinguir cancelamento explícito do cancelamento de remanescente IOC já implementado.

Testar cancelamento de:

- Ordem pendente não ativada.
- Stop ativada ainda sem fill.
- Fase Limit de Stop Limit.
- Ordem parcialmente preenchida.
- Ordem já preenchida.
- Ordem já cancelada.
- Ordem expirada.

## 9. Alteração de preço

Implementar comandos identificados de alteração de preço, com revisões verificáveis.

Preservar:

- Preço anterior.
- Novo preço solicitado.
- Novo preço normalizado.
- Metadados utilizados.
- Instante de solicitação.
- Instante de confirmação.
- Motivo.
- Evidências.
- Revisão anterior e resultante.

Revalidar as condições de admissão da ordem.

Não permitir alteração retroativa.

Não apagar ativações ou fills anteriores.

Definir alterações permitidas para Stop, Limit e Stop Limit, considerando sua fase operacional.

Não inventar regras universais de corretoras.

Quando determinada alteração não for suportada pelo contrato, rejeitar explicitamente.

## 10. Alteração de quantidade

Permitir alterações sob política explícita.

Preservar:

- Quantidade original.
- Quantidade solicitada.
- Quantidade normalizada.
- Quantidade já executada.
- Quantidade restante.
- Unidade.
- Revisão.

Não permitir quantidade total inferior à quantidade já executada.

Não alterar retroativamente fills anteriores.

Não duplicar liquidez ou exposição.

Revalidar metadados, passos e limites quantitativos.

Distinguir redução de remanescente, aumento de quantidade e cancelamento.

## 11. Cancelamento e substituição

Implementar relação causal entre ordem anterior e nova ordem.

Preservar identidades distintas e vínculo verificável de substituição.

A nova ordem deverá passar por admissão própria.

Não transferir automaticamente prioridade, fills, liquidez ou estado de ativação.

Definir tratamento de:

- Cancelamento confirmado seguido de substituição.
- Cancelamento rejeitado.
- Cancelamento ainda desconhecido.
- Substituição rejeitada.
- Fill ocorrido durante cancelamento.
- Solicitação duplicada.

Não presumir atomicidade externa entre cancelamento e criação de nova ordem.

Distinguir atomicidade da publicação interna de fatos externos efetivamente ocorridos.

## 12. Corridas e conflitos

Implementar tratamento causal explícito para:

- Cancelamento versus ativação.
- Cancelamento versus preenchimento.
- Expiração versus ativação.
- Expiração versus preenchimento.
- Alteração de preço versus ativação.
- Alteração de quantidade versus preenchimento.
- Substituição versus preenchimento tardio.

Exigir ordenação verificável.

Quando eventos simultâneos não possuírem ordem causal suficiente, bloquear ou encaminhar para estado de reconciliação conforme contrato B.

Não resolver ambiguidades com preferência financeira arbitrária.

Não escolher retrospectivamente a sequência mais favorável.

## 13. Integração com estratégias

Demonstrar genericamente:

A. Buy Stop na máxima do candle de sinal, válida somente no candle seguinte.

B. Sell Stop na mínima do candle de sinal, válida durante três candles.

C. Buy Limit em nível de retração, cancelada ao encerramento da sessão.

D. Ordem pendente cancelada após evento operacional de invalidação do sinal.

E. Alteração de preço baseada em nova máxima ou mínima confirmada.

F. Alteração de preço baseada em indicador e distância matemática.

G. Substituição de ordem após mudança causal de condição.

H. Ordens simultâneas com políticas de validade independentes.

Reutilizar os contratos de memória, matemática, eventos, estados e intenções existentes.

Não criar mecanismos exclusivos para setups específicos.

Não implementar trailing stop de posição, gerenciamento de risco ou estratégias completas antecipadamente.

## 14. Identidades e idempotência

Definir identidades determinísticas para:

- Política de validade.
- Evento de expiração.
- Solicitação de cancelamento.
- Confirmação de cancelamento.
- Solicitação de alteração.
- Revisão.
- Substituição.
- Comando.
- Resultado operacional.

Vincular cada comando ao contexto causal, ordem, revisão e estado anterior.

Repetições não poderão gerar cancelamentos, alterações, substituições ou consumos duplicados.

Identidade repetida com conteúdo divergente deverá ser rejeitada.

Preservar isolamento entre experimentos e estratégias.

Não prometer idempotência após reinício.

## 15. Atomicidade e evidências

Utilizar a arquitetura incremental aprovada na D.1.

Preservar publicação conjunta de:

- Estados.
- Revisões.
- Eventos.
- Fills.
- Ativações.
- Consumo de liquidez.
- Identidades.
- Manifestos.
- Evidências.

Falhas de integridade, causalidade ou capacidade não poderão produzir publicação parcial indevida.

Preservar fatos anteriores já publicados.

Não confundir rollback de estado candidato com reversão de execução financeira.

## 16. Capacidade

Considerar obrigatoriamente as medições D.1:

- Duas IOC Market: 83.559 entradas.
- Duas Limit IOC: 60.898 entradas.
- Market/Buy Stop: 51.696 entradas.
- Duas Limit IOC: 958.549 bytes.
- Market/Buy Stop: 963.167 bytes.
- Teto de entradas: 100.000.
- Teto de bytes: 1.048.576.

O gargalo residual de serialização deverá permanecer registrado.

Reutilizar fontes verificadas e manifestos incrementais.

Contabilizar referências, índices, revisões, estados candidatos, provas e estruturas temporárias.

Não ampliar cotas.

Não truncar evidências.

Não reduzir coeficientes artificialmente.

Não reiniciar orçamentos para contornar bloqueios.

Não realizar refatoração geral de escala.

Demonstrar preservação dos três cenários recuperados pela D.1.

Caso um cenário fundamental da E seja bloqueado, documentar e interromper para avaliação humana.

## 17. Replay

Demonstrar replay determinístico de:

- Admissão.
- Validade.
- Expiração.
- Solicitações.
- Confirmações.
- Alterações.
- Revisões.
- Substituições.
- Ativações.
- Fills.
- Consumo de liquidez.
- Estados resultantes.

Verificar invariância causal de prefixo.

Rejeitar adulterações de políticas, comandos, revisões, calendários, referências e evidências.

Não implementar persistência definitiva.

## 18. Casos mínimos de aceitação

1. GTC sem expiração artificial.
2. Expiração por sessão.
3. Pausa intrassessão sem expiração indevida.
4. Sessão noturna.
5. Encerramento antecipado.
6. Expiração por timestamp.
7. Fronteira temporal exata.
8. Validade de um candle.
9. Validade de três candles.
10. Validade de cinco candles.
11. Validade em múltiplos timeframes.
12. Lacuna de dados.
13. Cancelamento antes da ativação.
14. Cancelamento após ativação.
15. Cancelamento de fase Limit.
16. Cancelamento após fill parcial.
17. Fill entre solicitação e confirmação.
18. Cancelamento rejeitado.
19. Cancelamento duplicado.
20. Alteração válida de preço.
21. Alteração inválida de preço.
22. Alteração válida de quantidade.
23. Quantidade inferior ao executado.
24. Revisão obsoleta.
25. Substituição válida.
26. Substituição rejeitada.
27. Cancelamento não confirmado.
28. Corrida entre expiração e fill.
29. Corrida entre cancelamento e ativação.
30. Corrida entre alteração e fill.
31. Eventos simultâneos sem ordenação verificável.
32. Identidade divergente.
33. Evidência adulterada.
34. Calendário incompatível.
35. Falha atômica de publicação.
36. Duas ordens com validade independente.
37. Preservação dos cenários recuperados D.1.
38. Replay determinístico.
39. Invariância de prefixo.
40. Bloqueio por capacidade sem publicação parcial.

Utilizar oráculos independentes, valores manuais e fixtures pequenas.

Acrescentar testes negativos conforme riscos identificados.

## 19. Preparação da O12.8F

Documentar interfaces futuras para:

- Persistência transacional.
- Retomada após interrupção.
- Recuperação de ordens pendentes.
- Recuperação de revisões.
- Recuperação de solicitações não confirmadas.
- Recuperação de políticas de validade.
- Recuperação de ativações e fills.
- Preservação de identidades.
- Consumo de liquidez.
- Replay sem duplicação.
- Integridade dos manifestos incrementais.
- Limites de confiança e rollback.

Não implementar essas funcionalidades antecipadamente.

## 20. Restrições

- Não iniciar O12.8F–H.
- Não iniciar O12.9 ou posteriores.
- Não enviar ordens reais.
- Não implementar posições financeiras.
- Não implementar netting ou hedging.
- Não implementar gerenciamento de risco.
- Não implementar cálculo de lucro ou patrimônio.
- Não implementar persistência definitiva.
- Não implementar scheduler ou cache global.
- Não ampliar cotas.
- Não modificar CAS.
- Não alterar fórmulas ou runtimes históricos.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

Executar testes direcionados durante o desenvolvimento e uma única consolidação final após revisão.

## 21. Entrega

Produzir:

- Relatório técnico SF_O12_8E_REPORT.md.
- Contrato versionado.
- Política de validade e expiração.
- Política de cancelamento.
- Política de alterações.
- Política de substituição.
- Política de conflitos e ordenação causal.
- Matriz de aceitação.
- Testes positivos e negativos.
- Evidências de atomicidade.
- Evidências de replay.
- Medições de orçamento combinado.
- Registro dos gargalos remanescentes.
- Preparação documental da O12.8F.

Preservar os 1.779 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a O12.8F.

Priorizar qualidade, causalidade, determinismo, integridade e extensibilidade. Não ampliar o escopo para compensar limitações de capacidade.