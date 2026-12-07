# sf-order-controls-1 — contrato funcional parcial, não homologado

07/12/2026. Base `0bec84d`. `strategy_factory/order_controls_v1.py` contém
`Model(source,opt_in=True)`, derivado de `sf-operational-evidence-1`, sobre D.1.
Não substitui automaticamente versões aprovadas. Todos os runtimes anteriores
ficam intactos. Implementação interrompida no gate de capacidade; não é contrato
de validade, alterações ou substituição completas. Rollback: não usar este módulo.

## Comandos e confiança

Command fixa versão, key, alvos únicos (1–4), kind, ocorrência, disponibilidade,
sequência/domínio causal, identidades B anteriores esperadas, motivo e 1–16
referências probatórias sintéticas explícitas. As referências são declarações
de fixture vinculadas ao comando, não autenticação de corretora ou do mercado.
O comando inteiro e os resultados entram no registro/segmento E.1 e no selo.
Não se confia em um hash isolado como prova de fonte externa.

Vocabulário parcial: propose_cancel, cancel_started, cancel_confirmed,
cancel_rejected, unknown e expired. Intenção identificada, solicitação e início
não cancelam a ordem. Somente confirmação B pode encerrar o remanescente. O evento
expired é uma declaração sintética explícita B, sem produtor de validade nem
verificação de calendário; não satisfaz critérios funcionais de expiração E.
Não há suporte de ordens externas/reais neste contrato.

Solicitação de cancelamento cria request/attempt determinísticos próprios do
comando e da ordem. Início, rejeição, confirmação e unknown exigem o par anterior
resolvível. Nova solicitação após rejeição tem novos IDs. Quantidade de confirmação
é obtida do estado B anterior verificado e comprovada no manifesto sintético.
Essa é uma política de produtor de teste, não inferência de confirmação externa.

B.apply e suas invariantes são as únicas transições financeiras. Comandos não
editam executed, remaining, cancelled, expired, fills ou preço médio diretamente.
Unknown preserva execução e marca reconciliação B; monitor local fica suspenso.
Terminal é rejeitado explicitamente neste produtor, sem apagar fills ou fingir
reconciliação de fatos externos tardios. IOC histórico continua mecanismo distinto.

## Causalidade e identidade

Ocorrência ≤ disponibilidade explícitas; não há relógio de parede. Entregas não
recuam e o prefixo de cotações previamente admitido precisa coincidir integralmente.
Comandos simultâneos e comando versus observação exigem sequência crescente no
mesmo domínio verificável. Sem ordem suficiente, bloqueio sem preferência financeira.
As sequências financeiras locais B continuam contíguas por ordem.

Cada alvo é vinculado ao hash integral do State B anterior. Guarda obsoleta ou
estrangeira é rejeitada. Isso é controle de concorrência parcial, **não** implementação
de revisão de preço/quantidade da ordem. Mesmo comando+prefixo retorna idempotent
sem alterar head; mesmo key com conteúdo divergente é rejeitado. Não há garantia
de idempotência após reinício ou isolamento por cache global.

## Publicação, limites e replay

Preparação privada estende os manifestos D.1, aplica eventos B apenas no candidato,
reserva estados/resultados/provas e publica por D._commit. Todos os materiais e
selos E.1 são verificados antes da troca conjunta head/selo. Terminais e unknown
suspendem o monitor por seu marcador operacional, sem nova máquina financeira.
Falha de integridade, causalidade ou capacidade preserva o head anterior inteiro.

Preservadas cotas de 256 registros combinados, 100.000 entradas, 1.048.576 bytes,
2.000.000 unidades de trabalho e 4.096 referências. Sem alteração de coeficientes,
desconto de evidências, persistência, CAS, cache global ou otimização adicional.
Fonte única, residentes antigos/candidatos, fixtures, deltas, auditorias, referências
e scratch seguem E.1/D.1. A margem de bytes da E.1 não altera reserva de registros.

Replay reconstrói A, admissão, observações e comandos na ordem original; criação e
operações compartilham teto cumulativo de trabalho. Resultados completos sem custo
são comparados. Prefixo admitido do caso bloqueado tem replay verificado. O bloqueio
é reconstruído deterministicamente em dois ensaios; replay que bloqueia retorna
verified=false, não é promovido a replay funcional E completo.

## Escopo ainda pendente

Não há política completa de validade GTC/sessão/timestamp/candles, expiração
automática, preço/quantidade/revisões, cancelamento-substituição ou integração
matemática/memória completa E. As 40 condições são classificadas na matriz,
sem promover a aprovação dos testes parciais a aprovação integral da E.
F–H/O12.9 continuam não iniciadas.
