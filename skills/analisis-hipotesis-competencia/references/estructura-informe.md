# Estructura fija del informe AHC

El informe `.docx` que genera `scripts/generar_ahc.py` lleva siempre estas secciones, en este orden. No se añaden ni se quitan secciones. Si una no tiene contenido, se escribe «Sin contenido en este análisis» y el motivo.

| N.º | Sección | Origen en `caso.json` |
| --- | --- | --- |
| — | Ficha: título, fecha, fecha de corte, analista, solicitante, difusión, horizonte temporal | `ficha` |
| 1 | Conclusiones clave (BLUF), con término, rango y confianza | `conclusiones_clave` |
| 2 | Pregunta clave y alcance | `ficha.pregunta_clave`, `ficha.alcance` |
| 3 | Hipótesis | `hipotesis`, `engano_no_aplica` |
| 4 | Evidencias y argumentos (con código del Almirantazgo) | `evidencias` |
| 5 | Matriz AHC resumida e inconsistencia ponderada | calculado |
| 6 | Diagnosticidad y refinamiento | calculado + `refinamiento` |
| 7 | Evaluación de las hipótesis | `evaluacion` |
| 8 | Análisis de sensibilidad | `sensibilidad` |
| 9 | Indicadores y señales a vigilar | `indicadores` |
| 10 | Lagunas de información y requerimientos | `lagunas` |
| 11 | Fuentes | `evidencias[].fuente`, `url` |
| 12 | Nota metodológica (escalas, ponderación y desviaciones del modelo) | fija + `nota_metodologica` |
| — | Nota sobre el uso de IA, si `ficha.nota_ia` es `true` | fija |

La matriz completa, con fórmulas, desplegables y formato condicional, va en el `.xlsx` que acompaña al informe.
