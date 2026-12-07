# AUTORIZAÇÃO — SF-O12.8E.2 — Retomada funcional da O12.8E

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 0bec84d.
- 1.798 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–D/D.1 aprovadas no escopo experimental offline.
- O12.8E.1 aprovada tecnicamente no escopo experimental offline.
- O12.8E funcional permanece pendente.
- F–H/O12.9 não iniciadas.

Autorizar exclusivamente a retomada funcional da O12.8E, denominada E.2.

Preservar esta autorização integral em documento próprio.

Conferir Git, remoto e integridade.

## 2. Reutilização da autorização original

A autorização SF_O12_8E_AUTHORIZATION.md permanece integralmente aplicável, incluindo seus 40 critérios mínimos de aceitação, objetivos, restrições e entregáveis.

A presente autorização complementa a anterior, substituindo apenas a base técnica e determinando o uso da arquitetura probatória aprovada na E.1.

Consultar obrigatoriamente:

- SF_O12_8E_AUTHORIZATION.md.
- SF_O12_8E_REPORT.md.
- SF_O12_8E_CAPACITY.json.
- SF_O12_8E1_REPORT.md.
- SF_O12_8E1_CONTRACT.md.
- SF_O12_8E1_COST.json.
- SF_O12_8E1_GROWTH.json.
- SF_O12_8E1_EQUIVALENCE.json.
- SF_O12_8E1_REPLAY.json.
- SF_O12_8E1_VALIDATION.json.
- Contratos anteriores pertinentes.
- Roadmap atualizado.

Registrar formalmente a aprovação E.1 com todas as ressalvas.

## 3. Objetivos funcionais

Implementar integralmente o escopo originalmente autorizado:

- Validade GTC.
- Validade por sessão.
- Validade até timestamp.
- Validade por quantidade de candles.
- Expiração causal.
- Cancelamento solicitado e confirmado.
- Alterações de preço.
- Alterações de quantidade.
- Revisões de ordens.
- Cancelamento e substituição.
- Corridas entre ativação, cancelamento, expiração, alteração e preenchimento.
- Integração com memória operacional e condições matemáticas.
- Identidades, atomicidade, integridade e replay.

Preservar todos os critérios originais.

Não considerar o diagnóstico E.1 como implementação funcional da E.

## 4. Arquitetura obrigatória

Utilizar a arquitetura versionada sf-operational-evidence-1, aprovada na E.1, sobre a ponte incremental D.1.

Preservar:

- B como única autoridade das transições financeiras.
- Fontes imutáveis verificadas.
- Serialização progressiva.
- Segmentos e referências resolvíveis.
- Encadeamento de raízes.
- Publicação conjunta.
- Contabilização combinada.
- Causalidade.
- Identidades históricas.

Não criar máquina de estados financeiros paralela.

Não reintroduzir buffers integrais desnecessários nas selagens já corrigidas.

Preservar os runtimes anteriores.

## 5. Capacidade e limitações

Considerar os resultados aprovados da E.1:

- Cenário recuperado: 611.954 bytes.
- Margem de serialização: 41,64%.
- Entradas modeladas: 84.870.
- Trabalho da operação final: 200.046.
- Sequência progressiva: 24 operações admitidas.
- Operação 25 bloqueada por trabalho cumulativo.
- Nenhuma publicação parcial.

Manter os limites existentes:

- 100.000 entradas modeladas.
- 1.048.576 bytes.
- 2.000.000 unidades de trabalho.

A margem de bytes não representa margem equivalente nos demais recursos.

Monitorar especialmente:

- Crescimento cumulativo do trabalho.
- Revisões sucessivas.
- Retenção de estados candidatos.
- Verificação repetida de envelopes.
- Fixtures cumulativas.
- Custos de replay.
- Entradas modeladas.

Preservar no rastreador a necessidade futura de checkpoints operacionais e verificação incremental.

Não implementar nova otimização geral nesta etapa.

Caso um cenário funcional fundamental seja bloqueado, documentar precisamente e interromper para avaliação humana.

Não ampliar cotas, truncar evidências ou reiniciar orçamentos para contornar bloqueios.

## 6. Validação

Executar os 40 critérios da autorização original E.

Acrescentar regressões específicas para:

- Preservação dos três cenários recuperados pela D.1.
- Preservação do cenário recuperado pela E.1.
- Validade e cancelamento utilizando serialização progressiva.
- Revisões e substituições com referências históricas resolvíveis.
- Falhas de capacidade sem publicação parcial.
- Integridade dos segmentos após alterações sucessivas.
- Replay determinístico.
- Invariância causal de prefixo.

Utilizar oráculos independentes e fixtures pequenas.

Não repetir benchmarks históricos de escala.

Utilizar testes direcionados durante o desenvolvimento e uma única consolidação final após revisão.

## 7. Restrições

- Não iniciar F–H/O12.9.
- Não ampliar cotas.
- Não modificar CAS.
- Não implementar checkpoints operacionais definitivos.
- Não implementar persistência definitiva.
- Não implementar scheduler ou cache global.
- Não implementar posições, risco, PnL, netting ou hedging.
- Não modificar runtimes históricos.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

## 8. Entrega

Produzir:

- SF_O12_8E2_REPORT.md.
- Contrato funcional versionado.
- Políticas de validade, expiração, cancelamento, alterações e substituição.
- Matriz integral dos 40 critérios originais.
- Evidências de integração com E.1.
- Evidências de atomicidade e integridade.
- Evidências de replay.
- Medições de orçamento combinado.
- Diagnóstico dos gargalos remanescentes.
- Parecer sobre aprovação integral da O12.8E.
- Preparação documental da O12.8F.

Preservar os 1.798 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a O12.8F.

Priorizar qualidade, causalidade, determinismo e integridade, evitando perfeccionismo desnecessário e consumo redundante de recursos.