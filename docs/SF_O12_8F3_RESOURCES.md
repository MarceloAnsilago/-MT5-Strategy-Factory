# Recursos e custos dur?veis

Mantidos: opera??o cumulativa 64M; auditoria cumulativa 520M; combinado 584M; chamada 4M;
1.024 registros l?gicos; 1.024 reservas residentes; 200.000 entradas; 4 MiB combinados;
4.096 refer?ncias; fonte/codec JSON individual 1 MiB; Tape/Fixture 128; guardas de RAM,
compromisso privado e rel?gio originais. Recursos EXPERIMENTAL F.2.1 n?o s?o alterados.

A chamada completa compartilha 4M: leitura/codec do snapshot, varredura de integridade,
resolu??o de requests, engine, novas provas, codec do resultado e publica??o. Medidores
internos recebem o saldo completo menos custos j? incorridos. H? reten??o conservadora
de 250k de trabalho para publica??o antes de executar engine. N?o cria saldo adicional.
Cada admiss?o exige saldo para reservar 4M, mesmo quando seu custo efetivo seria menor;
essa restri??o conservadora pode bloquear antes do teto nominal. Nenhuma auditoria financia
opera??o. Cr?dito de auditoria desconta tamb?m seus custos persistentes.

Custos confirmados: contadores F.2.1 mais op_extra/audit_extra SQL, com totais redundantes
conferidos. Cada sucesso liquida a reserva pelo trabalho medido. Custos reservados: registro
pending dur?vel, ligado ao livro e token. Falha/rejei??o ap?s reserva conserva-a e invalida
handle. Na pr?xima recupera??o consome integralmente 4M, sem estimar custo menor.
Trabalho n?o observ?vel ap?s morte do processo n?o ? apresentado como medi??o exata: a
reserva ? debitada conservadoramente; n?o se afirma medir CPU/instru??es f?sicas perdidas.
A sem?ntica hist?rica da primeira cobran?a que detecta excesso continua sendo um limite
de admiss?o; n?o publica candidato excedente. N?o h? novo or?amento por restart ou cursor.

Candidatos rejeitados por falta de acesso, identidade inv?lida antes da reserva, escritor
concorrente ou armazenamento/esquema ileg?vel n?o podem gravar contadores nesse recurso.
S?o falhas de admiss?o externa, sem efeitos operacionais; n?o se alega d?bito dur?vel nesses
casos. Tentativas admitidas, rejei??es sem?nticas/head e falhas de recupera??o s?o debitadas.
Read_only tem inspe??o estrutural e custo local, sem autoridade para alterar o livro dur?vel.

Volume soma banco, rollback journal existente, lockfile, todos os envelopes e ?rf?os.
Cache SQL de 64 KiB e controle/codec recebem 128 KiB de reserva residente conservadora,
al?m dos buffers do snapshot; SQL/request metadata acrescentam registros e refer?ncias.
Varredura f?sica/integridade e tr?fego de snapshot/resultados usam coeficiente I/O F.2.1.
Snapshot atual/anterior, scratch e metadados coexistentes entram nas verifica??es. Dados
internos OS/controlador n?o s?o medidos byte a byte. Grafo Python alcan??vel n?o ? RSS.

SF_O12_8F3_MEASUREMENTS.json cont?m fixture de tr?s opera??es: publica??o inclui engine,
fsync e commits FULL; custo de retomada, livros, volume, resid?ncia e invent?rio SHA-256.
EQUIVALENCE.json traz dez sequ?ncias pequenas. CRASHES.json mede retomada ap?s queda.
N?o foi feita curva 128, benchmark de velocidade controlado ou compara??o FULL/OFF; portanto
n?o se atribui um ganho ou percentual causal ? durabilidade. Seu custo observado est? inclu?do.
