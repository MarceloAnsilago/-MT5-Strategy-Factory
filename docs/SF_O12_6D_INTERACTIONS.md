# SF-O12.6D — Interações causais com níveis e zonas

Entrega offline de 04/12/2026 para avaliação humana. Estado inicial conferido:
`580aeb7f43d36172dc8fba30122573d8ef25bd7d`, branch `sf-o12-offline`, limpa e sincronizada
após fetch; 777 testes aprovados na evidência C, 201 hashes históricos íntegros e catálogo
inalterado de 53 indicadores públicos/30 auxiliares privados.

## Arquitetura e contratos

Fachada canônica opt-in `indicator_library_v7`: sf-library-7, sf-expression-15, sf-types-8,
sf-buffer-demand-7, sf-library-snapshot-7 e sf-interaction-1. Operadores de interação ficam
separados do catálogo sf-indicators-7. As versões anteriores, seus snapshots, fórmulas e
identidades permanecem congelados; não há migração automática.

O runtime de interações estende o estrutural C, booleano B e temporal A, reutilizando
o mesmo avaliador AST, kernels, buffers, calendário, contexto, Missing e orçamentos.
Não há segunda linguagem nem infraestrutura de execução. Na nova versão, documentos
podem ter zero nós explícitos quando contêm interação: OHLC é dependência implícita do
operador, com registro causal completo e custo contabilizado. Indicadores continuam
exigindo os nós públicos do DAG, sem kernels ocultos em indicator_ref.

Seis kinds: `zone_value`, `touch`, `breakout`, `rejection`, `retest`, `touch_episodes`.
TouchCount de candles é composição CountTrue(Touch,N); não possui kernel duplicado.
Zonas e filtros usam aritmética aprovada, não novos passes vetoriais de indicadores.

## Conhecimento prévio e políticas

O candle analisado é sempre a última observação fechada do timeframe declarado na decisão.
**Nível e ambas as tolerâncias são reavaliados no instante de abertura desse candle.**
Todas as referências fechadas selecionam somente os valores disponíveis nesse instante.
Uma EMA conhecida na abertura é diferente da EMA calculada com o fechamento atual.
O High final atual não pode servir de nível previamente conhecido para tocar a si próprio.

| reference | Semântica |
|---|---|
| fixed | Constantes/parâmetros e aritmética sem dependência histórica, declarados fixos |
| prior_open | Expressão de preço e larguras disponíveis na abertura de cada candle |
| structural | Referência estrutural explícita, com origem/confirmação/identidade preservadas |
| Congelada em evento | Retest conserva a zona do rompimento confirmado anterior |
| Congelada na janela | touch_episodes pode conservar uma zona única anterior a todas as observações requeridas |

fixed trata os valores fornecidos no documento como atribuições disponíveis para a análise;
isso não certifica quando um preço manual foi cadastrado fora do sistema. A disponibilidade
de dados derivados é comprovada pelas referências causais. Não se oferecem políticas que
usem forming, valores conhecidos só durante/depois do candle, ou níveis reconstruídos
posteriormente como se já fossem conhecidos. Referência estrutural confirmada no fechamento
atual só pode ser usada em candle posterior, a partir de sua disponibilidade.

Níveis podem vir de preço fixo, médias/indicadores com saída preço, extremos, sessão anterior,
pivôs/fractais, linhas, bandas/canais, SAR, Supertrend, retrações, projeções e aritmética
compatível. Não há restrição por nome de indicador. Variantes históricas de expressões
estruturais dentro da definição do nível (por exemplo AtOffset de NthConfirmedPivot)
são recusadas nesta versão: referências diretas e composições matemáticas são suportadas,
com congelamento explícito quando necessário. Operadores históricos anteriores permanecem
disponíveis em suas superfícies; não se inventa identidade estrutural por igualdade de preço.

## Identidades e zonas

Uma definição de zona contém grafo/parâmetros, fórmula das expressões, instrumento,
timeframe analisado, calendário, tipos, dependências e política. Cada avaliação contém
instante de conhecimento, valores, limites, disponibilidade e identidades dos pontos
estruturais efetivamente referenciados. Duas estruturas com preço igual continuam distintas.
Para referência móvel, a identidade da amostra inclui sua época; para estrutural, os pontos
e valores da zona. Congelar conserva identidade e proveniência, sem transformá-las em preço
anônimo. Os caches são locais à avaliação; não existe memória operacional persistente.

