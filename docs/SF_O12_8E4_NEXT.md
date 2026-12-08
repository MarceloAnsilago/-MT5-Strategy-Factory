# E.4 — parecer e proposta delimitada para a próxima etapa

08/12/2026. O envelope balanceado recupera o caso E.2 e permite a curva observada
até 128 operações. Isso oferece capacidade para experiências funcionais pequenas,
mas não fundamenta retomada integral e irrestrita da E. Aprovação da E.4 e retomada
funcional dependem de avaliação humana; nenhuma E.5 foi iniciada.

Ainda existem JSON/hash individual 1 MiB, Tape/Fixture 128, referências 4.096,
fontes históricas e comandos pequenos. O histórico continua quente e integral;
trabalho cumulativo permanece superlinear, e cada auditoria percorre o passado.
Aumentar o perfil não resolve essas fronteiras. A reserva conservadora de estados
antigo/candidato também continua crescendo. Não se promete capacidade além dos
128 pontos demonstrados de uma Stop monitorada sem ativação.

Para uma retomada integral que exija ultrapassar essas fronteiras, considera-se
indispensável avaliar segmentação física antes de ampliar o escopo funcional.
Proposta para autorização própria, sem implementação nesta etapa:

1. Payloads probatórios imutáveis fisicamente segmentados, com fonte única,
   resolução integral e manifesto encadeado, sem alteração de CAS ou persistência
   definitiva de ordens por consequência automática.
2. Índices autenticados de IDs/eventos/fills/consumos/revisões, cobrando memória,
   bytes, leitura e manutenção. Nenhuma liberação de residência antes de comprovar
   disponibilidade íntegra do arquivo e de todos os vínculos antigos.
3. Separar experimento, residência quente, arquivo, scratch, auditoria e replay,
   preservando o livro cumulativo e a capacidade de reconstruir tudo.
4. Somente em autorização posterior, checkpoint semântico com âncora e regras de
   confiança, comparação com replay integral e testes de adulteração entre prefixo
   e extensão. Não declarar O(delta) sem implementar e medir validação própria.

Gate de avaliação: recuperar os cinco cenários atuais com quantidades/preços/IDs,
liquidez e causalidade equivalentes; demonstrar falhas de publicação/resolução,
prefixo intacto, custos de verificação/leitura e fronteiras de codec. Explicitar se
uma API futura segmenta as Tapes/fixtures ou mantém seus limites atuais por segmento,
sem transformar isso em autorização para fonte matemática maior ou budgets zerados.

Riscos E.5: crescimento de provas/controles e IDs entre segmentos. F: durabilidade,
âncora contra rollback e recuperação após interrupção ainda ausentes. G/H: posições,
risco, reconciliação e ampliação de consumidores não herdam homologação financeira
desta fachada. F–H/O12.9, scheduler, cache global e novos perfis permanecem fora.
