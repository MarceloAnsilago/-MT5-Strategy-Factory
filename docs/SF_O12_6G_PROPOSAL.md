# Proposta SF-O12.6G — Escalabilidade

Proposta documental de 04/12/2026, posterior à aprovação técnica offline da F no
commit `e61509d`. **Não constitui autorização de implementação.** G.1–G.4 não iniciadas;
O12.7 continua não autorizada. A G é proposta como etapa anterior à O12.7.

Base: [diagnóstico aprovado da F](SF_O12_6F_SCALE_DIAGNOSTIC.md),
[custos](SF_O12_6F_COST.json), [alternativas](SF_O12_6F_ARCHITECTURE_OPTIONS.md) e
[aprovação](SF_O12_6F_APPROVAL.md). O escopo de execução, contratos e critérios finais
de cada subetapa exigem autorização futura explícita.

## Sequência e critérios comuns preliminares

G.1 define demanda e retenção; G.2 depende dessas definições para organizar provas;
G.3 depende de G.1 e da política de evidências/checkpoints de G.2 para eventual adoção;
G.4 depende das entregas autorizadas e avaliadas de G.1–G.3. Não há autorização em cadeia
ou avanço automático entre subetapas.

Preservar o runtime integral como oráculo de resultados, disponibilidade, tipos,
proveniência, precisão e replay, e como rollback. Preservar os 201 históricos, catálogo
53/30, contratos/fórmulas/evidências anteriores e avaliação estrita. Uma futura extensão
deverá ser explicitamente versionada e opt-in se necessária; migração ou alteração de
contrato não é consequência automática desta proposta.

Orçamentos de referência permanecem: trabalho 2.000.000; entradas modeladas 100.000;
512 bytes estimados por entrada; registros temporais combinados 4.096; expansão conjunta
4.096; canonicalização temporal 1 MiB e 128 KiB por valor. Não criar cotas independentes
para contorná-los, truncar recorrências ou apagar provas. Qualquer mudança futura exige
proposta e aprovação próprias. Memória modelada, RSS e alocações Python são medidas distintas.

## G.1 — Retenção, demanda e orçamento de memória

**Dependências:** plano v8, dependências/aliases por buffer, perfis existentes e
decomposição dos bloqueios F.3/Ichimoku da F. Conhecer consumidores históricos,
referências congeladas e vidas úteis antes de propor liberação de valores.

**Entregas candidatas:** mapa de retenção matemática versus auditoria; análise do último
consumidor; orçamento de alocações permanentes e temporárias; proposta limitada para
reduzir retenção/scratch com justificativa por componente. Não pressupor que a reserva
conservadora possa ser descontada apenas porque só um buffer foi solicitado.

**Critérios preliminares:** explicar e reproduzir a decomposição de 101.966 entradas;
conferir scratch contra alocações efetivas; preservar consultas históricas, origem,
warmup, disponibilidade e referências necessárias; admitir ou bloquear antes da alocação
insegura; comparar resultados e provas com o integral nos mesmos dados/consultas.
Não prometer antecipadamente que G.1 sozinha resolverá todos os bloqueios.

**Riscos:** liberar vetor ainda necessário; aliases ocultarem consumidores; retenção
histórica variável; subestimar scratch; confundir menor memória matemática com menor
custo de auditoria. Eventual implementação precisa ser reversível ao integral.

## G.2 — Segmentação e compartilhamento de provas

**Dependências:** G.1 avaliada, identidade de dados/calendário/fórmula, grafo de
dependências e requisitos de replay A–E. Considerar o bloqueio A de 1.211 provas e o
experimento da F que mantém payloads completos compartilhados.

**Entregas candidatas:** proposta de segmentos resolvíveis, registros compartilhados e
referências por identidade; definição de fronteiras, recuperação e verificação; política
de demanda/canonicalização e checkpoints de evidência. Não implementar cache global de
produção nem alterar CAS por consequência implícita desta proposta.

