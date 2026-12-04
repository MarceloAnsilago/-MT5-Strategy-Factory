# SF-O12.6F — Alternativas e recomendação

Diagnóstico de 04/12/2026, exclusivamente documental. Nenhuma alternativa abaixo foi
integrada ao runtime, e O12.7 não foi iniciada.

## Comparação arquitetural

Esforço S/M/L/XL é relativo ao projeto, sem compromisso de prazo. Precisão e rastreabilidade
são critérios de aceite, juntamente com tempo e memória.

| Alternativa | Benefício / tempo e memória | Complexidade, risco e compatibilidade | Precisão e rastreabilidade | Esforço, dependências, migração e rollback |
|---|---|---|---|---|
| A. Integral atual | Referência estável e auditável; sem migração. Custo cresce com histórico × buffers/provas | Baixa mudança; limites já impedem alguns casos em 2.000/5.000 | Mantém fórmulas/identidades congeladas | S para manter; nenhuma migração; rollback trivial. Não resolve escala |
| B. Retenção por demanda | Liberar vetores após último consumidor; reduzir scratch e memória quente | Análise de liveness, consultas históricas e aliases; risco de apagar valor ainda requerido | Exigir backing resolvível e os mesmos resultados/availability | L; depende de plano de demanda e grafo de prova; opt-in futuro, manter integral como referência/rollback |
| C. Incremental com estado | Atualizar novos candles em vez de reconstruir todo prefixo; memória matemática limitada | Estados e sementes por fórmula, gaps e revisões; equivalência SMA já refutada no protótipo amplo | Mesma ordem Decimal e domínio, checkpoint verificável; não aceitar simples tolerância | XL para catálogo completo; iniciar por kernels selecionados em contrato separado; comparação paralela e retorno ao integral |
| D. Segmentos/checkpoints | Tirar provas históricas e valores frios da RAM sem descartá-los; replay por segmento | Dependências transfronteiras, estado e custos de leitura/verificação | Checkpoint assinado por hash não basta: resolução do prefixo e replay do estado | L/XL; formato versionado e auditoria; nenhuma alteração CAS autorizada aqui; opt-in e reconstrução integral como rollback |
| E. Compartilhar entre candidatos | Reusar dados e indicadores equivalentes; experimento 100 candidatos tem 400→11 dependências | Invalidação, limites cumulativos, isolamento e chave completa | Provas por identidade compartilhada com payload; não compartilhar origens/calendários incompatíveis | L; depende de B/D e admissão do conjunto; cache de produção separado e opt-in; desligar sem alterar estados operacionais |
| F. Híbrida B+C+D+E | Combina menor retenção quente, atualização e prova persistente | Maior coordenação; risco de redesenho amplo se não for dividido em marcos | Catálogo de equivalências por fórmula; integral permanece oráculo | XL total, em etapas autorizadas separadamente; versões e rollback por marco |

O protótipo de interning demonstra integridade/resolução de payloads completos, não
um formato final de prova nem implantação de armazenamento. O protótipo EMA demonstra
casos exatos, não equivalência universal. A diferença SMA impede substituição automática.
Também não há demonstração de que descongelar o teto de scratch seria seguro.

## Continuidade obrigatória: recomendação 2

**Recomenda-se criar uma subetapa específica de escalabilidade antes de O12.7**, sujeita
a autorização humana própria. A validação funcional permite propor encerramento técnico
da F; não encerra as pendências de escala nem homologa produção. O nome e o escopo final
da subetapa devem ser aprovados, sem início automático.

Motivos: o bloqueio Ichimoku ocorre em 2.000 antes de qualquer pass de kernel; A continua
bloqueando a 1.211 provas, e os dois diagnósticos F.3 em 5.000 confirmam retenção/scratch.
Construir memória operacional sobre uma política de retenção ainda indefinida aumentaria
o custo da migração e poderia congelar referências cujo armazenamento não foi dimensionado.

Marcos candidatos para uma autorização futura, sem implementação nesta F:

1. Definir grafo de demanda, liveness e orçamento de scratch com demonstração das
   alocações reais; critérios positivos/negativos para cada kernel escolhido.
2. Propor registros/provas segmentadas resolvíveis, sem apagar evidência nem alterar
   contratos antigos; verificar integridade e replay por prefixo.
3. Avaliar um conjunto mínimo de estados incrementais, com seed, warmup, precisão,
   lacunas e checkpoint testados contra o integral. A SMA precisa de contrato explícito
   se a ordem de operações mudar; não passar divergência por tolerância arbitrária.
