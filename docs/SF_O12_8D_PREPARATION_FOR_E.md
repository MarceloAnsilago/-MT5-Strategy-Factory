# Preparação documental O12.8E — não iniciada

A D fornece Admission/Evaluation, identidade de ordem, Activation, fase Limit,
observação/cursor, ponte B e resultados auditáveis em memória. Seus limites de
capacidade precisam de avaliação humana antes de consolidar O12.8.

Interface futura deve receber comando identificado, alvo/revisão, instante de
ocorrência/disponibilidade, sequência/domínio, motivo, provas e política versionada.
Preservar solicitação, aceite e confirmação como fatos distintos, não alteração
imediata do estado por comando do usuário.

| Contrato futuro | Informação necessária |
| --- | --- |
| GTC | Cancelamento explícito, sem assumir duração externa infinita |
| Sessão | Calendário/fuso/revisão, sessões e disponibilidade verificáveis |
| Até horário | Timestamp exato, ordenação e relógio declarado |
| Quantidade de candles | Timeframe/calendário e contagem de candles elegíveis |
| Expiração | Evidência temporal, quantidade restante e transição B correspondente |
| Cancelamento solicitado/confirmado | IDs próprios, desconhecido e corrida com fill |
| Alteração de preço/quantidade | Revisões, admissão, invariantes e causalidade |
| Cancelar/substituir | Ordem anterior/nova e ausência de duplicação indevida |
| Corridas ativação/cancelamento/fill | Sequência verificável ou bloqueio explícito |
| Identidades | Preservar ordem, fase Limit, ativações e consumos anteriores |

Nenhuma dessas funcionalidades foi implementada. D rejeita session/until/candles.
Cancelamento IOC é somente disposição sintética imediata de remanescente de uma
tentativa, não o mecanismo geral da E. Persistência/retomada de ordens pertence à F.
Não iniciar E automaticamente; nova autorização humana é obrigatória.
