# SF-O12.5F.3 — Validação integrada da biblioteca inicial

Data: 04/12/2026. Base aprovada `e1f9274f70d8eb0ec3533ad699d1759eca118147`, branch `sf-o12-offline`. Estado inicial conferido com fetch: árvore limpa e sincronizada, 457 testes registrados, 201 arquivos históricos protegidos, 53 componentes públicos e 30 auxiliares privados. F.2 aprovada offline. Escopo exclusivo F.3, sem indicadores novos e sem iniciar SF-O12.6.

## Contratos e arquitetura

Nova superfície opt-in `indicator_library_v3`: sf-library-3, sf-expression-11, sf-types-4, sf-buffer-demand-3 e sf-library-snapshot-3. O registro continua **sf-indicators-7**, sem acrescentar ou alterar fórmulas, sementes, parâmetros, catálogo ou kernels numéricos. O inventário gerado pela fachada é o inventário executável consolidado da F.2, conferido com cobertura funcional identificável para cada um dos 53 públicos. Componentes privados não aumentam essa contagem.

Admissão valida **todo** o documento, inclusive dependências que depois não serão executadas. Há inspeção incremental de JSON antes de deepcopy/serialização/expansão, detecção de ciclos de containers, orçamento de bytes/itens/profundidade e controle de inserções durante cada etapa de expansão. Em seguida, verificam-se fórmulas, parâmetros e todos os domínios, fontes, tipos, arestas, ciclos do DAG, contextos, AST, calendário e histórico. Somente depois ocorrem planejamento por buffer, encaminhamento transparente, deduplicação e verificação dos limites efetivos. Todas as atribuições categóricas são validadas e planejadas, não só a atual.

O contrato integrado exige indicadores computacionais como **nós explícitos** do DAG. `indicator_ref` legado dentro de AST é recusado nesta versão para não ocultar kernels/vetores em um executor auxiliar fora da contabilização. Versões anteriores continuam aceitando seus próprios documentos, sem migração ou reinterpretação automática. Preços e consultas históricas/calendário permanecem causais e tipados. Registros e identidades antigos continuam disponíveis pelas fachadas congeladas.

## Capacidade e segurança

Há somente dois perfis de capacidade: `legacy` e `composition_offline`, ambos explicitamente selecionados na nova fachada. O segundo é uma capacidade experimental **offline**, sem homologação automática de produção. Não se modifica o default de nenhum consumidor anterior.

| Limite | Referência preservada | Perfil composition_offline |
|---|---:|---:|
| Bytes JSON antes de cópia | contratos anteriores intactos | 65.536 |
| Itens JSON / profundidade de containers | contratos anteriores intactos | 4.096 / 32 |
| Caracteres por string | contratos anteriores intactos | 8.192 |
| Nós declarados | 32 | 32 |
| Nós expandidos estruturais | 32 | 40 |
| Kernels declarados estruturais | 16 | 28 |
| Referências AST estruturais | 16 | 24 |
| Arestas estruturais | 64 | 64 |
| AST/grafo conjunto | 128 | 128 |
| Profundidade / composição / grupos | 16 / 8 / 32 | 16 / 8 / 32 |
| Nós efetivos / arestas efetivas | 32 / 64 | 32 / 64 |
| Kernels únicos efetivos | 16 | 18 |
| Referências canônicas efetivas | 16 | 18 |
| Buffers solicitados únicos | 64 | 64 |
| Entradas temporárias modeladas | 100.000 | 100.000 |
| Bytes modelados por entrada | 512 | 512 |
| Trabalho de avaliação | 2.000.000 | 2.000.000 |
| Categorias / atribuições cartesianas | 4 / 16 | 4 / 16 |

Os tetos estruturais são fundamentados nos documentos recuperados: H exige 39 nós, 27 kernels declarados e 22 referências antes do compartilhamento; 40/28/24 são margens pequenas e explícitas. E efetivo exige 30 nós, 18 kernels e 18 referências, motivando os dois tetos efetivos em 18. Não houve aumento proporcional de todos os limites ou do orçamento máximo de trabalho/memória. Perfis maiores ou elevação desses dois orçamentos continuam sujeitos a proposta e avaliação humana. O perfil legacy da nova fachada também exige os tetos estruturais antigos; os contratos antigos permanecem literalmente congelados.

