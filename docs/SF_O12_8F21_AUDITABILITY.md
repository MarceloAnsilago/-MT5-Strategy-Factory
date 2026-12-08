# Auditabilidade: crédito conservador e limites da garantia

Antes de publicar um prefixo de N extensões, a sucessora exige crédito de
auditoria disponível de pelo menos **(N+2) × 4 milhões**. Esse número é gravado
no certificado e conferido ao reler sua cadeia. Recursos e ordinal são vinculados
à origem; N é limitado a 128. `auditability()` expõe crédito exigido, disponível
e situação financiada, sem executar operações financeiras.

## Propriedade demonstrada

Para um replay com N avanços bem sucedidos, uma gênese e um diagnóstico, todas
as chamadas admitidas sob o teto individual de 4M somam no máximo (N+2)×4M.
A estimativa não depende de um coeficiente observado favorável. O gate impede
publicação quando nem esse crédito numérico está disponível. A tentativa privada
e eventual nó órfão continuam cobrados; head/índice anteriores são preservados.

No alvo 66, o crédito é 272M; no alvo estrutural 128, 520M. A folga não pode ser
transferida à execução. Não se modifica uma conta antiga para financiar o alvo.

## O que não é garantido

**Não se declara garantia universal de auditabilidade.** Crédito não demonstra
que cada avanço concluirá em 4M ou dentro de memória, entradas, referências,
fonte, Tape/Fixture e 120 s. Falha física, corrupção, custo individual maior e
consultas/tentativas adicionais podem impedir a conclusão. O crédito é verificado
na admissão, não é uma reserva irrevogável protegida contra gastos posteriores.
O estado atual pode ficar sem esse financiamento após consultas ou replays extras;
novas admissões então bloqueiam. Contadores nunca são reiniciados para recompor saldo.

Garantir conclusão para todo comando/estado aceito exigiria um limite provado de
custo individual e demais recursos por extensão, ou replay prospectivo completo
como condição de publicação. Essa prova universal não foi implementada nesta etapa.
Não se disfarça a diferença com um hash ou rótulo semântico.

## Replay independente

O auditor revalida fonte, materializa o estado já verificado e executa cada
comando seguinte pelo runtime aprovado B. Compara resultados completos sem custo,
Core, estados, pools e IDs. O cursor só conclui ao atingir a raiz e o índice do
alvo; pending > 0 nunca é verificado. O alvo pode ser um CP anterior emitido pelo
mesmo Store, sem restaurar autoridade operacional sobre ele. Isso permite auditar
explicitamente o prefixo 66 após encerrar a curva operacional.

Outro alvo só pode iniciar após concluir o anterior, sem resetar livros. Recibos
finais são evidências físicas próprias, não sessões restauradas. Mudança de alvo,
fonte, perfil, recursos, contadores, sequência ou cursor adulterado é recusada.
Falha de preflight não altera alvo/relógio/cursor anterior. Âncora externa e
transação durável continuam pendentes de F.3.
