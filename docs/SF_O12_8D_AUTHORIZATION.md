# AUTORIZAÇÃO — SF-O12.8D — Ordens pendentes e gatilhos causais

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 6d483e6.
- Última consolidação: 1.696 testes aprovados.
- Ajuste posterior de identidade: 316 testes direcionados aprovados.
- 201 históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.7 formalmente encerrada.
- O12.8A/B/C aprovadas tecnicamente no escopo experimental offline.
- O12.8D–H não iniciadas.

Esta autorização contempla exclusivamente a O12.8D.

Conferir Git, remoto e integridade antes de implementar.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- SF_O12_8A_CONTRACT.md
- SF_O12_8B_CONTRACT.md
- SF_O12_8C_REPORT.md
- SF_O12_8C_CONTRACT.md
- SF_O12_8C_VALIDATION.json
- SF_O12_8C_PREPARATION_FOR_D.md
- SF_O12_8C_COST.json
- SF_O12_8C_REPLAY.json
- SF_O12_8_SUBSTAGES_PROPOSAL.md
- SF_O12_7_CLOSURE.md
- Roadmap atualizado.

## 2. Objetivo

Implementar modelo experimental versionado e opt-in de ordens pendentes e gatilhos causais.

Reutilizar as intenções da O12.8A, ciclo de vida da O12.8B e mecanismos de observação, liquidez e execução da O12.8C.

Contemplar:

- Buy Stop.
- Sell Stop.
- Buy Limit.
- Sell Limit.
- Buy Stop Limit.
- Sell Stop Limit.

Não enviar ordens reais.

Não substituir o Strategy Tester nativo do MT5.

## 3. Arquitetura

Separar explicitamente:

- Intenção.
- Solicitação.
- Aceite simulado.
- Ordem pendente.
- Observação de mercado.
- Condição de ativação.
- Evento de ativação.
- Elegibilidade de preenchimento.
- Preenchimento parcial ou total.
- Liquidez consumida.
- Estado resultante.
- Evidências.

Não confundir ativação com execução.

Reutilizar contratos existentes sem criar máquina de estados financeira paralela.

Utilizar extensão versionada quando necessário, preservando integralmente os contratos anteriores.

## 4. Buy Stop e Sell Stop

Implementar política inicial explícita baseada em cotações sintéticas:

- Buy Stop: ativação quando Ask elegível atingir ou superar o gatilho.
- Sell Stop: ativação quando Bid elegível atingir ou ficar abaixo do gatilho.

Distinguir condição inicial de admissão e condição posterior de ativação.

Definir tratamento de ordens já negociáveis no momento da admissão.

Não presumir aceitação de ordens inválidas pela corretora.

Após ativação, aplicar política de execução compatível com o modelo causal da O12.8C.

Não presumir execução pelo preço exato do gatilho.

Considerar gaps, latência, spread, slippage e liquidez.

Não alegar equivalência nativa com MT5.

## 5. Buy Limit e Sell Limit

Implementar política inicial explícita:

- Buy Limit: elegibilidade quando Ask atingir ou ficar abaixo do limite.
- Sell Limit: elegibilidade quando Bid atingir ou superar o limite.

Preservar a restrição de preço:

- Compra não poderá ser preenchida acima do limite.
- Venda não poderá ser preenchida abaixo do limite.

O preço efetivo deverá decorrer de observação elegível e política declarada.

Não presumir preenchimento apenas porque o mercado tocou o limite.

Não presumir prioridade na fila de negociação.

Não inventar liquidez.

Tratar explicitamente situações de melhoria de preço, gaps e slippage incompatível com o limite.

## 6. Buy Stop Limit e Sell Stop Limit

Implementar representação causal dos dois estágios:

1. Ativação pelo preço Stop.
2. Formação de ordem Limit elegível conforme política explícita.

Preservar separadamente:

- Preço Stop original e normalizado.
- Preço Limit original e normalizado.
- Evento de ativação.
- Instante de disponibilidade da ativação.
- Identidade da fase Limit.
- Observações posteriores elegíveis.

Não transformar Stop Limit diretamente em ordem a mercado.

Não presumir preenchimento simultâneo à ativação.

Se a mesma observação puder ativar e tornar a ordem Limit elegível, exigir política e ordenação causal explícitas.

Quando não houver informação suficiente, bloquear ou aguardar nova observação conforme contrato declarado.

Validar relações entre os preços sem presumir regras universais de corretoras.

## 7. Observações e causalidade

Reutilizar as observações sintéticas verificáveis da O12.8C.

Considerar:

- Bid.
- Ask.
- Last, quando informado.
- Sequência.
- Instante da observação.
- Instante de disponibilidade.
- Instrumento.
- Revisão.
- Liquidez.
- Metadados.
- Proveniência.