Canonicalização tem teto de 131.072 bytes por valor antes de serializar e 1.048.576 bytes acumulados por fase, compartilhado entre alternativas; compilação e planejamento possuem fases separadamente limitadas. Objetos grandes são recusados antes de cópias profundas, expansão para antes de inserir o 41º nó, arestas são verificadas incrementalmente e consultas canônicas possuem limite de visitas. As verificações posteriores não substituem essas barreiras antecipadas. O custo dos registros autorizados é finito e fixo; nenhum código de documento, eval, callback ou import arbitrário é admitido.

Referências efetivas distinguem consulta canônica de encaminhamento: leitura fechada shift=1 de fonte numérica representa a expressão dessa fonte; não cria uma segunda consulta matemática independente. Células, cópias, chamadas AST e provas realmente executadas continuam contabilizadas. Isso não presume equivalência algébrica geral. Métodos, sementes, origem, parâmetros, proveniência, calendário e timeframe diferentes continuam distintos.

O contexto integrado limita prefixos causais e alocações de slots. Memória modelada inclui prefixos, caches de calendário/barras e provas, além de vetores/memo/scratch; dados auditados de entrada e RSS não são confundidos com essa estimativa. Barreiras de trabalho e memória interrompem a avaliação, sem retry, aumento automático de teto ou execução nativa.

## Cenários originais e integração

Os documentos A–H da F.1 e o Ichimoku bloqueado da F.2 são recuperados diretamente dos JSONs aprovados. Os originais são preservados na evidência nova com hash. Para adoção na v11 mudam somente os quatro cabeçalhos de versão/registro/tipos/política. Com 600 candles usa-se o mesmo calendário e manifesto da fixture original: nós, fórmulas, parâmetros, expressão e fontes não são simplificados.

Resultados iniciais em 600 candles: E passa a 30 nós efetivos/18 kernels/18 referências; H a 13/7/8; Ichimoku a 14/4/13. Os três executam dentro do perfil offline controlado. A, B, C, D, F e G preservam suas especificações e executam; combinação recorrente da F.2 também é reavaliada. Resultado booleano false é um resultado disponível, não uma falha de capacidade ou recomendação financeira.

Nas medições maiores, só o vínculo de calendário/cobertura/manifesto da fixture é estendido para realmente conter 2.000/5.000 observações. As fórmulas e condições permanecem iguais. Mudanças de identidade por nova cobertura são esperadas e explicitadas. Bloqueios de memória/trabalho continuam bloqueios, não aprovação funcional nem motivos para reduzir períodos ou condições artificialmente.

## Proveniências booleanas

Sf-types-4 acrescenta conjunto imutável e ordenado de origens em booleanos. Cada origem preserva instrumento, timeframe do valor, natureza, unidade e identidade completa da fonte. AND/OR/NOT e eq/ne booleanos unem os conjuntos; também são preservados os manifestos e provas causais dos operandos. Não se reduz um conjunto a uma tag representativa única. Comparações numéricas ainda usam integralmente as regras dimensionais sf-types-3: real versus ticks, fontes incompatíveis, operações financeiras e conversões proibidas continuam recusadas.

A execução continua estrita: todos os operandos e ramos são avaliados. OR true com outro ramo indisponível permanece indisponível. Não há curto-circuito que esconda ausência. Um guard booleano de múltiplas origens não pode produzir valor numérico descartando essas origens; essa coerção é recusada. Mistura instrumental proibida continua recusada. A nova semântica existe somente no contrato novo; a F.2 mantém a rejeição conservadora anterior.

## Disponibilidade e recuperação

