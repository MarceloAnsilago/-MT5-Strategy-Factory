# SF-O12.8D — bloqueio conhecido e proposta para autorização

Não ampliar cotas. Não implementar esta proposta sem autorização humana.

## Evidência

C aprovada registra duas IOC bloqueadas em **106.132 entradas tentadas** frente
ao teto **100.000**, com duplicação da fonte probatória nos livros B. O diagnóstico
permanece pendente antes da consolidação O12.8. Não foi repetido benchmark histórico.

D mede sua própria sequência pequena. Admissão de duas Limit IOC: 85.862 entradas.
Avaliação das duas IOC, pedidos 10+10 e liquidez 15, bloqueia em **103.134**.
Nenhum fill, consumo ou estado candidato é publicado; o head continua idêntico.

Fonte mista Market/Buy Stop: admissão funciona; primeira observação que preencheria
Market e ativaria Stop bloqueia em **100.027** entradas tentadas. Não se demonstra
concorrência financeira concluída nesse caso, nem se atribui consumo parcial.
Assim, há bloqueio de caso fundamental da D. Interrompe-se evolução funcional para
avaliação humana; esta entrega é parcial nesse requisito, não aprovação completa.

Os três cenários individuais medidos (Stop, Stop Limit e Limit IOC) completam
execução/replay dentro das cotas. Não se extrapola para lotes maiores.
[JSON de custos, tentativas e estados](SF_O12_8D_COST.json).

## Correção localizada proposta, não realizada

Avaliar uma ponte de produtor incremental **nova e versionada**, sem editar B v1
nem C v1, com admissão de manifesto acrescentado vinculada à raiz anterior e
reserva conjunta do estado candidato. A nova ponte deve manter B como única
autoridade das transições financeiras e preservar provas anteriores resolvíveis.

Reutilizar uma fonte A imutável verificada por experimento pode evitar reconstrução
integral a cada oportunidade. Compartilhamento exige cobrança explícita de fonte,
referências, índices, material temporário e trabalho real de verificação; identidade
Python ou hash isolado não justificam crédito de capacidade. Não é cache global.
São hipóteses de desenho: não há ganho medido ou correção homologada.

Critérios de uma autorização futura: resolver duas IOC 10+10/liquidez 15 e Market/
Stop no mesmo pool abaixo dos tetos; oráculos independentes de prioridade e
quantidade; prova de atomicidade quando a segunda ordem bloqueia; adulteração de
fonte/manifesta/raiz rejeitada; mesmo replay/identidade/prefixo; preservação integral
de todos os testes e arquivos A/B/C; autorização explícita da fronteira da ponte.

Isso não inicia refatoração geral de escala nem E–H. Não contornar bloqueio com
mais Models, reset de cotas, execução parcial de lote, truncamento de provas ou
outra política de fill para disfarçar o caso IOC solicitado.
