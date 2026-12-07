# E.3 — decisão arquitetural proposta

Nenhuma alternativa foi implementada definitivamente. A comparação considera a
carga sintética medida e os contratos atuais, sem homologação de produção.

| Dimensão | A: limites atuais + otimizações | B: perfis configuráveis | C: checkpoints/verificação incremental | D: híbrida |
|---|---|---|---|---|
| Complexidade | Baixa/média por intervenção, crescente se cada barreira for isolada | Média: propagação, admissão, telemetria e manifesto | Alta: prefixos imutáveis, índices, confiança e semântica de delta | Alta, divisível em fases verificáveis |
| Escalabilidade | Reduz redundância, mas a cota total fixa acaba limitando histórico legítimo | Amplia envelope pequeno, preserva crescimento cumulativo ruim | Pode limitar trabalho quente; histórico completo continua crescendo | Separa carga quente, histórico, scratch e duração |
| Segurança | Regressões fáceis; risco de otimização virar desconto artificial | Requer limites físicos globais e estruturais independentes | Requer âncora, semântica de continuidade e índices de IDs | Permite defesa em camadas e margens explícitas |
| Integridade | Contratos existentes conhecidos | Mesma semântica; mudar cotas não pode relaxar provas | Maior risco na fronteira entre prefixo e extensão | Fonte/segmentos íntegros, transações B e auditoria completa |
| Desempenho | Ganhos localizados demonstrados em D.1/E.1; não universais | E.2 conclui no laboratório; tempo ainda cresce | Protótipo comprova continuidade, não aceleração integral | Potencial de menor repetição; ainda necessita validação |
| Compatibilidade | Melhor, desde que opt-in e sem mudanças históricas | Novas fachadas/versionamento; guardas embutidas não desaparecem | Nova representação/protocolo, sem migração automática | Versão nova, históricos ficam oráculos/rollback |
| Implementação | Curta por caso; manutenção repetitiva | Curta/média para contrato e instrumentação; ampla para propagação completa | Maior custo de prova, arquivo e restore | Médio/alto, com gates de comparação por fase |
| Próximo gargalo | Outra unidade ou teto estrutural | Bytes/fixtures/referências/replay mesmo com records maior | Índices históricos, armazenamento e confiança | Limites físicos, tráfego, replay frio e concorrência futura |

## Recomendação

**D, solução híbrida**: perfis explícitos e fundamentados para envelope por operação,
mais orçamento cumulativo de experimento/histórico, segmentação verificável e
checkpoints com validação incremental própria. Preservar guardas de entrada e
invariantes B como barreiras independentes. Não fixar 256/1 MiB como limites físicos
definitivos, nem converter RAM ociosa em autorização para histórico sem limite.

O controle records-only demonstra a insuficiência de B mal dimensionada. O perfil
balanceado demonstra que a carga E.2 é tecnicamente pequena e pode concluir com
margem em envelope testado. A curva e os limites embutidos impedem tratar isso
como solução definitiva. Checkpoint em memória, sozinho, não elimina verificação
integral e cobra um head adicional; por isso C isolada também não basta.

## Plano subsequente proposto, sujeito a autorização

1. Definir contrato de unidades: registros financeiros, entradas de índice,
   referências físicas, residência quente, arquivo histórico, scratch e trabalho.
   Manter comparadores de custo dos contratos antigos; qualquer mudança de
   dimensão deve ser explícita, justificada e versionada.
2. Implementar perfis/admissão/telemetria numa fachada nova, propagando quotas
   a todos os consumidores e inventariando guardas individuais. Inicialmente usar
   cargas pequenas e margens; não alterar os runtimes históricos nem liberar
   fontes matemáticas maiores automaticamente.
3. Segmentar o histórico e autenticar índices de IDs/fills/consumos/revisões.
   Demonstrar que todo passado é resolvível antes de liberar qualquer retenção
   quente. Sem truncamento, quotas por segmento ou orçamento reiniciado.
4. Introduzir checkpoint incremental com equivalência a replay integral, falhas
   de integridade/capacidade, publicação conjunta e testes de prefixo. Avaliar
   tempo, memória e trabalho de resolução/replay frio, não apenas caminho quente.
5. Reavaliar E.2 e somente após decisão humana retomar o escopo funcional E.
   Persistência definitiva, retomada após processo e demais etapas F–H/O12.9
   permanecem separadas e exigem autorização própria.

Não há cronograma de entrega ou estimativa de produtividade inventada. O maior
risco técnico está na fronteira de validação incremental e confiança, seguido da
compatibilidade de codecs/limites estruturais e do índice histórico acumulado.
Cada fase deve produzir evidências de custo completo e possibilidade de rollback.
