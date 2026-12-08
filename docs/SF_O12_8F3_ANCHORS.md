# ?ncoras confi?veis e rollback

Anchor imut?vel vincula vers?o, experimento, revis?o transacional, head, raiz do certificado,
CP sem?ntico, raiz do ?ndice, trabalho operacional/auditoria/combinado, perfil e digest do
snapshot. O snapshot vincula tamb?m a raiz dos resultados/solicita??es. open(trusted_anchor=...)
exige igualdade exata antes de promover a retomada. Cada retomada publica nova revis?o/custos;
portanto obter e guardar a ?ncora nova ap?s cada a??o para a pr?xima compara??o exata.

Teste guarda a ?ncora fora do diret?rio, rep?e c?pia anterior e demonstra rejei??o. Sem essa
refer?ncia independente, a c?pia semanticamente v?lida anterior pode abrir: limita??o expl?cita.
Uma reserva interrompida convertida em custo tamb?m altera a ?ncora; diverg?ncia exige avalia??o
com a refer?ncia independente e diagn?stico do resultado incerto, n?o aceita??o silenciosa.

N?o h? servi?o externo, assinatura, autentica??o remota, HSM ou prote??o contra adultera??o
coordenada do banco, arquivos, ?ncoras e rel?gio. Hash ? v?nculo de integridade, n?o identidade
externamente autenticada. A trava protege escritores cooperantes; n?o c?digo hostil/administrador.
