# AUTORIZAÇÃO — SF-O12.8A — Intenções de ordens e unidades

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit documental: 6104ef7.
- Commit técnico anterior: 2842c7c.
- 1.502 testes distintos aprovados na última consolidação.
- 201 arquivos históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.7 formalmente encerrada.
- O12.8 ainda não iniciada.

Fica aprovada a subdivisão da O12.8 em A–H.

Esta autorização contempla exclusivamente a O12.8A.

Conferir Git, remoto e integridade antes de implementar.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- SF_O12_7_CLOSURE.md
- SF_O12_8_SUBSTAGES_PROPOSAL.md
- SF_O12_8_PREPARATION_FROM_7D.md
- SF_O12_7A_CONTRACT.md
- SF_O12_7B_CONTRACT.md
- SF_O12_7C_CONTRACT.md
- SF_O12_7D_CONTRACT.md
- Roadmap e documento de retomada atualizados.

## 2. Objetivo

Implementar contrato experimental versionado e opt-in de intenções de ordens, com unidades explícitas, identidade determinística, validação causal e metadados de instrumento.

A intenção deverá representar uma solicitação operacional local.

Não representa ordem enviada, aceita, executada ou posição financeira.

Não implementar ciclo de vida completo, simulação de execução ou integração com corretora.

## 3. Contrato de intenção

Definir representação imutável, verificável e extensível contendo:

- Identidade da estratégia.
- Identidade da instância.
- Instrumento.
- Revisão.
- Identidade da regra produtora.
- Identidade da transição causal.
- Identidade do evento, quando aplicável.
- Chave individual da intenção.
- Tipo de ordem.
- Lado.
- Quantidade solicitada.
- Unidade da quantidade.
- Preços aplicáveis.
- Política de validade.
- Instante de emissão.
- Parâmetros e políticas declaradas.
- Metadados do instrumento.
- Proveniência.
- Referências probatórias.
- Versão do contrato.

Reutilizar identidades e evidências da O12.7 quando compatíveis.

Não criar arquitetura paralela desnecessária.

## 4. Tipos de ordens

Representar e validar estruturalmente:

- Compra a mercado.
- Venda a mercado.
- Buy Stop.
- Sell Stop.
- Buy Limit.
- Sell Limit.

Avaliar a pertinência de Buy Stop Limit e Sell Stop Limit.

Caso admitidos nesta etapa, limitar-se à representação estrutural dos dois preços e seus significados.

Caso não admitidos, documentar explicitamente a ausência e preparar extensão futura.

Não substituir silenciosamente tipos não suportados.

Não implementar ativação, disparo ou preenchimento.

Distinguir:

- Preço de referência.
- Preço de ativação.
- Preço-limite.
- Preço solicitado.
- Preço normalizado.
- Preço efetivo de execução, ainda indisponível.

## 5. Metadados do instrumento

Definir contrato versionado de metadados, considerando:

- Identidade do instrumento.
- Mercado.
- Provedor.
- Revisão.
- Moeda.
- Point size.
- Tick size.
- Precisão decimal.
- Tamanho do contrato.
- Unidade de quantidade.
- Quantidade mínima.
- Quantidade máxima.
- Passo de quantidade.
- Origem e disponibilidade dos metadados.

Distinguir metadados sintéticos, observados e autenticados.

Não promover fixtures ou metadados locais a especificações atuais da corretora.

Não presumir equivalência entre point size e tick size.

Não presumir equivalência entre lote, ação e contrato.

Não introduzir conversões implícitas.

## 6. Preços e quantidades

Reutilizar tipos e unidades existentes.

Definir regras explícitas para:

- Preço.
- Distância de preço.
- Pontos.
- Ticks.
- Quantidade.
- Lotes.
- Ações.
- Contratos.

Quando houver conversão autorizada, exigir metadados compatíveis e verificáveis.

Utilizar aritmética decimal determinística.

Rejeitar:

- Valores não finitos.
- Quantidades negativas ou nulas.
- Preços incompatíveis com o contrato do instrumento.
- Unidades incompatíveis.
- Metadados ausentes.
- Revisões incompatíveis.
- Conversões não autorizadas.
- Valores fora dos limites declarados.

Não confundir quantidade solicitada com dimensionamento de risco aprovado.

## 7. Normalização

Implementar política explícita, determinística e auditável de normalização.

Considerar:

- Rejeição de valores fora da grade.
- Arredondamento para baixo.
- Arredondamento para cima.
- Arredondamento para o valor válido mais próximo, com desempate definido.

Não selecionar política de arredondamento financeiro implicitamente.

Preservar separadamente:

- Valor original.
- Valor normalizado.
- Política aplicada.
- Diferença resultante.
- Metadados utilizados.

Não normalizar quantidade de modo a ultrapassar limites declarados.

Não assumir que normalização estrutural comprova aceitação pela corretora.

Validações dependentes de Bid/Ask, distância mínima de stops, margem ou regras atuais de mercado deverão permanecer explicitamente pendentes.

## 8. Identidade e idempotência

Definir identidade determinística da intenção.

Distinguir:

- Identidade da intenção.
- Chave de solicitação.
- Identidade da transição.
- Identidade de futura tentativa de envio.
- Identidade de futura ordem externa.
- Identidade de futura execução.

