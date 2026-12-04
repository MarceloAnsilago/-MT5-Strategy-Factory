# Errata documental F.2 (04/12/2026)

Arquivo original preservado por hash. A perda textual existe nos bytes: 86 caracteres ASCII U+003F no trecho final, sem U+FFFD; UTF-8 permanece decodificável. Esta errata restaura apenas grafia, preservando valores, nomes, tabelas e conclusões técnicas.

Origem: `docs/SF_O12_5F_2_RECURRENT.md`; SHA-256 `db81dd265a28a41aa4329006298a1cd42120a936390f0e5f5eb57ea6d2a657fa`.

## Resultado final, arquivos e entrega


Rodada consolidada única após estabilização: **457 testes distintos aprovados (397 anteriores + 60 novos)**, zero falhas, erros ou pulos, em **35,211 s**. Históricos antes/depois: **201/201 intactos**. Os 44 casos A–AR são individualizados no JSON: 43 verificações funcionais no escopo delimitado e AN como diagnóstico de limites; o cenário adicional Ichimoku com 17 referências é bloqueio documentado, não funcionalidade aprovada. Ichimoku completo/deslocado continua adiado. Nenhuma implementação/teste foi alterada após essa rodada; apenas este resultado e o hash correspondente são registrados.

Inventário final: **53 públicos e 30 privados** na versão nova; o inventário congelado F.1 continua 49/26. Criados 15 arquivos: seis módulos (`indicator_library_v2.py`, `library_inventory_v2.py`, `library_plan_v2.py`, `library_executor_v2.py`, `recurrent_graph.py`, `research/recurrent_indicators.py`); quatro arquivos de teste/fixture/medição/validação (`recurrent_fixtures.py`, `test_recurrent_indicators.py`, `measure_recurrent.py`, `validate_recurrent.py`); cinco evidências em docs (`SF_O12_5F_2_RECURRENT.md`, `SF_O12_5F_2_REFERENCES.json`, `SF_O12_5F_2_INVENTORY.json`, `SF_O12_5F_2_COST.json`, `SF_O12_5F_2_VALIDATION.json`). Modificados somente `.gitignore` e `docs/SF_SUCCESSOR_PLAN.md` entre arquivos preexistentes, de forma aditiva.

As contagens de recorrências no JSON/tabela anterior se referem às máquinas de estado **novas**; o custo e passes do ATR/EMA legados também são contabilizados, sem tratá-los como trabalho gratuito. O diagnóstico bloqueado contém cinco nós declarados/15 expandidos: 17>16 referências, não excesso de nós.

| Caso | Pico modelado (bytes) | Compilação mediana (ms) | Contexto mediano (ms) | Avaliação mediana (ms) |
|---|---:|---:|---:|---:|
| SAR_main | 4915200 | 6.087 | 92.427 | 9.255 |
| SAR_joint | 5836800 | 6.463 | 92.229 | 12.002 |
| Supertrend_main | 10017792 | 18.134 | 91.309 | 148.686 |
| Supertrend_basic_only | 8201216 | 18.105 | 92.026 | 141.866 |
| Supertrend_joint | 12475392 | 18.507 | 90.973 | 150.468 |
| Supertrend_ATR_median_shared | 10017792 | 24.531 | 91.377 | 146.646 |
| HiLo_main | 10724352 | 17.875 | 90.153 | 129.350 |
| HiLo_means_joint_shared | 11953152 | 29.433 | 91.380 | 135.963 |
| Ichimoku_tenkan | 9158656 | 23.601 | 90.266 | 147.713 |
| Ichimoku_joint | 13952000 | 24.423 | 92.395 | 548.329 |
| Ichimoku_extrema_shared | 9158656 | 24.431 | 90.964 | 147.703 |
| Means_dynamic_distances | 10939392 | 35.427 | 90.772 | 156.425 |

Tempos de amostras locais sintéticas não constituem SLA, desempenho nativo ou capacidade de produção. A revisão de whitespace, diff e hashes antecede commit específico/push em sf-o12-offline; hash e sincronização são informados na entrega final, sem referência circular no commit. Não há merge.

Recomendação para F.3: avaliar humanamente esta entrega e, somente com autorização própria, validar a biblioteca integrada, formular a separação admissão/execução com tetos absolutos e custo de validação, retomar E/H e o bloqueio de referências e priorizar propostas de proveniência/recuperação/especialização conforme evidência. As variantes têm sementes deliberadamente próprias e limitações legadas de precisão; não promover equivalência de plataforma ou recuperação após lacunas sem contratos/provas novos. **F.3 não iniciada.**
