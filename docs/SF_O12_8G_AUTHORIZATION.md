# AUTORIZAÇÃO — SF-O12.8G — Reconciliação, netting e hedging

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 73200f4.
- 1.977 testes aprovados, zero falhas, erros ou skips.
- 201 históricos preservados.
- Catálogo 53/30.
- O12.8A–F aprovadas no escopo experimental offline.
- G, H e O12.9 não iniciadas.

Autorizar exclusivamente a O12.8G.

Registrar formalmente a aprovação delimitada da F.3 e o encerramento técnico da F, preservando todas as ressalvas históricas.

Preservar esta autorização integral em documento próprio.

Consultar os contratos, relatórios e evidências A–F, especialmente:

- SF_O12_8F3_REPORT.md.
- SF_O12_8F3_CONTRACT.md.
- SF_O12_8F3_PROTOCOL.md.
- SF_O12_8F3_RECOVERY.md.
- SF_O12_8F3_LIMITATIONS.md.
- SF_O12_8F3_PREPARATION_FOR_G.md.
- Contratos financeiros da O12.8B.
- Contratos de execução C, D e E.
- Roadmap atualizado.

## 2. Objetivo

Implementar reconciliação operacional e representação experimental dos modelos de conta netting e hedging.

Estabelecer uma base confiável para a futura gestão de posições, risco e portfólios.

Criar contrato versionado, experimental e opt-in.

Manter B como única autoridade das transições financeiras de ordens e negócios.

A representação de posições deverá ser derivada dos negócios admitidos, sem inventar fills ou criar autoridade financeira paralela.

## 3. Identidades e relacionamentos

Definir explicitamente:

- Identidade da conta experimental.
- Modelo de conta.
- Instrumento.
- Estratégia.
- Ordem.
- Intenção.
- Negócio.
- Posição.
- Perna lógica.
- Revisão.
- Evento de reconciliação.

Preservar os relacionamentos entre ordens, negócios e posições.

Não confundir ordem com posição ou negócio.

Não permitir agregação entre contas ou instrumentos incompatíveis.

## 4. Modelo netting

Implementar representação de uma posição líquida por instrumento dentro da mesma conta experimental.

Demonstrar:

- Abertura comprada.
- Abertura vendida.
- Aumento de posição.
- Redução parcial.
- Encerramento integral.
- Reversão.
- Múltiplos negócios provenientes de uma ordem.
- Múltiplas ordens contribuindo para uma posição.
- Atualização determinística do preço médio.
- Preservação das identidades e da causalidade.

Em reversões, distinguir quantidade encerrada da quantidade efetivamente aberta na direção oposta.

Não utilizar preço médio inadequado após redução ou reversão.

## 5. Modelo hedging

Implementar representação de múltiplas posições independentes no mesmo instrumento.

Demonstrar:

- Duas posições compradas simultâneas.
- Duas posições vendidas simultâneas.
- Posições compradas e vendidas coexistentes.
- Encerramento parcial de posição específica.
- Encerramento integral de posição específica.
- Preservação das demais posições.
- Múltiplos fills associados à mesma posição.

Exigir identificação inequívoca da posição afetada.

Não inferir automaticamente qual posição deverá ser encerrada.

Operações especiais não contempladas, incluindo Close By, deverão ser explicitamente rejeitadas ou registradas como pendentes.

## 6. Pernas lógicas e atribuição

Avaliar representação de pernas lógicas independentes dentro de uma posição líquida.

Essa capacidade será importante para estratégias com:

- Entradas escalonadas.
- Entradas independentes.
- Saídas parciais.
- Alvos diferentes.
- Múltiplos sinais.
- Estratégias coexistentes.

Distinguir posição física simulada de atribuição lógica.

Não inventar posições físicas adicionais em netting.

Definir política explícita e determinística de atribuição de quantidades.

Não escolher silenciosamente FIFO, LIFO ou outra política.

Caso a atribuição completa exija mecanismos da O12.9, implementar somente o contrato necessário e registrar a pendência.

## 7. Reconciliação

Implementar reconciliação entre:

- Ordens.
- Negócios.
- Quantidades solicitadas.
- Quantidades executadas.
- Quantidades canceladas.
- Quantidades pendentes.
- Posições.
- Pernas lógicas.
- Identidades consumidas.
- Estado persistido.

Demonstrar conservação das quantidades.

Distinguir exposição líquida de exposição bruta.

Detectar:

- Negócio duplicado.
- Negócio ausente.
- Negócio incompatível.
- Quantidade excedente.
- Identidade divergente.
- Evento fora de ordem.
- Posição incompatível.
- Referência inexistente.
- Divergência entre estado derivado e estado informado.

Produzir diagnóstico tipado.

Não corrigir divergências silenciosamente.

