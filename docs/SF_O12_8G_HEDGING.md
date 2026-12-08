# Contrato hedging

Posições independentes podem coexistir no mesmo instrumento, inclusive compradas
e vendidas. Toda Route exige ação `open` ou `close` e identificação da posição.
Não se escolhe automaticamente qual posição fechar.

`open` cria posição ou aumenta uma posição ativa da mesma direção; múltiplos fills
podem compor a mesma posição/perna. Misturar direção por open é rejeitado.
`close` exige posição ativa existente, negócio de direção oposta e quantidade
não superior ao saldo. Alocações explícitas identificam as pernas e somam o fechamento.
Redução mantém média; fechamento integral remove a média e conserva o histórico.
Não se reabre silenciosamente uma identidade hedging já encerrada.

Fechar parte ou todo o saldo de p1 não altera p2. Exposição líquida é a soma
assinada por instrumento; exposição bruta é a soma dos módulos das posições,
com unidade explícita em Exposure. Compra 10 e venda 10 produzem líquida zero e
bruta 20, mantendo duas posições. Não existe agregação de instrumentos/unidades.

Close By, compensação automática, seleção implícita, conversão de unidades e
correções de corretora são rejeitados. Não há posições nativas MT5, margem ou PnL.
