# E.4 — propagação e limites remanescentes

| Consumidor | Propagação | Natureza / restrição mantida |
|---|---|---|
| Fachada E.4 | Perfil fechado desde admissão, hash no selo | Configurável somente por dois perfis homologados para E.4 |
| Proprietário E.2/E.1/D.1 privado | `_budget` aplica teto por operação e saldo cumulativo | Registros, entradas, bytes e trabalho combinados; fontes continuam históricas |
| Preparação de extensão D.1 | Recebe saldo do proprietário e reserva de registros remanescente | Candidato privado coexistindo com proprietário anterior |
| Bridge E.1 / B.apply | Instância privada conserva tipo exato E.1; somente validação e criação de Budget vinculadas ao perfil | B.apply/admissão/campos/vínculos/invariantes/evolução permanecem herdados, sem nova máquina |
| C/IOC Market | Mesmo envelope, ponte/produtor D.1 e política C | `market=True` explícito; não adiciona finanças |
| Fonte A / matemática | Sem ampliação; construtor com defaults históricos | Admissão independente, até oito batches; specs/decisões/calendário anteriores |
| JSON/hash auxiliar | Sem alteração | Codec: 1 MiB individual, mesmo quando orçamento operacional é 4 MiB |
| Selagem E.1 | Progressiva, hash adicional liga perfil | Mantém coeficientes, tokens e scratch cobrados |
| Tape / Fixture B | Sem alteração | Estrutural: até 128 observações/linhas; até oito fontes B |
| Referências | Sem alteração | Segurança estrutural: 4.096; índices cumulativos ainda crescem |
| Tickets / controles | Sem alteração | Até quatro alvos, até 16 provas nos controles; sequência/causalidade anteriores |
| Replay D.1/E.1/E.2 | Sem alteração | Mantém 8/32 nas APIs históricas |
| Replay E.4 | API própria vinculada à admissão, até 128 operações | Nova fronteira explícita compatível com carga ensaiada; não remove limites Tape/Fixture |
| Auditoria E.4 | Cota por chamada e acumulador separado | Integral, não incremental; tempo de resolução cresce com histórico |
| Guardas físicas | Independentes do perfil | RAM disponível, compromisso privado e tempo em checkpoints |
| Persistência O12.7D / CAS | Sem alteração ou adoção automática | Banco/codec e demais restrições antigas; não há persistência definitiva de ordens |

Inventário detalhado de constantes/fontes: [E.3 LIMITS](SF_O12_8E3_LIMITS.md) e
[extração com hashes](SF_O12_8E3_LIMITS.json), preservados. Em particular:
memória O12.7B (8 KiB registro, 32 KiB sinal, 8 observações, consulta 32 nós/profundidade 8),
transições O12.7C (8 estados, 16 regras, 128 auditorias), codec O12.7D (profundidade 48,
string 8.192, inteiro 256 bits), matemática (documento 64 KiB/4.096 itens/profundidade 32,
hash individual 128 KiB), calendário (3.660 dias/50.000 intervalos).

Seleção balanceada não muda essas restrições. O head continua contendo provas,
fixtures cumulativas e índices completos, com verificação/replay integrais.
Falhas de codec/fonte/causalidade continuam bloqueios legítimos, mesmo com saldo
operacional disponível. Não se declara suporte a mais de 128 operações nesta carga.
