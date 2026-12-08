# sf-account-reconciliation-1 — reconciliação experimental

08/12/2026, base `73200f4`, branch `sf-o12-offline`. Opt-in explícito, Windows,
offline, BALANCED e EXPERIMENTAL. Implementação isolada em
`account_reconciliation_v1.py` e `reconciled_session_v1.py`. Nenhum runtime
histórico é modificado. [Autorização integral](SF_O12_8G_AUTHORIZATION.md).

B é a única autoridade de ordens e negócios. G não cria eventos, fills, preços,
aceites, cancelamentos ou correções. Sua autoridade limita-se à representação
derivada de posições e à comparação com informes. Fatos financeiros confirmados
continuam nos Steps, resultados e auditorias B, conservados pela F.3.

## Identidades e relacionamentos

| Entidade | Identidade e vínculo |
|---|---|
| Conta experimental | Hash de versão G, nome, modelo, política e revisão Account |
| Modelo | `netting` ou `hedging`, escolhido explicitamente na Account |
| Experimento | Namespace G1 com rótulo, conta, modelo e revisão; até 128 caracteres codificados |
| Instrumento | Símbolo e identidade completa dos metadados aprovados A |
| Estratégia | Consumer.strategy e Consumer.instance originais da intenção |
| Intenção | Identidade A original; relações sempre dentro da conta |
| Ordem | `(conta, local_order B)`; não é negócio nem posição |
| Negócio | `(conta, source B, fill_id B)` com intenção, ordem, quantidade, preço e evidência |
| Posição netting | Hash de conta, instrumento e metadados, slot único do instrumento |
| Posição hedging | Referência explícita dentro da conta; helper position_id vincula rótulo e metadados |
| Perna lógica | Hash de conta, metadados, posição e rótulo explícito; preserva estratégia/instância |
| Revisão | Account.revision, Position.revision por negócio e revisão transacional F.3 |
| Evento de reconciliação | Solicitação F.3 identificada e vinculada ao informe, estado e resultado |

Uma posição fechada permanece na evidência com quantidade zero e preço médio
ausente. Negócios retêm quantidades fechadas/abertas, alocações, evento, ocorrência,
sequência B e ordinal de reconciliação. A evidência original conserva disponibilidade
e entrega. Fechamentos referenciam as pernas afetadas, sem apagar ordens de entrada.

## Entradas e API

`replay_book` reconstrói a fonte A e executa as entregas declaradas por B,
comparando resultados completos sem custo. Retorna projeção/diagnóstico de
verificação, sem publicar um experimento ou substituir a API persistente.

`Session.create(source, directory, experiment=..., account=Account(...),
profile=BALANCED, resources=EXPERIMENTAL, opt_in=True, market=...)` cria novo
diretório. `open` exige os mesmos vínculos. `apply` exige request_id,
expected_checkpoint e tuple explícito de Routes para todos os novos fills.
Cada Route vincula conta, intenção e negócio à posição/perna e às quantidades
de fechamento. O pedido transacional inclui essas instruções no digest.

`projection` expõe DTO imutável. `reconcile(Report, request_id=...)` produz
Diagnostic tipado e persiste o resultado na mesma infraestrutura F.3.
`reconciliation_required` distingue fatos locais confirmados de reconciliação
inconclusiva. `audit_reconciliation` reexecuta a fonte financeira e deriva G
independentemente. A auditoria progressiva F continua disponível e retomável.

## Diagnósticos e fronteira de confiança

Relatos duplicados, ausentes, desconhecidos, divergentes ou excessivos não são
adotados. Report exige Decimal, referências explícitas e preço racional tipado.
Cada negócio informado inclui intenção/ordem, instrumento/metadados, lado,
quantidade/unidade, preço e posição; igualdade de fill_id não encobre conteúdo divergente.
Diagnósticos distinguem conta, negócios, posições, pernas e quantidades de ordens;
erros de admissão G carregam Diagnostic. Não há reparação silenciosa.

Divergência de informe persiste como resultado inconclusivo e bloqueia novas
publicações financeiras nesse experimento. Um informe posterior coincidente não
apaga a divergência. Duplicata já confirmada pode ser resolvida sem novo efeito.
Leituras e auditorias continuam possíveis. Resolução externa/futuro levantamento
do bloqueio exige contrato próprio; não foi inventado mecanismo de corretora.

Quarentena B, correções bloqueadas e submission desconhecida preservam os fills
confirmados e exigem reconciliação. Eventos que B não admitiu não viram negócios G.
O replay usa a ordem original de entregas B ou a sequência de eventos publicada
pelo produtor C/D/E em cada Step. Não ordena timestamps/IDs para escolher resultado
favorável. Essa ordem declarada offline não certifica cronologia de corretora.

Read_only oferece somente inspeção estrutural do estado persistido; não promove
verificação financeira, não publica custos e não autoriza apply/reconciliação/auditoria.
Código hostil que invoque helpers privados ou altere armazenamento está fora da API.

Contratos complementares: [netting](SF_O12_8G_NETTING.md),
[hedging](SF_O12_8G_HEDGING.md), [atribuição](SF_O12_8G_ATTRIBUTION.md),
[persistência](SF_O12_8G_PERSISTENCE.md), [recursos](SF_O12_8G_RESOURCES.md).
