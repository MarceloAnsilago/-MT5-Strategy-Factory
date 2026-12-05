# SF-O12.6G.1 ? Relat?rio t?cnico

Entrega experimental offline de 05/12/2026, base `7a54245`, branch `sf-o12-offline`.
Autoriza??o integral: [SF_O12_6G1_AUTHORIZATION.md](SF_O12_6G1_AUTHORIZATION.md).
Arquitetura/contrato: [SF_O12_6G1_ARCHITECTURE.md](SF_O12_6G1_ARCHITECTURE.md).
Resultados quantitativos e matriz: [SF_O12_6G1_COST.json](SF_O12_6G1_COST.json).
Regress?o consolidada: [SF_O12_6G1_VALIDATION.json](SF_O12_6G1_VALIDATION.json).

## Resultado e alcance

Foi criado o contrato opt-in `sf-retention-1`, isolado do runtime integral v8.
O diagn?stico identificou reserva antecipada e reten??o at? o fim de todos os vetores,
c?pias de dicion?rios em aliases, tempor?rios de normaliza??o/sa?da nos kernels, memo AST,
provas e caches de contexto. A implementa??o acrescenta grafo de consumidores, ?ltima
leitura, pins hist?ricos, reserva por n? e libera??o segura de intermedi?rios. N?o muda
f?rmulas, ordem matem?tica ou pol?ticas de disponibilidade. Ret?m integralmente provas,
fontes resolv?veis e os vetores que podem ser lidos por consultas hist?ricas.

Os 28 casos integrados e casos adicionais de SMA/EMA, DEMA/TEMA, MACD seletivo,
Bollinger, Donchian, ADX independente e Supertrend comparam valor textual Decimal,
tipo, status e os 14 campos completos de evid?ncia com o integral. Incluem OBV+EMA,
multitimeframe, temporais compostos, estruturas/intera??es e seletores da F.
N?o se aceita toler?ncia. Os testes exercitam aliases compartilhados, depend?ncias
inexistentes/n?o causais, tentativa de libera??o prematura, lacunas, warmup, limites,
replay incompleto e contrato de replay ausente. A preserva??o de provas ? comparada
ap?s a libera??o de intermedi?rios, com replay integral e experimental nos casos admiss?veis.

## Medi??es

| Cen?rio / observa??es | Pico modelado integral ? G.1 | C?lulas vetoriais finais integral ? G.1 | Pico Python integral ? G.1 (bytes) |
|---|---:|---:|---:|
| DEMA / 600 | 15.629 ? 14.474 | 2.400 ? 1.800 | 2.522.664 ? 2.495.814 |
| Ichimoku / 600 | 32.986 ? 28.960 | 8.400 ? 2.400 | 3.444.323 ? 3.392.935 |
| ADX independente / 600 | 21.487 ? 17.988 | 6.000 ? 600 | 1.614.615 ? 1.356.765 |
| Supertrend / 600 | 27.373 ? 25.653 | 4.200 ? 600 | 2.932.215 ? 2.837.801 |
| SMA / 2.000 | 48.031 ? 48.052 | 4.000 ? 2.000 | 4.775.502 ? 4.021.466 |
| Bollinger seletivo / 2.000 | 71.919 ? 65.982 | 14.000 ? 4.000 | 5.323.298 ? 5.257.744 |
| Ichimoku / 2.000 | 101.966 bloqueado ? 96.162 dispon?vel | sem conclus?o ? 8.000 | execu??o bloqueada e completa n?o s?o compar?veis |

Ichimoku/600 conserva 4 de 14 buffers, liberando 10 buffers/6.000 c?lulas; seu pico
vetorial cai de 8.400 planejadas para 4.200 vivas. Em 2.000, o experimental libera
20.000 c?lulas, conserva 8.000 e tem pico vetorial de 14.000. ADX/600 reduz pico Python
rastreado em aproximadamente 16%; SMA/2.000 tamb?m reduz aproximadamente 16% nessa amostra.
Nem todo perfil melhora o pico: EMA/600 e Donchian/600 t?m pequeno aumento de mem?ria
rastreada, e SMA mant?m pico modelado um pouco maior pelo custo de metadados de liveness.
A libera??o final n?o garante redu??o de todos os picos, inclusive quando provas dominam.
Os quatro cen?rios de 5.000 (SMA, DEMA, Ichimoku e Bollinger) bloqueiam em ambos os bra?os.
Os detalhes de tentativa, fase e mem?ria observada dos bloqueios constam no JSON.

