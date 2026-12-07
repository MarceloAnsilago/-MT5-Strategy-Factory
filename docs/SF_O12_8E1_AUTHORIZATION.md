# AUTORIZAÇÃO — SF-O12.8E.1 — Arquitetura de serialização probatória

## 1. Base

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: fd6d12a.
- 1.781 testes aprovados.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–D/D.1 aprovadas no escopo experimental offline.
- O12.8E bloqueada por capacidade, sem implementação funcional.
- F–H/O12.9 não iniciadas.

Autorizar exclusivamente a O12.8E.1.

Preservar esta autorização integral e conferir Git, remoto e integridade.

Consultar obrigatoriamente os relatórios, contratos, medições e evidências da D.1, diagnóstico da E e mecanismos de segmentação probatória desenvolvidos na O12.6G.

## 2. Objetivo

Resolver estruturalmente o gargalo de serialização das evidências operacionais, evitando correções pontuais sucessivas a cada nova funcionalidade.

Não limitar a solução à recuperação dos 4.259 bytes excedentes.

Preparar uma arquitetura extensível para futuras revisões, cancelamentos, substituições e persistência, sem implementar antecipadamente essas funcionalidades.

## 3. Diagnóstico obrigatório

Preservar o cenário histórico bloqueado:

- Duas Stop Limit ativadas.
- Cancelamento conjunto.
- 82.839 entradas modeladas.
- 171.158 unidades de trabalho.
- 1.052.835 bytes tentados.
- Teto de 1.048.576 bytes.
- Nenhuma publicação parcial.

Identificar precisamente a contribuição de:

- Fontes originais.
- Manifestos cumulativos.
- Evidências repetidas.
- Estados anteriores e candidatos.
- Envelopes.
- Índices.
- Referências.
- Material temporário de serialização.
- Auditoria e replay.

Distinguir volume lógico acumulado, volume físico retido e pico temporário de serialização.

## 4. Arquitetura autorizada

Avaliar e implementar mecanismo novo, versionado e opt-in, utilizando, quando compatível:

- Segmentação probatória.
- Selagem incremental.
- Referências verificáveis por conteúdo.
- Manifestos compactos.
- Compartilhamento de fontes imutáveis.
- Separação entre evidências históricas e deltas operacionais.
- Serialização progressiva.
- Resolução verificável de referências.

Reutilizar os princípios homologados na O12.6G e D.1.

Preservar B como única autoridade das transições financeiras.

Não criar máquina de estados paralela.

Não modificar runtimes históricos.

Não modificar CAS.

Não implementar cache global.

## 5. Integridade

Preservar todas as evidências necessárias à reconstrução e auditoria.

Demonstrar:

- Resolução de referências históricas.
- Verificação de segmentos.
- Encadeamento de raízes.
- Identidade determinística.
- Integridade de manifestos.
- Isolamento entre experimentos.
- Invariância causal de prefixo.
- Replay integral.

Rejeitar referências inexistentes, adulteradas, incompatíveis ou pertencentes a outro experimento.

Não considerar igualdade de hashes suficiente para conceder economia de recursos.

## 6. Contabilização

Preservar os limites vigentes:

- 100.000 entradas modeladas.
- 1.048.576 bytes de orçamento combinado aplicável.
- 2.000.000 unidades de trabalho.

Contabilizar fontes, referências, índices, segmentos, estados candidatos, provas e scratch.

Não ampliar cotas.

Não reduzir artificialmente coeficientes.

Não dividir operações para reiniciar orçamentos.

Não excluir evidências retidas da contabilização aplicável.

Qualquer proposta de mudança futura na natureza ou dimensão dos limites deverá ser apresentada separadamente para autorização humana.

## 7. Recuperação obrigatória

Reproduzir o cenário bloqueado da O12.8E utilizando a nova arquitetura.

Demonstrar:

- Admissão das duas Stop Limit.
- Ativação sem preenchimento.
- Solicitações de cancelamento.
- Confirmações causalmente ordenadas.
- Cancelamento conjunto.
- Quantidades conservadas.
- Ausência de fills indevidos.
- Ausência de consumo adicional de liquidez.
- Publicação conjunta íntegra.
- Conclusão dentro das cotas.