4. Demonstrar o caso Ichimoku de 2.000 e o consumidor A sem truncar histórico ou elevar
   cotas; depois escolher critérios progressivos em 5.000/10.000. Níveis maiores continuam
   diagnósticos até que dataset, calendário, prova e estado também estejam incluídos.
5. Somente após um marco de retenção/identidade aprovado, autorizar O12.7 com a interface
   de memória operacional fixada. A etapa futura terá de preservar isolamento por estratégia.

Consequências das demais opções: (1) avançar diretamente para O12.7 seria admissível
apenas com domínio offline pequeno e marco bloqueante de escala antes de qualquer
homologação, mas acumula dívida de interfaces; (3) correções limitadas de scratch/provas
podem ser um primeiro marco, mas não resolvem sozinhas fonte M1 e retenção histórica;
(4) suspender todo avanço funcional não se justifica pelos 28 casos aprovados e pela
ausência de defeito sistêmico de causalidade encontrado. Suspender implantação em escala
continua necessário. Nenhuma opção foi executada automaticamente.

## Interfaces para O12.7 — somente preparação

Consumidor futuro precisará distinguir `Evaluation.status`, valor tipado, identidades
de expressão/atribuição/fórmula, dataset/calendário/revisão, candle de origem, fechamento,
confirmação, instante de disponibilidade, evento nativo e referências de prova resolvíveis.
False, Missing e erro não são eventos equivalentes; chamadas repetidas do mesmo evento
superior não podem criar entradas duplicadas.

| Conceito operacional futuro | Dependência de ferramentas atuais | Interface/decisão ainda necessária |
|---|---|---|
| Memória/candle de sinal | Evento causal e snapshot de preço/indicadores | Política de captura, expiração, revisão e chave por estratégia |
| Preço de entrada, stop e risco iniciais | Referências matemáticas e unidades | O12.7 captura; O12.8 execução/preço realizado; O12.9 risco/gestão |
| Estado/lucro da posição | Não são estados de indicador | Eventos reais de execução, custos, quantidade e moeda; etapas operacionais próprias |
| Barras desde entrada, eventos e contadores | Slots esperados e identidade de evento | Definir relógio, fronteiras, reinício e eventos idempotentes |
| Referências congeladas | Zonas/estruturas D e provas de origem | Duração operacional, ownership, resolução durável e isolamento |
| Independência entre estratégias | Identidade de fórmula/dados pode ser compartilhável | Estado de negociação nunca compartilhado; persistência e replay próprios |

EMA/SAR/ADX e seus checkpoints são **estado matemático**. Eles não representam posição,
sinal pendente, ordem executada ou risco. Esta F não implementa nenhum desses estados
operacionais nem uma máquina de negociação.

## Viabilidade conceitual MQL5

| Capacidade | Classe de tradução candidata | Incompatibilidades / prova pendente |
|---|---|---|
| Aritmética, comparação e booleanos | Direta, com funções auxiliares para tipos/Missing | `double` não garante ordem/precisão Decimal; avaliação estrita deve ser preservada |
| Condicionais | Funções auxiliares estritas | Curto-circuito/branch preguiçoso implícito mudaria disponibilidade |
| Indicadores simples/compostos | Buffers e/ou estado incremental | Seeds/métodos/offsets e variantes proprietárias não são equivalências automáticas |
| Histórico e AtOffset | Buffers/indexadores | Indexação reversa, observado versus gráfico e exclusão do candle analisado |
| Temporais e sequências | Funções auxiliares e janelas/estado matemático | Relógio nativo, gaps, identidade de evento e repetição em timeframe inferior |
| Pivôs/fractais e interações | Buffers, funções auxiliares e registro de confirmação | Confirmar em t+R, conhecer nível na abertura, congelar zona original |
| Sessões/seleções/period_ref | Dependente de calendário e dados específicos | IANA/TZif/revisão não equivalem a horário do servidor; pausas e DST precisam de fonte |
| Volume/RVOL/OBV/VWAP | Dependente de dados, buffers e origem | Tick volume e quantidade real não são intercambiáveis; volume financeiro não inferido |
| Ichimoku causal | Buffers e funções de alinhamento explícito | Deslocamento de desenho não autoriza acesso futuro ou conhecimento antecipado |
| Grafo de prova, precisão e checkpoint integral | Tradução ainda não demonstrada | Necessita arquitetura e homologação próprias; custo e rastreabilidade não demonstrados |

Nenhum MQL5 foi gerado, compilado ou executado; nenhuma equivalência MT5, Profit ou
TradingView foi declarada. Esta tabela é análise conceitual, não validação nativa.
