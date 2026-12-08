# AUTORIZAÇÃO — SF-O12.8E.5 — Conclusão funcional delimitada da E

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: dbd3adc.
- 1.836 testes aprovados.
- 201 históricos preservados.
- Catálogo 53/30.
- E.4 aprovada no escopo experimental offline.
- E funcional permanece parcial.

Autorizar exclusivamente a E.5.



Registrar formalmente a aprovação E.4 e preservar esta autorização integral.



Consultar os contratos, relatórios e autorizações da E original, E.2, E.3 e E.4, especialmente SF_O12_8E4_NEXT.md.

## 2. Objetivo

Concluir as funcionalidades originalmente previstas na O12.8E, em cenários experimentais delimitados:

- Validade GTC.
- Validade por sessão.
- Validade por timestamp.
- Validade por quantidade de candles.
- Expiração causal.
- Cancelamento solicitado, confirmado e rejeitado.
- Alterações de preço.
- Alterações de quantidade.
- Revisões.
- Cancelamento e substituição.
- Corridas e conflitos operacionais.
- Integração com memória, eventos e expressões matemáticas.

Reutilizar integralmente os requisitos e os 40 critérios de aceitação da autorização original E.



Preservar e reaproveitar a implementação parcial da E.2.

## 3. Arquitetura obrigatória

Utilizar a fachada sf-profiled-operations-1, aprovada na E.4, com seleção explícita do perfil balanceado.



Limites autorizados:

- 1.024 registros.
- 200.000 entradas modeladas.
- 4 MiB de orçamento combinado.
- 4 milhões de unidades de trabalho por operação.
- 64 milhões de trabalho cumulativo.

Preservar as guardas físicas e os limites estruturais independentes.



Manter B como única autoridade das transições financeiras.



Reutilizar a ponte incremental D.1 e a arquitetura probatória E.1.



Não criar máquina de estados financeiros paralela.

## 4. Preservação semântica

Garantir:

- Causalidade.
- Conservação de quantidades.
- Preservação de fills anteriores.
- Revisões identificadas.
- Normalização de preços e quantidades.
- Ordenação verificável.
- Idempotência.
- Atomicidade.
- Integridade das evidências.
- Replay determinístico.

Não presumir confirmação de cancelamento a partir de mera solicitação.



Não modificar retroativamente ativações, fills ou prioridades.



Não resolver ambiguidades escolhendo retrospectivamente o resultado financeiro mais favorável.

## 5. Capacidade

Utilizar fixtures pequenas e representativas.



Não exigir grandes sequências operacionais para demonstrar funcionalidades individuais.



A aprovação funcional delimitada não representa homologação para backtests prolongados.



Preservar os limites estruturais de JSON, Tape, referências e fontes.



Não ampliar novamente os perfis.



Não fragmentar artificialmente experimentos para contornar cotas.



Registrar consumo individual e cumulativo.



Caso um cenário funcional fundamental seja bloqueado, preservar os resultados válidos, documentar precisamente o recurso limitante e interromper para avaliação humana.



Não iniciar nova correção arquitetural automaticamente.

## 6. Validação

Executar os 40 critérios originais da E.



Identificar individualmente:

- Critérios aprovados.
- Critérios parcialmente atendidos.
- Critérios bloqueados.
- Critérios não executados.

Preservar os cinco cenários de referência da E.4.



Demonstrar equivalência semântica, integridade, atomicidade e replay.



Utilizar oráculos independentes e testes negativos.



Executar testes direcionados durante o desenvolvimento e uma única consolidação final após revisão.

## 7. Restrições

- Não iniciar E.6, F–H ou O12.9.
- Não implementar segmentação física definitiva.
- Não implementar índices autenticados definitivos.
- Não implementar checkpoints ou persistência definitiva.
- Não modificar CAS.
- Não ampliar cotas.
- Não modificar runtimes históricos.
- Não truncar evidências.
- Não implementar posições, risco, PnL, netting ou hedging.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

## 8. Entrega

Produzir:

- SF_O12_8E5_REPORT.md.
- Contrato funcional versionado.
- Matriz dos 40 critérios originais.
- Evidências de integração com E.4.
- Evidências de atomicidade, integridade e replay.
- Medições de capacidade.
- Limitações remanescentes.
- Parecer sobre conclusão funcional delimitada da E.
- Preparação documental da E.6.

Preservar os 1.836 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.



Validar UTF-8 efetivamente.



Realizar commit, push e confirmar Git limpo.



Encerrar para avaliação humana.



Não iniciar automaticamente outra etapa.



Priorizar qualidade e conclusão funcional, evitando otimizações prematuras e consumo redundante de recursos.
