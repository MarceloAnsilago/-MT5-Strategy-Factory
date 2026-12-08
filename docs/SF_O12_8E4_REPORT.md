# SF-O12.8E.4 — perfis versionados e orçamentos operacionais

08/12/2026, America/Sao_Paulo. Base `b945586`, branch `sf-o12-offline`.
[Autorização integral](SF_O12_8E4_AUTHORIZATION.md) preservada byte a byte.
Git inicial limpo; origin conferido por fetch e revisão; fsck sem erros.
[Aprovação humana E.3 e suas ressalvas](SF_O12_8E3_APPROVAL.md) registrada.
[Fontes consultadas e hashes](SF_O12_8E4_CONSULTED.json).

## Resultado

Nova fachada opt-in `sf-profiled-operations-1`, com contrato de recursos e dois
perfis fechados/versionados, admissão canônica vinculada ao experimento, cotas
propagadas às instâncias privadas E.2/E.1/D.1/B e guardas físicas independentes.
B continua única autoridade financeira. Nenhum runtime ou teste histórico foi
modificado; não há nova funcionalidade financeira, persistência ou checkpoint.

[Contrato de recursos/unidades](SF_O12_8E4_RESOURCES.md),
[perfis e admissão](SF_O12_8E4_PROFILES.md),
[matriz de propagação e limites estruturais](SF_O12_8E4_PROPAGATION.md).
Balanceado exige seleção explícita; referência é o default somente da nova API.
Não se ativaram backtest prolongado/lote, novos limites globais ou fontes maiores.

## Caso fundamental E.2 e equivalência

| Recurso na confirmação | Laboratório E.3 | Fachada E.4 balanceada | Diferença |
|---|---:|---:|---:|
| Bytes combinados | 1.094.232 | 1.111.477 | +17.245 |
| Entradas modeladas | 65.419 | 65.775 | +356 |
| Trabalho por operação | 195.228 | 197.608 | +2.380 |
| Trabalho completo, com criação | 1.338.012 | 1.358.206 | +20.194 |

Explicação medida: 16.384 bytes de reserva conservadora de dois envelopes de
controle mais 861 bytes do descritor completo de admissão. A reserva acrescenta
1.536 trabalho/160 entradas; o descritor acrescenta 310/66. As duas verificações
de selo da confirmação acrescentam 2×267 trabalho/2×65 entradas para vincular o
perfil (162 bytes de tráfego cada, sem aumentar scratch já reservado).
Logo 1.536+310+534=2.380 e 160+66+130=356. O histórico tem oito operações:
8×2.380+1.154 da construção=20.194. Coeficientes históricos preservados.

Margem de bytes na confirmação: 3.082.827 (73,50%). Reserva de registros requerida
267/1.024; head final 172 registros modelados. Nenhum deles representa ordens
independentes. Duas Stop Limit ativadas completam solicitação, início, rejeição,
nova solicitação, início e confirmação; cada ordem termina executada=0,
cancelada=10, restante=0, sem fills e sem pools/consumo adicional de liquidez.
Os resultados completos sem custos, estados, eventos e identidades coincidem
exatamente com o protótipo E.3. O selo técnico E.4 muda para ligar o perfil.

Referência histórica mantém bloqueio `incremental bridge records`: 160+103=263,
teto 256. Head/selo anteriores e suas sete operações permanecem íntegros e resolvíveis.
Replay desse prefixo verificado. [Medições e provas resolvidas](SF_O12_8E4_MEASUREMENTS.json).

[Matriz de equivalência](SF_O12_8E4_EQUIVALENCE.json) cobre duas IOC Market,
duas Limit IOC, Market/Buy Stop e cancelamento conjunto E.1; E.2 é comparada ao
laboratório nas medições e testes. Preservados quantidades, preços, identidades,
ativação separada de fill e consumo de liquidez. Os testes históricos negativos
continuam negativos; a nova fachada não os substitui.

## Crescimento direcionado

Uma Stop sem ativação: admissão mais observações; não 128 fills ou ordens.

