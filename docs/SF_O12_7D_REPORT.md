# SF-O12.7D — persistência, restauração e integração offline

Entrega experimental de 06/12/2026 (America/Sao_Paulo), sobre
`8780b98e7b4f82607449e25aaa0ddf2662a3c342`, branch `sf-o12-offline`.
Autorização integral em [SF_O12_7D_AUTHORIZATION.md](SF_O12_7D_AUTHORIZATION.md).
Git inicial limpo, remoto coincidente, fsck sem corrupção; somente objetos dangling
preexistentes. Aprovação técnica offline da C registrada em documento próprio,
sem modificar arquivos anteriores.

## Resultado e arquitetura

`sf-operational-persistence-1` integra A/B/C por módulo novo opt-in, usando SQLite
local e runtime matemático integral. Transação única publica fontes/decisão,
estado/memória/consumo/receipt e head. A confirmação ao chamador ocorre depois do
commit durável; resposta perdida exige restore e repetição pelo mesmo request_id.
Um escritor por banco, enforced por BEGIN IMMEDIATE; heads obsoletos conflitam.

Decisões e fontes completas ficam retidas, inclusive candidatos perdedores.
Restauração operacional exige replay semântico de cada decisão e verificação das
receipts, não apenas hashes. Inspeção estrutural entrega somente diagnóstico,
sem sessão confiável. Fontes, aliases, memória invalidada, prefixos e watermarks
são conferidos. Não há defaults silenciosos, migração automática, truncamento de
provas, alteração de runtime/fórmula, CAS ou cotas.

Arquitetura, políticas transacional/restauração/retenção, API, fronteiras de
confiança e capacidade constam do [contrato](SF_O12_7D_CONTRACT.md).

## Aceitação e interrupções

40 testes D direcionados aprovados antes da rodada final. Métodos A–Z correspondem
aos 26 casos da autorização; AA–AN ampliam interrupção de abertura/restauração,
schema/triggers, opt-in, parâmetros, entradas inválidas, cotas, rollback, resposta
incerta, codec seguro, watermark forjado, capacidade, fontes órfãs, observação
tipada e duplicate nativo após reinício. A matriz por ID está na validação JSON.

Subprocessos locais terminados abruptamente: before_begin, prepared, written,
before_commit, after_commit, opening, restoring e after_commit na sequência
integrada. Antes do commit recupera-se geração 0; depois, geração 1, um consumo e
14 records. A sequência integrada continua após reinício, reconhece o evento
anterior, admite outro, substitui/invalida e reseta: waiting → signal → signal →
invalid → waiting, quatro transições, dois consumos, 28 records e provas retidas.
Concorrência real com outro processo segurando a transação resulta em conflict;
após encerramento desse processo, rollback permite publicação válida.

Oráculos independentes: horários/valores OHLC da fixture, contagens explícitas,
fases e regras esperadas. A restauração também é comparada ao engine C integral.
Hashes recalculados de avaliação falsa e watermark retirado passam somente pela
inspeção estrutural e são rejeitados pelo replay. Fonte ausente/adulterada,
revisão incompatível, reordenação e schema alterado são rejeitados/bloqueados.
Não há skip, expectedFailure ou alteração de assertions anteriores.

Consolidado final: 1502/1502 aprovados; falhas/erros 0, skips 0; sucesso True.
Os 1.462 IDs anteriores são exigidos como subconjunto exato, sem substituições.
Todos os 638 arquivos rastreados da base C são congelados por conteúdo normalizado
LF; incluem os 201 históricos, catálogo 53/30 e runtimes aprovados. Os logs originais
das duas falhas históricas A conservam seus SHA-256 originais. UTF-8 estrito validado.

Evidências: [validação](SF_O12_7D_VALIDATION.json),
[recuperação](SF_O12_7D_RECOVERY.json), [replay](SF_O12_7D_REPLAY.json) e
[custos](SF_O12_7D_COST.json). Log final local em artifacts/SF_O12_7D_FINAL_TESTS.log,
com hash registrado na validação. Não foram repetidos benchmarks de escala.

## Custos e limitações

Medição D pequena, não benchmark: quatro publicações somam 839.264 unidades;
integridade/abertura do estado final 2.848; restauração integral 1.094.207,
incluindo replay 826.523 e verificação semântica 264.836. Armazenamento lógico final
174.506 bytes, físico 335.872 bytes; pico canônico da restauração 623.652 bytes e
65.770 entradas modeladas. Publicações: 110.046 / 136.624 / 241.695 / 350.899.
Custos C anteriores (107.808 / 817.702 / 1.080.589) são referências preservadas,
não novas medições. Cotas cumulativas incluem o custo D e os saldos entregues a C.

Não ocorre replay histórico semântico integral em cada publicação; ainda existe
varredura de integridade crescente e custo integral da nova decisão. Restore
reexecuta todo o histórico sob orçamento único e bloqueia se não couber.
Não há solução geral de escala, checkpoint semântico incremental ou compactação.
Métricas de memória são modeladas, não RSS; journal/filesystem têm custo adicional.

Durabilidade foi testada contra encerramento de processo, não corte de energia.
Depende de flush SQLite/OS/disco. Hash não autentica fonte ou protege contra
reescrita válida/rollback coordenado sem âncora externa expected_head.
Restauração compatível requer banco íntegro, fontes retidas e contratos atuais.
Não há garantia financeira exatamente uma vez.

## Consolidação A/B/C/D e proposta de encerramento

| Etapa | Resultado técnico preservado | Fronteira vigente |
| --- | --- | --- |
| A | Identidade causal e consumo nativo único por namespace | A isolada continua em memória. |
| B | Memória tipada, candle congelado e lifecycle explícito | Não é memória autenticada de mercado. |
| C | Transições determinísticas, prioridade declarada, receipts e replay integral | Uma transição por decisão, sem efeitos financeiros. |
| D | Registros locais transacionais, reinício verificável e retry idempotente | Persistência experimental opt-in com capacidade limitada. |

Propõe-se à avaliação humana o encerramento técnico da O12.7 no escopo offline
aprovado, condicionado à aceitação desta entrega e de suas ressalvas. **O encerramento
formal não é declarado por este relatório.** O12.6 permanece formalmente encerrada.

Preservam-se PETR4 como admissão real restrita, multiativo não homologado,
runtimes experimentais sem adaptador operacional geral aprovado, limites O12.6/G4,
ausência de autenticação de origem e ausência de ordens/posições/execução.
Consumo A/B/C sem D permanece exclusivamente em memória; D acrescenta apenas a
garantia local contratada quando explicitamente utilizada. Nenhuma ressalva foi
removida por extrapolação para produção.

A [preparação da O12.8](SF_O12_8_PREPARATION_FROM_7D.md) contém apenas interfaces
e requisitos futuros. O12.8 não foi iniciada. Sem subagentes, MT5/Rico, MCP MT5,
compilação MQL5, backtest, merge, alteração GeraSet/Uni ou execução financeira.

Arquivos novos: módulo operational_persistence_v1.py; teste, worker de crash,
medidor e validador D; autorização, aprovação C, contrato, relatório, custo, replay,
recuperação, validação e preparação documental O12.8. Nenhum arquivo da base alterado.
Commit/push e Git limpo são conferidos ao finalizar; entrega encerrada para avaliação humana.
