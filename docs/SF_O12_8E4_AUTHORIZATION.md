# AUTORIZAÇÃO — SF-O12.8E.4 — Perfis versionados e orçamentos operacionais

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: b945586.
- 1.825 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–D/D.1 e E.1 aprovadas no escopo experimental offline.
- E.2 parcialmente implementada.
- E.3 aprovada como estudo arquitetural.
- Solução híbrida aprovada como direção técnica.
- E funcional e F–H/O12.9 permanecem pendentes.

Autorizar exclusivamente a E.4.

Preservar esta autorização integral em documento próprio.

Conferir Git, remoto e integridade.

Consultar obrigatoriamente:

- SF_O12_8E3_REPORT.md.
- SF_O12_8E3_DECISION.md.
- SF_O12_8E3_PROFILES.md.
- SF_O12_8E3_LIMITS.md.
- SF_O12_8E3_LIMITS.json.
- SF_O12_8E3_MEASUREMENTS.json.
- SF_O12_8E3_BUDGET_COMPONENTS.json.
- SF_O12_8E3_GROWTH.json.
- SF_O12_8E3_CHECKPOINTS.md.
- SF_O12_8E3_VALIDATION.json.
- Contratos D.1, E.1 e E.2.
- Roadmap atualizado.

Registrar formalmente a aprovação E.3, preservando suas ressalvas.

## 2. Objetivo

Implementar a primeira parte definitiva da arquitetura híbrida:

- Contrato versionado de recursos.
- Perfis explícitos de capacidade.
- Admissão por perfil.
- Propagação das cotas.
- Separação dos orçamentos por operação e experimento.
- Contabilização de histórico e estruturas temporárias.
- Telemetria verificável.
- Proteções físicas e estruturais independentes.

Criar fachada nova, versionada e opt-in.

Não modificar os runtimes históricos.

## 3. Contrato de unidades

Definir precisamente:

- Registros operacionais e financeiros.
- Entradas modeladas.
- Entradas de índices.
- Referências.
- Evidências retidas.
- Residência quente.
- Histórico acumulado.
- Scratch.
- Bytes de serialização.
- Trabalho por operação.
- Trabalho cumulativo.
- Trabalho de replay.

Distinguir unidades modeladas de medições físicas.

Preservar comparadores históricos.

Não modificar silenciosamente coeficientes ou unidades de custo.

## 4. Perfis autorizados

Implementar perfil de referência compatível com os limites históricos:

- 256 registros.
- 100.000 entradas modeladas.
- 1 MiB.
- 2 milhões de unidades de trabalho por operação.
- 2 milhões de trabalho cumulativo.

Implementar perfil balanceado experimental, fundamentado na E.3:

- 1.024 registros.
- 200.000 entradas modeladas.
- 4 MiB.
- 4 milhões de unidades de trabalho por operação.
- 64 milhões de trabalho cumulativo.

Preservar exatamente a semântica de contabilização utilizada nas medições correspondentes.

O perfil balanceado deverá ser explicitamente selecionado.

Não transformar o perfil balanceado em padrão global.

Não ativar perfis de backtest prolongado ou descoberta em lote ainda não homologados.

Esses perfis poderão permanecer documentados ou estruturalmente representados como não admitidos.

## 5. Admissão e identidade

Vincular o perfil ao experimento desde sua admissão.

Registrar:

- Identidade.
- Versão.
- Limites.
- Unidades.
- Origem.
- Revisão.
- Políticas.
- Guardas aplicáveis.
- Hash canônico.

Rejeitar:

- Perfil desconhecido.
- Perfil adulterado.
- Perfil incompatível.
- Limites negativos ou inválidos.
- Configuração incompleta.
- Alteração silenciosa durante experimento.
- Substituição retroativa do perfil.
- Perfil não homologado para a fachada.

Não permitir que o chamador contorne as cotas por configuração arbitrária.

## 6. Separação dos orçamentos

Implementar contabilização explícita e independente de:

A. Trabalho por operação.

B. Trabalho cumulativo do experimento.

C. Recursos retidos pelo estado atual.

D. Recursos necessários ao estado candidato.

E. Recursos temporários.

F. Histórico e evidências.

G. Verificação e replay.

Não zerar o trabalho acumulado após cada operação.

Não criar novo experimento artificialmente para contornar bloqueios.

Não liberar recursos ainda retidos.

Não descontar evidências apenas por igualdade de hash.

Preservar contabilização conservadora de estados simultaneamente existentes.

## 7. Propagação

Propagar os perfis de forma explícita aos consumidores necessários da nova fachada.

Inventariar limites embutidos nos contratos anteriores.

Distinguir:

- Limites configuráveis.
- Limites estruturais.
- Guardas de segurança.
- Limites de admissão de dados.
- Restrições de codecs.
- Restrições de replay.

Considerar especialmente:

- JSON/hash individual de 1 MiB.
- Tape de até 128 linhas.
- 4.096 referências.
- Limites de replay 8/32 das fachadas anteriores.
- Limites matemáticos, calendário e fontes.

Não remover automaticamente essas restrições.

Não liberar fontes matemáticas maiores por consequência da seleção do perfil operacional.

Documentar incompatibilidades e bloqueios restantes.

## 8. Proteções físicas

Reutilizar os fundamentos das medições E.3.

