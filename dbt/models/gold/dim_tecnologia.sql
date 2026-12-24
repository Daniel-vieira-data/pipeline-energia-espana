-- Una fila por tecnología. El total no es una tecnología y no está aquí.
SELECT DISTINCT
    tecnologia_id,
    tecnologia,
    tipo = 'Renovable' AS es_renovable
FROM {{ ref('generacion') }}
WHERE tecnologia <> 'Generación total'
