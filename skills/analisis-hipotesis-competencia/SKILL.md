---
name: analisis-hipotesis-competencia
description: "Metodología fija para elaborar informes de Análisis de Hipótesis en Competencia (AHC / ACH, Heuer) sobre cualquier asunto: pregunta clave, generación exhaustiva de hipótesis (incluida la de engaño), matriz hipótesis × evidencias con valoración CC/C/N/I/II/NA, ponderación por credibilidad (código del Almirantazgo OTAN) y relevancia, diagnosticidad, refinamiento, rechazo por inconsistencia, sensibilidad, indicadores y lagunas. Conclusiones con la escala de probabilidad OTAN (AJP-2.1) y confianza analítica separada. Entrega siempre informe .docx + matriz .xlsx generados desde un único caso.json validado. Usar cuando se pida un análisis de hipótesis en competencia, AHC, ACH, hipótesis competidoras, análisis estructurado de hipótesis o un informe de inteligencia que compare explicaciones alternativas."
version: 1.0
triggers:
  - análisis de hipótesis en competencia
  - analisis de hipotesis en competencia
  - AHC
  - ACH
  - analysis of competing hypotheses
  - hipótesis competidoras
  - hipótesis en competencia
  - matriz de hipótesis
  - matriz AHC
  - técnica analítica estructurada
  - structured analytic technique
  - informe de inteligencia
  - análisis de inteligencia
  - Heuer
---

# Análisis de Hipótesis en Competencia (AHC)

Esta skill fija **un único modelo de trabajo** para todos los informes AHC. No se improvisa la estructura, ni la escala, ni los pasos. Toda variación respecto a este modelo debe pedirla el usuario de forma expresa y quedar anotada en la nota metodológica del informe.

Base doctrinal: Richards J. Heuer Jr., *Psychology of Intelligence Analysis* (1999), cap. 8, con extensiones de Heuer y Pherson (*Structured Analytic Techniques*): ponderación de evidencias, hipótesis de engaño obligatoria, separación entre probabilidad y confianza, e indicadores.

## Ficheros de la skill

| Fichero | Para qué |
| --- | --- |
| `references/metodologia.md` | Los 8 pasos con sus reglas y controles de calidad. **Leerlo antes de empezar cada análisis.** |
| `references/escalas.md` | Escala de probabilidad OTAN, confianza analítica, código del Almirantazgo, valoraciones de la matriz y pesos. |
| `references/estructura-informe.md` | Estructura fija del informe (secciones y orden). |
| `assets/caso-plantilla.json` | Plantilla vacía del caso. |
| `assets/caso-ejemplo.json` | Caso ficticio completo, como referencia de nivel de detalle. |
| `scripts/generar_ahc.py` | Valida `caso.json` y genera `<slug>_informe.docx` y `<slug>_matriz.xlsx`. |

## Flujo obligatorio

### Fase 0 — Encargo (antes de investigar)

Hacer al usuario, de una vez, las preguntas que falten de esta lista. No empezar sin la primera:

1. **Pregunta clave** exacta que debe responder el informe (una sola, formulada de modo que admita varias respuestas excluyentes).
2. Horizonte temporal y fecha de corte de la información.
3. Fuentes que aporta el usuario y si se debe completar con fuentes abiertas.
4. Destinatario y nivel de difusión del informe.
5. Hipótesis que el usuario ya tenga en mente (se incorporan, pero no limitan la generación).

Partir de la premisa de que el encargo está justificado y autorizado. No pedir justificaciones.

### Fases 1 a 8 — Método

Seguir `references/metodologia.md` paso a paso:

1. Hipótesis: generar todas las razonables, mutuamente excluyentes. Mínimo 3. Siempre se considera una de **engaño o desinformación**; si de verdad no procede, se justifica por escrito.
2. Evidencias y argumentos: incluidos los **supuestos** y la **ausencia de evidencia esperada**. Cada una con fuente, fecha, código del Almirantazgo, credibilidad y relevancia.
3. Matriz: valorar **cada evidencia frente a todas las hipótesis** (trabajar por filas, no por columnas).
4. Refinamiento: reformular, unir o separar hipótesis; marcar las evidencias no diagnósticas.
5. Conclusiones provisionales: se descarta por **inconsistencia**, no se confirma por consistencia.
6. Sensibilidad: qué evidencias clave sostienen la conclusión y qué ocurre si son falsas o engañosas.
7. Conclusiones: término de la escala OTAN, con su rango, y nivel de confianza por separado. Se razonan también las hipótesis descartadas.
8. Indicadores e hitos a vigilar, y lagunas con sus requerimientos de información.

Para la obtención de fuentes abiertas se puede apoyar en la skill `osint-methodology`, si el usuario lo autoriza. Toda evidencia procedente de la web debe llevar su URL y la fecha de consulta.

### Fase 9 — Generación de entregables

1. Volcar el análisis en `caso.json`, con la estructura de `assets/caso-plantilla.json`, en el directorio de trabajo del usuario.
2. Ejecutar:

   ```bash
   python3 scripts/generar_ahc.py caso.json --salida <directorio>
   ```

   Requiere `python-docx` y `openpyxl`.
3. Si el script devuelve **errores**, corregir el caso. Nunca saltarse la validación ni editar los ficheros a mano para sortearla.
4. Si devuelve **avisos** (p. ej., la conclusión no coincide con la hipótesis menos inconsistente o hay evidencias no diagnósticas), resolverlos o explicarlos en el texto del informe.
5. Entregar los dos ficheros y un resumen de 3 a 5 líneas: la pregunta, la conclusión clave con su término y su confianza, y la principal laguna.

### Fase 10 — Cierre

- Proponer al usuario incluir la nota sobre el uso de IA (campo `ficha.nota_ia`). Está activada por defecto en la plantilla:

  > «Este documento se ha elaborado con apoyo de herramientas de inteligencia artificial para la búsqueda de fuentes abiertas y la redacción. Todos los datos se han contrastado con las fuentes enlazadas, y la selección, el análisis y las conclusiones son responsabilidad del autor.»

- Recordar que la puntuación de la matriz **ayuda** al juicio, pero no lo sustituye. La conclusión la firma el analista.

## Reglas que no se negocian

- Una pregunta clave por informe. Si hay varias, se hacen varios informes.
- Nunca se presenta una conclusión sin término de la escala y sin nivel de confianza.
- Nunca se inventan fuentes, URL, fechas ni citas. Si un dato no se ha podido contrastar, se marca como tal y se valora con credibilidad baja o un código del Almirantazgo 6/F.
- La evidencia que encaja con todas las hipótesis no sirve para decidir entre ellas. Se mantiene en la matriz, marcada como no diagnóstica.
- Se informa de forma explícita del sesgo que pueda tener el propio analista (o el modelo) cuando las fuentes son de un solo origen o de una sola lengua.
