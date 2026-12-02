# SF-O11.3B.1 — Homologação integrada controlada

Em 02/12/2026, na branch `sf-o11-offline`, origem `192502f`, foi concluído o canário expressamente autorizado: **uma compilação fresca e um backtest real, uma tentativa, zero retries e zero paralelismo**. Implementação congelada no commit `d252ee4`. Propõe-se o encerramento técnico da SF-O11 para avaliação, limitado ao escopo demonstrado. Não há aprovação genérica de produção ou início da SF-O12.

## Preservação e readmissão

Antes da preparação, Git estava limpo e sincronizado com `192502f`. A operação interrompida `sf-o11-3b-cas-canary-1` foi conferida novamente: zero compilações, backtests, reservas e consumos; tabelas `pilot`, `cas_canary` e `events` vazias. Seus 82 arquivos, incluindo marcadores, hashes, ledger e chave DPAPI, foram inventariados e novamente conferidos após o canário. Os 201 arquivos históricos também permanecem iguais aos hashes preexistentes. Nenhum registro foi resetado, excluído ou reancorado.

A sucessora explícita `sf-o11-3b-1-cas-successor-1` usa a raiz protegida nova `SFO11CASCanarySuccessorV1`, artefatos `artifacts/sf_o11_3b_1_20261202/` e worker `runs/sfo11_cas_successor/`. O fingerprint do inventário predecessor é `598106e0807d94741f6c697e5d3de899594a8fdee0edf4b3324eb2ec7b1b16cb`. Esse vínculo, o hash do preflight e o hash da nova aceitação offline integram o escopo autenticado do produtor. Os marcadores anteriores permanecem intactos.

`cas_native_readmission.py` configura instâncias privadas do adaptador e orquestrador existentes. Reutiliza produtor, preparador, política, validadores, autenticação, worker, backend, executor e coletor oficiais. Os arquivos dos verificadores históricos não foram alterados. Não foi criado outro agendador ou executor.

## Preflight e testes antes da autoridade

O preparador oficial materializou o pacote novo com `manifest.json`, validado antes de inicializar a autoridade sucessora. Manifesto `d33acf79c29d5bde5483b28f32494875742e78e157419dcd658d9c7afc169c35`, fonte `1d2c22a8232b4fcd245c73fd0c1ea49fee2d2b635a1807f6d69a6b0b51564c67`, candidato EMA 5/20 `g1_7c8b8c987b584dbb`. Foram conferidos cenário, compilador real, sete dependências e caminhos efetivos, incluindo ancestrais/reparse e hardlinks. O preflight completo exportou e validou os oito inputs pelo contrato `sf-compilation-cas-2` em CAS temporário, sem conceder autoridade nativa.

**25 testes pertinentes passaram em 15,823 s:** nove de readmissão e dezesseis do adaptador corrigido. Cobrem pacote preparado versus pasta de especificações, drift de compilador/dependências, adulteração de preflight, vínculo predecessor, preservação de chave/ledger, reservas anteriores não vazias, inicialização bloqueada antes do preflight e controles MAC/consumo/worker existentes. Regressóes históricas inalteradas não foram repetidas. Pins e resultados estáo no marcador novo `preparation/offline_tests.json`.

## Execução observada

Run: `local_c4452056edd66dc06147b15381e53a15`; invocação: `e4e0a462477c4f93af18d2031ac736f2`.

| Fase | Tempo observado | Teto |
|---|---:|---:|
| Preflight e preparação nativa | 6,171 s | 120 s |
| Compilação e autenticação CAS | 10,063 s | 60 s |
| Vínculo e plano | 2,062 s | saldo da preparação |
| Renovação demo | 11,672 s | 60 s |
| Worker, controle e captura | 44,141 s | lote 300 s / tarefa 180 s |
| Validação | 11,937 s | 120 s |
| Operação total | **86,046 s** | **900 s** |

O relógio global abrange a operação nativa controlada; preparação/testes offline prévios e documentação posterior são separados. A reserva global de 240 s ficou disponível. MetaEditor dedicado build 6363, SHA `903471761004f637ff0b884aeb77edbe8aeceeaa4ea6782cf2d625e8ca183a05`. A captura preserva código de saída **1**, uma invocação, zero erros/avisos, ausência prévia de EX5/log, timestamps frescos e identidade antes/depois. A divergência foi tratada por revisão autenticada somente nesse escopo, sem mudar recibos 1.0 ou política histórica. EX5 novo SHA `d089e81edfdbf42912c5d5f5a49c65bffb26f343ef9a592b5a77069850d7f2c2`; log novo SHA `9d4f201d8f3241259aa0188c654c151b51761ceab9fff164c25a9f04d34096ca`.

Cenário preservado: EURUSD/M5, 01/11/2023 até 02/11/2023 exclusivo, M1 OHLC, USD 10.000, alavancagem 1:1, lote 0,01 e atraso solicitado zero. A renovação demo ocorreu imediatamente antes do worker, sem EA/tester; identidade verificada, idade da prova 7,650 s, TTL 900 s, envelope reservado 300 s e margem 60 s. O atraso efetivo continua não verificável pelo comparador.

O worker e executor oficiais concluíram uma tentativa, captura selada atribuída ao ledger e ao mesmo run. A consulta independente do ledger sucessor mostra `cas_canary(consumed=1, closed=1)`. O `pilot` original registra emissão (`issued`, `dispatched=0`): nessa ponte o despacho é controlado exclusivamente pelo consumo CAS autenticado, não pelo token de despacho legado. Dois eventos de compilação foram registrados. Uma chamada posterior de consumo e um token com MAC adulterado foram recusados, sem construção de outro backend. Não houve segunda operação nativa.

