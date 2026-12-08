# Contrato de recupera??o

open em escrita obt?m exclus?o antes de recuperar SQLite. Reserva pendente anterior
? convertida integralmente em consumo do mesmo livro; nova reserva operacional de 4M
? comprometida ANTES de decodificar/restaurar. Nova queda na recupera??o mant?m essa
nova reserva. A publica??o bem-sucedida substitui reserva por custo modelado efetivo.

Restaura??o exige digest e esquema tipado do snapshot, v?nculo dos resultados e sua
raiz, totais iguais a contadores internos mais custos persistentes, perfil/recursos,
certificados f?sicos, cadeia de Steps, fonte revalidada por A, identidade da admiss?o,
?ndice por deltas e Core/fronteira. S? ent?o entrega handle operacional. N?o reexecuta
todo o prefixo financeiro para operar; a confian?a local persistida ? a sucessora F.2.1.
Replay financeiro independente continua separado, progressivo e explicitamente solicitado.

Matriz real: antes da prepara??o; durante escrita parcial com flush/fsync; ap?s seal;
antes de commit; depois de preparar snapshot SQLite; ap?s commit; antes da resposta;
durante recupera??o. Os subprocessos usam os._exit(93), sem finally ou close SQLite.
Outro subprocesso mant?m transa??o aberta para o teste de exclus?o concorrente.
Esses testes n?o simulam perda f?sica de energia.

Uma cria??o interrompida antes de publicar g?nese n?o ? experimento recuper?vel: abertura
recusa aus?ncia de authority, preserva arquivos e exige avalia??o do diret?rio. N?o h?
inicializa??o/default ou ado??o autom?tica. Banco/evid?ncia ausente ou corrupto falha fechado.

Rel?gio original de 120 segundos ? preservado por ?poca civil persistida e convertido para
perf_counter na reabertura. O tempo desligado tamb?m conta. N?o h? autoriza??o para renovar
esse prazo: retomada ap?s vencimento bloqueia. Depende de rel?gio local confi?vel; altera??o
coordenada de tempo/armazenamento n?o recebe garantia. N?o h? retomada longa homologada.
