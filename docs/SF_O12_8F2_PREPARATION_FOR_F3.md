# Preparação F.3 — somente documental

A integração F.2 não é autorização para persistência transacional. Nenhum código
F.3/G/H/O12.9 foi iniciado. Aprovação humana continua necessária para outra etapa.

Interfaces disponíveis para futura decisão:

- Checkpoint canônico, namespace/admissão, raízes lógica/física e índice segmentado.
- Store vivo com livros monotônicos e âncora explícita; cursor progressivo ligado
  ao alvo exato e ao estado já verificado.
- Publicação local depois de preparar, verificar, escrever, selar e reler candidato.
- Referências imutáveis e distinção entre envelope selado, prefixo publicado e órfão.

Uma futura autorização precisará definir uma transação única e durável para
estado, head, índices e contadores; protocolo de interrupção abrupta e resposta
incerta; identificação de tentativa/solicitação que sobreviva ao processo;
âncora externa confiável e proteção contra rollback; política verificável de
isolamento/remoção de órfãos sem adoção automática; e continuidade após reinício
sem duplicar efeitos. Fsync de arquivos isolados não fornece essas garantias.

AuditDiagnosis/audit_view não são sessão restaurada. Cursor e autoridade de
emissão são locais e voláteis. Copiar um digest ou abrir o diretório não autoriza
novas operações. Mudanças de unidade de registros, coeficientes ou cotas também
exigem decisão explícita própria, não se tornam autorizadas pela F.3 documental.
