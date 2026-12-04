# MT5 Strategy Factory — SF-O12.6E
## Recuperação da autorização aprovada — Seleção temporal, referências de sessão e alinhamento causal

A autorização da SF-O12.6E foi concedida anteriormente. Esta mensagem restabelece seu escopo após a interrupção por limite de uso e compactação de contexto.

### 1. Estado inicial aprovado

- Projeto: `C:\estrategia`.
- Branch: `sf-o12-offline`.
- Commit aprovado: `fe26305c5f3e55ab1ff112029816630c318e8ddb`.
- 898 testes distintos aprovados.
- 201 arquivos históricos protegidos.
- 53 indicadores públicos e 30 auxiliares privados.
- SF-O12.6D aprovada offline.
- SF-O12.6F não autorizada.

Conferir o estado real do Git e eventuais alterações realizadas antes da interrupção.

Aproveitar trabalho válido já realizado.

Não descartar alterações automaticamente.

Não duplicar implementações.

Consultar prioritariamente:

- `docs/SF_O12_6D_INTERACTIONS.md`
- `docs/SF_O12_6D_VALIDATION.json`
- `docs/SF_O12_6C_STRUCTURES.md`
- `docs/SF_O12_6B_SEQUENCES.md`
- `docs/SF_O12_6A_TEMPORAL.md`
- `docs/SF_O12_4_HISTORY.md`
- `docs/SF_O12_5F_2_RECURRENT.md`
- `docs/SF_O12_5E_VOLUME.md`
- `docs/SF_O12_5F_3_CLOSURE.md`
- Roadmap vigente.
- `strategy_factory/indicator_library_v7.py`
- Implementações pertinentes de calendários, contextos, indicadores, estruturas, interações, sequências e operadores temporais.

Interromper diante de divergências relevantes.

### 2. Objetivo exclusivo

Implementar ferramentas genéricas para:

- Seleção de candles por horário.
- Seleção por posição ordinal.
- Horários não consecutivos.
- Horários relativos à sessão.
- Janelas temporais.
- Parâmetros condicionados ao horário.
- Referências de períodos anteriores.
- Expressões avaliadas em observações selecionadas.
- Volume relativo no mesmo horário.
- Alinhamento causal do Ichimoku.

Reutilizar capacidades existentes.

Não criar uma segunda linguagem de estratégias.

Não iniciar SF-O12.6F.

### 3. Inventário e reaproveitamento

Antes de implementar, identificar capacidades já disponíveis em:

- Calendários.
- period_ref.
- FirstCandle.
- LastClosedCandle.
- Referências D1/W1/MN1.
- Sessões.
- Extremos históricos.
- AtOffset.
- Operadores temporais.
- Expressões condicionais.
- Volume relativo.
- Ichimoku sem deslocamento.

Classificar cada requisito como:

- Já implementado.
- Disponível por composição.
- Necessita extensão.
- Necessita novo operador.
- Adiado por limitação fundamentada.

Não duplicar kernels ou contratos existentes sem necessidade.

### 4. Modelo temporal explícito

Distinguir rigorosamente:

- Instante da decisão.
- Abertura do candle.
- Fechamento do candle.
- Horário civil local.
- Horário UTC.
- Data civil.
- Data operacional da sessão.
- Posição ordinal.
- Instante de disponibilidade.
- Calendário e revisão.

Preservar calendários versionados e timezone IANA aprovado.

Não utilizar timezone implícito do computador.

Não confundir horário do servidor MT5 com horário da bolsa.

### 5. Seleção de candles por horário

Disponibilizar seleção conceitualmente equivalente a:

CandleAtTime(contexto,referência_de_sessão,horário).

Permitir selecionar candles por horário explícito de abertura.

Exemplos:

- Candle M5 das 10:00.
- Candle M15 das 09:15.
- Candle H1 das 11:00.
- Candle de determinado horário da sessão anterior.

A seleção deverá identificar:

- Instrumento.
- Timeframe.
- Sessão.
- Horário local.
- Abertura.
- Fechamento.
- Disponibilidade.
- Prova causal.

Não selecionar automaticamente o candle mais próximo.

Se o horário solicitado não corresponder a uma observação esperada, retornar motivo explícito.

Não substituir candle ausente por outro.

### 6. Expressões sobre candles selecionados

