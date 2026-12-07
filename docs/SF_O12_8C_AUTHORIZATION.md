# AUTORIZAÇÃO — SF-O12.8C — Simulação causal de ordens a mercado

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 16a2743.
- 1.626 testes distintos aprovados.
- Zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.7 formalmente encerrada.
- O12.8A/B aprovadas tecnicamente no escopo experimental offline.
- O12.8C–H não iniciadas.

Esta autorização contempla exclusivamente a O12.8C.

Conferir Git, remoto e integridade antes de implementar.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- SF_O12_8A_CONTRACT.md
- SF_O12_8B_REPORT.md
- SF_O12_8B_CONTRACT.md
- SF_O12_8B_PREPARATION_FOR_C.md
- SF_O12_8B_COST.json
- SF_O12_8B_REPLAY.json
- SF_O12_8_SUBSTAGES_PROPOSAL.md
- SF_O12_7_CLOSURE.md
- Roadmap atualizado.

## 2. Objetivo

Implementar modelo experimental versionado e opt-in de simulação causal de ordens a mercado.

Transformar intenções Buy Market e Sell Market em eventos simulados verificáveis, utilizando exclusivamente observações de mercado disponíveis no instante elegível de execução.

Reutilizar os contratos aprovados de intenção e ciclo de vida.

Não enviar ordens reais.

Não implementar simulador financeiro completo ou substituir o Strategy Tester nativo do MT5.

## 3. Arquitetura

Separar explicitamente:

- Intenção de ordem.
- Solicitação simulada.
- Observação de mercado.
- Política de execução.
- Disponibilidade de liquidez.
- Resultado do modelo.
- Eventos produzidos.
- Estado resultante da ordem.
- Evidências.

Reutilizar order_lifecycle_v1.py e os contratos da O12.8A.

Avaliar interface versionada de integração sem alterar contratos históricos.

Não criar arquitetura paralela de estados, identidades ou evidências.

## 4. Observações de mercado

Definir contrato versionado de observações contendo, quando aplicável:

- Instrumento.
- Provedor.
- Dataset e revisão.
- Instante da observação.
- Instante de disponibilidade.
- Sequência.
- Bid.
- Ask.
- Last.
- Quantidade disponível por lado.
- Unidade da quantidade.
- Metadados do instrumento.
- Proveniência.
- Evidências.

Distinguir dados sintéticos, observados e autenticados.

Não presumir que Last representa Bid ou Ask.

Não inventar spread a partir de dados OHLC.

Não interpretar volume de candles como liquidez imediatamente executável.

Não utilizar informações futuras.

## 5. Política causal de execução

Definir regras explícitas para:

- Instante de emissão da intenção.
- Instante elegível de execução.
- Latência declarada.
- Próxima observação elegível.
- Observações simultâneas.
- Observações atrasadas.
- Ausência de cotação.
- Cotação desatualizada.
- Mercado fechado.
- Gaps de preço.
- Descontinuidade de dados.

Não executar retroativamente uma ordem utilizando preços anteriores à sua elegibilidade.

Quando intenção e observação possuírem o mesmo timestamp, exigir ordenação causal verificável ou bloquear a execução.

Não escolher automaticamente o melhor preço disponível posteriormente.

## 6. Preços de execução

Para o modelo inicial baseado em cotações:

- Compra a mercado utiliza Ask elegível.
- Venda a mercado utiliza Bid elegível.

Considerar slippage somente mediante política explícita.

Validar preços, unidades e grade de ticks conforme metadados vinculados.

Rejeitar cotações inválidas, incompatíveis ou sem evidência suficiente.

Não utilizar automaticamente:

- Fechamento do candle de sinal.
- Máxima ou mínima favorável.
- Last como substituto de Bid/Ask.
- Spread zero.
- Slippage zero como premissa implícita.

Uma política sintética explícita de slippage zero poderá ser admitida para testes controlados, sem alegação de realismo.

## 7. Liquidez e preenchimentos

Implementar modelo inicial de liquidez explicitamente declarada.