Não substituir Bid/Ask por Last automaticamente.

Não utilizar preços anteriores à admissão da ordem.

Não antecipar observações futuras.

Não escolher retrospectivamente a observação mais favorável.

Distinguir ausência de gatilho, indisponibilidade, rejeição e bloqueio por capacidade.

## 8. Gaps e ambiguidades intrabar

Demonstrar tratamento de:

- Gap acima de Buy Stop.
- Gap abaixo de Sell Stop.
- Gap favorável a Buy Limit.
- Gap favorável a Sell Limit.
- Gap através de Stop Limit sem preço Limit executável.

Não preencher artificialmente uma ordem em preço que não foi observado ou permitido pelo modelo.

Não inferir trajetória intrabar a partir de OHLC.

Manter modelo OHLC adiado nesta etapa.

Registrar que toque em máxima ou mínima de candle não comprova sequência, liquidez ou preenchimento.

## 9. Monitoramento causal

Implementar mecanismo offline limitado de avaliação de ordens pendentes em sequência declarada de observações.

Permitir:

- Ordem aguardando condição.
- Observação sem ativação.
- Ativação única.
- Ordem ativada sem preenchimento.
- Avaliação posterior, quando suportada.
- Preenchimento parcial ou total.
- Bloqueio por indisponibilidade.

Não implementar scheduler, monitoramento em tempo real ou processamento contínuo de corretora.

Não implementar antecipadamente políticas completas de validade e cancelamento da O12.8E.

Quando uma ordem possuir validade incompatível com o escopo implementado, rejeitar ou bloquear explicitamente, sem ignorar sua validade.

## 10. Liquidez e preenchimentos

Reutilizar os mecanismos de liquidez da O12.8C.

Preservar:

- Identidade do pool.
- Quantidade disponível.
- Quantidade consumida.
- Unidade.
- Lado.
- Observação correspondente.
- Prioridade explícita.

Não reutilizar liquidez já consumida.

Testar concorrência entre ordens a mercado e pendentes no mesmo experimento, quando compatível com os contratos existentes.

Distinguir liquidez inexistente de liquidez desconhecida.

Não presumir liquidez ilimitada.

Definir políticas FOK e IOC aplicáveis ao modelo.

Não implementar RETURN sem contrato explícito e validação correspondente.

Não presumir suporte nativo dessas combinações.

## 11. Integração com memória operacional

Demonstrar intenções pendentes derivadas de:

- Máxima congelada do candle de sinal.
- Mínima congelada do candle de sinal.
- Máxima acrescida de percentual.
- Mínima reduzida de percentual.
- Indicador combinado com distância.
- Amplitude histórica.
- Nível estrutural verificável.

Reutilizar os contratos aprovados da O12.7 e O12.8A.

Não modificar AST histórica.

Não criar mecanismos exclusivos para setups específicos.

## 12. Identidade e idempotência

Definir identidade determinística para:

- Ordem pendente.
- Admissão.
- Observação avaliada.
- Ativação.
- Fase Limit.
- Tentativa de preenchimento.
- Fill.
- Consumo de liquidez.
- Resultado do modelo.

Preservar o endurecimento de identidade realizado ao final da O12.8C, incluindo vínculo com o contexto causal anterior.

Repetição da mesma observação não poderá ativar ou preencher indevidamente uma ordem pela segunda vez.

Mesma identidade com conteúdo divergente deverá ser rejeitada.

Preservar isolamento entre estratégias e instâncias.

Não prometer idempotência após reinício.

## 13. Atomicidade

Publicar conjuntamente, em memória:

- Estado resultante.
- Evento de ativação.
- Eventos do ciclo de vida.
- Fills.
- Consumo de liquidez.
- Identidades.
- Evidências.

Falhas de integridade, causalidade ou capacidade não poderão produzir efeitos parciais indevidos.

Preservar a distinção entre uma ativação válida sem preenchimento e uma operação interrompida por falha.

## 14. Capacidade e gargalo conhecido

Considerar obrigatoriamente o resultado da O12.8C:

- Limite: 100.000 entradas modeladas.
- Lote de duas IOC: bloqueio em 106.132 entradas tentadas.
- Duplicação de fontes probatórias nos books do ciclo de vida.

Registrar esse gargalo como pendência explícita de capacidade antes da consolidação da O12.8.

Nesta etapa:

- Evitar introduzir duplicações adicionais desnecessárias.
- Medir pequenas sequências de ordens pendentes.
- Identificar custos de monitoramento, ativação e preenchimento.
- Preservar todas as cotas.
- Não truncar evidências.
- Não mascarar bloqueios.
- Não ampliar limites.
- Não iniciar refatoração geral de escala.

