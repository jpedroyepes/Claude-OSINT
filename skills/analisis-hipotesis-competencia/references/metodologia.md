# Metodología AHC: pasos, reglas y controles

Modelo: Heuer (1999, cap. 8) más extensiones. Cada paso termina en un **control**. Si el control no se supera, no se pasa al paso siguiente.

## Paso 1. Identificar las hipótesis

- Partir de la pregunta clave. Formularla de modo que admita respuestas excluyentes. Ejemplo: «¿Quién es responsable de X?», y no «¿Es responsable A?».
- Generar las hipótesis en dos tiempos: primero sin filtrar (lluvia de ideas) y luego depurando.
- Distinguir entre hipótesis **no probadas** (se mantienen) e hipótesis **refutadas** (solo se retiran con evidencia en contra).
- Tipos que se deben considerar siempre:
  - `principal`: la explicación que se tiene por más obvia.
  - `alternativa`: explicaciones distintas y verosímiles.
  - `engano`: la apariencia observada ha sido fabricada para inducir a error (desinformación, operación de falsa bandera, maquillaje contable, etc.).
  - `nula`: no ocurre nada anómalo; statu quo, azar o coincidencia. Recomendada.
- Cada hipótesis se redacta como una afirmación completa y comprobable.

**Control:** al menos 3 hipótesis; mutuamente excluyentes, o con el solapamiento declarado; hay una de engaño o la justificación escrita de por qué no procede (`engano_no_aplica`).

## Paso 2. Reunir evidencias y argumentos

Entra en la matriz todo lo que pese en el juicio, no solo los hechos:

| Tipo | Ejemplo |
| --- | --- |
| `Hecho` | Registro mercantil, dato oficial |
| `Documento` | Informe, contrato, comunicado |
| `Testimonio` | Declaración de un testigo o de una fuente humana |
| `Medio` | Noticia de prensa o publicación en redes sociales |
| `Supuesto` | Premisa que asume el analista («el actor actúa racionalmente») |
| `Ausencia` | Algo que *debería* observarse bajo alguna hipótesis y no aparece |
| `Argumento` | Inferencia lógica relevante (motivo, capacidad, oportunidad) |

Por cada evidencia se registra:

- `fuente` y, si existe, `url` (con fecha de consulta para la web).
- `fecha` del hecho o de la publicación.
- **Código del Almirantazgo**: `fiabilidad_fuente` (A–F) y `credibilidad_info` (1–6). Ver `escalas.md`.
- `credibilidad` (Alta, Media o Baja): juicio de síntesis que se usa para ponderar.
- `relevancia` (Alta, Media o Baja): cuánto importa para la pregunta clave.

**Control:** ninguna evidencia sin fuente; se han buscado activamente las ausencias esperadas de cada hipótesis.

## Paso 3. Construir y valorar la matriz

- Filas: evidencias. Columnas: hipótesis.
- **Se trabaja por filas.** Para cada evidencia se pregunta: «si esta hipótesis fuera cierta, ¿qué probabilidad habría de observar esta evidencia?». Se valoran todas las hipótesis antes de pasar a la siguiente fila.
- Valores: `CC` muy consistente, `C` consistente, `N` neutra o ambigua, `I` inconsistente, `II` muy inconsistente, `NA` no aplica.
- Se anota en `comentario` el porqué de cada valoración que no sea obvia, sobre todo de las `I` y `II`.

**Control:** todas las celdas están valoradas, sin huecos.

## Paso 4. Refinar la matriz

- **Diagnosticidad:** una evidencia con la misma valoración en todas las hipótesis no es diagnóstica. Se mantiene, pero no decide nada. El script la marca de forma automática.
- Si dos hipótesis reciben siempre la misma valoración, es posible que deban fusionarse o que falte la evidencia que las separa (esto va a lagunas).
- Si aparece una hipótesis nueva, se añade como columna y se valora **toda** la columna.
- Se resume lo cambiado en el campo `refinamiento`.

**Control:** el campo `refinamiento` explica qué cambió, o declara de forma expresa que no hubo cambios y por qué.

## Paso 5. Conclusiones provisionales

- Se ordenan las hipótesis por **inconsistencia ponderada**, de menor a mayor (ver fórmula en `escalas.md`).
- La hipótesis más probable es la que tiene **menos evidencia en contra**, no la que más evidencia a favor acumula.
- La puntuación sirve de guía. Si el juicio del analista se aparta de ella, se explica (el script emite un aviso).

## Paso 6. Análisis de sensibilidad

Para las 2 o 3 evidencias o supuestos que más pesan en la conclusión:

- ¿Qué pasa si son falsos, se han interpretado mal o son fruto de un engaño?
- ¿Vienen de una sola fuente o de un solo canal?
- ¿Cambiaría el orden de las hipótesis si se eliminaran?

**Control:** al menos una entrada en `sensibilidad`, que apunte a evidencias existentes.

## Paso 7. Comunicar las conclusiones

- Cada conclusión clave lleva:
  - `termino`, de la escala OTAN, y su rango porcentual (lo añade el script).
  - `confianza` (Alta, Media o Baja): calidad de la base probatoria. **No es lo mismo que la probabilidad.**
  - `fundamento`: las evidencias que la sostienen, citadas por su ID.
- Se razona también por qué se descartan o se rebajan las demás hipótesis (`evaluacion`).
- Formato BLUF: lo esencial va al principio.

## Paso 8. Indicadores y lagunas

- `indicadores`: hechos observables futuros que reforzarían o debilitarían cada hipótesis, con un plazo. Al menos uno por cada hipótesis que no esté rechazada.
- `lagunas`: información que falta y el requerimiento concreto para obtenerla.

**Control:** hay indicadores para toda hipótesis en estado `Se mantiene` o `Abierta`.

## Sesgos a vigilar (lista de comprobación)

- **Confirmación:** ¿se buscó evidencia contra la hipótesis favorita?
- **Anclaje:** ¿la primera hipótesis condicionó las demás?
- **Disponibilidad:** ¿pesa más lo más reciente o lo más mediático?
- **Imagen especular:** ¿se atribuye al actor la lógica propia?
- **Fuente única:** ¿varias evidencias proceden en realidad del mismo origen (circular reporting)?
- **Sesgo del modelo:** si se ha usado IA, ¿se han verificado las fuentes enlazadas?, ¿hay sesgo de lengua o de cobertura?