`finite-window recovery` permanece **adiada**, com diagnóstico testado. Uma janela local limpa não basta quando uma fonte preserva prefixo bloqueado ou depende transitivamente de EMA/SMMA/ATR/ADX/OBV/SAR/Supertrend/HiLo/CUMSUM. Implementar recuperação exigiria contrato explícito de segmentos/fontes e provas de disponibilidade transitiva; trocar apenas o kernel de SMA seria incorreto. O requisito não compromete a entrega principal. Sem reinicialização recursiva, preenchimento com zero, backfill ou publicação tardia.

Distinção confirmada: consultas locais Highest/Lowest em AST sobre preços podem voltar a estar disponíveis quando sua janela fica limpa, comportamento já existente e preservado na F.2. Isso não autoriza reiniciar kernels vetoriais bloqueados ou recuperar uma SMA de EMA. O teste de preservação compara os dois contratos; nenhuma política genérica de recuperação foi acrescentada.

Preservados MACD main sem signal, K sem D, DI sem ADX final, centros sem SD/ATR, Force raw sem média, básicas Supertrend sem estado final, médias HiLo sem regime, históricos Ichimoku por buffer e recorrência conjunta SAR. Normalização indefinida não contamina banda/largura independente. Scratch e custo conservam saídas internas adicionais dos kernels compartilhados.

## Desempenho e manutenção

O executor novo permite instrumentação interna de avaliação, kernels vetoriais, extremos e construção de provas de fonte/buffer. Intervalos inclusivos de extremos se sobrepõem a provas/consultas e são identificados como tais; não se somam métricas sobrepostas. Validação, expansão, canonicalização, planejamento, contexto e auditoria são medidos separadamente. A medição interna exclui hashing público do envelope e não é throughput nativo.

Especialização candidata: memo de fingerprints AST por objeto durante **uma avaliação**, eliminando hashes estruturais repetidos nas mesmas consultas de janelas. Valores, fórmulas, ordem, offsets, calendário, disponibilidade, custo conservador e hashes produzidos permanecem idênticos; a comparação com o modo sem memo deve produzir snapshot integralmente igual. Não há cache global, persistente ou entre estratégias. Deque monotônico/Donchian, estatística incremental e refatoração geral não são necessários para o encerramento se essa melhoria e os limites explícitos forem suficientes; ficam propostas futuras, sem substituir kernels congelados.

As versões sucessivas duplicam compiladores/planejadores/executores. A extração ampla de núcleo comum é adiada: exige paridade, preservação de identidades e tratamento de provas/precisão. Novos consumidores usam a fachada v3 e não precisam importar a cadeia histórica. O registro segue uma única união executável, sem biblioteca paralela de indicadores.

## Codificação e integridade

O final de F.2 contém 86 bytes ASCII de interrogação substituindo acentos/travessão, embora seja UTF-8 decodificável. O erro existe no arquivo e está protegido pelo hash aprovado. O original não foi alterado; `SF_O12_5F_3_ENCODING_ERRATA.md` restaura somente a grafia e mantém valores/tabelas/resultados técnicos. Auditoria de bytes e hash em `SF_O12_5F_3_ENCODING.json`. As novas documentações são UTF-8.

## Preparação SF-O12.6 e pendências

Interfaces de consumo: buffers tipados, origens booleanas, identidade da fórmula/atribuição, contexto instrumento/timeframe, mínimo/máximo de histórico, instante de disponibilidade, fronteiras de sessão, provas e orçamentos de admissão/execução. Cruzamentos universais, Delta, Rising/Falling, ROC universal, Slope temporal entre pontos, ConsecutiveTrue, CountTrue, BarsSince, AllTrue, AnyTrue, toques, rompimentos, retestes, pivôs, fractais, seleção por horário/posição na sessão, horários relativos a abertura/fechamento e condições horárias exigem contratos novos. SLOPE/OLS já existentes não equivalem a todos esses operadores.

Definir em SF-O12.6 confirmação atrasada de pivôs/fractais, timestamps de conhecimento, igualdade e gaps em sequências, seleção discreta, limites de janelas booleanas e alinhamento causal de Ichimoku. Deslocamento gráfico não é observação futura. Matriz formal Setup019 permanece integralmente preservada. Nada dessa etapa temporal foi implementado.

