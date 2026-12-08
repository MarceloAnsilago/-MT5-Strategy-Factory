# Orçamentos independentes, finitos e não transferíveis

O teto operacional permanece **64 milhões**; cada chamada continua limitada
a **4 milhões** e ao saldo disponível. A auditoria/verificação recebe livro
próprio de **520 milhões**, e o combinado é limitado a **584 milhões**.
São valores fechados de `sf-operational-audit-resources-2`, escolhidos explicitamente
pelo chamador. Não são alteração do perfil balanceado histórico.

## Fundamentação do teto de auditoria

O contrato estrutural admite no máximo 128 extensões. Um replay progressivo bem
sucedido desse alvo usa 128 avanços, uma gênese e uma consulta diagnóstica final:
130 chamadas. Cada chamada bem sucedida deve custar no máximo 4 milhões.
Assim, (128+2) × 4M = **520M** é um limite conservador derivado da cardinalidade
e do teto individual, sem estimar custo médio ou exigir ganho de desempenho.
O combinado explícito é 64M+520M. Não se oferece auditoria ilimitada.

O teto inclui também consultas extras, falhas e tentativas. Ele não financia
replays ilimitados, nem garante que qualquer chamada possa concluir dentro de
4M, 4 MiB, 200.000 entradas, referências ou relógios físicos. Essa distinção
impede confundir crédito numérico com garantia universal de viabilidade.

## Separação executável

- Execução: criação, operações, retomadas e falhas operacionais debitam somente
  `Store.work`, com limite de 64M.
- Auditoria/verificação: gênese, avanço independente, consultas, validações e
  recibos debitam `Store.verification_work`, com limite de 520M.
- `Store.audit_work` discrimina o subconjunto de replay semântico; consultas
  diagnósticas estão no livro de auditoria/verificação, sem desaparecer.
- `cumulative_work` é sempre execução + auditoria/verificação; Anchor expõe os três.
- Cada medidor recebe min(4M, saldo do livro, saldo combinado). Não há empréstimo
  entre livros. Metadados/índices/arquivos continuam sujeitos aos mesmos tetos
  estruturais compartilhados, mesmo que sobre trabalho no outro livro.

Helpers verificam a identidade e a finalidade do medidor ativo. Store.put e
publicação de CP exigem execução; recibo/cursor exigem auditoria. Archive também
recusa uso da finalidade errada para cada kind. Auditoria utiliza somente motores
transitórios independentes e nunca troca o checkpoint operacional.

Retomada, mudança de alvo e avanço de cursor mantêm o mesmo Store e contadores.
Setters públicos de trabalho e relógio de auditoria são recusados. Só a admissão
validada de outro alvo inicia seu relógio; não renova trabalho. Falhas conservam
head/cursor e registram a primeira cobrança excedente, sem publicar candidato.

## Distinção histórica

A F.2 antiga terminou em 64.000.005 combinadas, com 12 extensões pendentes. Esse
resultado permanece. O orçamento separado só existe no experimento sucessor,
cujo namespace inclui o novo contrato e cujos certificados o declaram. Não há
conversão, reabertura ou complemento retroativo da auditoria F.2.
