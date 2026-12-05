# AUTORIZAÇÃO — SF-O12.6G.2.1

## 1. Base aprovada

- Diretório: C:\estrategia.
- Branch: sf-o12-offline.
- Commit: e6524e4.
- 1.193 testes distintos aprovados.
- 201 arquivos históricos preservados.
- Catálogo 53/30.
- G.1 aprovada experimentalmente.
- G.2 aprovada experimentalmente quanto à integridade, equivalência comparável e compactação, com ressalvas de desempenho e escalabilidade.

Preservar esta autorização integral em documento próprio.

Consultar os relatórios, contratos, arquitetura, validação e medições da G.1 e G.2.

## 2. Objetivo

Investigar e reduzir a sobrecarga temporária introduzida pela G.2, priorizando o fluxo de produção, identificação, armazenamento e resolução de evidências.

Não iniciar processamento incremental de indicadores, pertencente à G.3.

## 3. Problemas prioritários

A/2.000:

- 2.000 provas temporais produzidas.
- 868.822 bytes de representação canônica cumulativa.
- Barreira anterior de 1 MiB superada.
- Bloqueio posterior em 102.989 entradas modeladas.
- Arena com 42.945 entradas.
- Scratch de 14.005 entradas.
- 20.112.121 bytes de identificação Merkle processados.

Ichimoku/2.000:

- Disponível na G.1.
- Bloqueado durante empacotamento na G.2.

Investigar também o aumento do pico Python e do tempo observado nos perfis de 600 candles.

## 4. Diagnóstico obrigatório

Identificar:

- Duplicação simultânea entre representações expandidas e compactas.
- Retenção de payloads após confirmação de armazenamento.
- Crescimento dos índices da arena.
- Repetição de canonicalização e identificação Merkle.
- Retenção de memo AST.
- Custo de reconstrução integral.
- Dependências que exigem acesso aleatório.
- Possibilidade de resolução localizada.
- Ciclo de vida dos registros e segmentos.

Distinguir causas demonstradas de hipóteses.

## 5. Implementação autorizada

Desenvolver evolução experimental versionada e opt-in, limitada aos gargalos identificados.

Avaliar e implementar, quando comprovadamente seguro:

- Produção progressiva de registros.
- Confirmação incremental de segmentos.
- Liberação de payloads após armazenamento verificável.
- Reutilização de identificações já calculadas.
- Índices compactos.
- Retenção seletiva de memo.
- Resolução sob demanda.
- Limitação de buffers temporários.
- Verificação progressiva de integridade.

Preservar integralmente o runtime original, G.1 e G.2.

Não criar uma infraestrutura paralela desnecessária.

Não modificar CAS existente.

## 6. Segurança e equivalência

Preservar:

- Fórmulas e ordem matemática.
- Precisão Decimal.
- Valores, tipos e disponibilidade.
- Causalidade.
- Proveniência.
- Identidades de eventos.
- Evidências completas e resolvíveis.
- Verificação e replay.
- Atomicidade da publicação final.
- Limites cumulativos de memória, armazenamento e trabalho.

Uma avaliação incompleta não poderá produzir resultado final válido.

Não considerar registros descartados da RAM como eliminados do custo total.

Testar interrupções, referências ausentes, adulterações, segmentos incompletos e falhas de resolução.

## 7. Critérios prioritários

Tentar demonstrar:

A. Ichimoku/2.000 disponível na arquitetura integrada G.1 + evolução G.2.

B. A/2.000 disponível, superando as barreiras de canonicalização e memória.

C. Redução mensurável do pico temporário nos perfis representativos de 600 observações.

D. Redução do trabalho redundante de identificação e canonicalização.

E. Preservação da compactação e da integridade.

F. Equivalência nos 28 casos integrados.

G. Ausência de regressões nos contratos anteriores.

Não estabelecer metas artificiais de velocidade.

Caso algum objetivo permaneça bloqueado, demonstrar a causa e indicar se pertence efetivamente à G.3 ou à futura homologação G.4.

## 8. Medições

Comparar integral, G.1, G.2 e nova opção experimental nos casos pertinentes.

Priorizar 600 e 2.000 observações.

Testar 5.000 somente quando houver justificativa técnica de admissibilidade.

Medir:

- Tempo.
- Pico modelado.
- Pico Python rastreado.
- RSS amostrado.
- Memória retida.
- Scratch.
- Tamanho dos segmentos.
- Bytes processados em identificação.
- Trabalho acumulado.
- Custo de resolução.
- Verificação e replay.

Utilizar condições comparáveis e registrar limitações.

Não repetir indiscriminadamente benchmarks históricos.

## 9. Limites de escopo

Esta autorização permite uma intervenção localizada.

Caso seja identificada necessidade de redesenho amplo, alteração de fórmulas, ampliação de cotas ou mudança de contratos históricos, interromper e apresentar proposta fundamentada.

Não perseguir otimização ilimitada.

O objetivo é remover sobrecargas evitáveis e preparar a G.3.

## 10. Restrições

- Não iniciar G.3, G.4 ou O12.7.
- Não implementar processamento incremental de indicadores.
- Não ampliar cotas.
- Não truncar históricos.
- Não descartar evidências necessárias.
- Não modificar CAS.
- Não alterar fórmulas.
- Não modificar GeraSet ou Uni.mql5.
- Não utilizar subagentes.
- Não iniciar MT5 ou Rico.
- Não utilizar MCPs do MT5.
- Não compilar.
- Não executar backtests.
- Não realizar merge.

Testes direcionados durante desenvolvimento e uma rodada consolidada final.

## 11. Entrega

Produzir relatório técnico, arquitetura, matriz de equivalência, medições, validação e diagnóstico das pendências.

Validar efetivamente UTF-8.

Preservar os 201 históricos, catálogo 53/30 e os 1.193 testes anteriores.

Registrar novos testes e arquivos criados ou modificados.

Apresentar recomendação fundamentada entre:

1. Avançar para G.3.
2. Encerrar com ressalvas e tratar bloqueios específicos na G.4.
3. Solicitar intervenção adicional somente diante de impedimento estrutural demonstrado.

Realizar commit, push e confirmar Git limpo.

Encerrar para avaliação humana.

Priorizar eficiência real, precisão matemática e integridade, evitando tanto aprovação artific[https://virtualeurope.net/minha-conta/view-subscription/7056/#ial](https://virtualeurope.net/minha-conta/view-subscription/7056/#ial) quanto perfeccionismo desnecessário.