## 8. Eventos tardios e inconsistências

Integrar a reconciliação com os mecanismos de quarentena da O12.8B.

Preservar fatos confirmados e evidências anteriores.

Demonstrar tratamento de eventos:

- Duplicados.
- Tardios.
- Ambíguos.
- Incompatíveis.
- Recebidos após cancelamento.
- Recebidos após encerramento.

Não inventar mecanismos de correção de corretora.

Quando a resolução exigir informação externa indisponível, manter estado inconclusivo e impedir efeitos indevidos.

## 9. Unidades e preços

Preservar unidades explícitas e metadados instrumentais aprovados.

Distinguir:

- Quantidade.
- Lote.
- Contrato.
- Preço.
- Distância.
- Tick size.
- Point size.
- Exposição líquida.
- Exposição bruta.

Preservar precisão determinística.

Não introduzir arredondamentos silenciosos.

Não declarar equivalência financeira nativa com MT5.

Não implementar nesta etapa cálculo completo de PnL, margem, patrimônio, custos ou risco.

## 10. Persistência e recuperação

Integrar o novo estado derivado com a arquitetura transacional F.3.

Demonstrar:

- Retomada após reinicialização.
- Preservação das posições derivadas.
- Idempotência.
- Preservação das identidades.
- Reconciliação após recuperação.
- Ausência de duplicação de efeitos.
- Compatibilidade com checkpoints e auditoria.

Utilizar cenários representativos.

Não repetir integralmente a matriz de interrupções F.3 sem necessidade.

Não alterar os runtimes históricos.

## 11. Cenários obrigatórios

Validar com fixtures sintéticas e oráculos independentes:

1. Netting: compra de 10 unidades.
2. Netting: compra adicional de 5 unidades a preço diferente.
3. Netting: venda parcial de 4 unidades.
4. Netting: encerramento integral.
5. Netting: reversão de posição comprada para vendida.
6. Netting: reversão de posição vendida para comprada.
7. Hedging: duas posições compradas independentes.
8. Hedging: compra e venda simultâneas.
9. Hedging: encerramento parcial de posição identificada.
10. Hedging: encerramento integral sem afetar outras posições.
11. Múltiplos fills e cancelamento do saldo remanescente.
12. Repetição de negócio já consumido.
13. Evento incompatível ou fora de ordem.
14. Reconciliação após reinicialização.
15. Separação entre contas e instrumentos.
16. Atribuição lógica de múltiplas entradas, no escopo efetivamente suportado.

Preservar os dez cenários funcionais aprovados na F.

## 12. Capacidade

Preservar os contratos de recursos F.2.1/F.3.

Contabilizar:

- Posições.
- Pernas lógicas.
- Índices.
- Relacionamentos.
- Evidências.
- Estado anterior e candidato.
- Reconciliação.
- Checkpoints.
- Persistência.
- Auditoria.

Não ampliar cotas.

Não reiniciar contadores.

Não exigir novas curvas extensas de crescimento.

Utilizar cenários pequenos e representativos, comprovadamente auditáveis.

Preservar as limitações anteriores, incluindo o prefixo 74 não auditado e o prazo absoluto de 120 segundos.

## 13. Critérios de aprovação

Exigir:

- Representação correta de netting.
- Representação correta de hedging.
- Conservação de quantidades.
- Identidades inequívocas.
- Preços médios determinísticos.
- Reconciliação verificável.
- Detecção de inconsistências.
- Idempotência.
- Atomicidade.
- Persistência e recuperação.
- Auditoria independente.
- Preservação histórica.

Não declarar homologação com corretoras ou MT5.

Caso um requisito fundamental permaneça bloqueado, entregar diagnóstico preciso e interromper para avaliação humana.

## 14. Restrições

- Não iniciar H ou O12.9.
- Não implementar gestão completa de posições e risco.
- Não implementar trailing stop, break-even ou proteção dinâmica.
- Não implementar PnL, margem ou patrimônio completos.
- Não ampliar cotas.
- Não modificar CAS.
- Não modificar runtimes ou testes históricos.
- Não truncar evidências.
- Não criar autoridade financeira paralela.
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

- SF_O12_8G_REPORT.md.
- Contrato versionado de reconciliação.
- Contrato netting.
- Contrato hedging.
- Contrato de atribuição lógica.
- Matriz de conservação de quantidades.
- Matriz de equivalência.
- Evidências de integridade e atomicidade.
- Evidências de persistência e recuperação.
- Medições de recursos.
- Inventário de limitações.
- Preparação documental da H.

Preservar os 1.977 IDs anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar UTF-8 efetivamente.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Não iniciar automaticamente a H.

Priorizar qualidade, correção financeira e soluções proporcionais, evitando perfeccionismo desnecessário.