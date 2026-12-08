# AUTORIZAÇÃO — SF-O12.8F.2.1 — Regularização dos recursos e auditabilidade

## 1. Base

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 37b1e3a.
- 1.927 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- E.6, F.1 e F.2 parcialmente aprovadas.
- F.3 e etapas posteriores não iniciadas.

Autorizar exclusivamente a F.2.1.

Registrar a aprovação parcial da F.2 e preservar esta autorização integral.

Consultar os relatórios, contratos, evidências e autorizações E.4–F.2, especialmente:

- SF_O12_8F2_REPORT.md.
- SF_O12_8F2_CLOSURE.json.
- SF_O12_8F2_RECORD_PRESSURE.md.
- SF_O12_8F2_RECORD_PRESSURE.json.
- SF_O12_8F2_AUDIT_CONTRACT.md.
- SF_O12_8F2_GROWTH.json.
- SF_O12_8F2_PREPARATION_FOR_F3.md.

## 2. Objetivo

Resolver estruturalmente os gargalos de contabilização de registros e auditoria integral.

Evitar novas correções pontuais que apenas transfiram o bloqueio para outro recurso.

Implementar contrato sucessor versionado, experimental e opt-in, preservando integralmente os contratos históricos.

## 3. Correção obrigatória de read_only

Corrigir Archive.prepare_blob e investigar todas as superfícies internas capazes de produzir mutações em modo somente leitura.

Garantir rejeição antes de qualquer efeito físico indevido.

Testar:

- Criação de arquivos.
- Criação de diretórios.
- Escrita de segmentos.
- Selagem.
- Alteração de índices.
- Publicação.
- Invocação direta dos helpers internos.

Preservar o runtime histórico F.2, utilizando implementação sucessora quando necessário.

## 4. Regularização dos registros

Investigar a composição da tentativa 67:

- Motor: 188 registros.
- Índices: 700 registros.
- Nós e certificados: 138 registros.
- Total: 1.026 registros.

As 140 identidades de índice recebem cinco reservas cada.

Identificar precisamente a finalidade, coexistência, duração e necessidade de cada reserva.

Avaliar representação incremental, compartilhamento imutável e eliminação comprovada de duplicações.

Separar contratualmente:

- Registros lógicos acumulados.
- Registros residentes.
- Reservas simultâneas.
- Índices.
- Registros arquivados.
- Metadados.
- Referências.
- Órfãos.

Não reduzir arbitrariamente o multiplicador cinco.

Qualquer redução deverá ser sustentada por mudança efetiva de representação, invariantes verificáveis e testes de coexistência.

Não tratar registros arquivados como inexistentes.

Preservar limites cumulativos independentes.

## 5. Orçamentos operacionais e de auditoria

Autorizar explicitamente o estudo e a implementação experimental de orçamentos independentes para:

A. Execução operacional.

B. Auditoria independente.

Preservar o teto operacional cumulativo de 64 milhões de unidades.

Preservar o teto individual de quatro milhões.

A auditoria deverá possuir orçamento próprio, finito, fundamentado e contabilizado integralmente.

Definir também um limite combinado explícito e conservador.

Não permitir transferência de saldo da auditoria para execução operacional.

Não permitir que a auditoria produza efeitos financeiros operacionais.

Não reiniciar contadores durante retomadas, checkpoints ou mudanças de cursor.

Registrar separadamente trabalho operacional, trabalho de auditoria e trabalho combinado.

A nova separação constitui alteração contratual explícita, não recuperação retroativa do experimento histórico F.2.

## 6. Garantia de auditabilidade

Investigar mecanismo conservador de admissão que considere a capacidade futura de auditoria do prefixo candidato.

Evitar admitir novos estados cuja auditoria integral não possa ser concluída dentro dos limites contratados.

Demonstrar a validade das estimativas ou reservas utilizadas.