| Operação balanceada | Entradas | Bytes combinados | Trabalho/operação | Trabalho acumulado |
|---:|---:|---:|---:|---:|
| 24 | 24.009 | 394.860 | 114.927 | 2.050.792 |
| 32 | 28.925 | 470.628 | 140.684 | 3.086.109 |
| 64 | 48.592 | 773.700 | 243.722 | 9.288.159 |
| 128 | 87.926 | 1.380.684 | 449.925 | 31.585.698 |

Balanceado: 128 admitidas e replay integral verificado, com 31.585.698 trabalho
mais 233.765 na finalização auditada. Sem procurar operação 129, fronteira Tape.
Referência: 23 admitidas, prefixo de 1.935.865 trabalho com replay verificado e
60.239 na finalização. Operação 24 bloqueia cumulativo, registra 2.004.806 de
trabalho tentado, preserva head/selo e impede continuidade com saldo renovado.
E.3 admitia 24: o novo overhead explica a antecipação; não se força igualdade de
custos nem se mantém capacidade artificial ignorando metadados.

[Curva, margens e amostras físicas](SF_O12_8E4_GROWTH.json). Um replay do maior
prefixo por perfil; não se repetiu o conjunto de benchmarks matemáticos. Houve
uma medição de desenvolvimento e uma atualização dirigida após a revisão da
reserva do descritor completo. Tempos não constituem benchmark de throughput;
parte das medições coincidiu com testes dirigidos no mesmo host.

Guardas verificadas antes/depois de chamadas: RAM disponível ≥512 MiB,
compromisso privado ≤256 MiB, 120 s por experimento/replay. WorkingSet/peak também
registrados. Não há guarda física contínua ou preempção; não se atingiram guardas
físicas nesta carga. Modelado e físico permanecem grandezas distintas.

## Atomicidade, auditoria e validação

[Testes positivos/negativos](../tests/test_profiled_operations.py) exercitam
registros, entradas, bytes, trabalho individual/cumulativo, perfil adulterado/
incompatível, referência adulterada, identidade divergente e falha injetada após
o commit privado, antes do retorno/publicação pela fachada. Head e selo anteriores
são preservados; a falha não libera evidências ou restitui trabalho consumido.
[Evidências de atomicidade da consolidação](SF_O12_8E4_ATOMICITY.json).

Replay exige a admissão original, reconstrói a fonte e todos os eventos e executa
auditoria integral final. Verificação/resolve têm livro separado; seu custo não
apaga o trabalho do experimento. Os segmentos do caso fundamental foram resolvidos
individualmente. Não há alegação O(delta), checkpoint definitivo ou persistência.

Uma consolidação final após revisão reúne os 1.825 IDs anteriores e 11 novos,
201 históricos e catálogo 53/30. [Resultados efetivos, IDs e integridade](SF_O12_8E4_VALIDATION.json).
UTF-8 estrito, ausência de substituições/mojibake novos e autorização byte-exata
são verificados executavelmente. Roadmap/tracker só recebem sufixos; demais arquivos
da base permanecem iguais após normalização de finais de linha.

## Parecer

A fachada recupera a pequena carga E.2 e permite estudos funcionais limitados;
não demonstra capacidade para retomada integral da E. Histórico quente, índices,
fixtures/JSON e auditoria integral continuam gargalos. Segmentação física e
índices autenticados devem ser avaliados antes de ultrapassar essas fronteiras;
checkpoints requerem autorização posterior e prova própria.
[Proposta delimitada e riscos E.5/F/G/H](SF_O12_8E4_NEXT.md), sem implementação.

Entrega E.4 para avaliação humana, sem aprovação automática. E funcional permanece
parcial. E.5/F–H/O12.9 não iniciadas. Sem subagentes, alteração de CAS, scheduler,
cache global, novas finanças, GeraSet/Uni.mql5, MT5/Rico/MCP MT5, compilação MQL5,
backtest nativo, merge ou truncamento de provas. Encerrar após commit/push e Git
limpo, sem continuação automática.
