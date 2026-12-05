# SF-O12.6G.4 — gargalos e capacidade futura

As classificações abaixo distinguem capacidade medida, limite inferior calculado e
necessidade arquitetural futura. Os valores completos, fases e diagnósticos parciais
estão em `SF_O12_6G4_CAPACITY.json`; as evidências históricas continuam congeladas.

| Gargalo | Evidência e consequência | Fronteira |
|---|---|---|
| Dados, hashes e calendário O(n) | A fixture densa armazena 5N linhas M1 para N observações M5, além de slots/fechamentos e caches; scratch limitado não elimina esse custo | Requer futura revisão de armazenamento/índices e contexto para alta escala; não impede fixtures offline pequenas |
| Retenção histórica | Saídas ainda consultáveis e provas continuam necessárias; a G.1 libera por último consumidor, não por janela ou slot | Compartilhamento e descarte exigem backing verificável e plano de demanda, não truncamento |
| Evidência cumulativa de 1 MiB | DEMA e OBV→EMA/5.000 G.3 bloqueiam em bytes canônicos; feeds/checkpoints competem com provas | Impede aceitar esses cenários como entrada auditada da O12.7; não autoriza aumentar cota |
| Quantidade de registros | Delta→SMA/5.000 bloqueia no limite de registros progressivos | Deduplicação atual não remove o custo de observações distintas; arquitetura futura deve demonstrar novo contrato antes de mudar isso |
| Memória modelada | ADX independente, Bollinger, Donchian, Ichimoku e ATR/5.000 bloqueiam por memória, em diferentes pontos | Kernels integrais e índices/arena podem ser a primeira barreira; não basta trocar a média |
| Auditoria de checkpoints O(n) | Restauração reexecuta o prefixo autenticado; Delta→SMA/2.000 G.3 já usa 1.837.746 unidades de verificação na amostra histórica | Checkpoint curto não implica retomada barata; preservação da prova de origem é obrigatória |
| Cadeias compostas | DEMA/600 G.3 pode ter pico maior apesar de menor scratch; múltiplos feeds/seeds/estados aumentam persistência e auditoria | Escolher por grafo e margens reais, sem política universal de runtime |
| Fallback integral | ATR legado e dependências não selecionadas mantêm fórmulas, precisão e scratch originais | Fallback correto preserva semântica, mas não assegura capacidade; ATR/5.000 é bloqueado |
| Resolução e replay | São operações completas com guardas próprias; uma avaliação disponível não qualifica um replay bloqueado | Falha deve ser explícita e impedir uso como resultado auditado; não reiniciar orçamento por prova |

## Limites inferiores para históricos maiores

Para estas fixtures densas M1→M5, somente `source_times` e `source_hashes` retidos
consomem 10N entradas. Uma entrada viva adicional já torna o limite estritamente
maior que 100.000 em N=10.000. Não se construiu nem executou esse cenário maior.

| M5 desejados | Limite inferior modelado usado na admissão | Classificação |
|---:|---:|---|
| 10.000 | 100.001 | Bloqueio estático; não executado |
| 50.000 | 500.001 | Bloqueio estático; não executado |
| 100.000 | 1.000.001 | Bloqueio estático; não executado |

Esses números não são bytes/RSS nem uma regra universal para todo dataset/timeframe.
Dados nativos M5 têm outra relação de linhas, mas não foram homologados aqui. Mesmo
retirar essa primeira barreira não demonstraria que evidência, scratch, metadados,
trabalho, verificação ou replay passem. As sondas matemáticas isoladas F/G.3 excluem
esses custos e não homologam o runtime completo nos mesmos tamanhos.

## Requisitos futuros, sem implementação

Para 10.000/50.000/100.000, será preciso propor separadamente índices de fonte e
calendário com retenção quente delimitada, prefixos autenticados e dados históricos
resolvíveis. Consulta aleatória, calendário/revisão, disponibilidade, origem e replay
devem sobreviver a qualquer mudança. Uma nova forma de checkpoint com auditoria
menor exigirá prova adicional; hashes isolados não substituem continuidade verificada.

Para múltiplas estratégias, o diagnóstico estrutural F identifica dependências
repetidas, sem medir throughput de um lote. Compartilhamento futuro exige identidade
matemática completa: fórmula/versão, parâmetros, instrumento/timeframe, dataset/revisão,
calendário, precisão, origem, seed, warmup, proveniência e demanda. Deve demonstrar
isolamento de estado operacional, quotas agregadas, política de vida útil, colisões
e invalidação de revisão. Não existe cache global implementado.

Paralelismo futuro exige orçamento global de memória/armazenamento/trabalho, publicação
atômica por resultado e ordenação/reprodutibilidade independentes da execução. Não se
mediu speedup nem capacidade de múltiplos candidatos; os ensaios G.4 são sequenciais.
Reutilização de estados entre avaliações depende de scheduler e prova de continuidade
do grafo, pois a G.3 atual reavalia o prefixo. Nada disso foi implementado na G.4.

## O que condiciona a O12.7

Para desenvolvimento offline limitado: evento com identidade nativa estável, prova
resolvível, avaliação/verificação/replay concluídos e margem para a memória operacional
ainda a especificar. Identidade/deduplicação, candle de sinal, transições determinísticas
e persistência atômica são requisitos funcionais futuros; ver documento de preparação.

Os bloqueios de alta escala não exigem resolvê-los para começar testes operacionais
pequenos após autorização própria. Também não permitem usar como entrada operacional
um cenário bloqueado, ignorar indisponibilidade ou dispensar replay. A suficiência é
condicional ao fixture, ao runtime e ao orçamento do novo estado; não é capacidade
de produção, corretora, backtest ou fechamento formal da O12.6.