Pendências encaminhadas: recuperação de janelas, perfis de produção, compartilhamento em larga escala com isolamento entre estratégias, especialização de extremos/estatística após perfil, manutenção das versões, homologação **native**/MQL5 e limitações float do ATR. Sem epsilon oculto, migração de precisão ou novos indicadores. Ordens, risco, memória operacional, GUI, motor criativo, Renko/boxes e geração MQL5 ficam fora desta entrega.

## Critérios de encerramento offline

Propor encerramento limitado quando inventário e cobertura dos 53 públicos forem conferidos, regressões anteriores passarem, os três gargalos originais tiverem resultado individualizado, os limites e os custos estiverem explícitos e os 201 históricos/Setup019 permanecerem íntegros. Pendências documentadas não exigem refatoração ampla imediata para SF-O12.6 consumir a fachada. Isso não é homologação nativa ou prontidão de produção, e a proposta depende de avaliação humana. A decisão final deve considerar o resultado consolidado e os bloqueios de 2.000/5.000 observações apresentados na evidência de custo.

Alternativa para históricos longos: estudar menor retenção de vetores já consumidos ou execução incremental com estado/origem e provas causais preservados, ou apresentar revisão explícita do orçamento para avaliação humana. Não truncar o início de séries recursivas para fazê-las caber. Esses caminhos não foram implementados nem homologados nesta etapa.

```python
from strategy_factory import indicator_library_v3 as library

request = library.request(document_v11, profile="composition_offline")
result = library.evaluate(request, dataset, decision, opt_in=True)
```


## Medicoes finais reproduziveis

| Cenario original | Nos declarados/expandidos/efetivos | Kernels declarados/efetivos | Referencias estruturais/canonicas | Celulas | Trabalho | Pico modelado (entradas) |
|---|---:|---:|---:|---:|---:|---:|
| A | 7/7/7 | 5/5 | 6/6 | 4200 | 37224 | 18203 |
| B | 8/14/12 | 10/8 | 7/7 | 7200 | 260083 | 24337 |
| C | 10/16/16 | 9/9 | 9/9 | 9600 | 338627 | 27049 |
| D | 7/16/11 | 12/7 | 6/5 | 6600 | 283572 | 23737 |
| E | 10/33/30 | 21/18 | 19/18 | 18600 | 577582 | 39598 |
| F | 7/8/8 | 3/3 | 10/8 | 6000 | 321353 | 23523 |
| G | 8/8/8 | 4/4 | 8/8 | 1712 | 26905 | 16212 |
| H | 18/39/13 | 27/7 | 22/8 | 7800 | 193824 | 22803 |
| Ichimoku | 5/15/14 | 4/4 | 17/13 | 10800 | 403933 | 35304 |
| Recurring | 5/9/9 | 6/6 | 7/7 | 6000 | 218305 | 29175 |

| Observacoes M5 | Resultados finais |
|---|---|
| 600 | A, B, C, D, E, F, G, H, Ichimoku, recorrentes e probe Donchian disponiveis |
| 2000 | A, B, C, D, F, G, H e recorrentes disponiveis; E e Ichimoku bloqueados por memoria modelada |
| 5000 | Todos os dez cenarios bloqueados por memoria/vetores, sem elevar limites |

No controle de fingerprints, o mesmo cenario Ichimoku executa com snapshot integralmente igual. A instrumentacao do controle mantem o mapa de bookkeeping, mas recomputa os hashes em cada chamada, para comparar a mesma forma de memoria.
Medianas locais (tres amostras): recomputacao 586.017 ms; memo local 271.684 ms. Chamadas AST: 103065; hashes: 103065 para 28. Trabalho, valores, provas, offsets e semantica permanecem iguais. Nao e extrapolacao para producao.

