# F.2 — aprovação parcial registrada

08/12/2026. A [autorização F.2.1](SF_O12_8F21_AUTHORIZATION.md), sobre `37b1e3a`,
registra E.6, F.1 e F.2 parcialmente aprovadas. Preservam-se integralmente seus
contratos, código, testes e resultados; a F.2.1 é um experimento sucessor.

A F.2 demonstrou continuidade física/semântica em dez cenários, com redução
observada de residência Python para 79.493 bytes. Admitiu 66 operações; a tentativa
67 bloqueou por registros, e o candidato completo exigiria 1.026. A auditoria
confirmou 54 de 66 extensões, deixando 12 pendentes ao esgotar o saldo combinado.
Permanece registrada a limitação de Archive.prepare_blob sem guarda read_only
no runtime histórico, conforme [fechamento](SF_O12_8F2_CLOSURE.json).

A sucessora corrige essa superfície sem editar a F.2 e pode alterar explicitamente
as unidades de recursos e separar livros, dentro da nova autorização. Não se
declara recuperado retroativamente o experimento antigo nem iniciada a F.3.