As tolerâncias inferior/superior são distâncias de preço não negativas:
Lower=Level−LowerTolerance; Upper=Level+UpperTolerance. Simetria é a mesma tolerância em
ambos os lados; assimetria é explícita. Tolerância zero define um nível pontual com igualdade
inclusiva no toque. Não se impõe largura mínima. Constantes e domínios de parâmetros diretos
negativos são recusados na admissão; expressão que produza largura negativa na observação
fica unavailable com `negative_zone_tolerance`, sem geometria ou valor substituto.

Podem-se usar distância fixa, fração de amplitude anterior, ATR, desvio-padrão dimensional
e outras distâncias compatíveis, avaliadas na abertura. Percentual exige conversão explícita
para escalar e distância a partir de preço, por exemplo P×(1+Convert(percent,scalar))−P.
Pontos/ticks sem metadados/conversão aprovada não são tolerâncias de preço implícitas.

`zone_value` expõe component level/lower/upper da zona causal, permitindo filtros/distâncias.
É uma vista de disponibilidade e identidade; os limites continuam usando add/sub existentes.
Todos os átomos usam args=[nível,tolerância_inferior,tolerância_superior], política explícita,
instrumento, timeframe, fórmula exata, sampling=closed_expected e availability=strict_full_window.

## Touch e direção

Touch geométrico: High>=Lower AND Low<=Upper. Indica interseção da faixa OHLC com a zona,
sem afirmar negócio exatamente no nível, trajetória, ordem de visitas ou execução de ordem.
O mesmo OHLC pode resultar de trajetórias intrabar diferentes; não se escolhe uma delas.

direction=any/from_above/from_below e direction_basis=open/previous_close são explícitos.
from_above exige base estritamente acima de Upper; from_below exige base estritamente
abaixo de Lower, além da interseção. A base é um proxy observável de aproximação, não a
direção real de cada movimento intrabar. Se a base estiver dentro ou igual à borda, as
variantes direcionais são false. any admite contato com abertura dentro da zona.
previous_close exige também disponibilidade do candle anterior, mesmo se outra condição
já impedir contato. Candle que cobre toda a zona ou está integralmente dentro pode tocar.

Gap de preço é diferente de lacuna de dados. Se o mercado salta a zona e todo o range
atual fica acima/abaixo dela, Touch=false: o gap não demonstra negociação dentro da zona.
Mesmo quando o range abrange o nível, a afirmação continua apenas geométrica.

## Breakout e Rejection

Breakout up: PreviousClose<=Upper AND Close>Upper. down: PreviousClose>=Lower AND Close<Lower.
**Os dois fechamentos usam a mesma zona, conhecida na abertura do candle atual.**
Igualdade atual não rompe; permanecer além não cria novo evento. Gap pode confirmar um
rompimento por fechamento sem produzir contato geométrico. Movimento exclusivo da referência
não cria rompimento: dois fechamentos iguais não atravessam a mesma borda fixa usada na prova.

CrossAbove/CrossBelow contemporâneos das versões anteriores não mudaram: comparam as duas
séries nos seus respectivos instantes. Eles podem divergir intencionalmente deste Breakout.

Rejection up: High>=Upper AND Close<Lower; down: Low<=Lower AND Close>Upper. Esta variante
alcança a borda distante e fecha estritamente de volta ao outro lado da zona. Penetração
sem esse retorno é false. Não se afirma a trajetória efetiva ou previsão de reversão.

Distância mínima, penetração, amplitude/corpo/sombras, direção do candle, aproximação,
persistência, volume e tendência são filtros opcionais por aritmética/comparações/sequências
existentes. Exemplos: Close−ZoneValue(upper)>distância; corpo/amplitude acima do mínimo;
Touch direcional AND Rejection; volume>média. Não se impõem esses filtros ao núcleo.
Penetração com retorno e ausência de confirmação pode ser composta com Rejection e
NOT Breakout, sem criar outro kernel ou transformar todo toque em falso rompimento.

## Retest congelado e busca

Retest recebe um descritor Breakout do mesmo timeframe, max_lookback positivo limitado,
confirmation=contact/close_beyond e invalidation=none/opposite_close. Pesquisa exclusivamente
os candles anteriores em offsets 1..max_lookback; nunca o candle atual. Exige disponibilidade
integral dos candidatos, seus níveis/tolerâncias e dos candles intermediários. Não se ignora
um candidato indisponível para selecionar outro mais antigo.