Os tempos de auditoria, admissao, expansao, canonicalizacao, planejamento, contexto, avaliacao e provas estao separados no JSON. Memoria de entrada auditada e RSS nao sao o pico temporario modelado. A contagem de memoria da v3 inclui contexto/cache, portanto nao deve ser comparada como se fosse o mesmo escopo da estimativa F.2.
Uma medicao preliminar detectou que os literais dimensionais de C ainda apontavam para o manifesto da fixture de 600 candles. O binding foi corrigido para fontes e anotacoes de literais, sem alterar formulas/valores/condicoes; acrescentou-se teste e a medicao final foi refeita. Documento/fixture invalido recebe classificacao propria, jamais bloqueio de capacidade. A tabela acima e o JSON refletem a rodada final corrigida.

Reprodução: `python -m unittest discover -s tests -p test_integrated_library.py`; `python tests/validate_integrated.py`; `python tests/measure_integrated.py`. Subtestes de cobertura dos 53 públicos não aumentam a contagem de testes distintos. As evidências anteriores não são regravadas.

## Resultado final e parecer de entrega

**509 testes distintos aprovados: 457 anteriores e 52 novos**, zero falhas, erros ou pulos, em **61,023 s** na rodada final. Os **201 históricos** permaneceram íntegros antes/depois. Cobertura funcional disponível e identificável dos **53 públicos** em `SF_O12_5F_3_COVERAGE.json`, com subtestes por componente, sem inflar a contagem distinta. Inventário final: **53 públicos/30 privados**, gerado do mesmo registro executável congelado.

Casos A–AP: **34 funcionais aprovados, sete diagnósticos concluídos e Z adiado** (recuperação genérica). Bloqueios em históricos maiores constam separadamente no custo; não são aprovações funcionais nesses tamanhos. Os 12 bloqueios receberam também uma sonda limitada de telemetria parcial: mesmos motivos e trabalho até a interrupção, com contagem de nós, passes concluídos, buffers, células planejadas, provas e tempo parcial. Estados de exceção são inspecionados somente para dados numéricos de diagnóstico; não se retomou ou executou acima do limite.

A primeira rodada tinha 508 testes aprovados. A revisão identificou que a contagem de referências efetivas também precisava consumir o orçamento compartilhado de hashes da fase de planejamento. A barreira foi estendida e um teste de esgotamento foi acrescentado; isso justificou a segunda rodada consolidada. Só o subintervalo de verificação de recursos foi medido novamente; avaliações/kernels/provas inalterados conservaram suas amostras. Depois da rodada final não houve mudança de implementação ou casos de teste: apenas documentação/evidências e instrumentação do utilitário de medição para registrar interrupções, verificada com as 12 sondas limitadas.

Criados **18 arquivos**: sete módulos (`admission_budget.py`, `integrated_types.py`, `integrated_graph.py`, `indicator_library_v3.py`, `library_plan_v3.py`, `library_executor_v3.py`, `research/integrated_context.py`); quatro arquivos de fixtures/testes/medição/validação (`integrated_fixtures.py`, `test_integrated_library.py`, `measure_integrated.py`, `validate_integrated.py`); sete documentos/JSONs de F.3 (relatório, custo, inventário, cobertura, validação, auditoria de codificação e errata). Entre arquivos anteriores, alterados apenas `.gitignore` e roadmap, aditivamente. Commit/push específicos na sf-o12-offline após conferência do diff, whitespace e hashes, sem merge; hash e sincronização são informados na entrega para evitar referência circular.

**Parecer:** propor encerramento offline limitado da biblioteca inicial, sujeito à avaliação humana. Os cenários representativos originais executam com 600 observações sob perfil offline explícito, há cobertura integrada e limites seguros documentados. A restrição de memória em históricos maiores exige os encaminhamentos apresentados, sem truncar estados ou ampliar orçamentos automaticamente. Não há homologação nativa, perfil de produção aprovado ou autorização decorrente desta entrega para SF-O12.6. Nenhum indicador novo, subagente, MT5 MCP, acesso Rico, compilação/backtest/paralelismo nativo, alteração GeraSet/Uni.mql5 ou CAS, merge ou operação financeira foi utilizado.