Considerar:

- RAM disponível.
- Memória residente do processo.
- Compromisso privado.
- Tempo de execução.
- Limites de segurança do ambiente.

Distinguir guardas verificadas em pontos de controle de limites efetivamente garantidos durante toda a execução.

Não alegar proteção física contínua quando houver apenas amostragem.

Não utilizar toda a RAM disponível como orçamento autorizado.

Não implementar scheduler ou gerenciamento global de processos.

## 9. Integração operacional

Preservar B como única autoridade das transições financeiras.

Reutilizar D.1 e E.1.

Preservar:

- Causalidade.
- Ativações.
- Fills.
- Cancelamentos.
- Estados.
- Identidades.
- Quantidades.
- Preços.
- Consumo de liquidez.
- Manifestos.
- Evidências.
- Atomicidade.

Não criar máquina de estados paralela.

Não implementar novas funcionalidades da E nesta etapa.

## 10. Cenário fundamental E.2

Reproduzir pela nova fachada o cenário:

- Duas Stop Limit.
- Ativação.
- Solicitação de cancelamento.
- Rejeição.
- Nova solicitação.
- Confirmação.

Demonstrar:

- Perfil histórico preservando o bloqueio esperado.
- Perfil balanceado concluindo o cenário.
- Equivalência semântica com o protótipo E.3.
- Quantidades conservadas.
- Ausência de fills indevidos.
- Ausência de consumo adicional de liquidez.
- Evidências resolvíveis.
- Replay determinístico.
- Publicação conjunta íntegra.

Utilizar como referência laboratorial:

- 1.094.232 bytes.
- 65.419 entradas.
- 195.228 unidades de trabalho na confirmação.
- 1.338.012 unidades de trabalho no histórico completo.

Não exigir igualdade artificial de custos caso a nova fachada introduza estruturas legítimas adicionais.

Explicar e medir todas as diferenças.

## 11. Preservação dos cenários anteriores

Demonstrar:

- Duas IOC Market.
- Duas Limit IOC.
- Market/Buy Stop.
- Cancelamento conjunto recuperado pela E.1.
- Cenário fundamental E.2.

Preservar os runtimes e testes históricos, incluindo os bloqueios originais.

Não transformar testes históricos negativos em aprovações.

## 12. Crescimento e telemetria

Reproduzir de maneira direcionada os pontos essenciais da curva E.3.

Utilizar preferencialmente:

- 24 operações.
- 32 operações.
- 64 operações.
- 128 operações.

Não repetir integralmente benchmarks já realizados sem necessidade.

Demonstrar:

- Contabilização cumulativa correta.
- Bloqueio previsível.
- Identificação do recurso limitante.
- Preservação do estado anterior.
- Replay do prefixo admitido.
- Custos de operação e histórico.
- Margem por recurso.

Não alegar capacidade superior à efetivamente demonstrada.

Registrar que a curva E.3 utiliza monitoramento de uma Stop sem ativação, não 128 fills ou ordens independentes.

## 13. Atomicidade e integridade

Testar:

- Falha por registros.
- Falha por entradas.
- Falha por bytes.
- Falha por trabalho individual.
- Falha por trabalho cumulativo.
- Perfil adulterado.
- Perfil incompatível.
- Referência adulterada.
- Identidade divergente.
- Falha durante publicação.

Nenhuma falha poderá produzir publicação parcial indevida.

Preservar integralmente o head anterior e suas evidências.

## 14. Replay

Demonstrar replay determinístico vinculado ao perfil original.

Contabilizar o replay separadamente, sem utilizá-lo para ocultar custos do experimento.

Preservar a capacidade de auditoria integral.

Não declarar verificação O(delta).

Não implementar checkpoints definitivos.

## 15. Preparação da próxima etapa

Avaliar se a nova fachada oferece capacidade suficiente para retomar integralmente a E funcional.

Registrar:

- Limites estruturais ainda existentes.
- Crescimento cumulativo.
- Custos de verificação integral.
- Necessidade de segmentação física.
- Necessidade de índices autenticados.
- Necessidade de checkpoints.
- Riscos para E.5, F, G e H.

Caso a segmentação adicional seja indispensável antes da retomada funcional, apresentar proposta delimitada para avaliação humana.

Não implementar antecipadamente essa correção.

## 16. Restrições

- Não iniciar E.5 automaticamente.
- Não iniciar F–H/O12.9.
- Não modificar runtimes históricos.
- Não alterar testes históricos.
- Não ativar novos limites globalmente.
- Não truncar evidências.
- Não reiniciar orçamentos artificialmente.
- Não implementar persistência definitiva.
- Não implementar checkpoints definitivos.
- Não modificar CAS.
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

## 17. Entrega

Produzir:

- SF_O12_8E4_REPORT.md.
- Contrato versionado de recursos.
- Contrato de perfis.
- Política de admissão.
- Matriz de propagação de cotas.
- Inventário de limites estruturais remanescentes.
- Medições de capacidade.
- Matriz de equivalência.
- Evidências de atomicidade.
- Evidências de replay.
- Testes positivos e negativos.
- Parecer sobre retomada funcional da E.
- Preparação documental da próxima etapa.

Preservar os 1.825 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Priorizar uma solução proporcional, extensível e fundamentada, sem perfeccionismo desnecessário.