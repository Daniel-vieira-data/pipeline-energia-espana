# Fallos y arreglos

Cada fallo real, con su causa y lo que se hizo para que no se repita. El más reciente, arriba.

Para añadir uno: qué se vio, la causa comprobada (no supuesta), el arreglo, la prueba que lo vigila y lo que queda por saber.

## 1. Un día de 25 horas se quedaba en 24

| | |
|---|---|
| **Encontrado** | Al construir el pipeline, antes de publicarlo (diciembre de 2026) |
| **Dónde** | Tabla `gold.fact_precio_horario` |
| **Efecto** | Dos horas distintas se juntaban en una, con la media de las dos |

**Qué pasaba.** El 25 de octubre de 2026 el reloj retrocede y las 02:00 ocurren dos veces. Ese día tiene 25 horas, pero la tabla sacaba 24.

**Causa.** `date_trunc('hour', …)` agrupa por la hora que marca el reloj, y las dos 02:00 marcan lo mismo. Se reproduce con las 100 lecturas de 15 minutos de ese día:

| Forma de agrupar | Horas que salen |
|---|---|
| `date_trunc('hour', instante)` | 24 ❌ |
| `floor(epoch(instante) / 3600)` | 25 ✅ |

**Arreglo.** Agrupar por el tiempo transcurrido (`epoch`), que nunca se repite.

**Qué lo vigila.** La prueba `dias_con_horas_incompletas` compara las horas de cada día con las que debería tener (23, 24 o 25). La prueba unitaria `las_dos_horas_de_las_02_no_se_juntan` falla si se vuelve a usar `date_trunc`.
