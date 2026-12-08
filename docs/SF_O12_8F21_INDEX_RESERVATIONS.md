# Fundamentação das reservas de índices

## Diagnóstico histórico

Na tentativa 67, F.1/F.2 exigiam motor 188 + 140 identidades × cinco reservas
(700) + nós/certificados 138 = 1.026 registros. A F.2 detectou o excesso um passo
antes do certificado candidato, em 1.025. Esses dados permanecem históricos.

| Reserva histórica | Finalidade e duração |
|---|---|
| Índice atual | Mapa recomposto pela verificação, vivo durante a chamada |
| Candidato | dict completo copiado de atual; existe da preparação à publicação |
| Reconstruído | Segundo mapa derivado dos Steps durante materialização; sobrepõe-se ao atual |
| Decodificado | Linhas de índice/representação JSON em verificação; E.6 tinha snapshots completos, F.2 já usava deltas |
| Temporário | Tupla ordenada e representação plain/canônica durante digest/publicação |

Cinco era uma reserva conservadora, não afirmação de que cinco cópias eram
necessárias e simultâneas em todos os caminhos. A F.2 conservou a regra mesmo
após mudar o arquivo para deltas. Não se reduz esse número no código antigo.

## Mudança efetiva da sucessora

Index é imutável, composto de tuplas de linhas ordenadas por extensão. Candidato
adiciona um bloco e reutiliza exatamente os objetos dos blocos anteriores. Não
há dict completo candidato. Não se reconstrói outro mapa completo nos Steps:
a verificação dos certificados confere seus deltas contra as identidades dos
Steps correspondentes. O root canônico é calculado por merge ordenado e SHA
progressivo de uma linha por vez; não cria tuple(sorted(index.items())) ou
plain do índice inteiro para calcular o digest.

Invariantes verificadas: nenhuma chave nova repetida, observação reutilizada
somente com prova idêntica, ordenação, contagem, cadeia de certificados/Steps,
raiz de cada prefixo e identidade dos blocos compartilhados. O teste de coexistência
retém dez versões derivadas: há somente 100 objetos de linha para 100 IDs,
e todos os blocos da base continuam sendo os mesmos objetos no candidato.
Também compara o hash progressivo com um encoder integral independente.

## Reservas da representação real

Para I linhas lógicas, D maior delta da chamada e K blocos, reservam-se:

- I linhas únicas da base/candidato compartilhados.
- 3D posições conservadoras para delta decodificado, normalizado e emitido.
- Duas linhas para serialização progressiva.
- 3K+2 slots de metadados para vetores de blocos atual/candidato e heap.
- Referências residentes de arquivo e 16 posições de controle separadas.

O medidor registra o maior D e K da chamada, incluindo verificação da gênese e
admissão anteriores. Logo, não se usa apenas o delta final para baratear um pico
maior já ocorrido. O orçamento lógico global não cai quando o auditor lê um
prefixo menor. Bytes físicos de deltas, Steps e certificados continuam somados.

A telemetria conserva `historical_five_copy_shadow=5I` para comparação; esse
valor não é a nova unidade lógica. A redução resulta das estruturas ausentes e
do compartilhamento provado, não de trocar cinco por outro multiplicador sem
mudar a implementação. Não se declara complexidade O(delta): há verificação,
leitura, merge e materialização de prefixos históricos.
