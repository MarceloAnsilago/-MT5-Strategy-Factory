# F.3 — preparação exclusivamente documental

A sucessora não inicia F.3/G/H/O12.9. Permanecem pendentes transação durável de
estado/head/livros/crédito, interrupção abrupta, solicitações incertas, âncora
externa, rollback, órfãos e continuidade após reinicialização sem duplicar efeitos.

Interfaces a considerar numa autorização futura: recursos fechados e ligados ao
namespace; Anchor com execução/auditoria/combinado; RecordHead e high-water lógico;
índice imutável por blocos e deltas físicos; CP com crédito e piso de registros;
alvo de auditoria emitido localmente; cursor verificável e recibo final físico.
Os livros e a autoridade do Store continuam voláteis. Um recibo não restaura sessão.

Uma transação futura precisará publicar esses componentes como uma unidade
durável, resolver resultado incerto e impedir adoção de órfãos ou repetição de
efeitos. Fsync de envelopes não é essa transação. Arquivos lidos por open em
read_only não autorizam publicação nem reabertura operacional.

O crédito (N+2)×4M é condicional; não prova que toda extensão termine dentro de
4M, memória ou prazo. Garantia mais ampla exige prova adicional ou auditoria
prospectiva antes de publicar. Nenhuma dessas arquiteturas foi iniciada como
correção automática após a curva. Nova etapa depende de avaliação humana.