**Critérios preliminares:** resolver todos os payloads e dependências; detectar adulteração,
duplicação incompatível e referência ausente; replay causal por prefixo e entre segmentos;
preservar origem e disponibilidade; contabilizar índices, metadados, leitura e verificação
no orçamento compartilhado. Hash isolado não substitui prova; segmentação não é descarte.

**Riscos:** perder dependências entre segmentos; checkpoint não resolvível; compartilhar
fontes, calendários ou políticas incompatíveis; apenas transferir o custo para outro
cache; invalidar identidades antigas. Forma de armazenamento e eventual versão nova
precisam de avaliação/autorizações próprias.

## G.3 — Processamento incremental e equivalência matemática

**Dependências:** retenção/precisão definidas em G.1; política de prova/checkpoint G.2
antes de integração. Usar o integral e os contraexemplos aprovados da F como referências.
Estado matemático de indicador permanece distinto de memória de negociação.

**Entregas candidatas:** selecionar conjunto restrito de kernels; especificar seed,
warmup, ordem Decimal, estado, continuidade entre sessões, gaps, checkpoint e reinício;
comparar por prefixo com o integral. Os protótipos F são experimentos, não implementações
autorizadas ou evidência de equivalência universal.

**Critérios preliminares:** classificar equivalência exata, equivalente sob critério
previamente fundamentado, divergente ou inconclusiva; validar domínios completos e casos
de cancelamento; não introduzir tolerância para esconder divergência; não trocar float
por Decimal, reiniciar após lacunas ou truncar origem silenciosamente. Provar restauração
do estado com prefixo/evidência resolvíveis e rollback para processamento integral.

**Riscos:** soma móvel SMA difere da ordem integral aprovada; erro acumulado e arredondamento;
estado incorreto após revisão/gap; alterar identidade/semântica de fórmula; generalizar
o caso exato EMA para todo o catálogo. Mudanças de fórmula/contrato exigem autorização
específica, não estão incluídas nesta preparação.

## G.4 — Validação offline progressiva de escala

**Dependências:** entregas autorizadas e avaliadas G.1–G.3, critérios finais aprovados,
fixtures auditadas e baseline integral preservada.

**Entregas candidatas:** plano progressivo em 600/2.000/5.000/10.000 observações e níveis
superiores apenas quando admitidos; seleção de casos representativos, negativos e
adversários; matriz medida/projeção e registro de bloqueios; recomendação de continuidade.

**Critérios preliminares:** mesmas consultas/fórmulas/dados, sem mudar disponibilidade
para obter sucesso; comparar valores, tipos, origem, disponibilidade, provas e replay;
preservar regressões e 201 históricos; medir trabalho, contexto, vetores/estado, provas,
canonicalização, verificação, tempo e memória com definições explícitas. Priorizar os
bloqueios Ichimoku 2.000, A/1.211 provas e F.3 5.000. Não insistir em execução inviável,
aumentar cotas ou anunciar protótipo numérico como capacidade canônica de produção.

**Riscos:** resultados sintéticos não representarem produção; comparar fixtures diferentes;
benchmark redundante; ignorar custo de dados/auditoria; alegar 1.000 estratégias a partir
de projeção estrutural. Um resultado parcial ou bloqueio precisa manter classificação
explícita e não autoriza automaticamente O12.7.

## Fronteira operacional e próxima autorização

Registrar para o futuro consumidor operacional a deduplicação de eventos multitimeframe:
mesmo query/anchor em A ou event_identity em D representa o mesmo evento nativo, ainda
que o booleano conhecido seja consultado em várias decisões inferiores. Captura de sinal,
contadores e estado independente por estratégia pertencem à autorização operacional futura.
Nenhum desses mecanismos é implementado na G proposta por este documento.

Próximo passo depende de autorização explícita para **SF-O12.6G.1**, delimitando escopo,
mudanças permitidas, critérios finais, evidências e condição de parada. G.2–G.4 e O12.7
não ficam autorizadas por essa eventual autorização de G.1. Até lá, manter o estado
documentado e encerrar o trabalho de hoje.
