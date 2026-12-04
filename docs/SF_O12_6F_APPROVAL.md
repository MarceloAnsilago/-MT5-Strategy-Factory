# SF-O12.6F — Aprovação técnica offline e encerramento documental

Em 04/12/2026, o responsável aprovou tecnicamente a SF-O12.6F offline, com base no
commit `e61509d5ceddc5bb98eb9e69ceb01c3c0e75fcc4`, na branch `sf-o12-offline`.

Ficam registrados **28 casos integrados aprovados** e **1.085 testes distintos
aprovados**, incluindo os 1.007 anteriores e 78 novos. Esta entrega documental não
executa novamente esses testes nem altera o resultado histórico. Fontes:
[integração](SF_O12_6F_INTEGRATION.md), [validação](SF_O12_6F_VALIDATION.json) e
[casos](SF_O12_6F_CASES.json).

Permanecem preservados os 201 arquivos históricos, contratos, fórmulas, identidades,
calendários, datasets, catálogo 53 públicos/30 privados, CAS, templates e evidências.
O runtime integral aprovado permanece referência de equivalência e caminho de rollback.
Os protótipos isolados da F não substituem o runtime canônico.

## Pendências mantidas

Os gargalos de escalabilidade **não foram resolvidos** pela aprovação técnica:

- F.3: dez cenários históricos bloqueados em 5.000 observações; a F reproduziu
  seletivamente A e Ichimoku, preservando as demais evidências.
- A: canonicalização de 1 MiB atingida após 1.211 provas completas em 2.000 observações.
- E/F: Ichimoku em 2.000 tenta 101.966 entradas modeladas, incluindo 27.958 de reserva
  temporária, acima do teto de 100.000.
- Retenção de vetores, provas, estados, scratch e fontes ainda requer projeto de escala.
- SMA incremental tem contraexemplo de equivalência; float não substitui Decimal aprovado.

Diagnósticos e limites estão em [SF_O12_6F_SCALE_DIAGNOSTIC.md](SF_O12_6F_SCALE_DIAGNOSTIC.md)
e [SF_O12_6F_COST.json](SF_O12_6F_COST.json). A aprovação não homologa produção,
equivalência de plataformas ou capacidade de executar centenas/milhares de estratégias.

## Continuidade autorizada somente como proposta

Acrescenta-se ao roadmap a proposta **SF-O12.6G — Escalabilidade**, antes da O12.7,
organizada em G.1–G.4 no [documento de proposta](SF_O12_6G_PROPOSAL.md).
Nenhuma subetapa G foi autorizada para implementação ou iniciada nesta entrega.

O consumidor operacional futuro deverá deduplicar eventos multitimeframe: A pode
conservar o mesmo valor booleano em decisões inferiores com o mesmo par query/anchor;
D conserva event_identity. Uma consulta repetida ao valor conhecido não constitui
um novo evento. O gate nativo E tem sua política própria de emissão no fechamento.
Essa necessidade fica registrada para a futura interface operacional, sem implementá-la.

Foi autorizada exclusivamente documentação, verificações pertinentes de integridade,
commit e push. Não se alteram runtime, fórmulas, orçamentos ou evidências anteriores.
Sem suíte integral repetida, compilações, backtests, subagentes, merge ou início da O12.7.

A [retomada de 05/12/2026](SF_O12_RETOMADA_2026_12_05.md) preserva o estado e a próxima
autorização necessária. Os trabalhos de hoje encerram após esta publicação documental.