Seleciona-se o rompimento true mais recente da mesma fórmula/política. A zona usada para
romper é congelada na confirmação desse evento, com identidade, conhecimento original e
prova. O nível atual não é consultado como substituto. EMA que mudou depois do rompimento
e novo pivô que substituiu o antigo não alteram o preço congelado deste reteste.

contact exige interseção geométrica posterior. close_beyond exige adicionalmente Close>Upper
no up ou Close<Lower no down. opposite_close invalida se qualquer fechamento posterior ao
evento, incluindo o atual, ficar estritamente abaixo de Lower no up ou acima de Upper no
down. Com none, não se aplica esse filtro. Invalidação é resultado false disponível, com
motivo descritivo na prova; não se retorna a um evento mais antigo para contorná-la.

Ausência de rompimento anterior na janela completa é unavailable:
`no_prior_breakout_in_window`, sem sentinela. Se o rompimento atual não tem anterior,
ele não pode simultaneamente justificar reteste. O mecanismo não infere rompimento e
retorno dentro do mesmo candle. Não há busca ilimitada, ordens ou estado persistente.

## Candles de contato e episódios

CountTrue(Touch,N) conta observações true, não episódios. Exemplo cronológico
[false,true,true,true,false,true,true,false]: cinco candles de contato e dois episódios.
Para referência móvel, CountTrue conta o predicado de cada candle explicitamente definido;
isso não declara cinco interações com um mesmo suporte fixo.

`touch_episodes` recebe um Touch do mesmo timeframe, period, boundary e identity_policy:

* intersecting: inclui o episódio que já estava em contato no primeiro candle da janela;
  conta o primeiro true e as transições false→true subsequentes.
* started: conta somente inícios dentro da janela, exigindo uma observação anterior;
  primeiro candle true não implica início se seu predecessor também era true.
* stable_identity: aceita referência fixed ou estrutural direta estável. Todas as identidades
  e valores/larguras devem permanecer iguais; novo pivô com o mesmo preço não é o mesmo nível.
* freeze_window: avalia e congela uma zona antes de todas as observações necessárias. Para
  started, congela na abertura do predecessor de fronteira; para intersecting, na abertura
  do primeiro candle. Assim não se aplica retroativamente uma zona desconhecida ao predecessor.

Uma observação geométrica sem contato rearma a contagem. Permanência contínua não é novo
episódio. Rearme por vários candles ou afastamento dimensional fica adiado, com variante
própria se futuramente autorizado. Referência dinâmica/linha/composição estrutural móvel
precisa de freeze_window para episódios. Mudança sob stable_identity retorna unavailable
`level_identity_changed`, mesmo quando os dois pivôs têm preço igual. Nenhuma ausência
é tratada como candle sem contato para fabricar rearme.

## Composição, tipos, calendários e MTF

Os 13 exemplos genéricos em SF_O12_6D_EXAMPLES.json demonstram Touch de EMA, fundo confirmado
e retração diária; Breakout da sessão anterior; Rejection de Bollinger; Retest estrutural;
contagem de suporte congelado; filtros Rising(ADX), RSI, volume, HigherHigh/HigherLow;
BarsSince de rompimento e CountTrue de rejeição. São capacidades matemáticas, sem EA exclusivo
ou validade financeira comprovada. Distância/proximidade/ATR usam abs/sub/div existentes;
proximidade não implica contato. SAR, Supertrend e demais saídas preço são admissíveis por
tipo, sem caminhos específicos por nome de indicador.

sf-types-8 reutiliza campos/regras sf-types-7 e acrescenta a tipagem dos novos operadores:
nível preço, tolerâncias distância; zone_value retorna preço; eventos booleanos; episódios
inteiro de contagem com observation_context. Proveniências de todos os operandos necessários
são conservadas. RSI, OBV, contagens e offsets não viram preço/distância financeira. Não há
conversão implícita entre instrumentos ou volumes incompatíveis. Resultados de interações
não são liberados como fontes numéricas de indicadores nesta versão.

