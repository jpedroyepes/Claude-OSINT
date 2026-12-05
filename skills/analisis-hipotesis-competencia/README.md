# `analisis-hipotesis-competencia` skill

Modelo de trabajo fijo para informes de **Análisis de Hipótesis en Competencia (AHC / ACH)**: siempre los mismos pasos, la misma escala y la misma estructura de informe.

| Campo | Valor |
| --- | --- |
| Nombre | `analisis-hipotesis-competencia` |
| Versión | 1.0 |
| Método | Heuer (1999, cap. 8) + extensiones (engaño, ponderación, confianza, indicadores) |
| Escala | Probabilidad OTAN (AJP-2.1) y código del Almirantazgo |
| Entregables | `<fecha>_<slug>_informe.docx` y `<fecha>_<slug>_matriz.xlsx` |
| Skill complementaria | [`osint-methodology`](../osint-methodology/), para la obtención de fuentes |

## Cómo funciona

1. Claude sigue `SKILL.md` y `references/metodologia.md`: encargo, 8 pasos con controles y cierre.
2. El análisis se vuelca en un único `caso.json` (ver `assets/caso-plantilla.json`).
3. `scripts/generar_ahc.py` valida el caso y **no genera nada si falta un paso obligatorio**. Con un caso válido produce el informe y la matriz.

```bash
pip install python-docx openpyxl
python3 scripts/generar_ahc.py assets/caso-ejemplo.json --salida /tmp/ahc
python3 scripts/generar_ahc.py caso.json --solo-validar
```

## Qué bloquea la validación

- Menos de 3 hipótesis, o ninguna de engaño sin justificación (`engano_no_aplica`).
- Evidencias sin fuente, sin código del Almirantazgo o sin credibilidad o relevancia.
- Celdas de la matriz sin valorar.
- Paso de refinamiento vacío.
- Conclusiones sin término de la escala OTAN o sin nivel de confianza.
- Hipótesis sin evaluación razonada.
- Ausencia de análisis de sensibilidad.
- Hipótesis vivas sin indicadores.

Avisa, sin bloquear, cuando la conclusión principal no coincide con la hipótesis menos inconsistente, cuando hay evidencias no diagnósticas, cuando falta la hipótesis nula y cuando no hay lagunas declaradas.

## Instalación

- **Claude Code:** `cp -r skills/analisis-hipotesis-competencia ~/.claude/skills/`
- **claude.ai:** ejecuta `./scripts/empaquetar-skill-ahc.sh` y sube `dist/analisis-hipotesis-competencia.zip` en Ajustes > Capacidades > Skills.

## Mantenimiento

Las escalas están en dos sitios, `references/escalas.md` y las constantes de `scripts/generar_ahc.py`, y deben mantenerse sincronizadas. Los rangos de la escala OTAN están pendientes de verificar frente a la edición de la AJP-2.1 en vigor en tu organización.
