# sf-operational-evidence-1 — contrato experimental

07/12/2026. Base `fd6d12a`; adoção explícita em
`strategy_factory/operational_evidence_v1.py`. `Model(source, opt_in=True)` e
`MarketModel(source, opt_in=True)` usam seleção, políticas e projeção D.1/C/D.
Não fornecem API funcional E. Rollback: selecionar diretamente a D.1 aprovada.

## Representação, fontes e selagem

A fonte original e a Book A verificada continuam únicas por experimento, com
referências resolvidas por conteúdo conforme D.1. Bridge herda B.apply e todas
as transições, admissões, invariantes, campos e vínculos financeiros da B.
A nova Bridge troca somente a serialização do selo. A preparação D.1 continua
reservando e verificando integralmente o envelope incremental antes da extensão.
Nenhum estado financeiro é recalculado por outra máquina.

Cada registro operacional imutável publicado é um segmento lógico. Segment contém
escopo do experimento, ordinal, raiz anterior, digest canônico completo e comprimento.
O payload é o registro original retido no head, não uma cópia num arquivo ou cache.
O manifesto versionado liga fonte verificada, material completo, raízes B e cadeia
de segmentos. Segmentos anteriores permanecem resolvíveis nos heads posteriores.
Acrescentar registro não altera descritores anteriores. O manifesto global muda.

`segments(budget)` reconstrói descritores sob orçamento; `resolve(segment,budget)`
confere escopo, fonte completa, head contra seu selo, cadeia e conteúdo. Não admite
digest arbitrário como prova: o material original precisa estar presente e válido.
Ordinal inexistente, referência estrangeira, digest/comprimento/raiz divergentes
são rejeitados. Não há índice externo não cobrado nem armazenamento de payloads
duplicados. Metadados são reconstruídos a partir de material retido; a âncora
publicada é o selo do proprietário. Integridade interna não autentica mercado.

## Serialização progressiva e contabilização

`stream` usa o JSON canônico aprovado, com ordenação, UTF-8 e ausência de NaN.
O SHA recebe fragmentos de no máximo 4.096 bytes. O encoder ainda pode produzir
um token maior; seu tamanho integral e a cópia do fragmento são reservados antes
do hash. Não se alega buffer total fixo de 4 KiB. O maior token vivo é registrado
como scratch sequencial por Budget. Não se cria o JSON completo por concatenação.

Preservados os coeficientes por material: 256+ceil(bytes/16) de trabalho e
64+ceil(bytes/512) entradas. Incrementos são cobrados durante o percurso, antes
do hash de cada token. Repetições continuam consumindo todo trabalho e entradas.
No lugar do buffer integral temporário há o maior token+fragmento efetivamente
necessário. Os bytes liberados são reutilizados sequencialmente, sem renovar cotas.

Não foi alterada a cobrança D.1 de residência: fontes originais/A, heads velho/novo,
estados, resultados, eventos, auditorias, ativações, fills, pools, provas, índices,
fixtures cumulativas, extensões e referências continuam cobrados integralmente.
Também permanecem cobranças integrais de envelopes e verificação D.1. Descritores
e manifesto são cobrados por conteúdo, com referências e limites adicionais.
Não se concede desconto só por igualdade de hash ou identidade Python.

Limites permanecem 256 registros combinados, 100.000 entradas, 1.048.576 bytes,
2.000.000 de trabalho e 4.096 referências. Limites locais só podem diminuir.
Bytes do orçamento são retenção canônica/probatória e reservas temporárias
combinadas; não são RSS, tamanho físico Python ou tráfego lógico acumulado.
O tráfego completo e o pico Python são medidos separadamente. Não há mudança
para uma cota baseada apenas em evidências únicas ou em bytes comprimidos.

## Atomicidade, equivalência e replay

O único ponto de publicação continua D._commit: todos os materiais candidatos e
o manifesto novo são reservados/verificados antes da troca conjunta head/selo.
B publica apenas em livros candidatos privados. Falhas preservam o head anterior,
sem eventos, fills, consumo, identidades ou segmentos parcialmente publicados.
Cancelar candidato não reverte fato financeiro externo.

O novo selo do proprietário possui domínio próprio; eventos e raízes de extensão
B continuam seguindo D.1. Nos cenários medidos, resultados completos sem custo
coincidem exatamente, inclusive IDs de eventos, ativações, fills e resultados.
Selos de proprietário de versões distintas não são apresentados como iguais.

`replay(..., expected=..., opt_in=True)` aceita até 32 operações explícitas já
suportadas. Reconstrói fontes, manifestações, segmentos e resultados; compara
integralmente resultados sem custo, com trabalho cumulativo de criação+operações
sob o mesmo teto. O orçamento restante diminui; não reinicia por segmento ou ordem.
A sonda de cancelamento E é reconstruída pelo harness diagnóstico preservado,
com comparação do material completo, estados, eventos, raízes e segmentos.
Isso não adiciona cancelamento funcional, persistência ou restauração após reinício.

## Limites remanescentes

Ainda há `events.plain` do grafo completo, travessia integral de fontes/histórico,
fixtures cumulativas, verificações D.1 de envelopes e descritores reconstruídos.
Não há checkpoint semântico, compactação geral de todo objeto Python ou promessa
de tempo constante. Não se adotou o armazenamento em disco da G.2/G.2.1, pois
persistência operacional pertence à F. Reutilizam-se seus princípios de cadeia,
resolução por conteúdo, separação payload/referência e buffers sequenciais.

O domínio continua sintético, sequencial, volátil e offline. Sem garantias após
reinício, autenticação externa, cache global, CAS, scheduler, novas transições,
posição, risco, MT5 ou equivalência com corretoras. F–H/O12.9 não iniciadas.
