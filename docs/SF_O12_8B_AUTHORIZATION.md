# AUTORIZAÇÃO — SF-O12.8B — Ciclo de vida e eventos de ordens

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 37d4cc8.
- 1.556 testes distintos aprovados.
- Zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.7 formalmente encerrada.
- O12.8A aprovada tecnicamente no escopo offline.
- O12.8B–H não iniciadas.

Conferir Git, remoto e integridade antes de implementar.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- SF_O12_8A_REPORT.md
- SF_O12_8A_CONTRACT.md
- SF_O12_8A_ACCEPTANCE.md
- SF_O12_8A_PREPARATION_FOR_B.md
- SF_O12_8A_COST.json
- SF_O12_8_SUBSTAGES_PROPOSAL.md
- SF_O12_7_CLOSURE.md
- Contratos operacionais A/B/C/D da O12.7.
- Roadmap atualizado.

## 2. Objetivo

Implementar contrato experimental versionado e opt-in para ciclo de vida das ordens e processamento determinístico de eventos.

Reutilizar as intenções aprovadas na O12.8A.

Distinguir intenção, solicitação, aceite, execução, rejeição, cancelamento, expiração e resultado desconhecido.

Nesta etapa, utilizar exclusivamente eventos sintéticos declarados e verificáveis em fixtures offline.

Não implementar simulador de mercado, envio real ou geração automática de fills.

## 3. Estados da ordem

Definir representação explícita e extensível para:

- Intenção registrada.
- Envio proposto.
- Solicitação em processamento.
- Ordem aceita.
- Ordem pendente.
- Ordem ativada, quando aplicável.
- Parcialmente executada.
- Totalmente executada.
- Rejeitada.
- Cancelamento solicitado.
- Cancelada.
- Expirada.
- Resultado desconhecido.
- Estado bloqueado ou pendente de reconciliação.

Avaliar a separação entre estado de execução, estado de solicitação e estado de reconciliação.

Não forçar uma única enumeração quando isso impedir representar fatos simultâneos.

Definir invariantes e tabela de transições permitidas e proibidas.

Não confundir estado da ordem com estado da estratégia ou posição efetiva.

## 4. Contrato de eventos

Representar eventos imutáveis e versionados contendo, quando aplicável:

- Identidade da intenção.
- Identidade da solicitação.
- Identidade da tentativa.
- Identidade da ordem.
- Identidade do evento.
- Identidade do fill.
- Instrumento.
- Estratégia e instância.
- Tipo de evento.
- Quantidade.
- Unidade.
- Preço informado.
- Horário de ocorrência.
- Horário de disponibilidade.
- Sequência.
- Origem e proveniência.
- Motivo de rejeição.
- Referência probatória.
- Versão do contrato.

Distinguir identidade local de identidade externa futura.

Identificadores sintéticos não deverão ser apresentados como provenientes de corretora.

## 5. Transições determinísticas

Implementar função de evolução baseada exclusivamente em:

- Estado anterior.
- Evento admitido.
- Política explícita.
- Metadados vinculados.
- Contexto causal.

Não depender implicitamente de relógio, aleatoriedade ou estado global.

Não produzir fills, preços ou quantidades por inferência.

Ack de recebimento não equivale a aceite.

Aceite não equivale a execução.

Ativação de ordem pendente não equivale a preenchimento.

Solicitação de cancelamento não equivale a cancelamento confirmado.

## 6. Execuções parciais

Representar fills individuais com identidades próprias.

Contabilizar:

- Quantidade originalmente solicitada.
- Quantidade aceita, quando informada.
- Quantidade executada acumulada.
- Quantidade remanescente.
- Quantidade cancelada ou expirada, quando comprovada.
- Preço individual de cada fill.
- Preço médio ponderado, quando verificável.

Utilizar aritmética decimal determinística e unidades compatíveis.

Não admitir preenchimento acumulado superior à quantidade autorizada.

Não confundir preço médio de execução com preço de posição consolidada.

Não calcular lucro, margem, exposição financeira ou resultado de estratégia nesta etapa.

Não inventar comissão, slippage ou liquidez.

## 7. Idempotência e ordenação

Definir tratamento de:

- Eventos repetidos.
- Mesmo identificador com conteúdo divergente.
- Fills duplicados.
- Eventos simultâneos.
- Eventos atrasados.
- Eventos fora de ordem.
- Eventos sem vínculo verificável.
- Eventos recebidos após estado aparentemente terminal.

Repetição idêntica não deverá aumentar quantidade executada ou gerar efeitos adicionais.

Não descartar silenciosamente eventos tardios.

Quando a ordem causal não puder ser determinada, preservar estado desconhecido ou bloquear para futura reconciliação.

Não escolher arbitrariamente uma sequência favorável.

## 8. Rejeições e resultado desconhecido

Distinguir:

- Rejeição da intenção local.
- Rejeição da solicitação.
- Rejeição da ordem.
- Rejeição de cancelamento.
- Falha de comunicação.
- Ausência de resposta.
- Resultado desconhecido.

Não interpretar ausência de resposta como ausência de execução.

Não implementar retry financeiro automático.

Preservar evidências necessárias à futura reconciliação.

## 9. Cancelamento, expiração e alterações

Nesta etapa, representar os eventos e estados necessários ao ciclo de vida.

