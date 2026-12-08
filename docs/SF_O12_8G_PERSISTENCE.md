# G integrada à unidade transacional F.3

O banco G usa application_id próprio `0x53464731` e meta.version G. Isso impede
abertura por gravador F.3 antigo, inclusive conhecendo o namespace completo.
Mantém o mesmo esquema SQL, DELETE/FULL, trava Windows, reserva durável, resolução
de solicitações incertas e unidade de commit do protocolo F.3. Não há segundo banco.

G head é envelope imutável tipado que contém versão, Account, CP financeiro exato,
Routes e Projection. Codec tem lista fixa de DTOs G; sem pickle/importação por dados.
O envelope usa a infraestrutura física existente, sem introduzir fonte financeira.
Seu locator e o marcador `sf-account-reconciliation-head-1` no mapa de referências
integram o snapshot F.3. O snapshot/digest/solicitação/resultado/contadores e as
referências ao estado G são publicados no MESMO commit que o novo CP financeiro.

Uma rota inválida depois da avaliação privada B causa rollback de toda a publicação:
não há head financeiro novo sem posições G correspondentes. Arquivos preparados
ficam órfãos retidos/contabilizados, jamais adotados ou apagados. Falha após reserva
invalida handle e conserva a reserva F.3 de 4M no livro correto.

Recuperação verifica formato G, conta/modelo/revisão/perfil, integridade F.3, envelope
G, CP vinculado e igualdade com a projeção novamente derivada da fonte/certificados.
Recomputar hashes de uma posição falsa não basta: a rederivação a rejeita.
Âncora F.3 liga namespace de conta/modelo/revisão, CP, contadores e snapshot, que
vincula o envelope G. Sem âncora independente, adulteração coordenada de todo um
histórico semanticamente válido continua fora da garantia.

Pedidos incluem comando financeiro, Tape e todas as Routes. Repetição após commit
sem resposta devolve o resultado original sem novos fills, posições, pernas ou
consumo. Antes do commit, conserva o conjunto anterior e permite nova tentativa
após recuperação. Dois subprocessos representativos terminam com os._exit(93)
após preparação SQL e antes da resposta. A matriz F.3 completa não foi repetida.

Resultados de Report inconclusivos permanecem no ledger de requests, cuja raiz
integra o snapshot. O bloqueio é reconstruído desse ledger após restart; não é
flag volátil nem correção da posição. Relato coincidente posterior não o remove.

Auditoria G reexecuta fonte e comandos por C/D/E/B, compara cada resultado/Core e
recalcula posições/pernas independentemente. A auditoria progressiva financeira F
mantém cursor e contadores ao reiniciar. `verified` significa consistência da fonte
confirmada; não significa reconciliação externa conclusiva. Auditor não publica
efeitos financeiros. Cada chamada continua limitada a 4M, sem garantia universal.

Persistem as limitações F.3: prazo absoluto de 120 s incluindo desligamento;
criação sem gênese publicada não é adotada; read_only é inspeção estrutural;
quedas de processo não demonstram perda física de energia; não há autenticação
externa nem execução financeira exatamente uma vez perante corretora.
