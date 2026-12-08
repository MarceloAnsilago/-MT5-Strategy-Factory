# sf-operational-audit-resources-2 — contrato sucessor experimental

Base `37b1e3a`, 08/12/2026. Implementações novas:
`strategy_factory/regularized_resources_v1.py` e
`strategy_factory/regularized_checkpoint_v1.py`. Seleção explícita simultânea de
`profile=BALANCED`, `resources=EXPERIMENTAL` e `opt_in=True`. Contratos históricos,
inclusive perfil balanceado e perfil histórico originais, ficam intactos.

## Unidades independentes

| Dimensão sucessora | Teto | Definição |
|---|---:|---|
| Registros lógicos acumulados | 1.024 | Piso do motor publicado/candidato, todas as identidades de índice, nós/certificados/recibos/órfãos e cursor lógico atual |
| Registros/reservas simultâneas residentes | 1.024 | Motor materializado, linhas únicas de índice e deltas coexistentes, slots de blocos/heap, metadados e cursores atual/candidato |
| Entradas modeladas | 200.000 | Reservas por registro/slot, buffers/codec e custos aprovados de A/B/E |
| Bytes combinados | 4 MiB | Todo arquivo físico mais metadados, materialização, estado anterior/candidato, índices e scratch |
| Referências | 4.096 | Referências financeiras, físicas, de índice, blocos, metadados e cursor |
| Trabalho individual | 4.000.000 | Cada operação ou avanço de auditoria, limitado também ao saldo de seu livro e ao combinado |
| Trabalho operacional cumulativo | 64.000.000 | Criação, operações, retomadas e tentativas operacionais |
| Trabalho de auditoria/verificação cumulativo | 520.000.000 | Replay independente, leituras diagnósticas, controles e tentativas de auditoria |
| Trabalho combinado cumulativo | 584.000.000 | Soma conservadora dos dois livros; nenhum terceiro saldo |

Esta é uma **alteração contratual autorizada**, não reinterpretação do experimento
F.2. A unidade lógica deixa de somar cinco materializações do mesmo índice como
cinco identidades acumuladas. As materializações continuam em dimensão residente,
com representação efetivamente alterada e reservas demonstradas no
[estudo de índices](SF_O12_8F21_INDEX_RESERVATIONS.md).

## Acúmulo e residência

O piso do motor é vinculado ao checkpoint por RecordHead imutável e âncora local.
Auditar um prefixo antigo não reduz esse piso ou o número lógico global de IDs.
Nós e certificados arquivados, recibos de auditoria e órfãos continuam contados,
mesmo quando seus payloads saem da RAM. O histórico tem high-water monotônico.
Bytes de todos os arquivos permanecem no teto combinado, sem desconto por hash.

Uma identidade de índice é um registro lógico; suas cópias/referências e buffers
são reservas residentes, entradas, bytes e referências. Metadados residentes
incluem as referências de nós/certificados/recibos e 16 posições de controle
para wrappers, admissão, recursos, checkpoints/âncoras e referências candidatas.
Os cursores atual/candidato recebem reserva própria; suas referências custam
64 entradas cada, além dos vínculos contabilizados.

Index usa uma sequência de blocos imutáveis ordenados. A base do candidato é
compartilhada por identidade de objeto, não por igualdade de hash. Reservam-se
uma representação completa I, três deltas D, duas linhas de serialização e
3K+2 slots para os vetores de blocos atual/candidato e heap de merge. K é o número
de blocos, não I. Entradas usam 64 por slot; bytes incluem a representação canônica
I, três deltas e 64 por slot de blocos. Nada disso elimina os IDs arquivados.

Custos financeiros, normalizações, fonte matemática e coeficientes históricos
de tráfego continuam os aprovados. Leitura/escrita/hash usam
256+ceil(bytes/16); buffers e entradas preservam suas reservas. Fonte/codec JSON
individual 1 MiB, Tape/Fixture 128, referências, RAM disponível ≥512 MiB,
compromisso privado ≤256 MiB e relógios de sequência de 120 s continuam independentes.
Há relógio operacional original e relógio próprio por alvo de auditoria; não
se renova trabalho ao trocar cursor ou retomar o mesmo Store.

## Confiança e publicação

Namespace liga versão da fachada, admissão completa e contrato de recursos.
Certificado físico liga também os recursos, piso lógico e crédito de auditoria.
Não há aceitação de hash isolado como autoridade nem migração automática de F.2.
Novo diretório e Store vivo local são obrigatórios; não há restauração após queda.

CP.work e verification_work são pisos de emissão; livros vivos incluem escrita,
leituras e falhas posteriores. Anchor expõe execução, auditoria e combinado.
Helpers operacionais exigem o medidor ativo operacional; publicação de cursor
exige o medidor ativo de auditoria. Auditoria não publica head financeiro.
Falhas preservam o head/cursor anterior e debitam trabalho e órfãos. A primeira
cobrança excedente é registrada sem publicação, conforme a semântica histórica.

Atomicidade é local sequencial. Não há transação durável, cache global, scheduler,
recuperação abrupta ou defesa contra adulteração coordenada/rollback sem âncora
externa confiável. [Orçamentos](SF_O12_8F21_BUDGETS.md) e
[limites de auditabilidade](SF_O12_8F21_AUDITABILITY.md) são partes do contrato.