Permitir avaliar expressões compatíveis no contexto temporal selecionado.

Exemplos:

- High do candle das 10:00.
- Low do candle das 11:00.
- Amplitude do primeiro candle.
- EMA20 disponível no fechamento do candle selecionado.
- RSI disponível em determinado horário.
- ADX calculado em horários específicos.
- Volume do candle selecionado.
- Expressões compostas sobre a observação selecionada.

Não utilizar o valor atual do indicador como substituto de seu valor histórico.

Reavaliar causalmente a expressão inteira.

Preservar restrições de composição e proveniência.

### 7. Seleção por posição ordinal

Disponibilizar mecanismo equivalente a:

SessionBar(contexto,sessão,ordinal).

Definir indexação explicitamente.

Permitir selecionar:

- Primeiro candle.
- Segundo candle.
- Terceiro candle.
- N-ésimo candle.
- Candle de sessão anterior.
- Último candle previsto, quando já fechado.

Distinguir último candle previsto de último candle atualmente fechado.

Não disponibilizar antecipadamente o OHLC final do último candle da sessão.

Definir ordinal através das observações esperadas pelo calendário.

Não comprimir ordinais diante de lacunas.

### 8. Sessões segmentadas

Validar sessões com:

- Um segmento contínuo.
- Múltiplos segmentos.
- Pausas programadas.
- Sessões reduzidas.
- Aberturas excepcionais.
- Encerramentos antecipados.
- Sessões overnight.

Distinguir ordinal da sessão inteira de ordinal dentro de um segmento.

Se ambas as variantes forem suportadas, utilizar contratos explícitos.

Não contar pausas como candles.

Não criar candles artificiais.

### 9. Horários não consecutivos

Disponibilizar mecanismo equivalente a:

TimeInSet(contexto,horários).

Exemplos:

- 10:00 e 11:00.
- 09:15, 10:30 e 15:45.
- Primeiro, terceiro e sétimo candles da sessão.

Permitir conjuntos discretos limitados.

Definir se o horário corresponde à abertura, fechamento ou instante de decisão.

Não misturar essas referências implicitamente.

Distinguir condição verdadeira no candle selecionado de condição persistente durante sua duração.

Evitar repetição artificial em decisões de timeframe inferior.

### 10. Janelas temporais

Disponibilizar condições matemáticas equivalentes a:

TimeInWindow(início,fim).

Permitir:

- Uma janela.
- Múltiplas janelas.
- Janelas não consecutivas.
- Janelas por dia da semana.
- Janelas overnight.
- Janelas relativas à sessão.

Definir inclusividade das fronteiras.

Preferir convenção explícita de início inclusivo e fim exclusivo.

Distinguir janelas civis de janelas vinculadas à sessão.

Não implementar autorização operacional de ordens nesta etapa.

Essas condições serão ferramentas para consumidores futuros.

### 11. Tempo relativo à sessão

Disponibilizar ferramentas equivalentes a:

- TimeSinceOpen.
- TimeUntilClose.
- BarsSinceSessionOpen.
- BarsUntilScheduledClose.

Distinguir:

- Tempo cronológico decorrido.
- Tempo previsto de negociação.
- Quantidade de observações esperadas.

Não tratar minutos e quantidade de candles como unidades equivalentes.

O horário futuro previsto de encerramento poderá ser conhecido pelo calendário.

O preço futuro de encerramento não poderá ser conhecido.

Preservar calendários e revisões.

Não afirmar que o calendário previsto representa necessariamente o horário efetivamente realizado em produção.

### 12. Condições dependentes do horário

Demonstrar parâmetros condicionados ao horário.

Exemplos conceituais:

- Amplitude mínima de 1.000 pontos às 10:00.
- Amplitude mínima de 700 pontos às 11:00.
- Amplitude mínima de 1.500 pontos às 15:00.
- Período de média diferente conforme horário.
- Filtro de tendência diferente conforme sessão.
- Tolerância estrutural diferente no início e no final do pregão.

Reutilizar expressões condicionais existentes.

Preservar unidades.

Não converter pontos em preço sem metadados aprovados.

Não introduzir períodos dinâmicos de indicadores implicitamente.

Quando necessário, representar indicadores distintos previamente declarados e selecionar suas saídas.

Preservar disponibilidade estrita das expressões condicionais anteriores.

