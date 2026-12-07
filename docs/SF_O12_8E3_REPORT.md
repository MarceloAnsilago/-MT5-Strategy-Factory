# SF-O12.8E.3 — revisão integrada da capacidade operacional

07/12/2026, America/Sao_Paulo. Base `e766fec`, branch `sf-o12-offline`.
[Autorização integral](SF_O12_8E3_AUTHORIZATION.md) preservada byte a byte.
Git inicial limpo, remoto na mesma revisão e `git fsck --no-dangling` sem erro.
[Fontes consultadas e hashes](SF_O12_8E3_CONSULTED.json).

## Resultado e recomendação

**Recomenda-se solução híbrida, sujeita a avaliação humana:** perfis versionados,
orçamento separado por operação/experimento/histórico/scratch, segmentação
verificável e checkpoints com futura verificação incremental. Não elevar um
único teto nem tratar os números experimentais atuais como capacidades físicas.
[Comparação A–D e plano subsequente](SF_O12_8E3_DECISION.md).

O protótipo isolado conclui o cenário E.2 em **1.094.232 bytes**, com 65.419
entradas e 195.228 unidades de trabalho na confirmação, sob perfil de teste
1.024 registros/200.000 entradas/4 MiB/4 M por operação. Margem de bytes:
**73,91%**. O histórico completo desse caso custa 1.338.012 de trabalho, com
replay integral equivalente. Isso não ativa cotas novas em nenhum runtime.

Elevar apenas records para 1.024 preservando os demais limites bloqueia em
bytes: 1.061.107 tentados. Não basta trocar 256 por 263, nem por 1.024 isoladamente.
O cenário completo ainda exige reserva depois dos 263 registros da falha inicial;
o head final balanceado contém 172 registros modelados, não 172 ordens.

A curva balanceada chegou a **128 operações**, com replay integral confirmado,
sem atingir as guardas físicas. O perfil atual parou após 24, na operação 25 por
trabalho cumulativo. Não se declara capacidade acima de 128, milhares de
estratégias, produção, MT5 ou backtest nativo.

## Diagnóstico integrado

[Inventário fundamentado](SF_O12_8E3_LIMITS.md) e [extração do código](SF_O12_8E3_LIMITS.json)
distinguem guardas de entrada/estrutura, cotas experimentais e medidas físicas.
Os quatro tetos operacionais foram herdados de contratos matemáticos/probatórios
e da admissão O12.7; não há calibração física universal que os torne definitivos.
Isso não autoriza removê-los ou modificar a unidade de custo silenciosamente.

O ciclo observado tem causas distintas: fontes repetidas e rematerialização em
C/D originais; buffers integrais nas selagens anteriores à E.1; reserva conjunta
de histórico/candidato e índices na E.2; verificação/replay cumulativos mesmo com
serialização progressiva. O gargalo migra quando só uma dimensão é tratada.

Além dos quatro tetos, permanecem hash/JSON individual de 1 MiB, fixtures/tapes
de até 128 linhas, referências 4.096, replay 8/32 nas fachadas aprovadas, limites
de fonte, strings/profundidade, consultas, calendário e persistência O12.7D.
O perfil experimental não remove esses limites adicionais. A curva usa uma Stop
sem ativação e observações distintas; não mede 128 fills ou 128 ordens.

## Histórico preservado e analisado

| Cenário | Evidência histórica preservada | Interpretação |
|---|---|---|
| Duas Market IOC | 106.132 entradas, bloqueio original | D.1 recuperou em 83.559, mantendo semântica |
| Duas Limit IOC | 103.134 entradas, bloqueio original | D.1 recuperou em 60.898; bytes continuaram relevantes |
| Market/Buy Stop | 100.027 entradas, bloqueio original | D.1 recuperou em 51.696; fonte única não elimina todo histórico |
| Duas Stop Limit canceladas em lote | 1.052.835 bytes tentados, sem publicação | Sonda E original continua reproduzível |
| Recuperação E.1 | 611.954 bytes, 41,64% de margem, 84.870 entradas/200.046 trabalho | Buffers progressivos resolvem aquela barreira, não toda capacidade |
| Sequência E.1 | 24 operações; operação 25 bloqueada por trabalho cumulativo | Duração total e orçamento de uma operação precisam de contrato distinto |
| E.2 rejeição/nova solicitação/confirmação | 160+103=263 registros, teto 256 | Estado anterior e provas preservados; limite conservador de retenção/candidato |

