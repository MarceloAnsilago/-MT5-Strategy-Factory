# SF-O12.7A — Regularização final dos testes históricos

## 1. Base

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 095b8fe.
- 1.369 testes distintos, dos quais 1.367 aprovados.
- 34 novos testes da O12.7A aprovados.
- O12.7A aprovada funcionalmente, com encerramento condicionado à regularização dos dois testes históricos.

Preservar esta autorização em documento próprio.

Consultar:

- SF_O12_7A_REPORT.md
- SF_O12_7A_CONTRACT.md
- SF_O12_7A_VALIDATION.json
- SF_O12_7A_BASELINE_DIAGNOSTIC.json
- SF_O12_6_CLOSURE.md

## 2. Objetivo exclusivo

Regularizar as falhas históricas:

- SelectionAcceptance.test_CF_frozen_contracts
- EvidenceDiagnostics.test_no_native_runtime_changes

Ambas reproduzidas na base limpa e026a1e, relacionadas à atualização documental autorizada de docs/research/RESEARCH_STATUS.md.

## 3. Correção autorizada

Inspecionar os testes, suas fronteiras históricas e os commits envolvidos.

Confirmar que a alteração documental foi efetivamente autorizada e não modificou contratos ou runtimes protegidos.

Corrigir exclusivamente as fronteiras de verificação necessárias, preservando:

- Identidades dos testes.
- Critérios originais de integridade.
- Proteção dos arquivos históricos.
- Detecção de alterações não autorizadas.
- Evidências originais das falhas.

Preferir vinculação explícita à revisão documental autorizada e seus hashes, quando tecnicamente apropriado.

Não adicionar permissões genéricas para alterações futuras.

Não desativar testes, utilizar skip, expectedFailure ou remover assertions para obter aprovação.

Demonstrar que alterações documentais não autorizadas continuam sendo detectadas.

## 4. Validação

Executar inicialmente os dois testes afetados e os casos de integridade diretamente relacionados.

Após aprovação direcionada, realizar uma única rodada consolidada final.

Meta: 1.369/1.369 testes aprovados, acrescidos de eventuais novos testes necessários à proteção da correção.

Preservar todos os 1.369 IDs anteriores.

Não repetir benchmarks.

Não modificar a implementação funcional da O12.7A.

## 5. Ressalvas preservadas

- Consumo exclusivamente em memória.
- Sem garantia de consumo único após reinício.
- Admissão real restrita a PETR4.
- Admissão multiativo não homologada.
- Runtimes experimentais ainda sem adaptador operacional aprovado.
- Limitações de escala da O12.6.
- Sem autenticação de origem de mercado.

Não tentar resolver essas limitações nesta autorização.

## 6. Restrições

- Não iniciar O12.7B/C/D.
- Não modificar fórmulas ou runtimes.
- Não ampliar cotas.
- Não modificar CAS.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não compilar MQL5.
- Não executar backtests.
- Não realizar merge.

## 7. Entrega

Produzir relatório sucinto contendo:

- Causa confirmada das duas falhas.
- Correção aplicada.
- Arquivos modificados.
- Evidência de preservação dos critérios de integridade.
- Resultado consolidado dos testes.
- Preservação dos 201 históricos e catálogo 53/30.
- Ressalvas da O12.7A.

Validar UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana, sem iniciar automaticamente a O12.7B.

Manter a intervenção pequena, objetiva e tecnicamente fundamentada.
