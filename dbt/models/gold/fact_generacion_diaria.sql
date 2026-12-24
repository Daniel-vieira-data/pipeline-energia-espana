-- Una fila por tecnología y día.
SELECT fecha, tecnologia_id, generacion_mwh
FROM {{ ref('generacion') }}
WHERE tecnologia <> 'Generación total'