Considerar:

- Preenchimento integral.
- Preenchimento parcial.
- Liquidez insuficiente.
- Ausência de liquidez.
- Quantidade remanescente.
- Rejeição.
- Resultado indisponível.

Não presumir liquidez ilimitada.

Não utilizar o mesmo volume disponível repetidamente para preencher múltiplas ordens concorrentes.

Definir identidade da disponibilidade de liquidez e política de consumo no escopo experimental.

Quando a prioridade entre ordens concorrentes não estiver explicitamente definida, bloquear a resolução ambígua.

Não inventar profundidade de book.

## 8. Políticas de preenchimento

Avaliar representação limitada de políticas como:

- FOK: preenchimento integral ou rejeição.
- IOC: preenchimento disponível e cancelamento do restante.
- RETURN: tratamento do remanescente conforme política explicitamente suportada.

Implementar somente comportamentos que possam ser demonstrados deterministicamente.

Políticas não suportadas deverão ser rejeitadas ou permanecer reservadas.

Não presumir que todas as políticas são permitidas para todos os instrumentos ou corretoras.

Não declarar equivalência com o MT5 sem homologação nativa.

## 9. Spread, slippage e custos

Preservar separadamente:

- Preço de referência.
- Bid e Ask observados.
- Spread observado.
- Preço-base elegível.
- Slippage declarado.
- Preço simulado resultante.
- Política aplicada.

Quando possível, representar spread em preço, pontos e ticks mediante metadados compatíveis.

Não contabilizar o spread duas vezes.

Não inventar comissões, taxas, swap ou custos financeiros.

Preparar representação futura de custos explícitos.

Valores indisponíveis deverão permanecer indisponíveis, e não ser convertidos silenciosamente em zero.

Não implementar cálculo de lucro líquido ou patrimônio.

## 10. Dados OHLC

Avaliar e documentar limitações da execução baseada exclusivamente em candles.

Distinguir:

- Observação de cotação.
- Abertura de candle.
- Fechamento de candle.
- Intervalo OHLC.
- Trajetória intrabar desconhecida.

Não inferir trajetória intrabar a partir de OHLC.

Não produzir execução baseada em abertura futura antes de sua disponibilidade causal.

Caso seja implementado modelo OHLC simplificado, deverá possuir contrato separado, opt-in, premissas explícitas e classificação experimental.

É aceitável adiar esse modelo e limitar a O12.8C às cotações sintéticas verificáveis.

## 11. Integração com ciclo de vida

Os resultados do modelo deverão produzir eventos compatíveis com a O12.8B.

Demonstrar:

- Solicitação simulada.
- Aceite simulado.
- Rejeição simulada.
- Fill parcial.
- Fill total.
- Cancelamento do remanescente, quando aplicável.
- Resultado indisponível ou bloqueado.

Não atualizar diretamente o estado da ordem ignorando o ciclo de vida aprovado.

Distinguir eventos sintéticos declarados manualmente na O12.8B de eventos produzidos deterministicamente pelo modelo da O12.8C.

Preservar identidade, proveniência e evidências do produtor.

## 12. Identidade e idempotência

Definir identidade determinística para:

- Execução do modelo.
- Solicitação simulada.
- Observação utilizada.
- Evento produzido.
- Fill produzido.
- Consumo de liquidez.

Repetição da mesma solicitação não deverá produzir fills adicionais.

Mesma identidade com conteúdo divergente deverá ser rejeitada.

Preservar isolamento entre estratégias, instâncias e instrumentos.

Não prometer garantia após reinício.

A persistência definitiva pertence à O12.8F.

## 13. Atomicidade

Publicar conjuntamente, em memória:

- Resultado do modelo.
- Eventos produzidos.
- Estado atualizado da ordem.
- Consumo de liquidez.
- Identidades.
- Evidências.

Falhas de admissão, integridade, causalidade ou capacidade não poderão deixar preenchimentos ou consumos parciais indevidos.

Não implementar efeitos financeiros externos.

## 14. Replay e orçamento combinado

