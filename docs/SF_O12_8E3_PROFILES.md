# E.3 — proposta versionada de perfis, sem ativação

Proposta `sf-capacity-profiles-proposal-1`. Valores abaixo são envelopes iniciais
de engenharia, sujeitos a revisão humana e calibração por carga. Não são nova
API aprovada, licença para remover guardas estruturais ou homologação de produção.

| Perfil proposto | Registros residentes/candidato | Entradas por operação | Bytes combinados/operação | Trabalho/operação | Trabalho acumulado/experimento | Histórico canônico separado |
|---|---:|---:|---:|---:|---:|---:|
| Desenvolvimento/regressão histórica | 256 | 100.000 | 1 MiB | 2 M | 2 M no replay | 1 MiB aplicável vigente; sem arquivo novo |
| Experimento individual | 1.024 | 200.000 | 4 MiB | 4 M | 64 M | Até 16 MiB propostos, mantendo fonte/provas/índices e retenção quente contabilizados |
| Backtest offline prolongado | 4.096 | 1.000.000 | 32 MiB | 8 M | 256 M por execução inicialmente | Até 1 GiB proposto, exigindo backing segmentado verificável e limites de leitura/replay |
| Descoberta em lote | Perfil individual por candidato | Limite por candidato mais reserva global | Reserva global explícita | Trabalho por operação mais total de lote | 256 M por lote piloto | 128 MiB total proposto; nenhum descarte de prova por candidato |

Para lote, propor residência global de min(25% da RAM disponível na admissão,
2 GiB), interrupção se RAM disponível cair abaixo de 1 GiB e primeiro piloto
sequencial. Não se implementou scheduler, paralelismo ou cache compartilhado.
Não se demonstrou capacidade de milhares de candidatos. Valores de backtest/lote
não foram ativados nem ensaiados neste trabalho.

## Fundamentação e consumo

O caso E.2 precisa mais que 263 registros: há reserva velha/candidata e eventos
adicionais após a preparação. O envelope 1.024 permite margem para essa pequena
carga e é avaliado junto com 4 MiB/200.000 entradas, em vez de aumentar só records.
O controle negativo records-only demonstra por que isso é necessário. O custo
completo de confirmação no perfil balanceado é medido, não estimado pelo excesso
histórico de sete registros.

4 MiB cobre aproximadamente quatro vezes o material de cerca de 1,1 MiB medido
no fechamento E.2. 200.000 entradas dá margem ao pico de cerca de 65 mil da
confirmação, sem declarar equivalência com RAM. 4 M por operação preserva um
interruptor para trabalho grande; 64 M acumulados permitem observar uma sequência
pequena sem transformar cada novo comando em experimento independente.

O teto histórico de 2 M por replay é útil para regressão limitada, mas, aplicado
como duração total indefinida de um experimento, garante encerramento após um
prefixo curto. Separar duração total e trabalho por operação é mudança de contrato
a avaliar, não reposição silenciosa de Budget. Todos os custos continuam somados.

Perfis de 32 MiB/1 GiB são **hipóteses**, não extrapolações de throughput ou de RAM
a partir da sonda. Precisam de índices compactos, retenção quente/fria, codec,
restore e replay próprios; as guardas atuais de hash 1 MiB, Tape/Fixture 128 e
referências 4.096 continuam impedindo adoção direta. A matemática integral e seus
limites também precisam de admissão independente.

## Proteções e critérios de interrupção

Perfis devem ser imutáveis/versionados, incluídos no manifesto do experimento e
validados antes de reservar recursos. Mudança de perfil durante uma execução
exige novo contrato verificável; não permite reapresentar operação bloqueada com
budget zerado. Crescimento do histórico permanece debitado ao experimento.

Proposta: barrar admissão se não houver reserva física disponível; limitar entradas,
bytes, referências, registros, profundidade e tamanho individual mesmo com RAM
ociosa. Interromper por deadline físico, RAM privada/RAM livre, quota de histórico,
trabalho acumulado ou impossibilidade de verificar/reproduzir o resultado. Bloqueio
não pode publicar candidato ou apagar histórico. RAM livre não prova segurança.

O laboratório E.3 usa salvaguardas mais restritas: processo privado ≤256 MiB,
RAM disponível ≥512 MiB, 120 s por sequência/replay e até 128 operações. Os contadores
de trabalho/entradas/bytes continuam modelados com os coeficientes aprovados.
As guardas físicas são consultadas entre operações; não preemptam uma chamada
em execução nem oferecem deadline de tempo real. Guardas estruturais/modeladas
continuam limitando cada chamada; os ensaios medidos ficaram longe dos tetos físicos.

Compatibilidade: os testes/runtimes históricos continuam com os valores anteriores.
Somente clones de instâncias do laboratório recebem validadores de recurso locais.
Nenhuma classe global, constante aprovada, regra financeira ou CAS é alterada.
Uma futura ativação dos perfis exige autorização e contratos/fachadas novos.
