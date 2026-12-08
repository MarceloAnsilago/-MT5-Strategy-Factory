# Limita??es e fronteiras F.3

- Experimental offline Windows, um diret?rio por experimento, chamadas sequenciais por handle.
- Recupera??o demonstrada para interrup??o de processo, sem teste de perda f?sica de energia.
- G?nese n?o publicada n?o pode ser restaurada/adotada; diret?rio ? preservado para avalia??o.
- Prazo original de 120 s inclui desligamento. N?o h? retomada de experimentos ap?s esse prazo.
- Reserva integral 4M por chamada e por recupera??o pode esgotar or?amento com poucas quedas.
- Falhas de admiss?o sem acesso de escrita n?o podem publicar custo dur?vel no armazenamento.
- Read_only ? inspe??o estrutural; exige reabertura em escrita para opera??o/replay e d?bito dur?vel.
- ?ncora independente ? responsabilidade do chamador. Sem ela, rollback coordenado n?o ? detect?vel.
- N?o existe autentica??o externa, nem prote??o contra c?digo hostil no processo/administrador.
- Idempot?ncia ? do registro operacional local, n?o execu??o financeira exatamente uma vez em corretora.
- N?o h? garantia universal de auditabilidade, resid?ncia constante ou complexidade O(delta).
- Prefixo hist?rico 74 continua n?o auditado; resultados parciais E.6/F.1/F.2 n?o s?o reescritos.
- Quotas f?sicas/modeladas n?o representam byte a byte o OS/SQLite/controlador; exceder guarda bloqueia.
- N?o h? migra??o autom?tica, coleta de lixo, truncamento, scheduler, cache global ou funcionalidades financeiras novas.
