# Escalas y convenciones

Estas tablas están replicadas en `scripts/generar_ahc.py` (constantes `ESCALA_PROBABILIDAD`, `ALMIRANTAZGO_*`, `PESOS`). Si se cambia una, hay que cambiar la otra.

## 1. Escala de probabilidad (OTAN, AJP-2.1)

| Término | Rango | Término OTAN (EN) |
| --- | --- | --- |
| Muy probable | > 90 % | Highly likely |
| Probable | 60–90 % | Likely |
| Tan probable como improbable | 40–60 % | Even chance |
| Improbable | 10–40 % | Unlikely |
| Muy improbable | < 10 % | Highly unlikely |

- En el informe se escribe el término **y** el rango, por ejemplo: «Es probable (60–90 %) que…».
- No se usan otros términos estimativos («posible», «cabe pensar», «podría») en las conclusiones.
- *Verificación pendiente:* los rangos corresponden a la tabla de la AJP-2.1 (Ed. B). Contrástalos con la edición en vigor que use tu organización y ajústalos aquí y en el script si difieren.

## 2. Confianza analítica

Se evalúa aparte de la probabilidad. Mide la solidez de la base, no la verosimilitud del hecho.

| Nivel | Criterio |
| --- | --- |
| Alta | Varias fuentes independientes y fiables; pocas lagunas; supuestos débiles o contrastados. |
| Media | Fuentes creíbles pero limitadas, o alguna dependencia de una fuente única; lagunas relevantes. |
| Baja | Información escasa, fragmentaria o de fiabilidad dudosa; fuerte dependencia de supuestos. |

## 3. Código del Almirantazgo (OTAN, STANAG 2511 / AJP-2.1)

### Fiabilidad de la fuente

| Código | Significado |
| --- | --- |
| A | Completamente fiable |
| B | Normalmente fiable |
| C | Bastante fiable |
| D | No siempre fiable |
| E | Poco fiable |
| F | No puede valorarse |

### Credibilidad de la información

| Código | Significado |
| --- | --- |
| 1 | Confirmada por otras fuentes |
| 2 | Probablemente cierta |
| 3 | Posiblemente cierta |
| 4 | Dudosa |
| 5 | Improbable |
| 6 | No puede valorarse |

Fiabilidad y credibilidad se valoran **por separado**: una fuente A puede dar una información 4.

## 4. Valoraciones de la matriz

| Valor | Significado | Contribución a la inconsistencia |
| --- | --- | --- |
| CC | Muy consistente | 0 |
| C | Consistente | 0 |
| N | Neutra / ambigua | 0 |
| NA | No aplica | 0 |
| I | Inconsistente | 1 |
| II | Muy inconsistente | 2 |

## 5. Ponderación (convención de esta skill, no doctrina)

```text
peso(evidencia)      = factor(credibilidad) × factor(relevancia)
factor               : Alta = 1,0 · Media = 0,7 · Baja = 0,4
inconsistencia(H)    = Σ peso(e) × contribución(valoración(e, H))
```

- Ordenación: de **menor** a **mayor** inconsistencia ponderada.
- Los factores se pueden cambiar en la hoja `Pesos` del Excel: las fórmulas se recalculan.
- La matriz también cuenta las consistencias (CC y C) como dato informativo, pero **no** las usa para ordenar.
