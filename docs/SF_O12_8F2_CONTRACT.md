# sf-archived-checkpoint-1 — contrato experimental F.2

Base `22a8003`, 08/12/2026. Novo módulo opt-in
`strategy_factory/archived_checkpoint_v1.py`, sem modificar runtimes históricos.
`Session(source, directory, profile=BALANCED, opt_in=True, market=False)` exige
diretório novo e seleção explícita do balanceado. O perfil histórico permanece
disponível somente em suas fachadas anteriores; suas definições não mudam.

## Integração e referências

Reutiliza os DTOs Step/Core/Checkpoint e o codec seguro da F.1, as verificações
incrementais F.1, as transições E.5/E.4/D.1/E.1/B e os leitores, descritores de
chunks e guardas físicas da E.6. Não lê/adota arquivos E.6/F.1 antigos como sessão
operacional. O namespace F.2 inclui versão da fachada e admissão completa; o
Checkpoint interno conserva a versão semântica F.1. Somente certificados emitidos
pelo caminho F.2 local validado autorizam continuidade.

Fonte, datasets, gênese, Steps e certificados são gravados em envelopes físicos
imutáveis com manifesto canônico, escopo, ordinal, kind, raiz anterior, hashes,
tamanho e chunks E.6 de até 128 KiB. JSON/codec individual permanece até 1 MiB.
Step.previous liga o prefixo lógico exato, enquanto os certificados têm cadeia
física própria. Source/perfil/calendário/revisão permanecem fixados pela admissão
e pela fonte completa revalidada. Todos os arquivos, inclusive incompletos e
órfãos, entram no volume físico combinado. Não há desconto por hash igual.

O índice físico é segmentado por novas entradas de cada certificado. A leitura
recompõe o índice, exige deltas ordenados/sem duplicação e confere index_root de
cada prefixo, origem, contadores monotônicos e ligações dos certificados.
A nova operação também confere o índice contra identidades dos Steps. Índices
físicos anteriores completos não são duplicados a cada publicação. As cinco
reservas conservadoras do índice lógico completo continuam cobradas.

## API, confiança e publicação

`apply(command, tape, expected_checkpoint=...)`, seus aliases, `checkpoint`,
`anchor` e `cumulative_work` preservam o vocabulário F.1. `last_cost` contém todo
o custo F.2; o Result mantém o custo do produtor histórico. `lookup(category,key)`
resolve índice sob orçamento de verificação. Propriedades states/pools/orders/
proposals/revisions resolvem o Core atual no arquivo, com custo.

`Session.resume(store, checkpoint, trusted_anchor=..., opt_in=True)` retoma
somente o mesmo Store local vivo. Confere certificado/índices físicos e Core,
preserva todos os livros e relógios, inclusive cursor/auditoria eventualmente em
andamento. Não restaura depois de reinicialização e não cria saldo novo.
CP.work/verification_work são pisos de emissão; escrita do próprio certificado,
retomadas, leituras e falhas posteriores continuam no livro vivo da âncora.

Antes de publicar, candidato privado passa pelo produtor B, verificador B dos
eventos novos, round-trip tipado, escrita, selagem, leitura física, limites e
guarda física. Só então mudam certificado/head/índice publicado. Falha mantém o
head anterior, mas debita trabalho, tentativas e arquivos criados. Órfãos não
são adotados automaticamente nem apagados para recuperar cota.

Hashes isolados não autenticam origem. Âncora externa confiável é necessária
contra adulteração coordenada ou rollback. A âncora local é uma premissa do
experimento, não barreira contra código hostil no processo. Atomicidade local
sequencial e fsync de evidências não são transação durável de head/estado/livros.

## Residência e orçamento

Entre chamadas não há Model/Book/Head, arena de payloads ou índice expandido
retidos. Permanecem admissão, CP corrente, referências finas de nós/certificados,
mapa de datasets, ordinais, IDs de quotes, livros e cursor canônico. Durante a
chamada, Steps são lidos sequencialmente; somente records/deltas/quotes exigidos
pelo motor legado e Core atual são materializados. Cores históricos e bytes dos
payloads anteriores são liberados. O motor transitório ainda contém história
necessária aos validadores legados; não se afirma residência constante.

Mantêm-se 1.024 registros acumulados, 200.000 entradas, 4 MiB combinados,
4M trabalho/chamada e 64M cumulativos. O orçamento de bytes soma arquivo físico,
metadados residentes, material histórico retido durante montagem, estado anterior
e candidato, índices e scratch. Coeficientes E.4/E.6 não são reduzidos. Fonte,
Tape/Fixture 128, referências 4.096 e guardas físicas independentes permanecem.

Registros: máximo do motor aprovado + cinco reservas do índice lógico + todos
os nós/certificados acumulados + envelopes órfãos + atual/candidato do cursor.
Arquivar um nó não o retira dessa contagem. Um envelope lógico não se torna novos
registros financeiros por ser dividido em chunks; seus chunks e links são
referências físicas cobradas separadamente. Arquivos de índices são deltas,
sem criar snapshots históricos completos para depois ignorar seus registros.

Entradas do cursor incluem 64 por referência verificada; atual/candidato são
reservados. Todas as leituras, escritas, resolução, materialização, fonte A,
índices, construção/validação/selagem e tentativas são cobradas. Os livros
operacional e de verificação são separados para diagnóstico, mas consomem juntos
os mesmos 64M. Nenhuma retomada ou avanço de auditoria renova esse saldo.

Auditoria usa um relógio próprio para toda a sequência progressiva, sem renovar
os 120 s em cada avanço; o relógio operacional original também não é reiniciado.
RAM disponível ≥512 MiB e compromisso privado ≤256 MiB seguem verificados nos
pontos físicos, sem garantia de preempção contínua.