Fontes: SF_O12_8D1_COST.json, SF_O12_8E_CAPACITY.json,
SF_O12_8E1_COST/GROWTH.json e SF_O12_8E2_COST/REPLAY.json. Arquivos, runtimes e
testes anteriores não foram reescritos; seus hashes são conferidos na consolidação.
Não se repetiram benchmarks matemáticos históricos de escala.

## Dimensionamento físico e unidades

Windows GlobalMemoryStatusEx informou **34.238.316.544 bytes** de RAM física
utilizável pelo SO (aproximadamente 31,89 GiB), com cerca de 20,7 GiB disponíveis
nas amostras. Não é dimensão de orçamento canônico nem prova de capacidade de
estratégias. A memória livre varia com outros processos.

No caso balanceado instrumentado: grafo Python alcançável de 241.452 bytes,
head lógico expandido de 167.499 bytes e fonte original de 26.497 bytes.
Tracemalloc registrou 1.326.155 bytes atuais/3.349.948 de pico no intervalo
instrumentado. A residência do processo na amostra após esse caso foi 44.433.408
bytes, com PeakWorkingSet de 47.890.432; compromisso privado, 35.827.712.
São medidas diferentes; não se convertem entradas modeladas em RAM por uma razão
universal. A reserva combinada de 1.094.232 bytes inclui retenção e temporários.

Na curva balanceada, o maior PeakWorkingSet informado nas amostras foi 52.740.096
bytes (cerca de 50,3 MiB). A operação 128 teve pico Python instrumentado de
5.595.301 bytes, grafo alcançável de 479.356 e head lógico de 327.286.
PeakWorkingSet é pico desde início do processo até a amostra, não um pico isolado
reiniciado por caso; não foi observado continuamente depois do último replay.
Grafo por getsizeof exclui código e buffers nativos; tracemalloc exclui alocações
anteriores ao start. Não é medição de toda RAM física usada pelo Python.

O caso balanceado levou cerca de 38 s sob tracemalloc, enquanto seu replay não
instrumentado levou 2,3 s. Não são protocolos comparáveis para inferir aceleração.
Tempos são perf_counter; trabalho continua uma unidade sintética separada.
[Medições completas, temporários/reservas e amostras físicas](SF_O12_8E3_MEASUREMENTS.json).

A [decomposição do Budget](SF_O12_8E3_BUDGET_COMPONENTS.json) confirma na operação
final 7.172 bytes de pico token+fragmento progressivo, pico sequencial dos budgets
B de 204.315 bytes e 1.071.689 bytes de tráfego progressivo no proprietário.
O pico B inclui retenção/candidato e scratch, não é um buffer temporário puro.
Essas grandezas se sobrepõem às reservas combinadas e não devem ser somadas
como se fossem componentes físicos independentes.

## Curva progressiva e segurança

Perfil balanceado: 4 M/operação e 64 M de trabalho cumulativo explícito. Todas
as operações debitam esse acumulador, sem criar um experimento novo ao bloqueio.
Perfil atual: 2 M também para o acumulado, conforme referência de replay.

| Operações | Entradas da operação | Bytes combinados da operação | Trabalho da operação | Trabalho acumulado |
|---:|---:|---:|---:|---:|
| 1 | 22.680 | 190.771 | 65.450 | 218.671 |
| 2 | 10.130 | 168.019 | 41.588 | 260.259 |
| 4 | 11.362 | 188.375 | 48.160 | 353.363 |
| 8 | 13.818 | 226.139 | 61.032 | 578.182 |
| 16 | 18.737 | 301.847 | 86.785 | 1.182.306 |
| 32 | 28.569 | 453.383 | 138.304 | 3.008.795 |
| 64 | 48.236 | 756.455 | 241.342 | 9.134.685 |
| 128 | 87.570 | 1.363.439 | 447.545 | 31.279.904 |

Fonte única em todos os pontos; no ponto 128 há 310 registros modelados, 128
segmentos e 1.281 referências no custo da operação. A sequência levou cerca de
53,9 s, incluindo instrumentação nos checkpoints; replay completo não instrumentado
levou cerca de 34,8 s e 31.279.904 de trabalho. O crescimento ainda é cumulativo e
superlinear no trabalho total; não houve redução de sua ordem de grandeza.