Não introduzir avaliação preguiçosa ou curto-circuito sem contrato versionado e autorização específica.

### 13. Seleção de observações não consecutivas

Avaliar suporte a conjuntos de observações selecionadas por:

- Horário.
- Ordinal.
- Dia da semana.
- Referência de sessão.
- Distância temporal relativa.

Demonstrar:

- ADX às 10:00 versus ADX às 11:00.
- Amplitude do primeiro versus terceiro candle.
- Volume atual versus volume no mesmo horário da sessão anterior.
- Fechamento de determinado horário versus média histórica.

Não tratar observações não consecutivas como candles adjacentes.

Não alimentar indicadores recursivos tradicionais com séries descontínuas sem fórmula específica.

Não redefinir Rising, Falling ou ConsecutiveTrue para ignorar observações intermediárias.

### 14. Referências diárias, semanais e mensais

Reutilizar period_ref e calendário aprovados.

Demonstrar:

- Máxima do dia anterior.
- Mínima do dia anterior.
- Abertura semanal.
- Fechamento semanal anterior.
- Máxima mensal anterior.
- Primeiro candle de determinada sessão.
- Último candle fechado da sessão.
- Amplitude de período anterior.

Preservar cobertura integral exigida.

Não presumir que dia civil equivale a sessão operacional.

Não liberar OHLC final de períodos ainda em formação.

Reutilizar somente capacidades parciais causais já aprovadas, sem ampliar suporte a forming.

### 15. Amplitude de abertura

Demonstrar composição equivalente a OpeningRange.

Exemplos:

- Amplitude do primeiro candle M15.
- Máxima e mínima dos três primeiros candles M5.
- Amplitude dos primeiros 30 minutos, quando integralmente observados.
- Rompimento posterior da máxima inicial.
- Reteste posterior da faixa inicial.

A referência deverá ficar disponível somente após o fechamento das observações necessárias.

Não utilizar antecipadamente máxima ou mínima final da janela.

Não duplicar extremos históricos quando uma composição for suficiente.

### 16. Volume relativo no mesmo horário

Avaliar e implementar variante explícita de volume relativo por posição temporal comparável.

Contrato conceitual:

SameTimeRelativeVolume = VolumeAtual / MédiaDosVolumesComparáveisAnteriores.

Permitir referência por:

- Horário local de abertura.
- Ordinal da sessão.

As variantes deverão possuir identidades distintas.

Utilizar somente sessões anteriores e observações causalmente disponíveis.

Excluir o volume atual do denominador na variante inicial.

Definir:

- Quantidade de sessões anteriores.
- Sessões elegíveis.
- Timeframe.
- Natureza do volume.
- Unidade.
- Fonte.
- Política de calendário.
- Tratamento de sessões reduzidas.
- Tratamento de horários inexistentes.
- Denominador zero.

Não pular silenciosamente sessões elegíveis com dados ausentes.

Não misturar tick volume com quantidade efetivamente negociada.

Não inventar volume financeiro ou agressão.

Preservar proveniência e tipos aprovados.

Caso exista necessidade de ampliar significativamente a arquitetura de volume, registrar bloqueio fundamentado em vez de improvisar.

### 17. Ichimoku — inventário inicial

Preservar a variante já aprovada:

factory-ichimoku-unshifted-midpoints-1.

Identificar:

- Tenkan.
- Kijun.
- Senkou Span A bruto.
- Senkou Span B bruto.
- Chikou bruto.

Não alterar fórmulas congeladas.

Distinguir valor matemático bruto de posição gráfica deslocada.

### 18. Ichimoku — alinhamento causal

Implementar ou disponibilizar composição explícita para consultar valores deslocados sem lookahead.

Separar:

- Candle de cálculo.
- Candle de origem.
- Posição gráfica.
- Instante de disponibilidade.
- Instante da decisão.

Para deslocamento positivo D:

- O valor calculado em t pode ser exibido graficamente em t+D.
- O valor da nuvem alinhado ao candle atual deriva do cálculo anterior correspondente.
- Não utilizar cálculos futuros para reconstruir a nuvem atual.

Permitir deslocamento inteiro parametrizável e limitado.

Não assumir automaticamente 26.

Validar domínios completos.

Utilizar observações esperadas pelo calendário.

### 19. Ichimoku — Chikou

Tratar Chikou com atenção especial.

