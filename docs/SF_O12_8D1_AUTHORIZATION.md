# AUTORIZAÇÃO — SF-O12.8D.1 — Correção localizada de capacidade operacional

## 1. Base

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 5f1b334.
- 1.755 testes aprovados, sem falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A/B/C aprovadas no escopo experimental offline.
- O12.8D parcialmente implementada, sem aprovação integral.
- O12.8E–H não iniciadas.

Fica autorizada exclusivamente a correção localizada de capacidade identificada na O12.8D.

Conferir Git, remoto e integridade.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- SF_O12_8D_REPORT.md
- SF_O12_8D_CAPACITY.md
- SF_O12_8D_CONTRACT.md
- SF_O12_8D_ACCEPTANCE.md
- SF_O12_8D_COST.json
- SF_O12_8D_REPLAY.json
- SF_O12_8D_VALIDATION.json
- Contratos e relatórios A/B/C.
- Contratos operacionais O12.7.
- Soluções anteriores de retenção e compartilhamento probatório da O12.6G.
- Roadmap atualizado.

## 2. Objetivo

Eliminar os bloqueios fundamentais de concorrência identificados na O12.8C/D, preservando as cotas, semântica, causalidade, identidades, evidências e atomicidade.

Não realizar refatoração geral de escala.

## 3. Bloqueios de referência

Preservar como evidências históricas:

- Duas IOC da C: 106.132 entradas tentadas.
- Duas Limit IOC da D: 103.134 entradas tentadas.
- Market/Buy Stop da D: 100.027 entradas tentadas.
- Limite vigente: 100.000 entradas modeladas.

Os bloqueios anteriores deverão continuar reproduzíveis pelos respectivos contratos e runtimes históricos.

Não modificar testes antigos para transformar bloqueios históricos em aprovações.

## 4. Diagnóstico

Identificar precisamente:

- Fontes probatórias duplicadas.
- Reconstruções integrais desnecessárias.
- Manifestos rematerializados.
- Estados candidatos simultaneamente retidos.
- Referências compartilháveis.
- Índices e estruturas auxiliares.
- Alocações temporárias.
- Custos de verificação e replay.

Separar memória modelada de memória física observada.

Não atribuir economia apenas à igualdade de hashes ou identidade de objetos Python.

## 5. Solução autorizada

Avaliar e implementar ponte incremental nova, versionada e opt-in, conforme proposta SF_O12_8D_CAPACITY.md.

Considerar:

- Fonte A imutável e verificada por experimento.
- Manifestos incrementais vinculados à raiz anterior.
- Compartilhamento explícito de fontes probatórias.
- Referências resolvíveis.
- Reserva conjunta do estado candidato.
- Verificação de integridade das extensões.
- Reutilização de mecanismos existentes quando compatíveis.

Preservar B como única autoridade das transições financeiras.

Não editar os contratos e runtimes B v1 e C v1.

Preservar o runtime D original como referência histórica.

Não criar uma segunda máquina de estados financeiros.

Caso a arquitetura proposta seja inviável, documentar o motivo e interromper para avaliação humana antes de ampliar o escopo.

## 6. Contabilização de recursos

Contabilizar efetivamente:

- Fontes compartilhadas.
- Referências.
- Manifestos.
- Índices.
- Estados.
- Evidências.
- Identidades.
- Memória temporária.
- Trabalho de verificação.
- Reconstrução.
- Replay.

Cobrar estruturas compartilhadas conforme sua retenção real e referências conforme seu custo próprio.

Não reduzir artificialmente os coeficientes de contabilização.

Não ampliar cotas.

Não reiniciar orçamentos durante uma operação para contornar limites.

Não dividir artificialmente o experimento em múltiplos Models.

Não descartar, truncar ou tornar provas irresolvíveis.

## 7. Casos obrigatórios de recuperação

### A. Duas IOC a mercado

Reproduzir o cenário bloqueado da O12.8C mediante nova ponte ou adaptador versionado.

Preservar política de preenchimento, prioridade, quantidades, liquidez e evidências.

Demonstrar conclusão abaixo das cotas.

### B. Duas Limit IOC

- Duas ordens de 10 unidades.
- Liquidez compartilhada de 15 unidades.
- Prioridade explicitamente definida.

Demonstrar:

- Primeira ordem: 10 unidades executadas.
- Segunda ordem: 5 unidades executadas e 5 canceladas.
- Consumo total: 15 unidades.
- Nenhum preenchimento adicional.
- Nenhuma reutilização indevida de liquidez.

### C. Market/Buy Stop

Reproduzir o cenário misto da D.

Demonstrar:

