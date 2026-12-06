# AUTORIZAÇÃO — SF-O12.7C — Transições determinísticas offline

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: 43b1b34.
- 1.414 testes distintos aprovados.
- 201 arquivos históricos preservados.
- Catálogo: 53 indicadores públicos e 30 componentes privados.
- O12.6 formalmente encerrada.
- O12.7A e O12.7B aprovadas tecnicamente no escopo offline.
- O12.7C/D não iniciadas.

Conferir Git, remoto e integridade antes de implementar.

Preservar esta autorização integral em documento próprio.

Consultar obrigatoriamente:

- SF_O12_RETOMADA_2026_12_06.md
- SF_O12_7A_REPORT.md
- SF_O12_7A_CONTRACT.md
- SF_O12_7B_REPORT.md
- SF_O12_7B_CONTRACT.md
- SF_O12_7B_INVENTORY.json
- SF_O12_7B_COST.json
- SF_O12_6G4_O12_7_PREPARATION.md
- Roadmap atualizado.

## 2. Objetivo

Implementar mecanismo experimental versionado e opt-in de transições operacionais determinísticas.

A transição deverá depender exclusivamente de:

- Estado anterior.
- Evento admitido e verificável.
- Memória operacional.
- Parâmetros declarados.
- Condições tipadas.
- Contexto temporal causal.

Produzir novo estado e resultado de transição verificáveis.

Não implementar ordens, posições ou execução financeira.

## 3. Arquitetura

Reutilizar:

- sf-strategy-events-1.
- sf-operational-memory-1.
- sf-memory-math-1.
- Tipos matemáticos aprovados.
- Evidências e mecanismos de causalidade existentes.

Separar:

- Estado matemático.
- Estado operacional.
- Definição de transição.
- Evento disparador.
- Condição de habilitação.
- Resultado da transição.
- Efeitos operacionais futuros.

Evitar arquitetura paralela de evidências.

A função de transição deverá ser determinística, sem dependência implícita de relógio, aleatoriedade, estado global ou efeitos externos.

## 4. Estados e transições

Implementar representação genérica, limitada e extensível de estados e transições declarativas.

Permitir, dentro do escopo offline:

- Permanecer no estado atual.
- Registrar sinal.
- Atualizar memória mediante política explícita.
- Aguardar nova condição.
- Invalidar sinal.
- Expirar sinal.
- Retornar ao estado inicial.
- Bloquear evolução por indisponibilidade ou inconsistência.

Estados que dependam de execução financeira deverão permanecer reservados ou explicitamente não disponíveis.

Não impor uma máquina rígida única para todas as estratégias.

Não permitir execução arbitrária de código.

Definir estado inicial, invariantes, estados alcançáveis e transições permitidas.

## 5. Condições de transição

Permitir utilização controlada de:

- Eventos discretos.
- Condições booleanas verificáveis.
- Valores congelados em memória.
- Observações atuais verificáveis.
- Comparações matemáticas tipadas.
- Parâmetros fixos ou declarados.
- Condições temporais.
- Combinações lógicas.

Preservar distinção entre condição persistente e evento discreto.

Não converter automaticamente condição verdadeira em novo acontecimento.

Não interpretar indisponibilidade como False.

## 6. Identidade e consumo

Cada transição deverá possuir identidade determinística vinculada ao contexto operacional.

Preservar:

- Identidade da estratégia e instância.
- Estado anterior.
- Evento nativo.
- Regra de transição.
- Versão do contrato.
- Parâmetros.
- Revisão e proveniência.
- Identidade do resultado.

Reprocessar o mesmo evento não deverá produzir efeitos duplicados.

A consulta M5 repetida de um evento H1 deverá respeitar o consumo único aprovado na O12.7A.

Distinguir evento consumido, transição aplicada e tentativa rejeitada.

Não consumir irreversivelmente um evento quando a transição correspondente falhar.

## 7. Ciclo de vida da memória

Implementar políticas declarativas e limitadas para:

- Preservação.
- Captura.
- Substituição explícita.
- Invalidação.
- Expiração.
- Reinicialização autorizada.

Preservar o registro original ou referência probatória necessária ao replay.

Não sobrescrever silenciosamente valores congelados.

Não confundir expiração da memória operacional com exclusão da evidência histórica.

Considerar múltiplos sinais sucessivos sem antecipar múltiplas posições financeiras.

## 8. Simultaneidade e conflitos

Definir comportamento determinístico para:

- Dois eventos simultâneos.
- Duas transições habilitadas.
- Eventos de compra e venda simultâneos.
- Regras com prioridades explícitas.
- Eventos de timeframes distintos.
- Eventos fora de ordem.
- Reentrada conceitual por condição persistente.