O fechamento atual pode ser representado graficamente D candles atrás.

Isso não significa que esse fechamento era conhecido naquela data anterior.

Demonstrar comparação causal equivalente entre:

- Fechamento atual.
- Preço histórico de D observações atrás.

Não disponibilizar valor futuro em uma decisão histórica.

Não introduzir índices negativos como forma de acesso a dados futuros.

Não confundir representação gráfica com série operacional disponível.

### 20. Composições Ichimoku

Demonstrar:

- Preço acima da nuvem causalmente alinhada.
- Preço abaixo da nuvem.
- Tenkan acima de Kijun.
- Cruzamento Tenkan/Kijun.
- Espessura da nuvem.
- Comparação do fechamento atual com preço histórico correspondente ao Chikou.
- Nuvem projetada a partir de valores já conhecidos.
- Interação com borda da nuvem conhecida antes do candle.

Não declarar equivalência integral com MetaTrader, TradingView ou Profit sem homologação específica.

Não alterar operadores de interação aprovados.

### 21. Integração com estruturas e interações

Demonstrar:

- Touch da máxima do primeiro candle.
- Breakout da faixa de abertura.
- Retest de nível originado em horário específico.
- Rejection de referência da sessão anterior.
- TouchCount de nível congelado.
- Pivô confirmado em determinada janela.
- Condição estrutural filtrada por horário.
- Cruzamento de indicador em horário selecionado.

Preservar conhecimento prévio dos níveis.

Uma referência selecionada no fechamento não poderá ser usada retroativamente como conhecida na abertura daquele mesmo candle.

### 22. Multitimeframe

Validar:

- Seleção M5 de referência M15.
- Seleção M5 de indicador H1.
- Referências D1 em decisões M5.
- Referências semanais e mensais.
- Ichimoku H1 como filtro M5.
- Volume relativo no timeframe nativo.

Não utilizar candles superiores em formação.

Preservar origem e disponibilidade.

Não repetir artificialmente eventos superiores em decisões inferiores.

Não realizar resampling implícito.

### 23. Calendários e disponibilidade

Validar:

- Feriados.
- Finais de semana.
- Pausas programadas.
- Sessões overnight.
- DST.
- Horários ambíguos.
- Horários inexistentes.
- Sessões reduzidas.
- Lacunas reais.
- Histórico insuficiente.
- Seleções fora da sessão.
- Seleções ainda não disponíveis.

Distinguir:

- Horário não pertencente ao calendário.
- Candle esperado ausente.
- Candle ainda não fechado.
- Ausência de referência comparável.
- Dados indisponíveis.
- Resultado booleano false.

Não substituir Missing por zero ou false.

Não utilizar o candle mais próximo como fallback.

### 24. Tipagem e proveniência

Preservar sf-types-8.

Criar extensão versionada somente quando necessária.

Avaliar tipos explícitos para:

- Horário civil.
- Duração.
- Quantidade de observações.
- Ordinal.
- Referência temporal.
- Identidade de sessão.

Não tratar duração como distância financeira.

Preservar instrumento, timeframe, calendário, origem, fonte e proveniência.

Não apagar proveniências ao selecionar observações históricas.

### 25. Contratos e integração

Integrar à fachada canônica aprovada.

Preservar:

- sf-library-7.
- sf-expression-15.
- sf-types-8.
- sf-buffer-demand-7.
- sf-library-snapshot-7.
- sf-interaction-1.
- sf-structural-1.
- sf-sequence-1.
- sf-boolean-series-1.
- sf-temporal-1.
- sf-indicators-7.

Criar extensão opt-in versionada quando necessária.

Não alterar contratos congelados.

Não realizar migração automática.

Caso SameTimeRelativeVolume exija novo indicador público, justificar alteração do catálogo e preservar os 53 indicadores anteriores.

Não contabilizar seletores temporais como indicadores técnicos.

### 26. Provas causais

Cada seleção deverá permitir verificar:

- Expressão.
- Contexto.
- Calendário.
- Timezone.
- Sessão.
- Horário solicitado.
- Ordinal solicitado.
- Candle efetivamente selecionado.
- Abertura e fechamento.
- Instante de disponibilidade.
- Identidade.
- Dependências.
- Resultado.

Para Ichimoku, incluir origem, deslocamento e disponibilidade.

