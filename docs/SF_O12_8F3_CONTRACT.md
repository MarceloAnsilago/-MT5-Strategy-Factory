# sf-transactional-checkpoint-1 ? contrato versionado

08/12/2026. Sucessor experimental offline, opt-in, Windows/Python/SQLite local.
Implementa??o: strategy_factory/transactional_checkpoint_v1.py. Exige simultaneamente
BALANCED, EXPERIMENTAL, opt_in=True, identidade expl?cita do experimento e diret?rio novo.
Nenhum runtime aprovado ? modificado. B continua a ?nica autoridade financeira.

API: Session.create(source, directory, experiment=..., profile=BALANCED,
resources=EXPERIMENTAL, opt_in=True, market=False); Session.open com os mesmos v?nculos.
apply(command, tape, request_id=..., expected_checkpoint=...) retorna o Result tipado
original ap?s commit. A repeti??o exata retorna esse mesmo Result, inclusive seu custo
original; cumulative_work inclui o custo adicional de resolu??o. N?o retorna novo fill.
begin_audit, advance_audit, audit_view e view tamb?m exigem request_id.
close encerra o handle. Falha ap?s reserva invalida o handle: reabrir e repetir a identidade.

SQLite publica numa ?nica transa??o: snapshot tipado do Store, refer?ncias f?sicas,
head, CP, certificado, ra?zes probat?ria/?ndice, IDs consumidas, RecordHead, high-water,
cr?dito, cursor/alvo/recibos e livros, revis?o e resultado/v?nculo de solicita??o.
O snapshot conserva a fonte por refer?ncia a envelopes completos, datasets, admiss?o,
perfil e todos os Steps; n?o serializa motor execut?vel ou Book vivo. Codec seguro
O12.7D/E.6/F.1 com lista fixa ampliada apenas pelos DTOs F.2.1 e cursor. Sem pickle,
importa??o dirigida por dados, migra??o ou ado??o de arquivos de outro experimento.

Persist?ncia reutiliza sqlite3, DELETE/FULL, PRAGMA de identidade/vers?o, esquema exato,
quick_check, cache de 64 KiB e BEGIN IMMEDIATE da arquitetura O12.7D. N?o reutiliza suas
sess?es matem?ticas como autoridade financeira. Uma trava Windows msvcrt por diret?rio
cobre inclusive o intervalo entre reserva dur?vel e transa??o de publica??o.

Read_only abre SQLite mode=ro e envelopes existentes. Oferece CP/?ncora e diagn?stico
estruturais; n?o promove autoridade operacional, n?o recupera hot journal nem permite
opera??es, auditoria sem?ntica ou publica??o. Inspe??o n?o equivale a replay verificado.
O custo de leitura estrutural ? medido em RAM; read_only n?o pode publicar esse custo.
Reabrir em escrita ? necess?rio para continuidade operacional e d?bito dur?vel.
Helpers mutadores verificam a guarda antes de efeitos. A fronteira n?o ? uma ACL contra
c?digo hostil que altere atributos privados ou invoque runtimes antigos por fora da API.