Não utilizar ordem lexical ou ordem incidental de estruturas de dados como decisão financeira implícita.

Conflitos sem política explícita deverão ser rejeitados ou bloqueados.

Não escolher automaticamente direção de negociação.

Limitar transições encadeadas na mesma decisão.

Detectar ciclos ou repetições que possam produzir execução ilimitada.

## 9. Atomicidade

A evolução em memória deverá publicar conjuntamente, conforme aplicável:

- Novo estado.
- Alterações autorizadas de memória.
- Consumo de evento.
- Identidade e resultado da transição.
- Referências probatórias.

Falhas de admissão, condição, orçamento ou integridade não poderão deixar efeitos parciais.

Não prometer atomicidade persistente após reinício.

A persistência definitiva pertence à O12.7D.

## 10. Replay determinístico

Demonstrar que:

- O mesmo estado inicial e a mesma sequência de entradas produzem os mesmos resultados.
- As identidades permanecem estáveis.
- Eventos duplicados não alteram indevidamente o resultado.
- Extensões futuras válidas não modificam o prefixo anterior.
- Revisões incompatíveis são rejeitadas ou isoladas explicitamente.
- Evidências ausentes impedem promoção do resultado como verificado.

Não implementar ainda restauração persistente definitiva.

## 11. Orçamento combinado

Contabilizar conjuntamente:

- Cálculo matemático.
- Evidências.
- Eventos.
- Memória operacional.
- Transições.
- Estado anterior e novo.
- Registros de auditoria.
- Trabalho acumulado.
- Reservas temporárias.

Preservar os limites existentes de memória, trabalho e evidência.

Considerar o custo reportado na O12.7B de 102.656 unidades de trabalho para a captura pequena.

Medir custos de sequências representativas, distinguindo custo por decisão e custo cumulativo.

Não extrapolar desempenho de uma única fixture.

Evitar repetição desnecessária de verificação e replay, sem omitir verificações obrigatórias.

Não implementar cache global, scheduler ou nova refatoração de escala.

## 12. Casos mínimos de aceitação

A. Transição válida a partir do estado inicial.

B. Condição falsa sem transição.

C. Condição indisponível sem promoção indevida.

D. Evento duplicado sem efeitos adicionais.

E. Evento H1 consultado repetidamente no M5.

F. Captura e preservação da memória de sinal.

G. Substituição explicitamente autorizada.

H. Tentativa de sobrescrita não autorizada.

I. Expiração por condição temporal verificável.

J. Invalidação de sinal.

K. Retorno autorizado ao estado inicial.

L. Eventos simultâneos com política explícita.

M. Conflito sem política explícita.

N. Isolamento entre estratégias e instâncias.

O. Eventos fora de ordem.

P. Revisão histórica incompatível.

Q. Evidência ausente ou adulterada.

R. Falha sem publicação parcial.

S. Limites de memória e trabalho.

T. Replay determinístico de sequência completa.

U. Invariância de prefixo com extensão futura válida.

V. Condição persistente com política declarada, sem duplicação artificial de evento.

W. Ciclo ou encadeamento excessivo de transições.

X. Tentativa de acessar estado dependente de execução financeira ainda indisponível.

Y. Identidade distinta para transições semanticamente distintas.

Z. Sequência de múltiplos sinais, invalidação e retorno ao estado inicial.

Utilizar oráculos independentes e fixtures pequenas.

## 13. Preparação da O12.7D

Documentar requisitos para persistência futura:

- Estado operacional.
- Memória.
- Consumos.
- Identidades de transição.
- Ordem e watermarks.
- Versões.
- Evidências resolvíveis.
- Revisões.
- Atomicidade.
- Recuperação após interrupção.
- Replay.

Não implementar a O12.7D antecipadamente.

## 14. Restrições

- Não iniciar O12.7D.
- Não iniciar O12.8 ou etapas posteriores.
- Não implementar ordens, posições ou execução financeira.
- Não implementar stops, targets ou trailing efetivos.
- Não implementar persistência definitiva.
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

- Relatório técnico O12.7C.
- Arquitetura e contrato versionado.
- Política de estados e transições.
- Política de simultaneidade e conflitos.
- Política de ciclo de vida da memória.
- Matriz de aceitação.
- Testes positivos e negativos.
- Medições de orçamento combinado.
- Evidências de replay determinístico.
- Diagnóstico de limitações.
- Preparação documental da O12.7D.

Registrar formalmente a aprovação da O12.7B.

Preservar os 1.414 testes anteriores, 201 históricos, catálogo 53/30 e runtimes aprovados.

Validar efetivamente UTF-8.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana, sem iniciar automaticamente a próxima etapa.

Priorizar causalidade, determinismo, integridade, extensibilidade e simplicidade arquitetural.