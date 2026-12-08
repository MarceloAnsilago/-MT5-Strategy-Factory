# Integração sucessora F.2.1

API: `Session(source, directory, profile=BALANCED, resources=EXPERIMENTAL,
opt_in=True, market=False)`. Diretório novo; nenhuma adoção automática da F.2.
`apply` e aliases preservam comandos financeiros aprovados. `last_cost` informa
o custo completo; o Result conserva o custo do produtor histórico.

`resume(store, cp, trusted_anchor=..., resources=EXPERIMENTAL, opt_in=True)`
reutiliza somente Store local vivo e seus livros. CP antigo não pode restaurar
autoridade operacional. `begin_audit(cp)` pode escolher um checkpoint anterior
realmente emitido pelo Store, mantendo o head operacional atual. `advance_audit`
reexecuta a próxima extensão independentemente; `audit_view` devolve diagnóstico,
sem sessão restaurada. Outro alvo só inicia após conclusão do atual.

## Caminho e representação

1. Validar recursos, namespace, Anchor e pisos lógicos imutáveis.
2. Ler certificados e Steps; conferir cadeia, recursos/crédito, IDs, quote-prefix
   e root do índice por merge progressivo. Não construir um segundo mapa completo.
3. Revalidar A e montar o motor transitório com o Core certificado e dados que
   os validadores legados exigem. Não reaplicar comandos financeiros anteriores.
4. Preparar o comando novo por E.5/E.4/E.1/D.1/B e conferir eventos novos pela F.1.
5. Acrescentar bloco imutável de índice compartilhando a base, escrever/reler Step,
   conferir crédito de auditoria e publicar certificado somente após limites/guardas.
6. Liberar motor, payloads e índice expandido; manter referências finas e livros.

Mantêm-se integridade, normalização, causalidade, IDs, revisões e preservação de
fills/prioridades. Solicitação de cancelamento não implica confirmação.

A auditoria tem motores privados e livro próprio. Seu cursor liga versão/recursos
por namespace, alvo, fonte, raízes, fronteira, segmentos verificados, estado e IDs.
Cada avanço compara resultado/Core novo com o arquivo após replay B. Recibo final
é evidência física, não persistência transacional do cursor ou da autoridade.

## Trabalho ainda repetido

A leitura dos Steps ocorre na verificação dos IDs/certificados e na montagem do
motor. A fonte A continua revalidada por chamada. Há hashing/merge e validações
de prefixo. Não foi introduzido cache global ou confiança em timestamps para
omitir leitura. Compartilhamento imutável elimina cópias de linhas, não o trabalho
histórico inteiro. O gargalo cumulativo operacional remanescente é explicitado.

Não há transação durável, continuidade após queda, scheduler ou proteção contra
adulteração coordenada sem âncora externa. As guardas read_only protegem as entradas
sucessoras, não código hostil que contorne a API escrevendo no filesystem.