Testar cenários sintéticos envolvendo:

- Solicitação de cancelamento.
- Confirmação de cancelamento.
- Rejeição de cancelamento.
- Fill durante cancelamento pendente.
- Expiração informada.
- Fill tardio após cancelamento ou expiração.

Não implementar ainda políticas completas de validade, relógios, expiração automática, cancelamento programado ou substituição de ordens.

Esses mecanismos pertencem à O12.8E.

Correções de eventos deverão ser explícitas, vinculadas e auditáveis ou permanecer bloqueadas até contrato próprio.

## 10. Integração com a O12.8A

Reutilizar os oito tipos estruturais de intenção.

Preservar:

- Identidade.
- Quantidade.
- Unidade.
- Preços solicitados e normalizados.
- Metadados.
- Validade declarada.
- Contexto causal.

Demonstrar múltiplas ordens independentes vinculadas à mesma estratégia.

Não presumir que múltiplas ordens correspondam a múltiplas posições.

Não implementar netting ou hedging nesta etapa.

Preparar interfaces futuras sem alterar contratos históricos.

## 11. Atomicidade e replay

Publicar conjuntamente em memória:

- Estado atualizado.
- Evento admitido.
- Identidade do evento.
- Fills e quantidades acumuladas.
- Resultado da transição.
- Evidências.

Falhas de integridade, unidade, ordem causal ou capacidade não poderão deixar efeitos parciais.

Demonstrar replay determinístico a partir do estado inicial.

Preservar a sequência original e os resultados de admissão.

Não declarar garantia após reinício.

Persistência definitiva pertence à O12.8F.

## 12. Orçamento combinado

Contabilizar conjuntamente:

- Intenções.
- Estados.
- Eventos.
- Fills.
- Identidades.
- Evidências.
- Registros de auditoria.
- Trabalho acumulado.
- Memória temporária.

Preservar cotas anteriores.

Medir pequenas sequências com múltiplos eventos e execuções parciais.

Distinguir custo individual, cumulativo e replay.

Não ampliar limites ou iniciar refatoração geral de escala.

Não repetir benchmarks históricos.

## 13. Casos mínimos de aceitação

A. Registro de intenção válida.

B. Envio proposto sem execução.

C. Ack sem aceite.

D. Aceite sem fill.

E. Ordem pendente.

F. Ativação sem execução.

G. Primeiro fill parcial.

H. Segundo fill parcial.

I. Execução total.

J. Preço médio ponderado verificável.

K. Fill superior à quantidade autorizada.

L. Fill duplicado.

M. Identidade repetida com conteúdo divergente.

N. Evento sem vínculo verificável.

O. Evento anterior à disponibilidade.

P. Eventos fora de ordem.

Q. Eventos simultâneos sem ordenação suficiente.

R. Rejeição explícita.

S. Resultado desconhecido.

T. Solicitação de cancelamento sem confirmação.

U. Fill durante cancelamento pendente.

V. Cancelamento confirmado com quantidade remanescente.

W. Rejeição de cancelamento.

X. Expiração informada.

Y. Fill tardio após estado aparentemente terminal.

Z. Transição proibida.

AA. Unidade incompatível.

AB. Metadados incompatíveis.

AC. Múltiplas ordens independentes.

AD. Isolamento entre estratégias e instâncias.

AE. Falha sem publicação parcial.

AF. Limite combinado de memória e trabalho.

AG. Replay determinístico.

AH. Ausência de execução financeira real ou simulador de mercado.

Utilizar oráculos independentes, horários conhecidos e quantidades calculadas manualmente.

Acrescentar testes negativos conforme riscos encontrados.

## 14. Preparação da O12.8C

Documentar interfaces futuras para simulação de ordens a mercado:

- Fonte de preço.
- Bid/Ask/Last.
- Disponibilidade temporal.
- Instante causal de execução.
- Quantidade disponível.
- Liquidez.
- Gaps.
- Custos.
- Slippage.
- Execuções parciais.
- Ambiguidades.

Não implementar essas capacidades.

Distinguir claramente evento sintético de teste e resultado de modelo de mercado.

## 15. Restrições

- Não iniciar O12.8C–H.
- Não iniciar O12.9 ou posteriores.
- Não enviar ordens.
- Não implementar simulador de mercado.
- Não implementar gatilhos de ordens pendentes.
- Não implementar posições financeiras.
- Não implementar netting ou hedging.
- Não implementar gerenciamento de risco.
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
- Não executar backtests.
- Não realizar merge.

Utilizar testes direcionados durante desenvolvimento e uma única rodada consolidada final.

## 16. Entrega

Produzir:

- Relatório técnico O12.8B.
- Arquitetura e contrato versionado.
- Inventário de estados e eventos.
- Matriz de transições permitidas e proibidas.
- Política de identidade e idempotência.
- Política de ordenação e resultados desconhecidos.
- Política de contabilização de fills.
- Matriz de aceitação.
- Testes positivos e negativos.
- Medições de orçamento combinado.
- Evidências de replay.
- Diagnóstico de limitações.
- Preparação documental da O12.8C.

Registrar formalmente a aprovação da O12.8A.

Preservar os 1.556 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a O12.8C.

Priorizar causalidade, determinismo, integridade, extensibilidade e simplicidade arquitetural.