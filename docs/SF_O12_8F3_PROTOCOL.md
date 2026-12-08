# Protocolo transacional

1. Adquirir trava de arquivo Windows n?o bloqueante. Conferir arquivo/esquema/vers?o,
experimento e perfil. BEGIN IMMEDIATE; reservar duravelmente 4M no livro apropriado;
COMMIT da reserva. Nenhum segundo escritor pode aproveitar esse intervalo.
2. BEGIN IMMEDIATE; decodificar estado comprometido e verificar livros/ra?zes/refer?ncias.
Exigir revis?o do handle corrente. Vincular request_id a vers?o, experimento, tipo,
conte?do completo e CP anterior. Para repeti??o, conferir v?nculo e devolver resultado
retido; para solicita??o nova, exigir expected_checkpoint corrente.
3. Executar F.2.1 em candidato privado. Preparar chunks com flush/fsync; selar manifesto,
renomear diret?rio imut?vel e conferir read-back. Manifesto conserva o formato sem?ntico
F.2, acrescentando nonce de transa??o: tentativas distintas n?o colidem nem adotam ?rf?os.
4. Codificar snapshot/resultado, conferir limites completos, gravar authority e requests
na MESMA transa??o; raiz dos requests integra o snapshot. Remover reserva e COMMIT.
S? depois responder. authority ? a ?nica publica??o l?gica; arquivo selado sozinho n?o ?.
5. Exce??o ou commit incerto invalida handle. Nunca continuar a partir do candidato privado.
Reabrir recupera o journal SQLite, conserva o ?ltimo conjunto publicado e cobra a reserva.

Reservas s?o outra transa??o intencional: sua sobreviv?ncia n?o publica efeitos financeiros.
Envelopes preparados/selados pertencem ? publica??o somente se referidos pelo snapshot
comprometido. Uma queda ap?s seal e antes de commit deixa ?rf?os retidos. N?o h? expurgo.

O fsync de cada chunk n?o equivale ? atomicidade do conjunto. A atomicidade l?gica vem
do commit SQLite de todos os v?nculos; DELETE/FULL ? a configura??o de durabilidade.
A garantia demonstrada ? interrup??o de processo no Windows local. N?o foi testado corte
de energia, controlador, filesystem que desobede?a flush, defeito de disco ou rede.
