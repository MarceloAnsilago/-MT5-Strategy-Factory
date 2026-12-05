# SF-O12.6G.4 — inventário consolidado de runtimes

Base aprovada: `19e7314`, branch `sf-o12-offline`. Todos os caminhos são offline,
versionados e opt-in. A G.4 não muda runtime, fórmula, contrato, perfil ou cota.
As medições históricas são preservadas com arquivo e SHA-256 normalizado em LF
na [matriz de capacidade](SF_O12_6G4_CAPACITY.json). Seus tempos não são agregados
às novas repetições. O catálogo público/privado continua 53/30.

| Opção | Entrada e contrato | Vantagem demonstrada | Custo e condição de escolha |
|---|---|---|---|
| Integral | `indicator_library_v8.evaluate`, contratos v8/F | Referência matemática e rollback, provas expandidas diretamente acessíveis | Vetores/scratch e evidências completas; usar quando admitido e quando a simplicidade probatória justificar o custo |
| G.1 | `retention_executor_v1.evaluate`, `sf-retention-1` | Libera intermediários após último consumidor; melhora alguns picos e admite Ichimoku/2.000 da fixture histórica | Mantém kernels, provas e memo; não garante redução em todo pico; escolher para grafos com intermediários liberáveis e provas integrais admissíveis |
| G.2 | `evidence_v1.evaluate`, evidência segmentada | Deduplicação, referências resolvíveis e persistência experimental com integridade | Índices/arena e reconstrução podem aumentar pico e trabalho; não é substituição automática da G.1 |
| G.2.1 | `evidence_stream.evaluate`, `sf-evidence-stream-1` | Publicação progressiva, índices compactos, leitores limitados; desbloqueia casos prioritários de 2.000 | Evidência, metadados e resolução continuam cumulativos; preferir quando a prova integral é o primeiro gargalo e o bundle/replay cabem nas cotas |
| G.3 | `incremental.evaluate`, `sf-incremental-runtime-1` | Scratch limitado nos kernels selecionados, checkpoints auditáveis e sonda SMA/5.000 demonstrada | Feeds/checkpoints ampliam armazenamento e auditoria linear; escolher após verificar margem do grafo completo, sem pressupor aceleração |

Os contratos de evidência e os domínios de identidade são próprios de cada caminho.
Equivalência entre versões compara conteúdo semântico, tipos e ordem dos 14 campos,
e não hashes de formatos diferentes. Dentro do mesmo contrato, subraízes tipadas só
são utilizadas depois da verificação semântica completa. O manifesto precisa de
âncora externa para autenticidade; integridade de conteúdo não autentica o autor.

## Classificação matemática efetivamente integrada

O [inventário G.3 dos 83 componentes](SF_O12_6G3_INVENTORY.json) continua sendo a
classificação detalhada de fórmulas, dependências, precisão, seeds e warmup.

| Classe | Componentes | Alcance exato |
|---|---|---|
| Estado recorrente/limitado no grafo | EMA, SMMA, SUM, CUMSUM, SF_SIGNED_VOLUME | Atualização local sem vetor temporário integral; seed, precisão e ordem congelados; saídas históricas continuam retidas |
| Janela limitada com recomputação exata | SMA | Soma cronológica O(p), precisão 34; não equivale a substituir por soma móvel; contraexemplo F preservado |
| Pointwise no grafo | SF_DONCHIAN, SF_PRICE_MIDPOINT | Processamento por linha; não têm checkpoint retomável; extremos anteriores continuam no despacho congelado |
| Receitas parcialmente incrementais | DEMA, TEMA, OBV e demais receitas assinaladas no inventário G.3 | Somente dependências selecionadas efetivamente alcançadas; método e demanda podem impor fallback; não há homologação universal da receita |
| Integral explícito | ATR legado, RSI, ADX legado e outros kernels não selecionados | Fórmulas, scratch e custo completos preservados e identificados; ADX independente também contém dependências integrais |
| Estados autônomos, sem despacho novo no grafo | highest, lowest, count_true, consecutive_true, all_true, any_true | Estados testados isoladamente; operadores reais do grafo continuam congelados |

Nenhuma opção constitui processamento incremental completo entre chamadas de
avaliação. A G.3 percorre novamente o prefixo em cada avaliação. Restauração de
estado matemático exige prefixo autenticado e calendário compatível; não é um
scheduler nem uma API para omitir histórico probatório.

## Uso e fallback

A aplicação deve escolher explicitamente o caminho e diretório de evidência,
vincular revisão/dataset/calendário/proveniência e verificar o bundle antes de
consumir uma avaliação como evidência auditada. `unavailable` é resultado semântico,
não falha de capacidade nem false. Falha de avaliação, verificação ou replay não
qualifica o cenário ponta a ponta, mesmo que o valor já tenha sido calculado.

O fallback G.3 ocorre por kernel não selecionado, dentro do mesmo grafo e com
contabilização integral. Se a avaliação inteira atingir uma cota, não existe
retomada automática por troca de runtime ou aumento de limite. Uma alternativa
deve ser uma nova operação explícita, com resultado verificável e orçamento próprio.
As guardas permanecem 100.000 entradas, 2.000.000 unidades de trabalho, 1 MiB de
evidência/armazenamento cumulativos, 128 KiB por registro/segmento e 32.768 registros.

Fontes normativas: arquiteturas e validações F, G.1, G.2, G.2.1 e G.3; errata UTF-8
G.1 preservada. Textos históricos são evidência congelada, não são regravados pela G.4.