M5 pode tocar uma EMA H1 disponível na abertura; M15 pode romper referência D1 anterior;
M5 pode rejeitar topo H1 ou retestar a zona congelada de resistência H1. Timeframe do nível
é distinto do candle analisado. Não há H1/D1 forming ou resampling implícito.
Eventos superiores consultados em decisões inferiores podem conservar seu flag, mas possuem
`event_identity` nativa estável por candle/fórmula/referência. Provas de decisões diferentes
não constituem novos eventos. Na nova superfície, sequências sobre interações devem usar
o timeframe nativo analisado; CountTrue(Breakout_H1,...) amostrado em M5 é recusado, evitando
repetição artificial. Breakout_M5 com nível H1 continua um evento M5 válido por candle.

Calendários, fins de semana, feriados, pausas, overnight e DST são reutilizados. Janelas
contam observações esperadas, não minutos. Gaps de preço são dados; lacunas reais são
unavailable. Não se preenchem candles nem se reinicia contagem diariamente. Mais histórico
não elimina indisponibilidade de fonte, estrutura ou cadeia recursiva bloqueada.

## Evidências, replay e limites

O snapshot novo preserva as tabelas anteriores e acrescenta definições/avaliações de zonas,
candles OHLC completos com ordinal/calendário/prefixo causal, contatos, referências congeladas
e provas de consulta. A prova registra candle, nível/identidade, conhecimento, tolerâncias,
bounds, fórmula/direção, resultado e dependências. Retest inclui todos os candidatos,
evento selecionado, zona congelada e candles posteriores. Episódios incluem contatos,
fronteira, política, predecessor quando necessário e identidade congelada/estável.

SHA-256 identifica payloads completos disponíveis para resolução, não os substitui.
`interaction_runtime.verify_bundle` estende os verificadores anteriores, resolve referências,
verifica integridade/ordem/conhecimento prévio e recalcula zonas/geometria/rompimentos/
rejeições/retestes/episódios. `replay_bundle(snapshot,dataset)` reavalia com calendário/dataset
fixados e compara todas as tabelas. Integridade não certifica a verdade de fonte externa;
replay exige o dataset original. Não se reescreveram contratos congelados.

| Cota específica | Valor |
|---|---:|
| Operadores de interação | 12, dentro dos 16 operadores temporais combinados |
| Composição própria | 2: Retest→Breakout ou Episodes→Touch |
| Busca de reteste | 1..16 candles anteriores, mais dependências |
| Janela de episódios | 1..32; started exige predecessor |
| Referências congeladas | 64, dentro dos registros combinados |

Profundidade histórica/estrutural continua 3 e AST total 16. Átomos de interação são
consumidores agendados na abertura, sem criar deslocamento histórico arbitrário adicional;
sua camada tem a cota própria acima, além do total 16 e AST/expansão compartilhados.
Isso permite Touch de linha estrutural sem ampliar a profundidade dos operadores de C.
Combinações mais profundas que excedam esses tetos são recusadas, não truncadas.

Mantidos: trabalho 2.000.000; memória 100.000 entradas de 512 bytes; 4.096 registros
combinados/expansão conjunta; canonicalização temporal 1 MiB e 128 KiB por valor. Novas
tabelas entram nessas mesmas cotas, sem orçamento independente adicional. Construção,
hashes, geometria e buscas são cobrados; reservas precedem crescimento. Perfis legacy e
composition_offline permanecem, sem perfil de produção homologado. Domínios inteiros
completos de janelas são validados; não há janelas negativas, nulas, fracionárias ou booleanas.

Fontes, kernels, buffers, zonas, candles, contatos, candidatos, congelamentos e provas
equivalentes compartilham caches locais por identidade. Não se reconstrói o indicador a
cada candle consultado. Nenhum cache global ou memória operacional persiste entre avaliações.
O planejador conserva validação integral antes da poda e informa dependências/histórico
conservadores por contexto; não soma contagens H1/M5 num único lookback.

## Medições e pendência de escala

`python tests/measure_interactions.py` gera SF_O12_6D_COST.json, uma amostra por cenário em
600/2.000 observações. Validação, planejamento e contexto são fases separadas; avaliação
de níveis/interações e provas têm instrumentação própria. Métricas inclusivas/nestadas
se sobrepõem e não devem ser somadas ao total. Contagens de provas incluem as tabelas de
fonte, buffer, temporal, booleanas, estruturais, zonas, candles, contatos e congelamentos.
Tempo é diagnóstico local; memória modelada não é RSS nem capacidade de produção.

