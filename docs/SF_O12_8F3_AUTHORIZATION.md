# AUTORIZAÇÃO — SF-O12.8F.3 — Persistência transacional e recuperação operacional

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 183d5c0.
- 1.955 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–E aprovadas funcionalmente no escopo experimental offline.
- F.2.1 aprovada no escopo delimitado.
- E.6/F.1/F.2 recuperadas pelo sucessor nos cenários demonstrados, preservando seus resultados históricos parciais.
- F.3, G, H e O12.9 não iniciadas.

Autorizar exclusivamente a F.3.

Registrar formalmente a aprovação F.2.1 e preservar esta autorização integral.

Conferir Git, remoto e integridade.

Consultar obrigatoriamente:

- SF_O12_8F21_REPORT.md.
- SF_O12_8F21_PREPARATION_FOR_F3.md.
- SF_O12_8F21_RESOURCES.md.
- SF_O12_8F21_BUDGETS.md.
- SF_O12_8F21_AUDITABILITY.md.
- SF_O12_8F21_INDEX_RESERVATIONS.md.
- SF_O12_8F21_READ_ONLY.md.
- Contratos E.6, F.1 e F.2.
- Persistência operacional O12.7D.
- Roadmap atualizado.

## 2. Objetivo

Implementar persistência transacional versionada, experimental e opt-in, permitindo:

- Encerramento e retomada de experimentos.
- Recuperação após interrupção abrupta.
- Continuidade semântica.
- Preservação dos efeitos operacionais.
- Recuperação sem duplicação de efeitos.
- Preservação dos orçamentos cumulativos.
- Resolução de resultados incertos.
- Auditoria independente após reinicialização.

Reutilizar a arquitetura regularizada da F.2.1.

Avaliar o reaproveitamento da infraestrutura SQLite da O12.7D antes de criar mecanismos novos.

Manter B como única autoridade das transições financeiras.

## 3. Transação durável

Garantir publicação logicamente atômica dos componentes:

- Estado operacional.
- Head.
- Checkpoint semântico.
- Certificado.
- Raiz probatória.
- Raiz dos índices.
- Identidades consumidas.
- Contadores operacionais.
- Contadores de auditoria.
- Contadores combinados.
- Crédito de auditoria.
- High-water de registros.
- Referências físicas.
- Identidade da solicitação.
- Resultado da solicitação.

Caso arquivos físicos e banco transacional sejam separados, definir protocolo explícito de preparação, selagem, publicação e recuperação.

Não confundir fsync isolado com atomicidade transacional de todo o conjunto.

## 4. Recuperação

Demonstrar retomada após:

- Encerramento normal.
- Interrupção antes da preparação.
- Interrupção durante escrita.
- Interrupção após selagem.
- Interrupção antes do commit.
- Interrupção após commit.
- Interrupção antes da entrega da resposta.
- Falha durante recuperação.

Utilizar subprocessos reais com encerramento abrupto nos pontos críticos.

Distinguir testes de interrupção de processo de testes de perda física de energia.

Não declarar garantias físicas não demonstradas.

## 5. Solicitações incertas e idempotência

Vincular cada solicitação à identidade do experimento, conteúdo, estado anterior e resultado.

Demonstrar:

- Repetição da mesma solicitação.
- Recuperação de solicitação confirmada sem resposta.
- Solicitação interrompida antes do commit.
- Identidade reutilizada com conteúdo divergente.
- Solicitação obsoleta.
- Conflito de head.
- Repetição após reinicialização.

Não duplicar fills, cancelamentos, revisões, ativações ou consumo de liquidez.

Não confundir idempotência operacional offline com garantia de execução financeira exatamente uma vez perante corretora externa.

## 6. Arquivos órfãos

Implementar identificação e tratamento seguro de arquivos preparados ou selados que não pertençam a transações publicadas.

Garantir:

- Não adoção automática de órfãos.
- Não utilização de evidências sem vínculo transacional.
- Preservação das referências válidas.
- Contabilização dos recursos físicos.
- Diagnóstico verificável.

Não realizar exclusão automática de evidências potencialmente válidas.

## 7. Concorrência e isolamento

Demonstrar proteção contra:

- Dois escritores concorrentes.
- Publicação sobre head obsoleto.
- Abertura incompatível.
- Experimento divergente.
- Perfil divergente.
- Reutilização indevida de namespace.
- Escrita em modo read_only.

Preservar as correções read_only da F.2.1, inclusive nos helpers internos.

## 8. Âncoras e rollback

