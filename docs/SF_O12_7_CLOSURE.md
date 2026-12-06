# SF-O12.7 — encerramento formal aprovado

Em 06/12/2026, America/Sao_Paulo, por avaliação e autorização humana expressas,
**SF-O12.7 está formalmente encerrada no escopo experimental offline**, com todas
as ressalvas abaixo. A decisão abrange A, regularização histórica da A, B, C e D.
Base técnica aprovada: `2842c7c6e760d5b83744f543af14a50543fd46c2`, branch
`sf-o12-offline`, workspace `C:\estrategia`.
[Autorização preservada](SF_O12_7_CLOSURE_AUTHORIZATION.md).

## Aprovações, commits e evolução dos testes

| Etapa aprovada | Commit técnico | Contratos/capacidades | Evolução registrada |
| --- | --- | --- | --- |
| O12.6, base anterior formalmente encerrada | e026a1e1455232de6a33ddf930fca6523d484c71 (fechamento documental) | Referência matemática, catálogo e runtimes anteriores preservados | 1.335 aprovados na validação G.4 |
| O12.7A — identidade e consumo | 095b8fe705e7f67ad458e22724039a1e8628a68d | sf-strategy-events-1; identidade causal e consumo nativo em memória | +34; 1.369 IDs, 1.367 aprovados inicialmente, duas falhas históricas documentais |
| Regularização da A | e20ca2187d63dddc73738426eae1c31f4cc3da79 | Fronteira documental exata, mesmos IDs e assertions de integridade | +5 negativos/positivos; 1.374/1.374 |
| O12.7B — memória e estados | 43b1b3458d09ba62b4e87e2ddaeb7a3dde48bea7 | sf-operational-memory-1 e sf-memory-math-1; memória tipada/lifecycle | +40; 1.414/1.414 |
| O12.7C — transições | 8780b98e7b4f82607449e25aaa0ddf2662a3c342 | sf-operational-transitions-1; prioridade explícita, transições e replay | +48; 1.462/1.462 |
| O12.7D — persistência e integração | 2842c7c6e760d5b83744f543af14a50543fd46c2 | sf-operational-persistence-1; SQLite transacional e restauração verificada | +40; **1.502/1.502**, zero falhas, erros ou skips |

As aprovações técnicas offline das quatro subetapas e da regularização são
ratificadas pela presente decisão humana. Pendências de aprovação/encerramento
nos relatórios anteriores descrevem suas épocas e são superadas por este registro.
Relatórios, contratos, resultados, hashes e falhas originais permanecem inalterados.

Referências por etapa: [A](SF_O12_7A_CONTRACT.md),
[regularização](SF_O12_7A_TEST_REGULARIZATION_REPORT.md),
[B](SF_O12_7B_CONTRACT.md), [C](SF_O12_7C_CONTRACT.md) e
[D](SF_O12_7D_CONTRACT.md). Tipos sf-types-9, biblioteca sf-library-8 e runtime
matemático integral seguem como bases aprovadas, sem alteração neste fechamento.

## Capacidades efetivamente demonstradas

- Identidade causal nativa, isolamento de estratégia/instância/revisão e consulta
  H1 no M5 sem novo consumo indevido. Consumo A/B/C isolado continua em memória.
- Captura tipada, candle congelado, aliases, parâmetros, substituição,
  invalidação, expiração e reset explícitos, com material probatório retido.
- Transições determinísticas com conflito/prioridade declarados e candidatos
  perdedores auditáveis; no máximo uma transição por decisão.
- Commit local conjunto de estado, memória, consumo, transição, provas e head;
  stale head e escritor concorrente incompatível bloqueados; retry confirmado
  por identidade anterior sem transição extra.
- Restauração por fontes arquivadas, replay semântico integral de cada commit e
  verificação de receipts/snapshot. Inspeção estrutural não promove estado confiável.
- Interrupções reais de subprocessos antes/depois do commit e durante abertura/
  restauração; sequência integrada com quatro transições, dois consumos e 28 records.
  Corrupção, falta de fonte, versões/revisões incompatíveis e falsificação com
  hashes recalculados são rejeitadas ou bloqueadas conforme o contrato.

