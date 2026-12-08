# Pol?tica de arquivos ?rf?os

Somente diret?rios referidos pelos locators, certificados e recibos do snapshot publicado
s?o v?lidos. orphans() lista nomes e bytes dos demais diret?rios e o volume f?sico total.
Pastas pending e envelopes selados sem v?nculo n?o s?o adotados, utilizados como evid?ncia
operacional, apagados ou truncados. Refer?ncias v?lidas s?o preservadas byte a byte.

Cada tentativa recebe nonce f?sico, inclusive ap?s restart. Repetir comando interrompido
prepara novos envelopes, deixando o anterior para diagn?stico. A contagem conservadora de
?rf?os e o high-water s?o persistidos na pr?xima publica??o; bytes f?sicos entram no medidor
imediatamente, antes dessa publica??o. Solicita??es SQL tamb?m recebem registros/refer?ncias.
H? limite de 4.096 entradas f?sicas e 4 MiB combinados. Excesso bloqueia, sem exclus?o.
Durante escritor ativo, inspe??o somente leitura pode ver candidato ainda n?o publicado;
a classifica??o significa aus?ncia de v?nculo no snapshot observado, n?o ordem para descarte.
