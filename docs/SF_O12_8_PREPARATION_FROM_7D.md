# Preparação documental da O12.8 — sem implementação

Este documento registra requisitos futuros decorrentes da O12.7D. Não autoriza
início da O12.8, nem declara encerramento formal da O12.7.

| Interface futura | Requisito para avaliação humana |
| --- | --- |
| Intenção de ordem | Identidade estável vinculada a namespace, transição causal, política e revisão; não confundir receipt local com ordem enviada. |
| Mercado | Protocolo explícito de envio, resposta, timeouts e resultado incerto; parâmetros e limites financeiros exigem contrato próprio. |
| Pendente | Identidade, preço/tipo/validade e ciclo próprio, separado do estado do sinal. |
| Confirmação de execução | Eventos externos autenticados, identidade da corretora, fills parciais, repetidos e fora de ordem. |
| Cancelamento | Intenção, confirmação e corrida com execução; pedido não equivale a cancelamento efetivo. |
| Expiração | Relógio/calendário e autoridade; distinguir expiração local de confirmação externa. |
| Rejeição | Motivo explícito, rastreabilidade e política de nova tentativa sem duplicação indevida. |
| Reconciliação | Comparar intenções locais com ordens/execuções/posições efetivas após reinício ou resposta perdida. |
| Estado efetivo da corretora | Fonte e namespace separados do estado operacional local; discrepâncias exigem tratamento explícito. |

Uma transação SQLite não inclui a corretora: outbox/inbox ou mecanismo equivalente,
autenticação, ancoragem externa e política de reconciliação devem ser estudados e
homologados antes de qualquer execução. Não há promessa de exactly-once financeiro.
Estados/identificadores desses mecanismos não são implementados pela D.

Avaliar também, sob autorização futura: transições encadeadas com cotas cumulativas
e sem consumo duplicado, checkpoints semânticos verificáveis para restauração longa,
retenção de fontes e migrações de contrato. O limite vigente continua uma transição
por decisão; não foi ampliado nesta entrega.
