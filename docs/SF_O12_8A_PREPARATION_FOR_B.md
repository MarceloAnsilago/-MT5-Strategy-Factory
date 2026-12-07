# Preparação documental O12.8B — não iniciada

A O12.8A entrega somente intenções locais. A próxima autorização poderá avaliar
as interfaces abaixo; nenhuma é implementada ou automaticamente autorizada.

| Interface futura | Vínculos e regra a definir na B |
| --- | --- |
| Ciclo de ordem | Estado versionado separado da intenção e do estado de sinal C |
| Tentativa de envio | ID próprio por tentativa, referência à intenção e request key |
| Aceite | Evento externo com identidade, origem, instante e prova; não é fill |
| Rejeição | Motivo e escopo da rejeição, sem inventar exposição |
| Resultado desconhecido | Preservar incerteza; retry depende de protocolo e reconciliação |
| Execução parcial | Fill ID, ordem externa, quantidade/unidade/preço efetivo comprovados |
| Execução total | Acúmulo de fills verificados, sem exceder quantidade admitida |
| Cancelamento | Pedido separado da confirmação; fill tardio precisa ser tratado |
| Expiração | Intenção de validade separada da confirmação do ambiente; mecanismo pertence à E |
| Repetição e reordenação | Identidade externa e política explícita para eventos repetidos/fora de ordem |
| Identidades externas | Namespace provedor/conta/ordem/fill, separado dos IDs locais |
| Reconciliação | Discrepância e ausência de fonte continuam desconhecidas; capacidade pertence à G |

O contrato A fornece identity, Consumer, request_key, transition, native_event,
emissão, Spec, metadados e provas. Não fornece envio, conta, aceite, ordem externa,
fill, posição ou preço efetivo. A B deverá decidir sua própria tabela declarativa
de estados e eventos sob autorização específica, incluindo concorrência entre
fill/cancelamento, terminais, rejeição parcial e resultado desconhecido.

Persistência de intenções/tentativas pertence à F; simulação à C/D; validade e
alterações à E; reconciliação/modelos de conta à G; integração à H. A interface
documental não antecipa implementação dessas etapas nem da O12.9/risco.
