# F.2 — preparação exclusivamente documental

A F.1 encerra para avaliação humana como entrega parcial. Nenhum código F.2/F.3,
G/H/O12.9 foi iniciado. A E.6 histórica continua admitindo 34 e bloqueando a 35.

Uma futura autorização F.2 deverá decidir como ligar referências Step/Core e
certificados semânticos ao arquivo físico E.6 e seus índices segmentados, sem
conservar toda a arena em RAM. Não basta trocar a função de leitura: a validade do
certificado, completude, fonte, orçamento, cadeia anterior e nova extensão devem
continuar verificáveis. Deve tratar a pressão de registros e a auditoria integral
limitada observadas na F.1 antes de alegar continuidade física recuperada.

Interfaces disponíveis: descritor Checkpoint canônico, Step.previous, Store.raw /
decode / chain, index_root, certificado local emitido, Anchor explícita com livros
monotônicos, candidato privado e publicação após verificação. Não constituem API
estável de armazenamento nem infraestrutura autenticada definitiva.

Para F.3 permanecem pendentes transação durável de estado/head/contadores,
interrupção abrupta, âncora externa, rollback coordenado, solicitações incertas e
tratamento de órfãos. audit retorna diagnóstico e nunca sessão restaurada.
Qualquer continuidade exige nova autorização humana; não se recomenda ampliar
cotas, descontar histórico ou fragmentar experimentos para atravessar o bloqueio.