Demonstrar reprodução determinística utilizando as mesmas:

- Intenções.
- Observações.
- Políticas.
- Metadados.
- Sequências.
- Evidências.

Contabilizar conjuntamente cálculo, intenções, estados, observações, eventos, fills, liquidez, auditoria e memória temporária.

Preservar limites existentes de trabalho, memória, bytes e referências.

Medir custo individual, cumulativo e replay em pequenas sequências representativas.

Não ampliar cotas.

Não repetir benchmarks históricos ou iniciar nova refatoração geral de escala.

## 15. Casos mínimos de aceitação

A. Compra a mercado pelo Ask elegível.

B. Venda a mercado pelo Bid elegível.

C. Spread não nulo.

D. Slippage explicitamente declarado.

E. Ausência de política obrigatória.

F. Cotação inválida.

G. Cotação desatualizada.

H. Observação anterior à intenção.

I. Observação posterior ao instante de disponibilidade permitido.

J. Próxima observação causalmente elegível.

K. Timestamp simultâneo sem ordem verificável.

L. Latência declarada.

M. Gap de preço.

N. Mercado fechado.

O. Ausência de Bid ou Ask.

P. Last sem Bid/Ask.

Q. Preenchimento integral.

R. Preenchimento parcial.

S. Liquidez insuficiente.

T. Liquidez zero.

U. Liquidez indisponível.

V. FOK com quantidade insuficiente, quando suportado.

W. IOC com cancelamento do remanescente, quando suportado.

X. Duas ordens concorrendo pela mesma liquidez.

Y. Conflito de prioridade não resolvido.

Z. Repetição idempotente sem novo fill.

AA. Identidade repetida com conteúdo divergente.

AB. Instrumento ou unidade incompatível.

AC. Normalização de preço incompatível.

AD. Evidência adulterada ou ausente.

AE. Falha sem publicação parcial.

AF. Limites combinados de memória e trabalho.

AG. Replay determinístico.

AH. Extensão futura válida sem alterar resultados do prefixo anterior.

AI. Integração com ciclo de vida O12.8B.

AJ. Ausência de trajetória intrabar inventada.

AK. Ausência de custos financeiros inventados.

AL. Rejeição de ordens pendentes nesta etapa.

Utilizar oráculos independentes, valores manuais e fixtures pequenas.

Acrescentar testes negativos conforme riscos encontrados.

## 16. Preparação da O12.8D

Documentar interfaces futuras para:

- Buy Stop.
- Sell Stop.
- Buy Limit.
- Sell Limit.
- Buy Stop Limit.
- Sell Stop Limit.
- Preços de ativação.
- Preços-limite.
- Gaps através do gatilho.
- Ativação distinta de preenchimento.
- Ambiguidades intrabar.
- Concorrência por liquidez.

Não implementar ordens pendentes nesta etapa.

## 17. Restrições

- Não iniciar O12.8D–H.
- Não iniciar O12.9 ou posteriores.
- Não enviar ordens reais.
- Não implementar gatilhos de ordens pendentes.
- Não implementar posições financeiras.
- Não implementar netting ou hedging.
- Não implementar gerenciamento de risco.
- Não implementar stops, targets ou trailing efetivos.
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

Utilizar testes direcionados durante desenvolvimento e uma única rodada consolidada final.

## 18. Entrega

Produzir:

- Relatório técnico O12.8C.
- Arquitetura e contrato versionado.
- Contrato de observações de mercado.
- Política causal de execução.
- Política de preços, spread e slippage.
- Política de liquidez e preenchimentos.
- Política de identidade e idempotência.
- Matriz de aceitação.
- Testes positivos e negativos.
- Medições de orçamento combinado.
- Evidências de replay.
- Evidências de integração com O12.8A/B.
- Diagnóstico de limitações.
- Preparação documental da O12.8D.

Registrar formalmente a aprovação da O12.8B.

Preservar os 1.626 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a O12.8D.

Priorizar causalidade, determinismo, integridade, realismo das premissas e simplicidade arquitetural.