Caso não seja possível garantir essa propriedade, documentar precisamente a limitação e não declarar garantia universal.

Preservar auditoria progressiva, cursor verificável e replay independente.

Não substituir replay semântico por simples conferência de hashes.

## 7. Redução de trabalho repetitivo

Investigar:

- Materialização repetida de estruturas históricas.
- Revalidação redundante da fonte.
- Reconstrução de índices.
- Leitura repetida de segmentos.
- Verificação repetida de prefixos imutáveis.

Reutilizar evidências verificadas somente quando sua validade e escopo permanecerem demonstráveis.

Preservar causalidade, integridade, isolamento e contabilização.

Não implementar cache global.

Não declarar complexidade O(delta) sem comprovação.

## 8. Validação funcional

Preservar os dez cenários obrigatórios F.1/F.2.

Demonstrar:

- Continuidade semântica.
- Equivalência financeira.
- Integridade dos índices.
- Conservação de quantidades.
- Preservação das identidades.
- Idempotência.
- Atomicidade.
- Replay integral.
- Auditoria progressiva.
- Isolamento dos orçamentos.
- Rejeição de adulterações.
- Respeito efetivo ao modo read_only.

Manter B como única autoridade das transições financeiras.

## 9. Validação de capacidade

Utilizar a sequência sintética histórica de monitoramento Stop sem ativação.

Avaliar:

- 32 operações.
- 35 operações.
- 64 operações.
- 66 operações.
- 67 operações.
- 128 operações, se admitidas.

Prioridade obrigatória: concluir a auditoria integral do prefixo de 66 operações em novo experimento sucessor, sem adulterar os resultados históricos.

Demonstrar recuperação do bloqueio de registros na operação 67, caso a arquitetura permita.

128 operações constituem objetivo experimental, não autorização para ampliar indiscriminadamente limites.

Medir:

- Registros por categoria.
- Reservas simultâneas.
- Entradas modeladas.
- Bytes combinados.
- Residência quente.
- Volume físico.
- Trabalho operacional individual e cumulativo.
- Trabalho de auditoria individual e cumulativo.
- Trabalho combinado.
- Tempo observado.
- Primeiro gargalo remanescente.

Executar uma única curva dirigida.

## 10. Critérios de aprovação

Exigir:

- Correção efetiva de read_only.
- Contrato de recursos coerente e versionado.
- Separação verificável dos orçamentos.
- Redução fundamentada da pressão de registros.
- Auditoria integral do prefixo de referência.
- Equivalência funcional.
- Integridade e atomicidade.
- Preservação histórica.

Não estabelecer metas artificiais de desempenho.

Caso permaneça bloqueio fundamental, documentar sua causa e interromper para avaliação humana.

## 11. Restrições

- Não iniciar F.3, G, H ou O12.9.
- Não modificar CAS.
- Não modificar runtimes históricos.
- Não truncar evidências.
- Não ampliar indiscriminadamente cotas.
- Não reiniciar artificialmente orçamentos.
- Não implementar persistência transacional definitiva.
- Não implementar novas funcionalidades financeiras.
- Não criar autoridade financeira paralela.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar MQL5.
- Não executar backtests nativos.
- Não realizar merge.

Utilizar testes direcionados durante o desenvolvimento e uma única consolidação final após revisão.

## 12. Entrega

Produzir:

- SF_O12_8F21_REPORT.md.
- Contrato sucessor de recursos.
- Fundamentação das reservas de índices.
- Contrato dos orçamentos independentes.
- Evidências de auditabilidade.
- Evidências da correção read_only.
- Matriz de equivalência.
- Evidências de integridade e atomicidade.
- Curva comparativa.
- Inventário dos gargalos remanescentes.
- Parecer sobre conclusão E.6/F.1/F.2/F.2.1.
- Preparação documental da F.3.

Preservar os 1.927 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Priorizar solução estrutural, proporcional e verificável, evitando perfeccionismo desnecessário.