Esse cenário permanece diagnóstico de capacidade, não implementação funcional da E.

Preservar os três cenários recuperados pela D.1.

## 8. Margem de capacidade

Não considerar suficiente uma recuperação que apenas fique marginalmente abaixo do teto.

Buscar margem operacional de pelo menos 25% no cenário fundamental da E, equivalente a consumo máximo de 786.432 bytes.

Tratar essa margem como meta de engenharia, não como autorização para alterar critérios de contabilização.

Caso não seja atingida, documentar os custos residuais e apresentar parecer fundamentado.

## 9. Crescimento progressivo

Construir pequenas sequências sintéticas progressivas de operações e eventos já suportados.

Medir, quando admitido pelas cotas:

- 1 operação.
- 2 operações.
- 4 operações.
- 8 operações.
- 16 operações.
- 32 operações.

Não implementar funcionalidades E para realizar essas medições.

Utilizar transições já suportadas pela B/D/D.1.

Registrar:

- Crescimento dos bytes.
- Entradas modeladas.
- Trabalho individual e cumulativo.
- Fontes únicas.
- Referências.
- Segmentos.
- Material temporário.
- Pico Python observado.
- Custos de replay.
- Primeiro bloqueio efetivo.

Interromper cada sequência ao atingir o limite.

Não extrapolar resultados para milhares de estratégias.

O objetivo é identificar tendências de crescimento e gargalos futuros, não realizar benchmark massivo.

## 10. Atomicidade

Demonstrar que falhas de capacidade ou integridade durante a preparação ou publicação de segmentos preservam integralmente o head anterior.

Não permitir publicação parcial de:

- Estados.
- Eventos.
- Ativações.
- Cancelamentos.
- Fills.
- Consumos.
- Identidades.
- Manifestos.
- Referências.

Preservar evidências anteriores resolvíveis.

## 11. Equivalência semântica

Comparar com os runtimes aprovados nos cenários anteriormente concluídos.

Exigir preservação de:

- Preços.
- Quantidades.
- Ativações.
- Fills.
- Estados.
- Prioridades.
- Políticas.
- Instantes.
- Consumo de liquidez.
- Ordenação causal.

Documentar relações verificáveis entre identidades técnicas antigas e novas quando a mudança de envelope exigir versionamento.

Não mascarar divergências.

## 12. Replay

Demonstrar reconstrução determinística integral da nova representação.

Verificar segmentos, raízes, referências, eventos e resultados financeiros simulados.

Testar adulterações e falhas deliberadas.

Não implementar persistência definitiva ou recuperação após reinício, pertencentes à F.

## 13. Critérios de entrega

Apresentar:

- Recuperação do cenário bloqueado da E.
- Preservação dos cenários D.1.
- Comparação antes/depois.
- Margem efetivamente disponível.
- Curva de crescimento probatório.
- Equivalência semântica.
- Atomicidade.
- Integridade.
- Replay.
- Diagnóstico dos gargalos remanescentes.

Se algum requisito fundamental não for atingido, entregar diagnóstico parcial e interromper para avaliação humana.

Não declarar a E funcionalmente concluída.

## 14. Restrições

- Não retomar automaticamente a implementação funcional da E.
- Não iniciar F–H/O12.9.
- Não ampliar cotas.
- Não truncar evidências.
- Não alterar runtimes ou testes históricos.
- Não modificar CAS.
- Não implementar persistência definitiva.
- Não implementar scheduler ou cache global.
- Não implementar novas funcionalidades financeiras.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

Utilizar testes direcionados durante o desenvolvimento e uma única consolidação final após revisão.

## 15. Entrega final

Produzir:

- SF_O12_8E1_REPORT.md.
- Contrato versionado.
- Diagnóstico de serialização.
- Arquitetura da solução.
- Medições antes/depois.
- Curva de crescimento.
- Matriz de aceitação.
- Evidências de equivalência.
- Evidências de integridade e atomicidade.
- Evidências de replay.
- Limitações remanescentes.
- Preparação documental para retomada funcional da E.

Preservar os 1.781 IDs anteriores, 201 históricos e catálogo 53/30.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Priorizar uma solução duradoura, sem perfeccionismo desnecessário e sem comprometer a integridade para obter ganhos de capacidade.