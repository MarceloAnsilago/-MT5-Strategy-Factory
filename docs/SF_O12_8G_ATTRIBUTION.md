# Atribuição lógica — política explícita

Account.attribution deve ser exatamente `explicit_targets`. FIFO, LIFO, rateio
automático ou política omitida são recusados. Route é uma instrução declarada
para um fill B específico, incluída na identidade da solicitação transacional.

Cada entrada exige rótulo de perna; entradas distintas podem usar pernas distintas.
Top-ups e vários fills da mesma ordem podem usar a mesma perna ativa, desde que
estratégia, instância, posição, instrumento e direção coincidam. Uma perna fechada
não reutiliza silenciosamente sua identidade para nova entrada.

Toda redução exige tuple de `(leg_id, quantidade Decimal positiva)`, sem alvos
duplicados. A soma deve ser exatamente a parcela fechada. Alvo inexistente,
posição divergente, direção incompatível ou excesso bloqueiam a publicação inteira.
Reversão fecha explicitamente as pernas anteriores e abre somente o resíduo em
nova perna nomeada. Não transforma pernas opostas em posições netting adicionais.

Leg conserva estratégia/instância, ordens de abertura, quantidade atual, total
aberto/fechado e média lógica exata. Deal conserva ordem de saída e suas alocações.
Conservação: soma das pernas de cada posição = quantidade física assinada;
quantidade aberta − fechada de cada perna = módulo de sua quantidade atual.

Escopo suportado: múltiplas entradas e saídas declaradas dentro da fonte A/Consumer
admitida pelo experimento. Estratégias e instâncias são preservadas, mas não existe
agregador de múltiplas fontes/estratégias, scheduler de sinais, alvos executáveis,
gestão de risco ou portfólio. Atribuição completa multiestratégia e decisões de
saída por alvo/sinal ficam pendentes de autorização própria, potencialmente O12.9.
Nenhuma parte da O12.9 foi iniciada.