Os 23 cenários completam em ambos os tamanhos: 20 disponíveis, dois retestes sem rompimento
anterior e um BarsSince sem ocorrência. As três ausências são respostas previstas, sem
sentinelas, falsos resultados completos ou bloqueio de capacidade.

| Caso | 600: ms / entradas / bytes canônicos | 2.000: ms / entradas / bytes canônicos |
|---|---|---|
| Touch isolado | 94 / 7.446 / 4.856 | 306 / 24.246 / 4.866 |
| Retest, busca 8 | 98 / 8.328 / 23.897 | 311 / 25.127 / 23.877 |
| Episódios,20 | 101 / 9.311 / 29.819 | 309 / 26.111 / 29.908 |
| Zona compartilhada | 96 / 7.560 / 8.040 | 299 / 24.360 / 8.050 |
| Touch de pivô | 132 / 10.584 / 23.865 | 421 / 32.984 / 23.934 |
| Nível DEMA | 220 / 15.659 / 5.579 | 711 / 52.059 / 5.589 |
| Nível H1 em candle M5 | 100 / 7.752 / 5.241 | 330 / 25.248 / 5.251 |
| Múltiplas proveniências | 543 / 17.342 / 6.672 | 1.772 / 57.942 / 6.681 |

Retest de busca 8 avalia oito candidatos anteriores e compartilha uma referência congelada
selecionada na fixture. Não se alteraram consultas para forçar ocorrência em outros exemplos.
**Escala continua prioridade alta:** o caso de A mantém 34.203 entradas/600 e bloqueio em
1 MiB após 1.211 provas/2.000, com 74.781 entradas modeladas. F.3 continua com dez cenários
bloqueados em 5.000; essa rodada não foi repetida. B–D compartilham dados locais, sem resolver
retenção geral. Não houve truncamento recursivo, descarte de evidências ou aumento de cotas.

O roadmap exige avaliação específica em SF-O12.6F antes do encerramento da O12.6: diagnóstico
e encaminhamento fundamentado de retenção, canonicalização, vetores e provas, sem autorização
automática para ampliar limites ou iniciar refatoração geral.

## Validação, Setup019 e preparação de E

Comandos: `python -m unittest discover -s tests -p test_interactions.py -q` e
`python tests/validate_interactions.py`. Exemplos, fórmulas, vetores e snapshot resolvível
estão em SF_O12_6D_EXAMPLES.json. Resultados esperados usam OHLC manual, referências simples
independentes e fachada congelada para valores prévios de indicadores. A–CB recebem
classificação individual; subtests não contam como testes distintos e diagnósticos ou
funcionalidades adiadas não são anunciados como implementações aprovadas.
Rodada consolidada aprovada: **898 testes distintos**, sendo 777 anteriores e 121 novos,
sem falhas, erros ou testes ignorados, em 86,775 segundos. Os 80 casos A–CB resultaram
em 70 aprovações funcionais e dez diagnósticos concluídos. Os 201 hashes históricos foram
conferidos antes e depois; contratos/evidências anteriores e catálogo 53/30 ficaram intactos.

Setup019 e seu bloqueio formal permanecem íntegros, com complemento aditivo das capacidades.
Não se inventaram regras de estratégias nem EA exclusivo. Ordens, forming, horários,
estados, stops/targets e gerenciamento continuam impedindo declaração de setup completo.

E poderá fornecer candles por horário, primeira/última observação e ordinal na sessão,
horários não consecutivos/relativos, períodos diários/semanais/mensais e alinhamento causal
Ichimoku. Cada seleção deve preservar candle de origem, calendário e disponibilidade
antes de ser usada como referência conhecida. Não confundir deslocamento visual com
conhecimento histórico. Esses itens não foram implementados nesta autorização.

Fora do escopo: trajetória intrabar, tick replay, execução de ordens, forming, agrupamento
subjetivo/padrões complexos, seleção por horário, Ichimoku deslocado, memória operacional,
ordens/stops/targets/risco, motor criativo, AG, UI, MQL5 e Renko/boxes. Zero subagentes,
MCP MT5/Rico, compilação/backtest/paralelismo nativo, alteração GeraSet/Uni.mql5, CAS/templates,
migração automática ou merge. D encerra para avaliação humana; E não foi iniciada.
