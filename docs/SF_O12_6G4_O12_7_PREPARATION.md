# SF-O12.6G.4 — preparação documental da O12.7

Este documento descreve interfaces futuras. Nenhuma memória operacional, transição,
ordem, posição, persistência operacional ou deduplicador foi implementado. O12.7
precisa de autorização própria e a O12.6 depende de aprovação humana para encerramento.

## Entrada auditada e separação de estados

Uma futura operação deverá receber uma avaliação verificada, seu contrato, escopo,
raiz/âncora externa, revisão do dataset, identidade do calendário, instrumento,
timeframe nativo e instante de decisão. A prova precisa continuar resolvível.
Os valores e eventos devem preservar a origem, o instante da observação, a confirmação
e `available_at`; a disponibilidade nunca pode avançar por deslocamento gráfico.

`State`/checkpoint G.3 é memória matemática de uma fórmula. Não representa sinal
consumido, ordem enviada, posição ou transição de estratégia. O estado operacional
futuro deverá ter namespace, versão e ciclo de persistência separados. Não restaurar
um estado operacional a partir de um checkpoint de média; não alterar o seed de um
indicador ao restaurar o candle de sinal.

## Identidade e deduplicação multitimeframe

A F demonstrou consultas M5 sucessivas que observam o mesmo evento H1. Repetir a
consulta ou observar true novamente não cria um evento nativo novo. Consultar
`higher_event_identity_diagnostic` em `SF_O12_6F_COST.json` e os 28 casos integrados.

O futuro registro deverá vincular identidade da estratégia/versão, tipo do evento,
identidade da definição/query, instrumento, timeframe nativo, anchor/observação,
confirmação, referência estrutural congelada quando aplicável, calendário, origem
e revisão. A `event_identity` existente deve ser preservada quando fornecida pela
prova. Para consultas sem esse campo, a política deverá fixar query + anchor nativo
e dependências, sem usar apenas horário de consulta M5 ou valor booleano.

A política de correção histórica deve ser explícita: revisão incompatível não pode
reusar silenciosamente o conjunto de eventos consumidos. Eventos diferentes com
mesmo valor continuam distintos; consultas diferentes ao mesmo evento precisam
de regra de equivalência autorizada antes de compartilhar consumo.

## Candle de sinal e transições determinísticas

O registro do candle de sinal deverá guardar identidade nativa, OHLC e proveniência
ou referência resolvível, instante de fechamento, disponibilidade e vínculo com o
evento aceito. Uma consulta posterior não pode substituir silenciosamente esse candle.

Uma futura transição deve ser função explícita de estado anterior versionado,
evento auditado e parâmetros da estratégia. A especificação deverá definir ordenação
de eventos simultâneos, eventos já consumidos, indisponibilidade, lacunas, revisão,
idempotência, cancelamento e retomada. O resultado incluirá novo estado e evidência
da decisão. Reexecutar o mesmo prefixo deve produzir a mesma sequência de transições.
Nenhuma semântica de envio de ordens está autorizada por esta preparação.

## Persistência e restauração futuras

Será necessário vincular versão do contrato, estratégia/parâmetros, contexto
matemático, dataset/revisão, calendário, último evento/ordinal aceito e prova de
continuidade. Persistência atômica e proteção contra escrita parcial devem abranger
estado e consumo de eventos juntos. Hash isolado não prova derivação nem origem.
Restauração deverá rejeitar corrupção, revisão incompatível, duplicação, eventos
fora de ordem e referência probatória ausente. Replay operacional será uma obrigação
adicional ao replay matemático já existente, com orçamento próprio explicitado.

## Condições e fronteiras de capacidade

As fixtures qualificadas e os 28 casos integrados permitem propor desenvolvimento
offline com históricos limitados e runtimes explicitamente escolhidos. O primeiro
teste operacional deverá caber simultaneamente nas cotas matemáticas, de evidência
e na nova memória operacional a ser especificada. A G.4 não prova que a soma caiba.

Bloqueio de evidência/verificação/replay impede aceitar aquele resultado como entrada
operacional auditada. `unavailable` requer regra explícita antes de transição. Identidade
de eventos multitimeframe e armazenamento atômico de consumo são requisitos funcionais
da O12.7, não ganhos de escala opcionais.

Já a capacidade para 10.000/50.000/100.000 M5 densos sobre base M1, cache entre
candidatos, scheduler e paralelismo são necessidades de produção futuras; não são
pré-condições para iniciar testes offline pequenos, nem funcionalidades autorizadas
agora. Não interpretar esta proposta como homologação operacional ou de corretora.