Repetição da mesma chave e conteúdo deverá ser reconhecida.

Reutilização da mesma chave com conteúdo diferente deverá ser rejeitada.

Permitir múltiplas intenções independentes, inclusive com mesmo instrumento, direção, preço e quantidade, desde que possuam identidades próprias.

Não deduplicar intenções somente por igualdade numérica.

Não ampliar o limite vigente de uma transição por decisão.

Não implementar persistência definitiva das intenções, pertencente à O12.8F.

## 9. Integração causal com a O12.7

Demonstrar criação de intenção a partir de:

- Evento admitido.
- Transição operacional válida.
- Memória tipada.
- Parâmetros declarados.
- Observações verificáveis.
- Cálculos matemáticos aprovados.

Exemplos:

A. Compra a mercado após sinal válido.

B. Buy Stop na máxima congelada do candle de sinal.

C. Sell Stop na mínima congelada do candle de sinal.

D. Buy Stop 0,5% acima da máxima do candle de sinal.

E. Sell Stop 0,5% abaixo da mínima do candle de sinal.

F. Buy Limit em preço calculado por indicador e distância.

G. Sell Limit em nível histórico verificável.

H. Duas intenções independentes vinculadas ao mesmo contexto causal, sem presumir duas posições.

Não alterar AST ou fórmulas históricas.

Não inventar observações, preços ou quantidades ausentes.

Não criar efeitos financeiros.

## 10. Validade e temporalidade

Representar estruturalmente políticas como:

- Validade até cancelamento.
- Validade por sessão.
- Validade até instante determinado.
- Validade por quantidade de candles esperados.

Distinguir intenção de validade e suporte efetivo do ambiente de negociação.

Utilizar calendários e referências temporais existentes quando aplicável.

Não implementar o mecanismo completo de expiração, cancelamento ou substituição.

Essas funcionalidades pertencem à O12.8E.

## 11. Orçamento combinado

Contabilizar:

- Eventos.
- Memória operacional.
- Transições.
- Intenções.
- Metadados.
- Evidências.
- Identidades.
- Normalização.
- Trabalho acumulado.
- Memória temporária.

Preservar limites combinados existentes.

Não criar orçamento paralelo para contornar cotas.

Utilizar fixtures pequenas e representativas.

Não repetir benchmarks de escala.

Não iniciar nova refatoração de desempenho.

## 12. Casos mínimos de aceitação

A. Intenção válida de compra a mercado.

B. Intenção válida de venda a mercado.

C. Buy Stop.

D. Sell Stop.

E. Buy Limit.

F. Sell Limit.

G. Tipo não suportado rejeitado.

H. Identidade determinística.

I. Repetição idempotente.

J. Mesma chave com conteúdo divergente.

K. Intenções independentes com valores iguais.

L. Isolamento entre estratégias e instâncias.

M. Quantidade inválida.

N. Unidade incompatível.

O. Point size distinto de tick size.

P. Normalização explícita de preço.

Q. Normalização explícita de quantidade.

R. Ausência de política de normalização.

S. Metadados ausentes ou adulterados.

T. Revisão incompatível.

U. Intenção baseada em candle de sinal congelado.

V. Intenção baseada em expressão matemática tipada.

W. Evento duplicado sem criação indevida de nova intenção.

X. Evidência causal ausente.

Y. Intenção anterior à disponibilidade da fonte.

Z. Validade estruturalmente incompatível.

AA. Falha sem publicação parcial.

AB. Limites combinados de memória e trabalho.

AC. Replay determinístico da construção da intenção.

AD. Ausência de execução financeira e de preço efetivo inventado.

Utilizar oráculos independentes e testes negativos.

Acrescentar casos específicos conforme riscos identificados.

## 13. Preparação da O12.8B

Documentar interfaces futuras para:

- Ciclo de vida da ordem.
- Tentativas de envio.
- Aceite.
- Rejeição.
- Resultado desconhecido.
- Execução parcial.
- Execução total.
- Cancelamento.
- Expiração.
- Eventos repetidos ou fora de ordem.
- Identidades externas.
- Reconciliação.

Não implementar essas capacidades.

## 14. Restrições

- Não iniciar O12.8B–H.
- Não iniciar O12.9 ou posteriores.
- Não enviar ordens.
- Não simular preenchimento de ordens.
- Não implementar posições financeiras.
- Não implementar dimensionamento de risco.
- Não implementar stops, targets ou trailing efetivos.
- Não implementar persistência definitiva das intenções.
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

## 15. Entrega

Produzir:

- Relatório técnico O12.8A.
- Arquitetura e contrato versionado.
- Inventário dos tipos de ordens admitidos.
- Contrato de metadados de instrumentos.
- Política de unidades e normalização.
- Política de identidade e idempotência.
- Matriz de aceitação.
- Testes positivos e negativos.
- Medições de orçamento combinado.
- Evidências de integração causal com a O12.7.
- Diagnóstico de limitações.
- Preparação documental da O12.8B.

Preservar os 1.502 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a O12.8B.

Priorizar causalidade, determinismo, integridade, extensibilidade e simplicidade arquitetural.