- Admissão das duas intenções.
- Preenchimento elegível da ordem Market.
- Ativação causal da Buy Stop.
- Ausência de preenchimento prematuro da Buy Stop.
- Consumo compartilhado correto.
- Continuidade posterior conforme política declarada.

Preservar a exigência de observação posterior e latência da fase ativada.

## 8. Atomicidade

Demonstrar que falhas durante a segunda ordem de um lote não deixam:

- Fills parciais indevidos.
- Ativações publicadas indevidamente.
- Liquidez consumida.
- Identidades parcialmente registradas.
- Manifestos inconsistentes.
- Estados candidatos acessíveis como definitivos.

Incluir falhas deliberadas de integridade e capacidade.

Preservar o head anterior integralmente quando a publicação conjunta falhar.

## 9. Integridade probatória

Testar rejeição de:

- Fonte adulterada.
- Manifesto adulterado.
- Raiz anterior incompatível.
- Referência inexistente.
- Referência de outro experimento.
- Revisão incompatível.
- Evidência indisponível.
- Identidade repetida com conteúdo divergente.
- Extensão que modifica indevidamente o prefixo.

Não confiar exclusivamente em hashes declarados pelo produtor.

Preservar provas anteriores resolvíveis.

## 10. Equivalência semântica

Comparar a nova implementação com os runtimes aprovados nos cenários que anteriormente concluíam dentro das cotas.

Exigir igualdade de:

- Ativações.
- Fills.
- Quantidades.
- Preços.
- Estados.
- Consumo de liquidez.
- Ordenação causal.
- Resultados de admissão.
- Políticas aplicadas.

Preservar identidades existentes quando seu conteúdo semântico for equivalente.

Quando uma nova identidade técnica for necessária por mudança versionada de manifesto ou envelope, documentar sua relação verificável com a identidade anterior.

Não mascarar divergências com tolerâncias arbitrárias.

Utilizar oráculos independentes nos cenários anteriormente bloqueados.

## 11. Replay

Demonstrar replay determinístico completo.

Verificar:

- Reconstrução das fontes compartilhadas.
- Resolução das referências.
- Integridade dos manifestos.
- Identidades.
- Ativações.
- Fills.
- Estados.
- Consumo de liquidez.
- Invariância causal de prefixo.

Não implementar persistência definitiva, pertencente à O12.8F.

## 12. Medições

Apresentar comparação antes/depois para:

- Execução individual Stop.
- Execução individual Stop Limit.
- Execução individual Limit IOC.
- Duas IOC a mercado.
- Duas Limit IOC.
- Market/Buy Stop.

Registrar:

- Entradas modeladas.
- Pico de memória Python observado, quando pertinente.
- Trabalho individual e cumulativo.
- Trabalho de replay.
- Quantidade de fontes únicas.
- Quantidade de referências.
- Estruturas duplicadas evitadas.
- Margem restante até os limites.

Não extrapolar resultados para centenas ou milhares de ordens.

Não repetir benchmarks históricos de escala.

## 13. Critérios de aprovação

A correção somente poderá ser proposta como concluída se:

- Os três cenários fundamentais anteriormente bloqueados forem concluídos.
- As cotas existentes forem respeitadas.
- A atomicidade for demonstrada.
- As evidências permanecerem verificáveis.
- Os cenários individuais preservarem equivalência semântica.
- O replay for determinístico.
- Os testes históricos permanecerem intactos.

Caso algum requisito não seja alcançado, entregar diagnóstico parcial e interromper para avaliação humana.

Não declarar automaticamente a O12.8D aprovada.

## 14. Restrições

- Não iniciar O12.8E–H.
- Não iniciar O12.9.
- Não ampliar cotas.
- Não alterar fórmulas históricas.
- Não modificar CAS.
- Não implementar cache global.
- Não implementar scheduler.
- Não implementar persistência definitiva.
- Não implementar novas funcionalidades financeiras.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

Executar testes direcionados durante o desenvolvimento e uma única consolidação final após revisão.

## 15. Entrega

Produzir:

- SF_O12_8D1_REPORT.md.
- Contrato versionado da correção.
- Diagnóstico de capacidade antes/depois.
- Matriz de equivalência semântica.
- Matriz de aceitação.
- Evidências de integridade e atomicidade.
- Evidências de replay.
- Medições de orçamento combinado.
- Testes positivos e negativos.
- Limitações remanescentes.
- Parecer técnico sobre a possibilidade de aprovação integral da O12.8D.

Preservar os 1.755 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a O12.8E.

Priorizar correção localizada, integridade, determinismo e capacidade efetivamente demonstrada.