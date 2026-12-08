# Preparação da O12.8F — somente documental após E.6 parcial

A E.6 reduziu residência entre chamadas por arquivo físico e índices verificáveis,
mas mantém reconstrução integral e encontrou gargalo de trabalho. A avaliação humana
precisa decidir a próxima intervenção antes de autorizar F. F–H/O12.9 não iniciadas.

Interfaces que uma futura autorização deverá delimitar:

- Transação conjunta de estado operacional, head de evidências e livro cumulativo,
  incluindo trabalho de tentativas falhas e solicitações de resultado incerto.
- Recuperação de ordens, propostas de revisão e revisões confirmadas, policies,
  pedidos request/attempt, cancelamentos, ativações, fills, pools e substituições.
- Prefixo imutável e índice autenticado com verificação incremental própria,
  confrontada com auditoria/replay integral, sem confiança em hash fornecido isolado.
- Checkpoint operacional semântico, com fonte/perfil/calendário/revisão fixos e
  detecção de duplicação de efeitos ao retomar, sem reiniciar budgets.
- Âncora externa confiável, domínio de origem e proteção contra rollback;
  durabilidade/recuperação sob interrupção, antes/depois da publicação.

Os arquivos E.6 podem ser auditados com uma âncora explícita, mas sua API read-only
não é Session restaurada. Não se pode transformar audit_archive em continuação
operacional: os contadores e a decisão de publicação autoritativos estão em RAM.
Órfãos e selos preparados após falha exigem protocolo/decisão própria; nenhum é
adotado automaticamente. Persistência O12.7D fornece fundamentos, não migração pronta.

Tape/Fixture, codecs, referências e fontes matemáticas mantêm seus limites. Avaliar
segmentação lógica de Tape/Fixture e validadores de continuidade exige contrato
novo e testes de fronteira; a E.6 apenas particiona bytes físicos. Não ampliar
perfis, introduzir CAS, scheduler/cache global, posições, risco ou PnL por consequência.