Para volume relativo, incluir todas as sessões e observações utilizadas no denominador.

Reutilizar provas resolvíveis.

Integrar verificação de integridade e replay causal.

Não substituir evidências completas por hashes sem resolução verificável.

### 27. Planejamento e reutilização

Compartilhar localmente:

- Calendários.
- Índices temporais.
- Sessões.
- Seleções equivalentes.
- Fontes.
- Buffers.
- Observações.
- Expressões.
- Provas.

Evitar percorrer todo o histórico para cada consulta de horário.

Reutilizar índices e planos de calendário existentes.

Não reconstruir indicadores a cada seleção.

Não introduzir cache global.

### 28. Complexidade computacional

Preservar perfis legacy e composition_offline.

Preservar orçamentos existentes:

- 2.000.000 unidades de trabalho.
- 100.000 entradas modeladas.
- 512 bytes estimados por entrada.
- 4.096 registros temporais combinados.
- 4.096 unidades de expansão conjunta.
- 1 MiB de canonicalização temporal.
- 128 KiB por valor canonicalizado.

Estabelecer cotas fundamentadas para:

- Horários selecionados.
- Janelas temporais.
- Ordinais.
- Sessões anteriores.
- Deslocamentos Ichimoku.
- Consultas únicas.
- Provas.
- Expansão transitiva.

Contabilizar os custos dentro dos orçamentos compartilhados.

Não criar cotas independentes para contornar limites.

Não ampliar automaticamente os orçamentos.

### 29. Históricos longos

Preservar prioridade alta.

Manter registrados:

- Bloqueios F.3 em 5.000 observações.
- Gargalo de canonicalização de A após 1.211 provas.
- Compartilhamentos introduzidos em B, C e D.

Investigar impacto específico das seleções temporais e do volume relativo.

Não implementar refatoração geral nesta autorização.

Não truncar estados recursivos.

Não descartar provas necessárias.

Preservar avaliação específica obrigatória na SF-O12.6F.

### 30. Casos obrigatórios de aceitação

**Seleções**

A. Candle por horário de abertura.

B. Candle de sessão anterior.

C. Horário inexistente.

D. Candle esperado ausente.

E. Candle ainda não disponível.

F. Primeiro candle.

G. N-ésimo candle.

H. Último candle fechado.

I. Último candle previsto ainda indisponível.

J. Ordinal preservado diante de lacuna.

K. Sessão segmentada.

L. Sessão reduzida.

**Expressões**

M. High de candle selecionado.

N. Low de candle selecionado.

O. Amplitude selecionada.

P. EMA histórica selecionada.

Q. RSI histórico selecionado.

R. ADX histórico selecionado.

S. Expressão composta selecionada.

T. Preservação da disponibilidade histórica.

**Horários**

U. Conjunto não consecutivo.

V. Conjunto de ordinais.

W. Janela simples.

X. Janelas múltiplas.

Y. Fronteiras explícitas.

Z. Dia da semana.

AA. Janela overnight.

AB. Tempo desde abertura.

AC. Tempo até fechamento previsto.

AD. Tempo cronológico versus observações.

AE. Horário local versus UTC.

AF. Parâmetros condicionados ao horário.

AG. Indicadores previamente declarados selecionados por condição.

**Referências**

AH. Máxima diária anterior.

AI. Mínima diária anterior.

AJ. Referência semanal.

AK. Referência mensal.

AL. Amplitude do primeiro candle.

AM. Faixa dos primeiros N candles.

AN. Faixa ainda indisponível.

AO. Rompimento posterior da faixa.

**Volume**

AP. Volume relativo pelo mesmo horário.

AQ. Volume relativo pelo ordinal.

AR. Exclusão da observação atual do denominador.

AS. Denominador zero.

AT. Sessão reduzida sem horário comparável.

AU. Lacuna em sessão anterior.

AV. Proveniência de volume real.

AW. Tick volume explicitamente identificado.

AX. Fontes incompatíveis recusadas.

**Ichimoku**

AY. Preservação dos buffers brutos.

AZ. Span A causalmente alinhado.

BA. Span B causalmente alinhado.

BB. Deslocamento parametrizado.

BC. Histórico insuficiente.

BD. Chikou sem acesso futuro.

BE. Comparação causal com preço histórico.

BF. Preço acima da nuvem.

