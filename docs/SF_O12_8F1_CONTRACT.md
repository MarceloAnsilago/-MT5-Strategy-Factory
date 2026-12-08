# sf-semantic-checkpoint-1 — contrato experimental F.1

08/12/2026, base `521aa8a`, implementação opt-in em
`strategy_factory/semantic_checkpoint_v1.py`. Perfil obrigatório `BALANCED` de
`sf-profiled-operations-1`: 1.024 registros, 200.000 entradas, 4 MiB combinados,
4.000.000 trabalho/chamada e 64.000.000 cumulativos. B permanece a única
autoridade financeira. Nenhum runtime ou teste histórico é modificado.

## Representação e cobertura

Checkpoint canônico imutável liga versão, escopo da admissão original, hash do
perfil, referência à fonte, prefixo exato, ordinal, raiz dos índices, raiz da
Tape, contadores operacionais/verificação/tentativas, geração e fronteira causal.
Seu digest exclui relógio e medidas físicas. Fonte inclui definição, consumidor,
calendário, revisão, parâmetros e datasets matemáticos originais, com codec seguro.

Cada Step referencia o anterior e contém comando tipado, metadados de Tape,
comprimento original, somente novas observações, resultado completo sem custo,
novas extensões/auditorias B e o Core semântico atual. Core contém ordens,
pools/consumo, estados B, raízes e selos, política/identidade das fixtures,
políticas de validade, propostas, revisões, substituições e fronteira causal.
Solicitações, tentativas, fills, cancelamentos, ativações e provas permanecem
nos estados, resultados e deltas B, sem truncamento. Índices vinculam comandos,
observações, eventos, fills, requests, ativações e consumos; propostas/revisões e
políticas são resolvidas integralmente pelo Core e prefixo tipado.

Store conserva bytes tipados e certificados locais, índices e livros cumulativos.
Não conserva instâncias de Model/Book/Head do motor entre chamadas. Core é DTO de
continuidade, não objeto executável serializado. Não há pickle, import dirigido
por conteúdo, cache global, arquivo operacional ou restauração após reinício.
Todas as evidências permanecem em RAM nesta etapa; não se promete baixa residência.

## API e confiança

`Session(source, profile=BALANCED, opt_in=True, market=False)` valida a fonte pelo
caminho aprovado e emite gênese. `apply(command, tape, expected_checkpoint=...)`
prepara candidato privado; aliases admit/evaluate/control/operate delegam a apply.
`checkpoint`, `anchor`, `cumulative_work` e `last_cost` expõem certificado,
âncora local atual, trabalho total e custo completo da chamada. O custo do Result
permanece o custo do produtor histórico; usar last_cost para contabilização F.1.

`Session.resume(store, cp, trusted_anchor=..., opt_in=True)` aceita somente
certificado já emitido pelo caminho local validado, exatamente o checkpoint
corrente e a âncora corrente. Confere fonte/perfil/índices/Tape/fronteira e lê o
Core tipado. Compartilha o Store, livros e relógio físico originais. Não cria
saldo novo. O checkpoint preserva os pisos do instante de emissão; tentativas,
auditorias e retomadas posteriores continuam no livro autoritativo da âncora.

Hash fornecido pelo chamador não autentica origem. Conteúdo desconhecido não é
adotado, mesmo estruturalmente consistente. A âncora recebida deve vir de canal
confiável. Alteração coordenada de bytes, receipts, índices, livros e âncora local,
ou rollback de todo o processo, exige âncora externa confiável, não implementada.
Objetos Python privados não são uma fronteira contra código hostil no processo.

`audit()` faz replay integral independente da fonte e de todos os comandos,
compara resultados completos e Core final. Não produz sessão operacional
restaurada. Auditoria é limitada; no prefixo de crescimento 66 atingiu 4M/chamada.
Os dez cenários funcionais pequenos têm auditoria integral aprovada.

## Contabilidade e publicação

Meter reutiliza coeficientes E.6/E.4: 256+ceil(bytes/16), entradas
64+ceil(bytes/512), reservas conservadoras de cinco cópias dos índices e dois
envelopes de 8 KiB. Conserva tetos estruturais independentes de JSON/codec,
Tape, referências, fonte e guardas físicas. Além do pico do motor anterior e
candidato cobrado pelos produtores, reserva bytes históricos, toda a cadeia
tipada materializada, scratch, índices, registros dos nós e certificados.

Construção, leitura, codec, fonte A, materialização, produtor, nova verificação B,
índices, selagem, histórico e tentativas bloqueadas são cobrados. O livro de
verificação é separado para diagnóstico, mas **ambos** consomem o mesmo saldo
cumulativo F.1 de 64M. Nenhum piso regride após retomada. A primeira cobrança
excedente registra trabalho tentado e rejeita publicação, conforme os Budgets
históricos. Registros/bytes representam reservas modeladas, não RSS.

Somente após verificação incremental, read-back tipado completo, limites e guarda
física são publicados certificado, prefixo e índice. Falha conserva certificado,
estado e índice anteriores; trabalho, tentativas e eventual folha órfã em RAM
continuam cobrados. Folha órfã não recebe certificado nem é adotada na retomada.
Esta é atomicidade sequencial em memória; não há transação durável, concorrência
suportada, recuperação de falha abrupta ou infraestrutura de âncoras externas.
