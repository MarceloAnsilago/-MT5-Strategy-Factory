# E.4 — perfis e admissão

Contrato `sf-resource-contract-1`, fachada `sf-profiled-operations-1`, revisão 1.
Origem: medições E.3 e autorização E.4. Políticas: B como única autoridade,
auditoria integral, coexistência conservadora e proibição de reiniciar orçamentos.
Guardas: JSON individual 1 MiB, Tape 128, referências 4.096, fonte histórica e
checagens físicas. Identidade, versão, unidades, origem, revisão, políticas,
guardas e limites entram no SHA-256 canônico completo do perfil.

| Perfil admitido | Registros | Trabalho/operação | Entradas | Bytes combinados | Trabalho cumulativo |
|---|---:|---:|---:|---:|---:|
| historical-reference-1 | 256 | 2.000.000 | 100.000 | 1.048.576 | 2.000.000 |
| balanced-experimental-1 | 1.024 | 4.000.000 | 200.000 | 4.194.304 | 64.000.000 |

`Model(source, opt_in=True)` usa referência histórica somente nesta fachada;
`Model(source, profile=BALANCED, opt_in=True)` exige escolha explícita do balanceado.
Para C/IOC Market, selecionar `market=True`. Nenhum padrão global foi alterado.
Perfis prolongado/lote não são admitidos nem registrados como alternativas ativas.

Admissão é imutável: versão da fachada, perfil completo/hash, referência de
experimento/fonte/revisão e modo Market, mais SHA canônico do descritor.
O descritor é cobrado, seu perfil liga a selagem probatória; cada chamada verifica
descritor, limites, perfil, referência e âncora anterior. Conteúdo incompleto,
perfil desconhecido, negativo, bool como inteiro, incompatível, revisão alterada
ou extensão arbitrária são rejeitados. Não há parâmetros públicos de override.
Não há método de rebind, migração retroativa ou restauração de orçamento.

A construção reconstrói A sob seus limites históricos. Só depois aplica o envelope
operacional selecionado. A fachada não autoriza fontes matemáticas maiores.
Repetir uma operação idempotente mantém o efeito financeiro, mas cobra a verificação.
Replay exige o descritor original e igualdade da admissão reconstruída; trocar
perfil/fonte/modo/identidade não é replay do mesmo experimento.

A política evita contorno pela API pública; não tenta proteger um processo Python
contra código que reescreva simultaneamente todos os seus atributos privados.
[Unidades e publicação](SF_O12_8E4_RESOURCES.md).
