# SF-O12.8G — reconciliação, netting e hedging

08/12/2026, branch `sf-o12-offline`, base `73200f4b634bb8fe31763d7b7c581cc1dbab2ed2`.
[Autorização integral](SF_O12_8G_AUTHORIZATION.md) preservada byte a byte.
[Aprovação delimitada F.3 e encerramento técnico da F](SF_O12_8F3_APPROVAL.md)
registrados, mantendo as ressalvas históricas. Git inicial limpo, remoto igual
após fetch e fsck sem corrupção; objetos não referenciados foram preservados.

## Resultado delimitado

Contrato opt-in `sf-account-reconciliation-1`: posições e pernas são derivadas
exclusivamente dos negócios admitidos por B. Não há autoridade financeira paralela,
fill inventado, alteração de runtime aprovado ou execução externa.

[Contrato de reconciliação](SF_O12_8G_CONTRACT.md), [netting](SF_O12_8G_NETTING.md),
[hedging](SF_O12_8G_HEDGING.md), [atribuição explícita](SF_O12_8G_ATTRIBUTION.md),
[persistência F.3](SF_O12_8G_PERSISTENCE.md), [recursos](SF_O12_8G_RESOURCES.md).

Netting tem um slot por conta/instrumento/metadados, com aumento, redução,
encerramento e reversão. Cada reversão separa quantidade fechada e aberta; redução
mantém média física e reversão usa o preço do resíduo novo. Médias são razões
exatas de inteiros, sem arredondamento implícito. Hedging conserva posições
independentes e só fecha o alvo explicitamente identificado, preservando as demais.

Pernas lógicas representam entradas e atribuição, sem criar posições netting
adicionais. Routes vinculam fill, intenção, posição, perna e quantidades de saída.
FIFO/LIFO omitido, alvo ausente, excesso, posição incompatível, reutilização
divergente e Close By são recusados. Identidades e relações permanecem auditáveis.

Reconciliação compara negócios completos, preços/unidades, posições, pernas e
quantidades de ordens. Divergência produz diagnóstico tipado, preserva fatos e
permanece inconclusiva após restart; novas publicações financeiras ficam bloqueadas.
Relato coincidente posterior não resolve silenciosamente a divergência. Quarentena
e incerteza B não viram fills; quantidades já confirmadas são conservadas.

## Validação e matrizes

[Validação final](SF_O12_8G_VALIDATION.json) contém a consolidação única após revisão,
IDs e resultado efetivo. Aprovação técnica exige `passed=true`; avaliação humana
continua necessária. São 40 testes novos previstos, preservando os 1.977 IDs anteriores.

| Caso obrigatório | Oráculo/verificação |
|---|---|
| 1. Compra netting 10 | quantidade 10, média 10 |
| 2. Compra adicional 5 a 14 | quantidade 15, média exata 34/3 |
| 3. Venda parcial 4 | quantidade 11, mantém 34/3 |
| 4. Encerramento | quantidade zero, média ausente |
| 5. Long para short | negócio 15 fecha 10 e abre 5 short |
| 6. Short para long | negócio 15 fecha 10 e abre 5 long |
| 7. Duas posições compradas | posições independentes 10 e 5 |
| 8. Compra/venda coexistentes | líquida zero, bruta 20 shares |
| 9. Fechamento parcial específico | p1 fica 6; p2 permanece 5 |
| 10. Fechamento integral específico | p1 zero; p2 permanece 5 |
| 11. Fills múltiplos/cancelamento | executado 7, cancelado 3, pendente zero |
| 12. Negócio repetido | uma identidade consumida, sem novo efeito |
| 13. Incompatível/fora de ordem | rejeição ou quarentena B; sem fill indevido |
| 14. Reconciliação após restart | mesmas posições/IDs, livros crescentes |
| 15. Contas/instrumentos | namespaces distintos e recusa de agregação/fonte não aprovada |
| 16. Atribuição lógica | entradas independentes, saída explícita, uma posição netting |

[Conservação](SF_O12_8G_CONSERVATION.json), [equivalência](SF_O12_8G_EQUIVALENCE.json),
[integridade/atomicidade](SF_O12_8G_INTEGRITY_ATOMICITY.json),
[recuperação](SF_O12_8G_RECOVERY.json), [reconciliação](SF_O12_8G_RECONCILIATION.json).
Os dez cenários F comparam resultados financeiros completos sem custo e replay
integral aprovado; a G é rederivada independentemente e o cursor F é retomado.

A integração usa application_id e versão G próprios sobre a unidade SQL F.3.
Envelope G, CP financeiro, solicitação/resultado, contadores e suas referências
comprometem juntos. Dois subprocessos representativos morrem após preparação SQL
e antes da resposta. Recuperação não duplica negócios/posições/consumo. Também há
reversão netting e fechamento hedging específico persistidos e auditados.

## Medições pequenas, sem curva extensa

[Dados e inventários físicos](SF_O12_8G_MEASUREMENTS.json), configuração DELETE/FULL:

| Modelo | Bytes físicos | Grafo Python | Trabalho operacional | Auditoria | Combinado |
|---|---:|---:|---:|---:|---:|
| Netting | 211.694 | 54.199 | 1.617.770 | 1.098.266 | 2.716.036 |
| Hedging | 212.270 | 54.440 | 1.618.272 | 1.099.528 | 2.717.800 |

Uma operação por modelo, retomada, comparação de informe, auditoria G e cursor F.
Tempos por fase, reservas de posições/pernas/índices, antigo/candidato, custos de
publicação e hashes dos arquivos constam do JSON. Grafo Python não é RSS. Medições
iniciais e de revisão foram preservadas separadamente, sem sobrescrever evidências.
Não houve comparação FULL/OFF ou extrapolação de escala. Cotas não foram ampliadas.

## Preservação, limites e parecer

Os 201 históricos, catálogo 53/30, runtimes e testes anteriores devem estar intactos
na validação final. Roadmap e tracker recebem somente apêndices. A autorização é
integral; novos documentos têm UTF-8 estrito e marcadores textuais verificados.
[Ressalva de acentuação histórica](SF_O12_8G_DOCUMENTATION_INTEGRITY.md) registrada
sem reescrever os documentos anteriores.

Parecer favorável à G **delimitada experimental offline**, condicionado ao resultado
final e à avaliação humana. [Limitações completas](SF_O12_8G_LIMITATIONS.md): fonte
financeira PETR4; um Consumer por experimento; sem agregação de estratégias/fontes;
roteamento declarado por fill; bloqueio inconclusivo sem protocolo de resolução
externa; prazo absoluto de 120 s incluindo desligamento; sem garantia universal
de auditoria, perda de energia, autenticação externa ou execução de corretora.
Prefixo 74 permanece não auditado e históricos parciais não são reescritos.

Sem PnL/margem/patrimônio/risco completos, trailing, break-even, proteção dinâmica,
CAS, scheduler ou cache global. Sem subagentes, MT5/Rico, compilação MQL5, backtests
nativos ou merge. [Preparação H apenas documental](SF_O12_8G_PREPARATION_FOR_H.md).
Commit/push e Git limpo encerram para avaliação humana. H e O12.9 não iniciadas.