Definir contrato explícito de âncora confiável, vinculando:

- Identidade do experimento.
- Head.
- Raiz probatória.
- Checkpoint.
- Contadores.
- Perfil.
- Revisão transacional.

Demonstrar rejeição de rollback quando existir âncora confiável independente.

Documentar os limites da proteção quando todo o armazenamento e suas referências forem adulterados conjuntamente.

Não alegar autenticação externa sem mecanismo efetivamente demonstrado.

## 9. Orçamentos

Preservar o contrato sucessor da F.2.1:

- Trabalho operacional cumulativo: 64M.
- Trabalho de auditoria cumulativo: 520M.
- Trabalho combinado: 584M.
- Trabalho individual: 4M.
- Registros lógicos: 1.024.
- Reservas residentes: 1.024.
- Entradas modeladas: 200.000.
- Bytes combinados: 4 MiB.

Preservar as demais guardas estruturais e físicas.

Contabilizar custos de persistência, retomada, recuperação, verificação, tentativas rejeitadas e arquivos órfãos.

Não reiniciar orçamentos após reinicialização.

Definir tratamento durável dos custos de tentativas interrompidas, distinguindo trabalho confirmado, reservado e não observável.

Não utilizar o orçamento de auditoria para financiar operações.

## 10. Auditabilidade

Preservar a auditoria progressiva independente.

Demonstrar continuidade do cursor após reinicialização e preservação dos respectivos contadores.

Manter auditoria separada da autoridade operacional.

Utilizar cenários comprovadamente auditáveis.

Não declarar garantia universal de auditabilidade.

O prefixo 74 da F.2.1 permanece não auditado. Não alterar retroativamente esse resultado.

## 11. Cenários obrigatórios

Preservar os dez cenários funcionais da F.2.1:

1. Duas IOC Market.
2. Duas Limit IOC.
3. Market/Buy Stop.
4. Cancelamento conjunto E.1.
5. Rejeição e nova solicitação de cancelamento de duas Stop Limit.
6. Fill durante cancelamento.
7. Revisão de preço.
8. Revisão de quantidade.
9. Expiração por candles.
10. Substituição de ordem.

Demonstrar equivalência antes e depois da persistência.

Selecionar casos representativos para interrupções reais, concorrência e resultados incertos.

Preservar preços, quantidades, identidades, causalidade, estados, prioridades e consumo de liquidez.

## 12. Medições

Medir:

- Custo de publicação transacional.
- Custo de retomada.
- Custo de recuperação.
- Volume físico.
- Residência quente.
- Trabalho individual e cumulativo.
- Custo de auditoria.
- Impacto das garantias de durabilidade.

Utilizar fixtures pequenas e sequências representativas.

Não exigir 128 operações nem repetir curvas extensas sem necessidade.

A prioridade é validar persistência e recuperação, não resolver novamente todos os problemas de escalabilidade.

## 13. Critérios de aprovação

Exigir:

- Persistência transacional efetiva.
- Recuperação após interrupção real de processo.
- Ausência de duplicação de efeitos.
- Preservação dos contadores.
- Resolução de solicitações incertas.
- Integridade dos checkpoints e índices.
- Isolamento concorrente.
- Respeito ao modo read_only.
- Auditoria independente.
- Equivalência funcional.
- Preservação histórica.

Caso um requisito fundamental seja bloqueado, documentar precisamente a causa e interromper para avaliação humana.

## 14. Restrições

- Não iniciar G, H ou O12.9.
- Não ampliar cotas.
- Não modificar CAS.
- Não modificar runtimes ou testes históricos.
- Não truncar evidências.
- Não implementar novas funcionalidades financeiras.
- Não implementar posições, risco, PnL, netting ou hedging.
- Não implementar scheduler ou cache global.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

Utilizar testes direcionados durante o desenvolvimento e uma única consolidação final após revisão.

## 15. Entrega

Produzir:

- SF_O12_8F3_REPORT.md.
- Contrato versionado de persistência.
- Protocolo transacional.
- Contrato de recuperação.
- Política de arquivos órfãos.
- Contrato de âncoras e rollback.
- Evidências de interrupção real.
- Evidências de concorrência.
- Evidências de idempotência.
- Matriz de equivalência.
- Medições de recursos.
- Inventário de limitações.
- Parecer sobre encerramento da F.
- Preparação documental da G.

Preservar os 1.955 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a G.

Priorizar qualidade, integridade transacional e soluções proporcionais, sem perfeccionismo desnecessário.