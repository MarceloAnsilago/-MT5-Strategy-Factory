# E.3 — estudo de checkpoints e verificação incremental

Protótipo `sf-capacity-lab-1` em `tests/capacity_lab.py`, exclusivamente em memória.
Não é persistência F, não reabre sessão após reinício, não exporta estado para
um banco e não fornece uma nova autoridade financeira.

## O que o checkpoint preserva

Uma referência ao head completo e seu selo, fonte/experimento, perfil explícito,
contagem e descritores de segmentos E.1. O head mantém estados B, IDs, solicitações,
ativações, fills, cancelamentos, pools/consumo, comandos/guardas e referências
históricas. Revisões de preço/quantidade ainda não existem em E.2: não se afirma
ter implementado sua recuperação; o contrato futuro deverá incluí-las explicitamente.

A captura faz verificação completa antes de selar o descritor. Retomada exige
âncora de confiança fornecida separadamente, confere perfil/fonte e revalida todo
o material retido. A continuidade clona o invólucro privado e começa do head
verificado, sem reaplicar os eventos anteriores. B continua aplicando apenas
eventos novos, com suas invariantes, referências e sequência.

O checkpoint retido coexiste com o head seguinte: o Budget do laboratório cobra
seu descritor e, quando são heads diferentes, todo seu material canônico e entradas
de registros conservadoramente. Evidências não foram removidas nem tornadas
gratuitas. Não existe armazenamento frio que libere esses bytes em E.3.

## Provas realizadas

Continuação após rejeição do cancelamento, seguida de nova solicitação/início/
confirmação, comparada com execução do início e replay integral. Resultados completos
sem custo são iguais; estados e pools coincidem. Duplicata final não adiciona
cancelamento ou qualquer efeito. Descritor adulterado, head adulterado e perfil
estrangeiro são rejeitados. Um cenário misto preserva fill Market, ativação Stop
e pool já consumido durante continuidade; nenhum consumo é duplicado.

A verificação de extensão confere os segmentos anteriores contra o checkpoint e
os novos segmentos contra o head atual. Ela **ainda executa a verificação integral
E.1/D.1**. Portanto, é prova de continuidade/integridade, não evidência de auditoria
financeira O(delta), nem afirmação de aceleração por checkpoint. Hashes sozinhos
não substituem a reconstrução nem autenticam origem externa.

## Arquitetura incremental futura recomendada

Separar três coisas: retenção física, integridade de segmentos imutáveis e
validação semântica de transições. A raiz verificada do prefixo pode ancorar
extensões somente se os segmentos antigos forem imutáveis/resolvíveis, seu escopo
e regras forem fixos e a fonte/calendário/revisão não mudarem silenciosamente.
Manter mapa de referências e IDs/fills/consumos para detectar duplicação cruzando
fronteiras de segmentos. Não basta comparar o hash fornecido pelo produtor.

Proposta para próxima implementação autorizada: segmentos imutáveis com fonte
única, manifesto encadeado, índice cumulativo autenticado e checkpoint com estado
B/operacional, cursor, fronteiras causais e políticas/revisões. Validação de cada
delta compara pré-estado/versão e atualiza o selo com publicação conjunta. Auditoria
integral periódica ou sob demanda continua possível a partir de todas as provas.
Contabilizar índice, novos segmentos, leitura, scratch, retenção quente/fria e
manifestações; checkpoint não zera o trabalho acumulado ou o tamanho do histórico.

## Confiança e limites

Head contém livros privados mutáveis; o protótipo não presume que sejam imutáveis
só por uma referência Python. Revalidação detecta alterações contra a âncora.
Reescrita coordenada de histórico e âncora continua fora da proteção de hashes
locais. Persistência, atomicidade de disco, durabilidade, rollback externo e
recuperação após interrupção pertencem a outro contrato autorizado.

O protótipo não resolve sozinho o crescimento de fixtures, hash individual 1 MiB,
128 eventos/observações ou verificação histórica repetida. Sem segmentação física
e validação incremental próprias, checkpoints podem aumentar a retenção e o custo.