Os JSONs distinguem tempo de avalia??o, entradas modeladas, c?lulas vetoriais finais e
no pico, buffers finais e liberados, n?s/c?lulas liberados, scratch experimental, trabalho, n?mero e
bytes de provas, verifica??o e replay. Scratch integral n?o instrumentado est? como null;
a f?rmula ? a mesma e a reserva da primeira barreira hist?rica ? conhecida (27.958).
RSS ? amostrado antes da avalia??o e ap?s avalia??o/verifica??o/replay; n?o ? pico.
tracemalloc mede somente aloca??es Python durante a avalia??o com dataset j? constru?do.
O or?amento modelado usa entradas conservadoras e n?o equivale a nenhum desses bytes.
Os tempos s?o uma amostra por bra?o com tracemalloc ligado; n?o demonstram acelera??o
estat?stica e n?o devem ser comparados diretamente com tempos hist?ricos sem tracing.
Aus?ncia leg?tima de estrutura na fixture monot?nica continua unavailable em ambos.

## Ichimoku e bloqueios

O primeiro bloqueio integral de Ichimoku/2.000 continua reproduz?vel: 101.966 entradas,
com 28.000 c?lulas vetoriais e scratch de 27.958, teto 100.000. No experimental, a mesma
composi??o conclui sob o teto com scratch preservado. Um kernel posterior usa 27.986;
essa ? a reserva m?xima, n?o a primeira reserva. N?o se ampliaram cotas nem se truncou
hist?rico. A admiss?o positiva ? sustentada por menor conjunto de vetores vivos.

Em 2.000, o integral bloqueia antes de calcular o resultado: portanto a equival?ncia
integral ponta a ponta n?o ? diretamente observ?vel nesse tamanho. A evid?ncia combina
igualdade exata da composi??o em 600, kernels/ordem matem?tica preservados e verifica??o
mais replay experimental completo em 2.000, sem alegar um resultado integral inexistente.

Os bloqueios em 5.000 permanecem diagn?sticos de capacidade. Reten??o seletiva n?o elimina
fontes/hashes, memo e provas. A canonicaliza??o A continua limitada a 1 MiB ap?s 1.211
provas, conforme evid?ncia congelada da F; nenhuma sonda foi repetida apenas para confirmar
o mesmo bloqueio. A reserva ocorre durante a constru??o da fonte, antes do kernel SMA:
liberar vetores depois de consumidores n?o resolve essa barreira. Sua resolu??o depende
do contrato de organiza??o/resolu??o de provas a ser tratado na G.2, sem implementa??o aqui.

## Preserva??o, verifica??o e entrega

O validador consolida todos os IDs da F e os novos testes, verifica hashes das fontes e
evid?ncias congeladas, preserva??o byte a byte dos 201 hist?ricos e cat?logo 53/30.
Somente `.gitignore` e roadmap recebem acr?scimos em arquivos existentes. Runtime integral,
kernels, contratos e relat?rios hist?ricos, CAS, GeraSet e Uni.mql5 permanecem inalterados.
A autoriza??o ? c?pia integral do anexo UTF-8. Os relat?rios novos s?o UTF-8.

Arquivos criados: autoriza??o, este relat?rio, arquitetura, custo/matriz e valida??o G.1;
`strategy_factory/retention_plan.py`, `strategy_factory/retention_executor_v1.py`,
`tests/test_retention.py`, `tests/measure_retention.py`, `tests/validate_retention.py`.
Arquivos modificados: `.gitignore`, `docs/SF_SUCCESSOR_PLAN.md`, ambos aditivamente.

Reprodu??o: `python -m unittest discover -s tests -p test_retention.py -q` durante o
desenvolvimento; `python tests/measure_retention.py` para medi??es controladas;
`python tests/validate_retention.py` para uma ?nica rodada consolidada final.
O relat?rio de valida??o fixa IDs, hashes, contagens e resultados efetivos. Recibo de
publica??o posterior em `artifacts/SF_O12_6G1_DELIVERY.json` e resposta final informa
commit, remoto e estado Git, sem hash circular dentro do pr?prio commit.

## Recomenda??o

Submeter G.1 ? avalia??o humana como op??o experimental limitada. Manter o integral como
refer?ncia/rollback. Recomenda-se avaliar autoriza??o pr?pria para G.2, priorizando provas
resolv?veis, metadados compartilh?veis e canonicaliza??o, antes de perseguir escala maior.
N?o declarar homologa??o geral, equival?ncia universal ou conclus?o dos bloqueios de escala.
A reten??o ainda ? por n? e n?o por slot/buffer individual; provas e memo continuam em RAM.

G.2, G.3, G.4 e O12.7 n?o iniciadas. Zero subagentes, MT5/Rico, MCPs MT5, compila??o,
backtests, merge, estado operacional, cache global, altera??o CAS ou segmenta??o permanente.
Encerrar ap?s commit/push e confirma??o de Git limpo, para avalia??o humana.