Se o gargalo impedir os casos fundamentais da D, documentar o bloqueio e apresentar proposta localizada de correção para autorização humana.

## 15. Replay determinístico

Demonstrar que as mesmas intenções, observações, políticas e evidências produzem:

- Mesmas ativações.
- Mesmos preenchimentos.
- Mesmas identidades.
- Mesmos estados.
- Mesmo consumo de liquidez.

Extensão futura válida das observações não deverá modificar resultados causais do prefixo anterior.

Não declarar persistência definitiva.

## 16. Casos mínimos de aceitação

A. Buy Stop sem ativação.

B. Buy Stop ativado.

C. Sell Stop sem ativação.

D. Sell Stop ativado.

E. Buy Limit elegível.

F. Sell Limit elegível.

G. Buy Limit sem preenchimento acima do limite.

H. Sell Limit sem preenchimento abaixo do limite.

I. Buy Stop Limit com ativação sem preenchimento.

J. Sell Stop Limit com ativação sem preenchimento.

K. Preenchimento posterior da fase Limit.

L. Gap acima do Buy Stop.

M. Gap abaixo do Sell Stop.

N. Gap favorável ao Buy Limit.

O. Gap favorável ao Sell Limit.

P. Stop Limit sem preço executável após gap.

Q. Ativação distinta de preenchimento.

R. Observação anterior à admissão.

S. Timestamp simultâneo sem ordenação verificável.

T. Observação duplicada.

U. Identidade repetida com conteúdo divergente.

V. Cotação ausente ou inválida.

W. Last sem Bid/Ask.

X. Liquidez insuficiente.

Y. Liquidez desconhecida.

Z. Preenchimento parcial.

AA. FOK insuficiente, quando suportado.

AB. IOC com remanescente cancelado, quando suportado.

AC. Concorrência pela mesma liquidez.

AD. Prioridade ambígua.

AE. Intenção baseada em máxima congelada.

AF. Intenção baseada em mínima congelada.

AG. Gatilho calculado por percentual.

AH. Limite calculado por indicador e distância.

AI. Metadados incompatíveis.

AJ. Evidência adulterada.

AK. Falha sem publicação parcial.

AL. Limites combinados de memória e trabalho.

AM. Replay determinístico.

AN. Invariância de prefixo.

AO. Ausência de trajetória intrabar inventada.

AP. Ausência de execução financeira real.

AQ. Validade não suportada rejeitada ou bloqueada explicitamente.

AR. Preservação do ajuste de identidade da O12.8C.

Utilizar oráculos independentes, valores manuais e fixtures pequenas.

Acrescentar testes negativos conforme riscos encontrados.

## 17. Preparação da O12.8E

Documentar interfaces futuras para:

- Validade até cancelamento.
- Validade por sessão.
- Validade até horário determinado.
- Validade por quantidade de candles.
- Expiração.
- Cancelamento solicitado e confirmado.
- Alteração de preços.
- Alteração de quantidade.
- Cancelamento e substituição.
- Corrida entre cancelamento, ativação e fill.
- Preservação de identidades.
- Ordenação causal de eventos.

Não implementar essas funcionalidades antecipadamente.

## 18. Restrições

- Não iniciar O12.8E–H.
- Não iniciar O12.9 ou posteriores.
- Não enviar ordens reais.
- Não implementar posições financeiras.
- Não implementar netting ou hedging.
- Não implementar gerenciamento de risco.
- Não implementar stops de proteção, targets ou trailing efetivos.
- Não implementar cálculo de lucro ou patrimônio.
- Não implementar persistência definitiva de ordens.
- Não alterar fórmulas ou contratos históricos.
- Não ampliar cotas.
- Não modificar CAS.
- Não implementar cache global ou scheduler.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

Utilizar testes direcionados durante o desenvolvimento e uma única rodada consolidada final, após revisão das alterações.

Essa consolidação deverá incluir integralmente a versão corrigida da O12.8C.

## 19. Entrega

Produzir:

- Relatório técnico O12.8D.
- Arquitetura e contrato versionado.
- Política de admissão e ativação.
- Política de execução de ordens pendentes.
- Política Stop Limit.
- Política de gaps e ambiguidades.
- Política de liquidez e preenchimentos.
- Política de identidade e idempotência.
- Matriz de aceitação.
- Testes positivos e negativos.
- Medições de orçamento combinado.
- Evidências de replay.
- Evidências de integração com O12.8A/B/C.
- Registro explícito do gargalo de capacidade.
- Diagnóstico de limitações.
- Preparação documental da O12.8E.

Registrar formalmente a aprovação da O12.8C, preservando a distinção entre sua consolidação anterior e validação direcionada posterior.

Preservar os 1.696 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a O12.8E.

Priorizar causalidade, determinismo, integridade, extensibilidade e realismo das premissas.