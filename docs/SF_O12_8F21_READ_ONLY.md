# Regularização de read_only no sucessor

O runtime F.2 histórico permanece intacto, inclusive sua limitação registrada.
Na classe Archive sucessora, prepare_blob verifica read_only antes de tamanho,
medidor, contador, mkdir, open, write, fsync, selagem ou rename. A criação explícita
com read_only=True é recusada; open somente leitura exige diretório já existente.
prepare legado não é uma superfície de escrita suportada no novo protocolo.

As guardas também precedem Store.put, publicação do checkpoint, apply e aliases,
retomada operacional, início/avanço/publicação de auditoria, setters de cursor e
reinitialização direta de Archive, Store ou Session. Um objeto aberto somente
leitura não pode ser convertido em gravador por chamada direta de __init__.

## Evidências negativas

Os testes invocam diretamente todas essas entradas com o modo ativo e verificam:

- nenhum arquivo, diretório, segmento ou manifesto criado/alterado;
- nenhum open de arquivo, mkdir, rename ou fsync alcançado nos mutadores;
- nenhuma alteração de head, índice publicado, attempts, órfãos ou contador do arquivo;
- recusa anterior aos pontos de falha de escrita, selagem, índice e publicação;
- setters de trabalho/relógio não reiniciam contas, inclusive fora de read_only;
- helpers não podem trocar o livro de origem do medidor.

Asserções com spies de filesystem e snapshots byte a byte tornam a ausência de
efeitos verificável. Consultas continuam permitidas: resolvem dados, debitam o
livro de leitura/auditoria e não publicam índice nem arquivo. Cache de índice não
é populado em read_only. Atualização do medidor de leitura em RAM é contabilização,
não publicação financeira ou efeito físico de escrita.

Garantia cobre as superfícies do sucessor e seu protocolo sequencial. Não é ACL
do sistema operacional nem barreira contra código hostil que escreva diretamente
via Path/os, altere campos privados ou invoque funções históricas não corrigidas
por fora do sucessor. Não se altera o runtime antigo para oferecer essa proteção.
