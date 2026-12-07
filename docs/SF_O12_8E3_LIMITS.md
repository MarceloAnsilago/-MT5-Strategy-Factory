# E.3 — inventário fundamentado de limites

Base `e766fec`. [Inventário extraído do código](SF_O12_8E3_LIMITS.json), com hashes,
linhas, constantes e guardas adicionais. Escopo: caminhos operacionais, matemática,
calendário e evidências relevantes; não é enumeração de toda constante do repositório.

## Origem, unidade e natureza

| Limite | Origem verificável | Finalidade/fundamentação encontrada | Classificação |
|---|---|---|---|
| 256 registros/eventos | event_consumption_v1, commit 095b8fe, O12.7A; propagado a memória/transições/A/B/C/D | Limitar retenção, varreduras e candidatos em fixtures operacionais pequenas; coeficientes posteriores somam estruturas distintas | Experimental e proteção estrutural; não limite físico de ordens |
| 100.000 entradas | composition_graph: MAX_VECTOR_CELLS, commit 2e8f78b; preservado na O12.7A | Unidade de memória vetorial na composição, depois somada a reservas operacionais/probatórias com coeficientes próprios | Modelo conservador experimental; não contagem de objetos Python nem RAM medida |
| 512 bytes/célula estimada | composition_graph, 2e8f78b | Estimativa do vetor matemático; 100.000 células equivalem nesse componente a cerca de 48,8 MiB estimados | Coeficiente daquele componente; conversão universal de entradas operacionais seria incorreta |
| 1.048.576 bytes | admission_budget.MAX_HASH_BYTES, commit fa739f1; O12.7A fixa MAX_EVIDENCE_BYTES | Canonicalização/evidências limitadas; dimensão foi reutilizada para retenção/reservas combinadas | Teto canônico experimental e guarda contra material sem limite; não RAM física disponível |
| 2.000.000 trabalho | expressions_v3.MAX_EVALUATION_WORK, 0442bb5; retomado por O12.7A/B | Limitar expansão, cálculos, serializações e verificação com unidades sintéticas | Admissão experimental e proteção de custo; não instruções CPU nem segundos |
| 4.096 referências | Guardas B/C/D.1/E.1 e memória/persistência | Limitar grafos probatórios e índices vivos | Segurança/estrutura adicional independente dos quatro tetos |

Não foi localizada calibração física universal que torne 256/100.000/1 MiB/2 M
valores definitivos para a Factory. Há justificativa de contenção e contratos
experimentais aprovados, não demonstração de saturação da máquina nesses números.
A origem Git identifica onde a regra foi introduzida; não prova sua suficiência
para novas cargas. Nenhuma constante aprovada foi alterada nesta entrega.

## Limites adicionais relevantes

| Caminho | Guarda vigente | Consequência para perfis futuros |
|---|---|---|
| events.encoded / digest | 1 MiB por valor canônico, inclusive em hashes auxiliares | Elevar o Budget não eleva esse teto; pode ser o próximo bloqueio |
| B fixtures | 1–8 fontes, até 128 linhas totais; fixture individual ≤128 | Histórico financeiro não cresce indefinidamente só por aumentar records |
| C/D Tape | ≤128 observações | Curva de 128 operações usa admissão+127 observações, atingindo essa fronteira |
| D.1/E.1 replay | ≤8/32 operações nas fachadas aprovadas | Laboratório tem harness próprio até 128; não ampliou as fachadas |
| Fonte A/B/D.1 | ≤8 batches; specs/ordens por entrada limitados | Perfis maiores não homologam fontes maiores; laboratório reconstrói a mesma fonte pequena |
| D admissão | 1–4 tickets únicos | Crescimento medido não demonstra carteira multiativo/multiordem arbitrária |
| Identidades | 256 bytes por identificador; sequência de comando 0–100.000 | Segurança de entrada/causalidade; não deve crescer automaticamente com RAM |
| E.2 | 1–4 alvos e 1–16 provas | Limite estrutural do comando parcial, não dimensão geral da Factory |
| Memória O12.7B | registro 8 KiB, sinal 32 KiB, 8 observações, consulta 32 nós/profundidade 8 | Guardas contra explosão/entrada patológica, a preservar/revalidar separadamente |
| Transições O12.7C | 8 estados, 16 regras, 8 inputs/aliases, 128 audits, audit 32 KiB, cadeia=1 | Parte do contrato operacional; perfil de recursos não muda semântica ou número de transições |
| O12.7D | banco 4 MiB, 16 namespaces, 128 commits, 256 fontes, 4.096 linhas/referências | Armazenamento persistente atual continua separado; não foi migrado para ordens |
| Codec O12.7D | profundidade 48, strings 8.192, inteiro 256 bits | Proteções de decodificação, não limites de capacidade a remover em bloco |
| Admissão matemática | documento 64 KiB/4.096 itens/profundidade 32/string 8.192; hash individual 128 KiB | Segurança de expansão/canonicalização independente do histórico operacional |
| O12.6G.2/G.2.1 | 32.768 registros, segmento 128 KiB, 1 MiB total, memória 100.000, trabalho 2 M | Demonstra que contagens dependem da representação; não autoriza transferir cotas entre runtimes |
| Calendário | 3.660 dias, 50.000 intervalos e caches de planos limitados | Segurança de compilação/consulta; não foi aumentado para medir operações |

## Por que os bloqueios mudam

D.1 cobra proprietário retido e candidato B privado em conjunto. Na E.2,
160 registros antigos +103 do candidato =263 antes de novo B.apply. O número
inclui estados, fixture/índice, auditorias com coeficiente 2, envelopes e referências
a deltas; não são 263 ordens nem objetos necessariamente distintos. Essa reserva
é conservadora e protege atomicidade, mas acopla tamanho histórico a capacidade
de uma operação pequena. A reserva ainda cresce depois da preparação.

E.1 reduz buffers integrais de selagem, mas mantém material original, fixtures,
envelopes e verificação histórica. Portanto bytes melhoram sem eliminar registros,
trabalho ou entradas. Trocar só 256 por um número maior libera a reserva inicial
e expõe a seguinte barreira de bytes. Não há evidência de que elevar apenas um
teto produza solução de escala.

## Medida física versus orçamento

GlobalMemoryStatusEx mede RAM total/disponível do host no instante. WorkingSet
é residência do processo; PeakWorkingSet é pico desde o início do processo,
não pico exclusivo de um cenário. PrivateUsage é compromisso privado, não RAM
residente; PeakPagefileUsage também não é equivalente a RSS.

Tracemalloc mede alocações Python no intervalo instrumentado, excluindo nativos
e objetos anteriores ao start. O grafo alcançável por sys.getsizeof conta objetos
Python distintos por identidade, exclui código/módulos e não mede buffers nativos.
Comprimento JSON é volume lógico canônico expandido. Budget.bytes soma reservas
probatórias/retidas/temporárias conforme o contrato; não é nenhuma dessas medidas
físicas. Trabalhos sintéticos e tempos perf_counter são registrados separadamente.
