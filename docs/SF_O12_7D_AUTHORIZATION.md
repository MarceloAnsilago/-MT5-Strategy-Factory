# AUTORIZAÇÃO — SF-O12.7D — Persistência, restauração e integração operacional

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 8780b98.
- 1.462 testes distintos aprovados.
- 201 arquivos históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.6 formalmente encerrada.
- O12.7A/B/C aprovadas tecnicamente no escopo offline.
- O12.7D não iniciada.

Conferir Git, remoto e integridade antes de implementar.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- SF_O12_RETOMADA_2026_12_06.md
- SF_O12_7A_CONTRACT.md
- SF_O12_7B_CONTRACT.md
- SF_O12_7C_CONTRACT.md
- SF_O12_7C_REPORT.md
- SF_O12_7C_COST.json
- SF_O12_7C_REPLAY.json
- SF_O12_6G3_ARCHITECTURE.md
- SF_O12_6G4_BOTTLENECKS.md
- Roadmap atualizado.

## 2. Objetivo

Implementar persistência operacional experimental, versionada e opt-in, integrando os contratos aprovados da O12.7A/B/C.

Permitir restauração verificável após interrupção, preservando estado, memória, consumo único e identidades de transição.

Não implementar ordens, posições ou execução financeira.

## 3. Arquitetura

Reutilizar:

- sf-strategy-events-1.
- sf-operational-memory-1.
- sf-memory-math-1.
- sf-operational-transitions-1.
- Tipos e evidências aprovados.

Avaliar os mecanismos transacionais e de armazenamento já existentes no projeto.

Preferir solução local simples, transacional e verificável, evitando criar infraestrutura paralela desnecessária.

Justificar a tecnologia escolhida.

Não modificar CAS ou contratos históricos.

Separar persistência operacional de checkpoints matemáticos.

## 4. Contrato persistente

Preservar, conforme aplicável:

- Identidade e versão da estratégia.
- Identidade da instância.
- Estado operacional.
- Memória tipada.
- Candles congelados.
- Aliases ativos e invalidados.
- Eventos admitidos.
- Consumos registrados.
- Identidades de transição.
- Parâmetros.
- Ordem e watermarks.
- Dataset e revisão.
- Calendário e proveniência.
- Evidências resolvíveis.
- Versões dos contratos.
- Identidade do estado anterior e posterior.
- Compromissos de integridade.

Não confundir integridade criptográfica com autenticação da origem dos dados.

## 5. Publicação atômica

Publicar conjuntamente:

- Estado resultante.
- Alterações de memória.
- Consumo de evento.
- Transição aplicada.
- Registros probatórios necessários.
- Identidade do novo head operacional.

Garantir que falhas não produzam:

- Consumo sem estado correspondente.
- Estado sem consumo correspondente.
- Memória parcialmente atualizada.
- Transição parcialmente publicada.
- Head apontando para dados incompletos.

Definir claramente a fronteira transacional.

Distinguir confirmação em memória de confirmação durável.

## 6. Interrupção e recuperação

Testar interrupções controladas:

- Antes de iniciar publicação.
- Durante preparação.
- Durante gravação.
- Antes da confirmação transacional.
- Após confirmação, antes de responder ao chamador.
- Durante abertura e restauração.

Após reinício, recuperar somente estado completo e válido.

Repetição de solicitação já confirmada deverá reconhecer a identidade anterior, sem novo consumo ou transição indevida.

Não declarar garantia de execução financeira exatamente uma vez.

A garantia desta etapa restringe-se aos registros operacionais locais homologados.

## 7. Restauração verificável

Validar:

- Versões.
- Identidades.
- Integridade.
- Ordem.
- Watermarks.
- Namespace.
- Consumos.
- Memória.
- Vínculos entre transições.
- Referências probatórias.
- Compatibilidade de revisão.

Rejeitar estado corrompido, incompleto ou incompatível.

Não restaurar silenciosamente valores padrão.

Não promover estado não verificado a estado operacional confiável.

Distinguir restauração estrutural, verificação de integridade e replay semântico completo.

## 8. Evidências

Preservar material necessário à reprodução das decisões, incluindo candidatos não selecionados quando exigidos pela O12.7C.

Não armazenar somente hashes de evidências indisponíveis.

Definir política explícita de resolução e retenção das fontes originais.

Reutilizar interfaces existentes quando compatíveis.

Não implementar adaptador operacional geral dos runtimes experimentais nesta etapa.

Manter runtime integral como referência inicial.

## 9. Replay e custos cumulativos