No perfil atual, operação 25 bloqueou, head preservado e prefixo de 24 teve replay
verificado com 1.992.518 de trabalho. Pontos 32/64/128 desse perfil não foram
executados. No perfil balanceado não se atingiu bloqueio até 128; não se procurou
o próximo ponto, pois 128 já é a fronteira da Tape nesta carga. Isso é limite
estrutural conhecido, não bloqueio efetivamente ensaiado na operação 129.

Guardas do laboratório: até 128 operações, 120 s por sequência/replay, processo
privado ≤256 MiB, RAM disponível ≥512 MiB, além de todos os budgets do perfil.
128 foi justificável por usar uma fonte pequena, uma ordem e observações existentes,
com dados individuais limitados; as medidas ficaram muito abaixo dos tetos físicos.
Não houve estresse de RAM, concorrência ou benchmark massivo. Apenas checkpoints
1/2/4/8/16/32/64/128 receberam tracemalloc; um replay final por maior prefixo evitou
repetição quadrática de benchmarks. [Curvas completas](SF_O12_8E3_GROWTH.json).

## Checkpoints: prova de continuidade, não solução definitiva

O protótipo captura head/fonte/perfil/selo/segmentos em memória, exige âncora
confiável e revalida o material antes de continuar. Prefixo não é reaplicado;
B evolui somente eventos novos. Resultados completos sem custo são iguais ao
replay integral, inclusive eventos/IDs/estados e pools. Alteração de descritor,
material, extensão ou perfil é rejeitada; duplicata não duplica efeito.

O checkpoint antigo é mantido e cobrado quando coexiste com o head novo. No caso
E.2, a confirmação passou a 1.219.220 bytes/74.496 entradas/203.552 de trabalho;
captura e retomada elevaram o acumulado a 1.458.244 antes da verificação adicional
de extensão. Esta última custou 77.884 e verificou três novos segmentos, mantendo
todo o prefixo. Portanto checkpoint sem arquivo frio pode **aumentar** retenção.
Custos adicionais não são zerados por continuar do checkpoint.

A verificação interna continua integral E.1/D.1: não há alegação de auditoria
O(delta). O protótipo mostra viabilidade de continuidade e o contrato de confiança;
verificação incremental eficiente ainda requer segmentação física/índices próprios.
[Estudo, limites e confiança](SF_O12_8E3_CHECKPOINTS.md).

## Perfis, validação e próximos passos

[Perfis propostos](SF_O12_8E3_PROFILES.md) cobrem desenvolvimento, experimentos
individuais, backtests prolongados e descoberta em lote, com limites, fundamentos,
riscos, proteções, interrupção e compatibilidade. Somente o perfil balanceado
pequeno foi ensaiado além dos tetos atuais, exclusivamente em clones do laboratório.
O controle records-only é um ensaio negativo separado. Perfis de backtest/lote
não foram executados nem ativados.

13 testes dirigidos novos verificam os controles atual/records-only/balanceado,
replay, checkpoints, prefixos, identidade, adulterações, duplicata, preservação de
fill/ativação/liquidez e falha de capacidade na captura sem publicação. As classes
globais e instâncias aprovadas são verificadas como inalteradas; os métodos de
recurso alternativos existem apenas nos clones e arquivos de teste E.3.

Havendo protótipo executável, justifica-se uma consolidação final única, com os
1.812 IDs anteriores e 13 novos, 201 históricos, catálogo 53/30 e UTF-8 estrito.
[Validação e integridade efetivas](SF_O12_8E3_VALIDATION.json). Os números de
tempo/memória são amostras desta máquina e protocolo, sem intervalos estatísticos
ou promessa de throughput em outras cargas.

Próxima etapa depende de avaliação humana da arquitetura/perfis e autorização
própria. Não se retomou E funcional, não se aprovou integralmente E.2, não se
implementou persistência/checkpoint definitivo F nem F–H/O12.9. Sem subagentes,
ordens reais, MT5/Rico/MCP MT5, MQL5/backtest nativo, merge, CAS, scheduler/cache
global, posições, risco ou nova máquina financeira. Encerrar após commit/push
e Git limpo, sem continuação automática.
