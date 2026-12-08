# Integridade textual e ressalva histórica

A consulta encontrou substituições de caracteres acentuados por `?` em alguns
documentos anteriores, inclusive o relatório F.3. Esses bytes são UTF-8 válidos,
mas isso não demonstra fidelidade textual. Os arquivos históricos foram preservados
integralmente conforme a autorização; nenhuma correção retroativa foi aplicada.

Esta ressalva não altera evidências numéricas, aprovação delimitada, runtimes ou
resultados anteriores. Os novos contratos G descrevem explicitamente a integração
e suas limitações. O manifesto de preservação compara os arquivos antigos com
`73200f4`, normalizando somente finais de linha nas comparações já estabelecidas.

A autorização G é preservada byte a byte. Documentos G novos são gravados em UTF-8
sem BOM e verificados por decode estrito e por marcadores acentuados esperados,
além da ausência de substituições indevidas. Não se equipara decode bem-sucedido
a preservação de texto original. O literal de diagnóstico acima é intencional.