Evidências aprovadas: [validação D e 1.502 IDs](SF_O12_7D_VALIDATION.json),
[recuperação](SF_O12_7D_RECOVERY.json), [replay](SF_O12_7D_REPLAY.json),
[custos](SF_O12_7D_COST.json) e [relatório D](SF_O12_7D_REPORT.md).
Custos já medidos: quatro publicações somam 839.264 unidades; restauração integral
1.094.207; armazenamento lógico 174.506 bytes na sequência pequena. São medidas
anteriores preservadas, sem reexecução ou extrapolação de escala neste fechamento.

## Ressalvas obrigatórias preservadas

- Persistência **experimental, local e opt-in**, em **SQLite local**.
- **Runtime matemático integral como referência operacional**.
- **PETR4 como único ativo de admissão real**; **multiativo não homologado**.
- **Ausência de adaptador operacional geral para runtimes experimentais**.
- **Uma transição por decisão**; **um produtor por predicado matemático**.
  Logic pode combinar predicados distintos segundo C; não se amplia a aritmética
  entre produtores nem se autorizam transições encadeadas.
- **Ausência de autenticação da origem de mercado**.
- **Ausência de execução financeira** e **ausência de garantia financeira
  exatamente uma vez**. Intenção/anotação operacional não é ordem ou fill.
- **Durabilidade testada contra interrupção de processo, não corte de energia**;
  **dependência de flush SQLite, sistema operacional e disco**.
- **Necessidade de âncora externa confiável contra rollback coordenado**.
  Hashes locais não autenticam a origem nem impedem reescrita válida coordenada.
- **Restauração dependente de replay semântico integral** e evidências retidas;
  **crescimento cumulativo de custos de integridade, memória, armazenamento e replay**.
  Incapacidade de verificar exige bloqueio, sem promoção parcial ou aumento de cotas.
- **Ausência de checkpoint operacional semântico incremental**.
- **Limitações de escala da O12.6** mantidas: sem homologação universal, sem ganho
  geral de velocidade demonstrado, sem homologação 10.000/50.000/100.000 e sem
  converter os runtimes experimentais selecionados em solução operacional geral.
  [Diagnóstico G.4](SF_O12_6G4_BOTTLENECKS.md).

Esta aprovação experimental não é homologação de produção, de corretora, de execução
nativa ou de equivalência MQL5. As cotas e fronteiras dos contratos permanecem vigentes.

## Integridade documental e continuidade

Este encerramento verifica preservação dos 1.502 IDs por coleta sem execução da
suíte, dos 201 históricos por seus hashes, do catálogo 53/30 e de todos os contratos,
runtimes e testes aprovados por comparação com a base técnica. Executa somente
os testes de integridade diretamente afetados, inclusive os negativos da regularização.
Não repete a suíte completa nem benchmarks.

O roadmap recebe acréscimo delimitado. O `research/RESEARCH_STATUS.md` permanece
exatamente na revisão/hash regularizados em A; o estado corrente é publicado no
[rastreador sucessor](research/DEVELOPMENT_TRACKER.md), vinculado pelo roadmap.
Isso evita reabrir a fronteira histórica sem editar testes/helpers ou criar
permissão genérica para mudanças futuras. O [registro de integridade](SF_O12_7_CLOSURE_INTEGRITY.json)
fixa hashes anteriores/posteriores e do acréscimo autorizado, UTF-8 e links verificados.

[Roadmap](SF_SUCCESSOR_PLAN.md), [proposta O12.8](SF_O12_8_SUBSTAGES_PROPOSAL.md)
e [retomada](SF_O12_RETOMADA_AFTER_O12_7.md) registram requisitos futuros.
**O12.8 não iniciada e não autorizada**; a proposta não implementa ordens/posições,
simulador, adaptador, reconciliação ou risco. Cada eventual subetapa exige nova
autorização, contratos, critérios e orçamento próprios, antes de qualquer implementação.
O12.9 permanece futura. Nenhuma etapa posterior é iniciada automaticamente.

Entrega exclusivamente documental/de integridade, com commit e push próprios.
Recibo local `artifacts/SF_O12_7_CLOSURE_DELIVERY.json` identifica commit publicado,
remoto e Git limpo, sem inserir o hash do próprio commit em seu conteúdo versionado.
Encerrar esta entrega para avaliação humana.