Considerar os resultados da O12.7C:

- Captura: 107.808 unidades de trabalho.
- Sequência de quatro decisões: 817.702 unidades.
- Replay completo: 1.080.589 unidades.

Distinguir:

- Custo de gravação por decisão.
- Custo de abertura.
- Custo de restauração.
- Custo de verificação de integridade.
- Custo de replay semântico.
- Custo acumulado de armazenamento.

Evitar replay integral desnecessário a cada nova decisão.

Não substituir verificação semântica por simples comparação de hashes.

Caso seja necessário replay integral para promover estado restaurado a verificado, documentar explicitamente seu custo e limite.

Se a capacidade impedir restauração verificável, bloquear corretamente.

Não ampliar cotas, truncar provas ou ocultar custos.

Não iniciar nova refatoração geral de escala.

## 10. Concorrência e isolamento

Definir explicitamente o modelo suportado de acesso.

É aceitável limitar inicialmente a um escritor por namespace, desde que a restrição seja efetivamente aplicada.

Testar:

- Tentativa de publicação concorrente incompatível.
- Head anterior desatualizado.
- Duplicação de solicitação.
- Isolamento entre estratégias.
- Isolamento entre instâncias.
- Separação de revisões.

Não implementar scheduler ou paralelismo de produção.

## 11. Casos mínimos de aceitação

A. Persistência de estado inicial.

B. Persistência de evento e memória congelada.

C. Persistência de transição válida.

D. Restauração após encerramento normal.

E. Interrupção antes da confirmação.

F. Interrupção após confirmação e antes da resposta.

G. Repetição idempotente após reinício.

H. Evento H1 consultado novamente no M5 após restauração.

I. Preservação do candle de sinal.

J. Preservação de substituição e invalidação.

K. Preservação de expiração.

L. Corrupção de registro.

M. Evidência ausente ou adulterada.

N. Versão incompatível.

O. Revisão histórica incompatível.

P. Reordenação ou duplicação de registros.

Q. Head desatualizado.

R. Isolamento entre estratégias e instâncias.

S. Falha por limite de memória ou trabalho.

T. Falha sem publicação parcial.

U. Replay determinístico após restauração.

V. Extensão futura válida sem alteração do prefixo.

W. Preservação de evidências dos candidatos não escolhidos.

X. Tentativa de publicação concorrente incompatível.

Y. Restauração estrutural sem evidência suficiente não promovida a verificação semântica.

Z. Integração completa A/B/C/D em sequência offline pequena.

Utilizar oráculos independentes.

Quando tecnicamente viável, utilizar subprocessos locais e interrupções reais controladas para validar durabilidade, sem depender exclusivamente de mocks.

## 12. Validação integrada

Demonstrar uma sequência representativa:

- Aguardar sinal.
- Admitir evento.
- Capturar memória.
- Aplicar transição.
- Persistir.
- Interromper.
- Restaurar.
- Reconsultar evento anterior sem duplicação.
- Admitir novo evento.
- Substituir ou invalidar memória.
- Retornar ao estado inicial.
- Verificar replay.

Preservar a restrição inicial de uma transição por decisão.

Registrar como requisito futuro a avaliação de transições encadeadas, sem implementá-las agora.

## 13. Preparação da O12.8

Documentar interfaces e requisitos futuros para:

- Ordens a mercado.
- Ordens pendentes.
- Identidade de intenção de ordem.
- Confirmação de execução.
- Cancelamento.
- Expiração.
- Rejeição.
- Reconciliação.
- Separação entre estado operacional e estado efetivo da corretora.

Não implementar esses mecanismos.

## 14. Restrições

- Não iniciar O12.8 ou etapas posteriores.
- Não implementar ordens, posições ou execução financeira.
- Não implementar stops, targets ou trailing efetivos.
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

- Relatório técnico O12.7D.
- Arquitetura e contrato persistente versionado.
- Política transacional.
- Política de restauração.
- Política de retenção e resolução de evidências.
- Matriz de aceitação.
- Testes de interrupção e recuperação.
- Evidências de replay.
- Medições de custos.
- Diagnóstico de limitações.
- Consolidação técnica da O12.7A/B/C/D.
- Proposta de encerramento formal da O12.7.
- Preparação documental da O12.8.

Registrar formalmente a aprovação da O12.7C.

Preservar os 1.462 testes anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não declarar encerramento formal da O12.7 sem aprovação humana.

Não iniciar automaticamente a O12.8.

Priorizar durabilidade, causalidade, determinismo, integridade e simplicidade arquitetural.