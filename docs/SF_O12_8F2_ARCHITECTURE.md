# F.2 — integração física e semântica

## Fluxo operacional

1. Fixar admissão completa, perfil balanceado e namespace F.2.
2. Resolver e verificar manifestos/certificados/índices segmentados até o head.
3. Revalidar a fonte A e percorrer Steps em ordem. Resolver cada chunk pelas
   guardas E.6; validar tipo, ordinal e Step.previous. Liberar os Cores antigos.
4. Montar motor transitório com Core certificado e records/extensões B exigidos
   pelos validadores legados. Não reexecutar comandos financeiros históricos.
5. Aplicar a extensão nova por E.5/E.4/D.1/E.1/B; reexecutar somente os novos
   eventos em sandbox B independente e comparar estados, auditorias e raiz F.1.
6. Escrever/reler Step e certificado, com delta de índice ligado ao prefixo.
   Conferir cotas e guarda física; só depois publicar o ponteiro lógico.
7. Liberar motor, bytes temporários e índice expandido, conservando referências
   finas, checkpoint, livros e cursor de auditoria, se houver.

Não é apenas substituir Store.raw. O Store físico possui namespace próprio,
manifestos imutáveis, cadeia de certificados, índices por deltas, validação de
origem/completude/counters, publicação privada e classificação de órfãos. A
montagem passa a ser sequencial, sem carregar todos os Steps/Cores de uma vez.

## Parcelas de residência

| Parcela | Local e duração | Contabilidade |
|---|---|---|
| Fonte, Steps, evidências e certificados anteriores | Arquivo físico imutável | Bytes físicos e registros acumulados |
| Mapa de referências, ordinais e datasets | RAM da sessão | Metadados canônicos, links e registros correspondentes |
| CP corrente e índice não expandido | Referências em RAM, índice físico por deltas | Checkpoint e cinco reservas do índice lógico |
| Índice expandido | Somente durante chamada | Bytes/entradas/cópias conservadoras, descartado ao final |
| Core atual e motor legado | Transitórios durante chamada | Custos A/B/E históricos completos |
| Registros/deltas/quotes da montagem | Transitórios exigidos pelo motor | Reserva acumulada materializada explícita |
| Core histórico não corrente | Liberado após passo da leitura | Scratch máximo do envelope atual |
| Estado anterior e candidato | Durante preparação e verificação | Reservas históricas mais atual/candidato locais |
| Cursor e suas referências verificadas | RAM local | Dois cursores, entradas e links, mesmo saldo global |
| Órfãos/incompletos | Arquivo, sem adoção | Volume físico e registros; sem remoção para recuperar cota |

Fonte original, revisão, calendário, IDs já usados, prioridades, fills, ativações,
cancelamentos, revisões e pools continuam resolvíveis. Nenhuma solicitação é
promovida a confirmação. Os limites estruturais não são removidos por chunking.

## Auditoria e fronteiras

[Contrato progressivo](SF_O12_8F2_AUDIT_CONTRACT.md): fonte/gênese independentes,
cursor emitido localmente e replay B do comando seguinte, sem reaplicar os já
auditados. Resultado/Core novo só são aceitos após comparação independente com
o arquivo. Todas as extensões do alvo são verificadas para concluir a auditoria.

Cada avanço tem seu teto individual e consome o mesmo saldo cumulativo original.
Há repetição de leitura/materialização/validação do prefixo; não se afirma custo
O(delta), baixo tempo assintótico ou ganho de velocidade. A montagem do motor
transitório integral permanece; sua execução financeira anterior não é repetida.

Não há transação durável, reabertura operacional, adoção de órfãos, scheduler,
cache global ou infraestrutura de âncora externa. Defesas contra adulteração
coordenada/rollback dependem de âncora confiável futura. F.3 não foi iniciada.
