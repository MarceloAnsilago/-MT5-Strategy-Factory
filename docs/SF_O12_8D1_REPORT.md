# SF-O12.8D.1 — correção localizada entregue para avaliação humana

07/12/2026, America/Sao_Paulo. Base `5f1b334`, branch `sf-o12-offline`,
`C:\estrategia`. [Autorização integral](SF_O12_8D1_AUTHORIZATION.md) preservada
byte a byte. Git inicial limpo, remoto na mesma base e `git fsck --no-dangling`
sem erro. Sem subagentes, MT5/Rico, compilação/backtests nativos ou merge.

## Resultado e alcance

A nova ponte `sf-pending-incremental-1` recupera os três casos fundamentais
anteriormente bloqueados, sob as cotas existentes. A/B/C/D originais e todos
os testes anteriores permanecem inalterados. O novo módulo exige opt-in próprio;
não substitui automaticamente nenhuma versão aprovada.

Duas IOC Market e duas Limit IOC, prioridades explícitas 100/99 e liquidez 15:
a primeira ordem executa 10; a segunda executa 5 e cancela 5; consumo total 15,
sem fill extra no retry. Preços manuais: Market 10,10 e Limit 9.
No misto, Market executa 10 enquanto Buy Stop apenas ativa na primeira observação.
Na observação posterior, o pool compartilhado esgotado impede fill da Stop (FOK
rejeitada); teste adicional com pool novo elegível demonstra continuidade com fill.
Teste de latência de 500 ms impede preenchimento aos 200 ms após a ativação.

Os três casos individuais Stop, Stop Limit e Limit IOC conservam estados
financeiros, eventos, preços, quantidades, políticas, instantes e ordenação.
As mudanças necessárias de identidade técnica são relacionadas explicitamente,
sem tolerâncias numéricas, em [equivalência](SF_O12_8D1_EQUIVALENCE.json).
O caso C individual também preserva eventos, fills, estados e IDs integralmente.

## Diagnóstico e implementação

Antes: cada Book B reconstruía toda a fonte A; cada extensão D rematerializava
o manifesto e reaplicava todos os eventos anteriores. O proprietário retinha
A e livros B com cópias das fontes, estados candidatos e material de auditoria.
Os bloqueios históricos permanecem: 106.132 entradas Market C, 103.134 Limit D
e 100.027 Market/Stop D, frente a 100.000. Os runtimes de referência continuam
reproduzindo esses bloqueios; os testes históricos não foram convertidos.

Depois: uma A verificada por experimento; referências resolvíveis, envelopes
incrementais vinculados à raiz anterior e índice cumulativo de eventos. A nova
Bridge herda a aplicação, admissão, invariantes e evolução financeira da B.
Não há segunda máquina financeira. Somente os eventos novos passam por B.
Heads velho/novo, deltas, índices, referências, provas e scratch são cobrados
antes da publicação conjunta. [Contrato e contabilização](SF_O12_8D1_CONTRACT.md).

O princípio de compartilhamento local verificável da O12.6G/O12.7D foi reutilizado
sem importar um cache global, modificar CAS ou reduzir coeficientes. A solução
é localizada: ainda mantém fixtures cumulativas e faz verificação integral de
fontes/manifestos. O índice usa tuplas e busca limitada, sem índice oculto gratuito.
Não há persistência definitiva nem promessa de idempotência após reinício.

## Medições pequenas antes/depois

O máximo abaixo inclui construção e operações individuais; não é RSS.
Custos completos, antes histórico, pico Python por cenário, trabalho individual,
cumulativo/replay, fontes, referências e margens estão em
[orçamento combinado](SF_O12_8D1_COST.json). Não se repetiu benchmark de escala.

| Caso | Antes: entradas das operações ou bloqueio | Depois: máximo de entradas | Depois: máximo de bytes | Trabalho cumulativo = replay |
| --- | --- | ---: | ---: | ---: |
| Stop | 39.285 / 50.163 / 58.928 / retry 6.501 | 21.853 | 620.970 | 297.925 |
| Stop Limit | 40.397 / 51.279 / 60.056 / retry 6.505 | 21.853 | 623.808 | 300.624 |
| Limit IOC individual | 39.285 / 66.815 / retry 6.502 | 27.762 | 598.829 | 269.153 |
| Duas IOC Market | bloqueio 106.132 | 83.559 | 638.922 | 326.775 |
| Duas Limit IOC | bloqueio 103.134 | 60.898 | 958.549 | 414.527 |
| Market/Buy Stop | bloqueio 100.027 | 51.696 | 963.167 | 425.818 |

As novas sequências medidas não incluem retry no total da tabela; retry é
verificado nos testes. As sequências individuais anteriores incluíam retry.
O JSON mantém ambos os protocolos históricos e acrescenta `before_same_protocol`
com criação, operações e replay antigos para exatamente os mesmos comandos novos.
Os totais históricos da tabela incluem operações diferentes e não constituem
uma comparação de velocidade em protocolo idêntico.
Não foi medido ganho geral de tempo. A memória física foi observada por tracemalloc
separadamente; a redução modelada decorre da retenção e reconstrução alteradas,
sem crédito baseado apenas em igualdade de hashes/identidade Python.

As margens de bytes são 90.027 (duas Limit IOC) e 85.409 (misto),
respectivamente, frente a 1.048.576. Não extrapolar para lotes maiores. Custos de
serialização, auditoria, índices, fontes e replay seguem crescendo. O runtime
matemático integral e as ressalvas anteriores de escala continuam vigentes.

## Validação e parecer técnico

24 testes novos dirigidos positivos/negativos, com resultado na consolidação.
Cobertura inclui adulteração de fonte, manifesto, raiz, revisão, referências,
evidência ausente, identidades divergentes e prefixo. Falhas deliberadas de
integridade/capacidade na segunda ordem e ativação, além de cota realmente
insuficiente, preservam integralmente o head anterior, sem fills, consumo,
ativações ou identidades parcialmente publicados. [Matriz](SF_O12_8D1_ACCEPTANCE.md).

Replay completo reconstrói A, referências, manifestos, auditorias, ativações,
fills, estados e pools, com igualdade de resultados e orçamento cumulativo.
[Evidências completas](SF_O12_8D1_REPLAY.json). A consolidação final única inclui
os 1.755 IDs anteriores e 24 novos, com 201 históricos e catálogo 53/30;
resultado efetivo, hashes, UTF-8 e contagens em [validação](SF_O12_8D1_VALIDATION.json).

Parecer: os impedimentos de concorrência delimitados para D.1 foram resolvidos
nos três cenários exigidos. É tecnicamente possível submeter a D, com a ponte
nova e estas ressalvas, à avaliação humana de aprovação integral offline.
Não se declara a D aprovada automaticamente, nem se homologa equivalência MQL5,
produção ou execução financeira. Referência PETR4 e demais limites O12.7 mantidos.

E–H/O12.9 não iniciadas; sem ordens reais, posições, risco, PnL, scheduler,
cache global, persistência definitiva, mudanças históricas, GeraSet ou Uni.mql5.
Após commit/push e Git limpo, encerrar para avaliação humana. Recibo local em
`artifacts/SF_O12_8D1_DELIVERY.json`.
