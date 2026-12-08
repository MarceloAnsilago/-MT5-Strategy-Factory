# sf-progressive-operational-audit-1 — auditoria integral progressiva

`begin_audit()` valida fonte e gênese independentemente, emitindo Cursor local.
`advance_audit(cursor)` verifica exatamente a próxima extensão operacional.
`audit_view(cursor)` retorna diagnóstico, estados/pools e pending; não fornece
sessão operacional restaurada. `audit()` integral implícito é recusado: o chamador
deve explicitar os avanços e observar seus custos. Há um alvo de auditoria por
Store nesta versão; retomada local preserva o cursor, relógio e livros existentes.

Cursor canônico liga versão, escopo, perfil, checkpoint-alvo exato, raiz inicial,
raiz corrente, lista ordenada dos segmentos verificados, hash do Core semântico
reconstruído, fronteira causal, índice de identidades consumidas, trabalho
acumulado e complete. Estado e identidades são resolvíveis pelos segmentos
referenciados; nenhum Model/Book é conservado como cursor. A lista de referências
não elimina a cobrança dos nós históricos nem substitui material por hashes.

O emissor local conserva somente o cursor corrente validado. Origem desconhecida,
alteração de campos, redução de contadores, cursor antigo, segmento omitido,
duplicado ou fora de ordem e alvo alterado são recusados. Nova operação que mude
o checkpoint torna o alvo anterior obsoleto; o laboratório deve terminar ou
abandonar explicitamente sua avaliação, sem migração automática do cursor.

Cada avanço materializa o estado já reconstruído/verificado do prefixo anterior,
reconfere seus vínculos e executa o comando seguinte pelo produtor aprovado B.
Compara resultado completo sem custo, Core, estado, pools, IDs e fronteira com
o segmento arquivado. Não confia no Core novo para pular sua execução. A nova
verificação é independente da execução operacional original e do verificador
incremental F.1. Não há transições financeiras implementadas pelo auditor.

Fonte/datasets, todos os Steps publicados e cadeias/índices dos certificados são
resolvidos/verificados durante a progressão. Complete só é publicado após a última
extensão, raiz terminal e índice consumido coincidirem com o checkpoint-alvo.
Enquanto houver pending > 0, verified é falso. Não se afirma conclusão se algum
avanço bloquear. Cursor anterior permanece válido após falha de candidato,
enquanto trabalho tentado continua no livro autoritativo.

Avanços são as extensões semânticas originais, não pedaços arbitrários de um
comando grande. Cada avanço recebe min(4M, saldo global), cobrando fonte,
materialização, leitura de prefixo, replay novo e cursor. Total de auditoria,
operações e falhas continua sujeito a 64M. Isso não autoriza fragmentar um
experimento ou reiniciar livros. O custo total continua crescente, com leitura
e validações repetidas; não se alega O(delta).

O cursor é volátil e emitido sob confiança local. Âncora externa, transação de
cursor/head/livros, reabertura após queda, interrupção abrupta e tratamento durável
de solicitações/órfãos são F.3, não implementadas.
