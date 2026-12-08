# F.1 — continuidade semântica e extensão verificada

## Caminho operacional

1. Conferir certificado local emitido, âncora atual, admissão, fonte e perfil.
2. Ler fonte e Steps imutáveis, verificando hashes, referências e ordinais.
3. Recriar A pela fonte aprovada e montar o proprietário transitório a partir do
   Core certificado e das extensões/auditorias históricas tipadas. Nenhum comando
   financeiro anterior é executado nessa montagem. Descartar o motor após a chamada.
4. Aplicar o novo comando no produtor E.5/E.4 sobre D.1/E.1/B, sob saldo restante.
5. Conferir extensão única do registro operacional, identidade do comando/resultado,
   preservação do prefixo, ordens, prioridades, ativações, políticas e conservação
   do consumo de pools. Não inferir confirmação a partir de cancelamento solicitado.
6. Para cada nova extensão B, partir do estado B anterior certificado e reexecutar
   **somente seus eventos novos** em sandbox B independente; comparar auditorias,
   estado e raiz candidatos. B aplica suas invariantes, sem máquina financeira nova.
7. Conferir eventos emitidos, cobertura dos estados e ausência de fill na mesma
   extensão de ativação. Preservar identidades históricas; observação já vista só
   pode ser referenciada com prova idêntica. Efeitos novos duplicados são rejeitados.
8. Serializar e reler a nova folha, verificar limites e guarda física, então emitir
   o certificado local. O certificado liga material e semântica verificados,
   não apenas um hash aceito de origem desconhecida.

O teste instrumentado de revisão de quantidade observa duas chamadas B para um
evento novo: uma pelo produtor e uma pelo verificador independente, nenhuma dos
eventos financeiros anteriores. Os dez cenários retomam antes de cada operação e
comparam resultados integrais, estados e pools com os runtimes aprovados; cada
cenário também tem replay completo independente desde a fonte.

## O que foi substituído e o que permanece

A E.6 repetia cada comando do prefixo antes do comando novo. A F.1 substitui esse
replay operacional por montagem tipada do estado certificado. A reexecução A,
leitura/materialização da cadeia, hashing, composição de fixtures e verificadores
de integridade E.1/D.1 legados ainda percorrem material histórico. As novas
auditorias financeiras são verificadas incrementalmente; o custo total **não é
O(delta)**, e ainda existe montagem do motor completo transitório.

A arena tipada é integralmente volátil e fica residente junto à sessão. Não usa
Archive/Session físico E.6, somente seu Codec/Meter seguro. Não demonstra recuperação
do experimento físico E.6 de ponta a ponta. A materialização de Core não é uma
serialização de motor: não há instância viva reutilizada ou execução dirigida pelo
payload; continuidade só é admitida com certificado emitido pelo caminho validado.

## Limites observados

A sequência Stop admitiu 66 operações; a tentativa 67 exigiu 1.026 registros
combinados, acima de 1.024. Head anterior preservado. Auditoria integral desse
prefixo atingiu o teto de trabalho por chamada. Preservam-se os resultados válidos,
sem nova correção arquitetural, ampliação de cotas ou particionamento artificial.
Esse diagnóstico torna a entrega parcial; não homologa backtests prolongados.
