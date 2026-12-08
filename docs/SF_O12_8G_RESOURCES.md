# Recursos G — sem ampliação de cotas

Mantidos os contratos F.2.1/F.3: 64M operacionais, 520M de auditoria, 584M combinados;
4M por chamada; 1.024 registros lógicos e 1.024 reservas residentes; 200.000 entradas;
4 MiB combinados; 4.096 referências; JSON/codec individual 1 MiB; Tape/Fixture 128;
guardas físicas e prazo absoluto de 120 s incluindo desligamento. B standalone
preserva também seus limites próprios 256/2M/100.000/1 MiB, compartilhados no replay.

Operação, G derivação/publicação, abertura e reconstrução debitam execução. Auditoria
independente G, comparação de Report e auditoria progressiva F debitam auditoria.
Não há empréstimo entre livros. Reservas/tentativas/recuperações seguem F.3; contadores
não reiniciam. Falhas externas anteriores à admissão, sem acesso ao banco, conservam
a limitação F.3 de impossibilidade de publicar custo durável nesse armazenamento.

Para P posições, L pernas, D negócios, O ordens, C consumidos e X diagnósticos,
G reserva P+L+2D+O+C+X+8 registros: incluem política de roteamento por negócio.
Reservas residentes incluem duas versões desse conjunto, mais 3D+2O+2L+P slots
para índices/lookup de eventos, roteamento, consumo, ordens, posições e pernas.
Entradas usam a reserva de 64 por slot do medidor sucessor. Bytes acrescentam duas
representações canônicas e 64 por slot, além de engine, scratch e cache já cobrados.

Referências G incluem 12 por negócio, alocações, vínculos de pernas/ordens e posição.
As contagens são conservadoras e cumuladas com as reservas existentes, não substituem
motor/índice F.2.1. Nós físicos de versões anteriores continuam no high-water; dados
de negócios, revisões, relações e provas nunca são truncados. Todo volume de banco,
journal, envelopes e órfãos permanece contado. Identidades lógicas repetidas nos
snapshots não são novas posições; suas cópias físicas e buffers são cobrados.

Leitura de auditorias causais, hashes/identidades, projeção, relações, codec G,
read-back, persistência e reconstrução do bloqueio pelos resultados são medidos.
Fonte A e transições B usam os custos aprovados. G não retém motor financeiro vivo,
cache global ou arena histórica nova entre chamadas. Mapas transitórios e candidato
coexistentes recebem reserva; grafo Python medido não equivale a RSS.

[Medições](SF_O12_8G_MEASUREMENTS.json): uma operação pequena por modelo, retomada,
auditoria G e cursor F. Tempos incluem durabilidade FULL; não há comparação FULL/OFF,
promessa de ganho ou nova curva extensa. Os dez cenários também registram custos.
