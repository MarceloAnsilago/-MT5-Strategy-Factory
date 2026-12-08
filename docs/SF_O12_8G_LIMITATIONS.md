# Limitações preservadas e novas fronteiras explícitas

- Experimental offline Windows, opt-in, fontes e contas explicitamente vinculadas.
- B continua única autoridade de ordens/negócios. G não é corretora ou runtime MT5.
- Fonte financeira aprovada é restrita a PETR4; VALE3 é recusada pelo runtime de
  origem antes da admissão. IDs separam instrumentos, mas não homologam multiativo.
- Um Consumer/fonte A por experimento. Não há agregação de estratégias/fontes ou
  portfólio; o contrato de pernas preserva a atribuição disponível nesse escopo.
- Roteamento explícito por fill é obrigatório no laboratório; não há scheduler,
  previsão de IDs reais, FIFO/LIFO silencioso ou decisão automática de saída.
- Ordem causal é a declarada por B/produtor offline; não autentica cronologia de venue.
- Divergência persistida exige reconciliação e bloqueia novas publicações. Não há
  protocolo de resolução externa ou levantamento automático desse bloqueio.
- Close By, reabertura silenciosa de hedge encerrado e seleção implícita são recusados.
- Médias são racionais exatas, sem arredondamento para tick ou promessa de preço MT5.
- Exposição é quantidade na unidade instrumental, não notional, risco, margem ou PnL.
- Prazo absoluto original de 120 s inclui desligamento; reserva F.3 de 4M por chamada
  pode bloquear antes do saldo nominal. Nenhuma cota ou relógio foi renovado.
- G audit é replay integral limitado para fixtures pequenas; F audit continua
  progressiva. Não há garantia universal de auditabilidade nem novo benchmark longo.
- Prefixo histórico 74 continua não auditado; resultados E.6/F.1/F.2 não são reescritos.
- Sem âncora independente não há proteção contra rollback/adulteração coordenada.
- Quedas demonstram interrupção de processo; perda de energia não foi testada.
- Read_only é inspeção estrutural e não pode publicar custos ou operar o experimento.
- Sem PnL, margem, patrimônio, risco completo, trailing, break-even ou proteção dinâmica.
- H e O12.9 não iniciadas. Não houve MT5/Rico, compilação MQL5 ou backtest nativo.