BG. Espessura da nuvem.

BH. Projeção conhecida sem dados futuros.

BI. Interação com nuvem previamente conhecida.

**Integração**

BJ. Touch de referência horária.

BK. Breakout da faixa inicial.

BL. Retest de referência selecionada.

BM. Condição estrutural filtrada por horário.

BN. Sequências com condições temporais.

BO. Multitimeframe causal.

BP. Não repetição de eventos superiores.

BQ. DST ambíguo.

BR. DST inexistente.

BS. Overnight.

BT. Feriados e pausas.

BU. Invariância diante de dados futuros válidos.

**Arquitetura**

BV. Compartilhamento de consultas.

BW. Compartilhamento de provas.

BX. Verificação de integridade.

BY. Replay causal.

BZ. Identidades determinísticas.

CA. Limites de seleção.

CB. Limites de expansão.

CC. Limites de trabalho e memória.

CD. Limites de canonicalização.

CE. Documentos adversariais.

CF. Preservação dos contratos anteriores.

CG. Preservação dos 898 testes anteriores.

CH. Integridade dos 201 arquivos históricos.

CI. Atualização aditiva do Setup019.

CJ. Preparação para SF-O12.6F.

Classificar individualmente como:

- Funcional aprovado.
- Diagnóstico concluído.
- Bloqueio de capacidade.
- Funcionalidade adiada.
- Não aplicável.

Não contabilizar diagnósticos ou adiamentos como funcionalidades implementadas.

### 31. Fixtures e referências independentes

Utilizar séries sintéticas auditadas contendo:

- Múltiplas sessões.
- Sessões segmentadas.
- Sessões reduzidas.
- Overnight.
- DST.
- Lacunas.
- Horários não consecutivos.
- Diferentes timeframes.
- Volume real sintético.
- Tick volume sintético.
- Vetores Ichimoku conhecidos.

Calcular resultados esperados independentemente dos novos operadores.

Testar decisões imediatamente antes e depois da disponibilidade.

Não utilizar os próprios operadores novos como única referência de validação.

### 32. Medições

Executar medições reproduzíveis para:

- Seleção isolada.
- Múltiplos horários.
- Ordinais.
- Janelas.
- Expressão composta selecionada.
- Faixa de abertura.
- Referências multitimeframe.
- Volume relativo por horário.
- Volume relativo por ordinal.
- Ichimoku alinhado.
- Interações com referências temporais.
- Composição com sequências.

Utilizar 600 observações como referência comparável.

Utilizar 2.000 quando permitido.

Quando necessário, criar fixtures com quantidade suficiente de sessões, sem alterar artificialmente os critérios de disponibilidade.

Registrar bloqueios sem ampliar limites.

Reportar:

- Consultas declaradas.
- Consultas efetivas.
- Consultas compartilhadas.
- Sessões examinadas.
- Observações selecionadas.
- Provas únicas.
- Bytes canonicalizados.
- Trabalho.
- Entradas modeladas.
- Tempo local.

Separar validação, planejamento, contexto, seleção, avaliação e provas.

Não confundir memória modelada com RSS.

Não alegar capacidade de produção.

### 33. Setup019

Atualizar a matriz de cobertura aditivamente.

Reavaliar especialmente:

- Horários não consecutivos.
- Seleção ordinal.
- Horários relativos à abertura e fechamento.
- Condições diferentes conforme horário.
- Parâmetros condicionados ao horário.
- ADX e médias com períodos independentes.
- Delta.
- Slope.
- Rising/Falling.
- ROC.

Demonstrar combinações genéricas representativas.

Não criar EA exclusivo.

Não inventar regras ausentes do vídeo.

Não declarar equivalência do ADX Profit com MQL5.

Preservar bloqueio formal enquanto houver requisitos não implementados.

### 34. Preparação para SF-O12.6F

Preparar inventário integrado das capacidades A–E.

Registrar:

- Operadores.
- Composições.
- Indicadores.
- Contratos.
- Dependências.
- Limites.
- Proveniências.
- Restrições de composição.
- Funcionalidades adiadas.
- Gargalos conhecidos.

Preparar avaliação específica de escalabilidade envolvendo:

- Retenção de vetores.
- Estados recursivos.
- Provas causais.
- Canonicalização.
- Compartilhamento.
- Planejamento de demanda.
- Históricos longos.

