# Contrato netting

Uma conta experimental tem no máximo um slot físico simulado por instrumento e
metadados compatíveis. Compras são quantidades positivas; vendas, negativas.
Ordens e negócios permanecem individuais, relacionados ao slot. Não se agregam
contas nem revisões incompatíveis de metadados do mesmo símbolo.

Para quantidade anterior Q, negócio assinado d e preço p:

- Mesma direção: Q novo = Q+d; média ponderada pelos módulos das quantidades.
- Direção oposta: fechado = min(abs(Q), abs(d)); aberto = abs(d)−fechado.
- Redução sem reversão: mantém o preço médio físico anterior.
- Encerramento integral: quantidade zero, média ausente.
- Reversão: somente o resíduo oposto é aberto, com média p do negócio de reversão.

Médias são Ratio canônicas de inteiros, calculadas com Fraction exata dos Decimal
originais. Não há arredondamento implícito, ajuste para tick, float ou reutilização
do preço médio arredondado da ordem B. Numerador/denominador têm guarda de 4.096 bits.
Quantidades preservam Decimal e unidade; nenhuma conversão lote/contrato é inferida.

| Sequência manual | Quantidade | Média física |
|---|---:|---:|
| Compra 10 a 10 | 10 | 10 |
| Compra mais 5 a 14 | 15 | 34/3 |
| Venda 4 a 20 | 11 | 34/3 |
| Venda das 11 restantes a 9 | 0 | ausente |
| Compra 10 a 10; venda 15 a 9 | −5 | 9 |
| Venda 10 a 10; compra 15 a 12 | 5 | 12 |

Na reversão de 10 para −5, o negócio de 15 fecha 10 e abre 5. Todas essas parcelas
são registradas em Deal e conferidas contra as alocações lógicas. Não há novo fill.
Múltiplos fills da mesma ordem e ordens distintas contribuem individualmente.
Position.revision cresce por negócio; o slot não é um ticket de posição MT5.

Pernas representam atribuição, não novas posições físicas. Após reduzir uma perna
específica, a média lógica das pernas remanescentes pode diferir da média física
mantida pelo modelo netting. Essa diferença é explícita e não calcula PnL.