A visão nova `Compile_e4e0a462477c4f93af18d2031ac736f2` foi encerrada após autenticação; a revalidação CAS e a coleta selada foram repetidas por materialização somente leitura e mantiveram o resultado. Fonte, EX5, log, envelope, captura e attestation persistem; não há snapshots locais duplicados na nova saída.

## Armazenamento efetivamente observado

O bootstrap lê snapshots históricos sem modificá-los. São oito objetos únicos (70.370.762 bytes de conteúdo), oito referências iniciais e depois dezesseis referências. O canário não acrescentou objetos de compilador/dependências: apenas referências/diário.

| Medida | Bytes |
|---|---:|
| Bootstrap CAS lógico, incluindo metadados | 70.384.722 |
| CAS final lógico | 70.392.809 |
| Incremento lógico real do CAS semeado | **8.087** |
| CAS final alocado em streams | 70.406.872 |
| Snapshots legados equivalentes observados: lógico / alocado | 70.370.762 / 70.381.568 |
| Raízes persistentes próprias inventariadas, alocado | 72.145.864 |
| Pico alocado observado nos checkpoints do adaptador | 213.053.064 |
| Pico conservador com captura/recibo externos e metadados tardios | **213.367.808** |

O diário avança de sequência 33 para 49; o relatório conserva ambos os heads e inventários. Comparar o incremento lógico de 8.087 bytes ao conjunto equivalente mostra redução incremental de aproximadamente 99,9885%; a duplicação evitada é o contrafactual de persistir outro conjunto legado, não uma cópia criada para medir. O bootstrap frio custa aproximadamente 70 MB e não foi amortizado globalmente por um único canário. Nenhum histórico foi apagado para produzir economia.

A alocação física inicial do CAS não foi isoladamente amostrada; não se afirma incremento físico exato de 8.087 bytes. A alocação final é medida via `AllocationSize`. O inventário persistente inclui artefatos, trust/CAS, worker, captura externa e recibo independente; a sub-raiz CAS não é somada duas vezes. O checkpoint operacional também acompanha crescimento de instalação/data folder/agente.

Limitação encontrada na auditoria: o rastreador original omitia a raiz externa `runs/local_<runid>` e o recibo independente. A auditoria complementar adiciona conservadoramente toda sua alocação final, mais comparação/resultado tardios, ao maior checkpoint. O total de 213.367.808 bytes continua abaixo de 512 MiB; CAS abaixo de 256 MiB e espaço livre observado 343.406.514.176 bytes, superior a 2 GiB. Esses valores não são pico contínuo do SO: não incluem diretórios/MFT, temporários globais ou alterações entre checkpoints. Inventários precedem os pequenos relatórios finais da auditoria; os documentos Git não entram como streams nativos. Recomenda-se incorporar as duas raízes ao rastreador antes de qualquer nova homologação, sem nova execução nesta etapa.

## Métricas e limites de comparabilidade

Os valores observados coincidem com a referência SF-O10: lucro líquido USD 1,50; bruto +6,50/-5,00; fator 1,30; 11 trades, 22 ordens/deals; saldo 10.000 → 10.001,50; sete ganhos/quatro perdas; drawdowns absolutos do relatório de balanço 1,03/equity 1,83; relativos 0,03%/0,05%; comissão e swap observados zero. A qualidade de histórico reportada é 100%, sem certificar origem/cobertura.

A reconciliação permanece `partial` / `inconclusive` (23 verificações coincidentes e 29 indisponíveis), e a comparação `conditional`. Contextos efetivos de agentes, configuração, custos e conteúdo do histórico não são integralmente confirmados; posições permanecem indisponíveis. Os deltas do comparador ficam nulos. Coincidência de valores não é certificação financeira, de custos, histórico ou equivalência integral.

## Encerramento proposto e limitações

Propõe-se aceitar o encerramento técnico da SF-O11 para o armazenamento/integridade offline previamente aprovado e este canário nativo finito integrado. A decisão de encerramento cabe à avaliação do usuário. Não se amplia limite nativo, não se autoriza produção geral nem novos candidatos/tentativas. SF-O12 não foi iniciada.

Mantêm-se as limitações da revisão 3A: confiança local em código revisado, Windows/ACL/DPAPI, usuário e compilador pinados; ausência de proteção contra administrador/kernel comprometido ou código hostil arbitrário sob o mesmo usuário; rollback coerente exige âncora externa; notificações não são transação contra processo hostil. Não há garantia de falha física de energia, filesystem remoto ou throughput nativo em escala. A limitação anterior de symlink real indisponível não foi alterada. Nenhuma política de limpeza foi contornada; fixtures bloqueadas não foram tocadas.

Consultas finais: zero processos dedicados ativos e ausência de `.sf_local_tester.lock`; autorização sucessora consumida/fechada, sem reserva operacional pendente. A namespace predecessora continua intacta e sem consumos. Não foram usados MCPs, subagentes, conta real, Rico, GeraSet ou Uni.mql5.

Evidências publicáveis e hashes: [SF_O11_3B_1_EXECUTION.json](SF_O11_3B_1_EXECUTION.json). Artefatos completos permanecem locais na namespace sucessora; chaves DPAPI e bancos privados não são publicados. Implementação e documentação serão publicadas por commits na mesma branch, sem merge automático. Entrega encerrada para avaliação.