Não executar refatoração geral nem iniciar F.

### 35. Fora do escopo

Não implementar:

- Candles em formação adicionais.
- Tick replay.
- Reconstrução intrabar.
- Memória operacional persistente.
- Máquina de estados de negociação.
- Ordens.
- Stops.
- Targets operacionais.
- Gerenciamento de risco.
- Execução programada de ordens.
- Motor criativo.
- Algoritmos genéticos.
- Interface gráfica.
- Geração MQL5.
- Renko ou gráficos baseados em boxes.

### 36. Preservação e restrições

Preservar:

- Os 898 testes anteriores.
- Os 201 arquivos históricos.
- Os 53 indicadores públicos e 30 auxiliares privados anteriores.
- Contratos e registros congelados.
- Fórmulas.
- Identidades.
- Calendários.
- Datasets.
- CAS.
- Templates MQL5.
- Evidências anteriores.

Não utilizar:

- Subagentes de IA.
- MCPs do MT5.
- Instalação Rico.
- Compilações nativas.
- Backtests nativos.
- Paralelismo nativo.

Não modificar GeraSet ou Uni.mql5.

Não alterar branches protegidas.

Não realizar merge automático.

Não realizar migração automática.

### 37. Validação e economia de recursos

Executar testes direcionados durante o desenvolvimento.

Após estabilização, realizar rodada consolidada das regressões pertinentes.

Não repetir rodadas extensas sem justificativa.

Priorizar:

- Causalidade.
- Calendários.
- Disponibilidade.
- Correção matemática.
- Alinhamento temporal.
- Reutilização.
- Segurança computacional.

Não perseguir perfeição arquitetural.

Quando uma ferramenta puder ser expressa integralmente por componentes existentes, documentar e validar a composição em vez de criar novo kernel.

### 38. Documentação e GitHub

Documentar:

- Contratos.
- Seletores.
- Fórmulas.
- Convenções temporais.
- Calendários.
- Horários.
- Ordinais.
- Janelas.
- Volume relativo.
- Ichimoku.
- Tipagem.
- Proveniência.
- Disponibilidade.
- Multitimeframe.
- Provas.
- Limites.
- Exemplos.
- Medições.
- Testes.
- Limitações.
- Pendências.

Utilizar UTF-8.

Atualizar roadmap de forma aditiva.

Após validação satisfatória:

- Revisar diff e whitespace.
- Conferir hashes históricos.
- Criar commit específico.
- Enviar para `sf-o12-offline`.
- Confirmar sincronização.
- Não realizar merge.

### 39. Relatório final

Apresentar:

1. Estado inicial.
2. Inventário e reaproveitamento.
3. Arquitetura temporal.
4. Operadores implementados.
5. Composições reutilizadas.
6. Funcionalidades adiadas.
7. Contratos e versões.
8. Arquivos criados e modificados.
9. Convenções temporais.
10. Seleção por horário.
11. Seleção ordinal.
12. Janelas e horários relativos.
13. Parâmetros condicionados ao horário.
14. Referências de períodos.
15. Faixas de abertura.
16. Volume relativo.
17. Ichimoku causal.
18. Tipagem e proveniência.
19. Calendários e disponibilidade.
20. Multitimeframe.
21. Planejamento e reutilização.
22. Provas e replay.
23. Controle de complexidade.
24. Resultados A–CJ.
25. Testes adversariais.
26. Total de testes distintos.
27. Medições.
28. Impacto sobre históricos longos.
29. Integridade histórica.
30. Atualização do Setup019.
31. Decisões arquiteturais.
32. Limitações e riscos.
33. Commit e confirmação do push.
34. Estado final do Git.
35. Recomendação fundamentada para SF-O12.6F.

Diante de bloqueio arquitetural relevante, interromper e apresentar diagnóstico.

Encerrar após SF-O12.6E e aguardar avaliação humana.

Não iniciar automaticamente SF-O12.6F.

### 40. Preservação da autorização para retomadas futuras

Registrar esta autorização integral em `docs/SF_O12_6E_AUTHORIZATION.md`, de forma aditiva, para permitir recuperação após compactações de contexto ou interrupções.

Não substituir a autorização por um resumo.

Em futuras retomadas, consultar esse documento antes de continuar.

Prosseguir com a implementação autorizada da SF-O12.6E.