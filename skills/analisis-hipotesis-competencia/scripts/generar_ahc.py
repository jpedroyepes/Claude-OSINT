#!/usr/bin/env python3
"""generar_ahc.py — valida un caso AHC (caso.json) y genera el informe .docx
y la matriz .xlsx con el modelo fijo de la skill `analisis-hipotesis-competencia`.

Uso:
    python3 generar_ahc.py caso.json [--salida DIR] [--solo-validar]

Código de salida: 0 si todo va bien (puede haber avisos), 1 si hay errores de
validación (no se genera nada) y 2 si hay un error de uso o de dependencias.

Requiere: python-docx, openpyxl.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# Escalas: mantener sincronizadas con references/escalas.md
# ---------------------------------------------------------------------------

ESCALA_PROBABILIDAD = {
    "Muy probable": "> 90 %",
    "Probable": "60–90 %",
    "Tan probable como improbable": "40–60 %",
    "Improbable": "10–40 %",
    "Muy improbable": "< 10 %",
}
ESCALA_EN = {
    "Muy probable": "Highly likely",
    "Probable": "Likely",
    "Tan probable como improbable": "Even chance",
    "Improbable": "Unlikely",
    "Muy improbable": "Highly unlikely",
}
CONFIANZA = {
    "Alta": "Varias fuentes independientes y fiables; pocas lagunas; supuestos débiles o contrastados.",
    "Media": "Fuentes creíbles pero limitadas o con alguna dependencia de fuente única; lagunas relevantes.",
    "Baja": "Información escasa, fragmentaria o de fiabilidad dudosa; fuerte dependencia de supuestos.",
}
ALMIRANTAZGO_FIABILIDAD = {
    "A": "Completamente fiable",
    "B": "Normalmente fiable",
    "C": "Bastante fiable",
    "D": "No siempre fiable",
    "E": "Poco fiable",
    "F": "No puede valorarse",
}
ALMIRANTAZGO_CREDIBILIDAD = {
    "1": "Confirmada por otras fuentes",
    "2": "Probablemente cierta",
    "3": "Posiblemente cierta",
    "4": "Dudosa",
    "5": "Improbable",
    "6": "No puede valorarse",
}
VALORACIONES = {
    "CC": ("Muy consistente", 0),
    "C": ("Consistente", 0),
    "N": ("Neutra / ambigua", 0),
    "NA": ("No aplica", 0),
    "I": ("Inconsistente", 1),
    "II": ("Muy inconsistente", 2),
}
PESOS = {"Alta": 1.0, "Media": 0.7, "Baja": 0.4}
TIPOS_HIPOTESIS = {"principal", "alternativa", "engano", "nula"}
TIPOS_EVIDENCIA = {"Hecho", "Documento", "Testimonio", "Medio", "Supuesto", "Ausencia", "Argumento"}
ESTADOS = {"Se mantiene", "Abierta", "Rechazada"}

NOTA_IA = (
    "Este documento se ha elaborado con apoyo de herramientas de inteligencia artificial "
    "para la búsqueda de fuentes abiertas y la redacción. Todos los datos se han contrastado "
    "con las fuentes enlazadas, y la selección, el análisis y las conclusiones son "
    "responsabilidad del autor."
)

COLORES = {  # relleno de celdas por valoración (hex sin #)
    "CC": "1E7B34",
    "C": "A8D5A2",
    "N": "EDEDED",
    "NA": "FFFFFF",
    "I": "F4B183",
    "II": "C00000",
}
TEXTO_BLANCO = {"CC", "II"}


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------

def _req(obj: dict, clave: str, donde: str, errores: list[str]):
    val = obj.get(clave)
    if val is None or (isinstance(val, (str, list, dict)) and not val):
        errores.append(f"{donde}: falta «{clave}».")
        return None
    return val


def validar(caso: dict) -> tuple[list[str], list[str], dict]:
    """Devuelve (errores, avisos, calculos)."""
    errores: list[str] = []
    avisos: list[str] = []

    ficha = caso.get("ficha") or {}
    for c in ("titulo", "pregunta_clave", "fecha", "fecha_corte", "analista", "difusion"):
        _req(ficha, c, "ficha", errores)

    # --- Hipótesis
    hips = caso.get("hipotesis") or []
    if len(hips) < 3:
        errores.append("hipotesis: se requieren al menos 3 hipótesis (paso 1).")
    ids_h: list[str] = []
    for i, h in enumerate(hips, 1):
        hid = _req(h, "id", f"hipotesis[{i}]", errores)
        _req(h, "enunciado", f"hipotesis[{i}]", errores)
        tipo = h.get("tipo")
        if tipo not in TIPOS_HIPOTESIS:
            errores.append(f"hipotesis[{i}]: tipo «{tipo}» no válido ({', '.join(sorted(TIPOS_HIPOTESIS))}).")
        if hid:
            if hid in ids_h:
                errores.append(f"hipotesis: id duplicado «{hid}».")
            ids_h.append(hid)
    tiene_engano = any(h.get("tipo") == "engano" for h in hips)
    if not tiene_engano and not (caso.get("engano_no_aplica") or "").strip():
        errores.append(
            "hipotesis: falta una hipótesis de tipo «engano» o la justificación «engano_no_aplica» (paso 1)."
        )
    if not any(h.get("tipo") == "nula" for h in hips):
        avisos.append("hipotesis: no hay hipótesis «nula» (statu quo / azar). Es recomendable considerarla.")

    # --- Evidencias
    evs = caso.get("evidencias") or []
    if not evs:
        errores.append("evidencias: la matriz no tiene evidencias.")
    ids_e: list[str] = []
    for i, e in enumerate(evs, 1):
        donde = f"evidencias[{i}]"
        eid = _req(e, "id", donde, errores)
        if eid:
            donde = f"evidencia {eid}"
            if eid in ids_e:
                errores.append(f"evidencias: id duplicado «{eid}».")
            ids_e.append(eid)
        _req(e, "descripcion", donde, errores)
        _req(e, "fuente", donde, errores)
        if e.get("tipo") not in TIPOS_EVIDENCIA:
            errores.append(f"{donde}: tipo «{e.get('tipo')}» no válido ({', '.join(sorted(TIPOS_EVIDENCIA))}).")
        if str(e.get("fiabilidad_fuente", "")) not in ALMIRANTAZGO_FIABILIDAD:
            errores.append(f"{donde}: «fiabilidad_fuente» debe ser A–F (código del Almirantazgo).")
        if str(e.get("credibilidad_info", "")) not in ALMIRANTAZGO_CREDIBILIDAD:
            errores.append(f"{donde}: «credibilidad_info» debe ser 1–6 (código del Almirantazgo).")
        for c in ("credibilidad", "relevancia"):
            if e.get(c) not in PESOS:
                errores.append(f"{donde}: «{c}» debe ser Alta, Media o Baja.")
        vals = e.get("valoraciones") or {}
        for hid in ids_h:
            v = vals.get(hid)
            if v is None:
                errores.append(f"{donde}: sin valoración para {hid} (paso 3: valorar todas las celdas).")
            elif v not in VALORACIONES:
                errores.append(f"{donde}: valoración «{v}» para {hid} no válida ({'/'.join(VALORACIONES)}).")
        extra = set(vals) - set(ids_h)
        if extra:
            errores.append(f"{donde}: valoraciones para hipótesis inexistentes: {', '.join(sorted(extra))}.")
        if e.get("url") and not re.match(r"^https?://", e["url"]):
            avisos.append(f"{donde}: la URL no empieza por http(s)://.")

    if not (caso.get("refinamiento") or "").strip():
        errores.append("refinamiento: describe los cambios del paso 4 o justifica que no los hubo.")

    # --- Conclusiones
    concl = caso.get("conclusiones_clave") or []
    if not concl:
        errores.append("conclusiones_clave: se requiere al menos una conclusión (paso 7).")
    for i, c in enumerate(concl, 1):
        donde = f"conclusiones_clave[{i}]"
        _req(c, "texto", donde, errores)
        _req(c, "fundamento", donde, errores)
        if c.get("termino") not in ESCALA_PROBABILIDAD:
            errores.append(f"{donde}: «termino» debe ser uno de: {', '.join(ESCALA_PROBABILIDAD)}.")
        if c.get("confianza") not in CONFIANZA:
            errores.append(f"{donde}: «confianza» debe ser Alta, Media o Baja.")
        if c.get("hipotesis") and c["hipotesis"] not in ids_h:
            errores.append(f"{donde}: hipótesis «{c['hipotesis']}» inexistente.")

    # --- Evaluación
    evals = caso.get("evaluacion") or []
    eval_ids = {ev.get("hipotesis") for ev in evals}
    for hid in ids_h:
        if hid not in eval_ids:
            errores.append(f"evaluacion: falta la evaluación de {hid} (paso 7).")
    for ev in evals:
        if ev.get("estado") not in ESTADOS:
            errores.append(f"evaluacion {ev.get('hipotesis')}: estado debe ser {', '.join(sorted(ESTADOS))}.")
        if not (ev.get("razonamiento") or "").strip():
            errores.append(f"evaluacion {ev.get('hipotesis')}: falta «razonamiento».")

    # --- Sensibilidad
    sens = caso.get("sensibilidad") or []
    if not sens:
        errores.append("sensibilidad: se requiere al menos una entrada (paso 6).")
    for s in sens:
        for ref in s.get("evidencias") or []:
            if ref not in ids_e:
                errores.append(f"sensibilidad: referencia a evidencia inexistente «{ref}».")
        if not (s.get("riesgo") or "").strip() or not (s.get("efecto") or "").strip():
            errores.append("sensibilidad: cada entrada requiere «riesgo» y «efecto».")

    # --- Indicadores
    inds = caso.get("indicadores") or []
    vivas = {ev.get("hipotesis") for ev in evals if ev.get("estado") in ("Se mantiene", "Abierta")}
    con_ind = {ind.get("hipotesis") for ind in inds}
    for hid in sorted(vivas - con_ind):
        if hid in ids_h:
            errores.append(f"indicadores: falta al menos un indicador para {hid}, que sigue viva (paso 8).")
    if not (caso.get("lagunas") or []):
        avisos.append("lagunas: no se han declarado lagunas de información. ¿De verdad no hay ninguna?")

    # --- Cálculos (solo si la matriz es coherente)
    calc: dict = {}
    if not errores:
        calc = calcular(caso)
        orden = calc["orden"]
        principal_c = [c.get("hipotesis") for c in concl if c.get("hipotesis")]
        if principal_c and principal_c[0] != orden[0]:
            avisos.append(
                f"La conclusión principal apunta a {principal_c[0]}, pero la hipótesis menos inconsistente "
                f"es {orden[0]}. Explica la divergencia en la evaluación."
            )
        for eid in calc["no_diagnosticas"]:
            avisos.append(f"evidencia {eid}: no diagnóstica (misma valoración en todas las hipótesis).")
        for hid in ids_h:
            est = next((ev.get("estado") for ev in evals if ev.get("hipotesis") == hid), None)
            if est == "Rechazada" and calc["n_inconsistencias"][hid] == 0:
                avisos.append(f"{hid} está «Rechazada» sin ninguna valoración I/II en la matriz.")
    return errores, avisos, calc


def calcular(caso: dict) -> dict:
    hips = [h["id"] for h in caso["hipotesis"]]
    incons = {h: 0.0 for h in hips}
    n_inc = {h: 0 for h in hips}
    n_con = {h: 0 for h in hips}
    no_diag = []
    pesos = {}
    for e in caso["evidencias"]:
        peso = PESOS[e["credibilidad"]] * PESOS[e["relevancia"]]
        pesos[e["id"]] = peso
        vals = e["valoraciones"]
        if len({vals[h] for h in hips}) == 1:
            no_diag.append(e["id"])
        for h in hips:
            v = vals[h]
            incons[h] += peso * VALORACIONES[v][1]
            if v in ("I", "II"):
                n_inc[h] += 1
            if v in ("C", "CC"):
                n_con[h] += 1
    orden = sorted(hips, key=lambda h: (incons[h], hips.index(h)))
    return {
        "inconsistencia": {h: round(x, 2) for h, x in incons.items()},
        "n_inconsistencias": n_inc,
        "n_consistencias": n_con,
        "no_diagnosticas": no_diag,
        "pesos": pesos,
        "orden": orden,
    }


# ---------------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------------

def generar_xlsx(caso: dict, calc: dict, ruta: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    hips = caso["hipotesis"]
    evs = caso["evidencias"]
    nh, ne = len(hips), len(evs)
    wb = Workbook()
    negrita = Font(bold=True)
    cab_fill = PatternFill("solid", fgColor="1F3864")
    cab_font = Font(bold=True, color="FFFFFF")
    fino = Side(style="thin", color="999999")
    borde = Border(left=fino, right=fino, top=fino, bottom=fino)
    envolver = Alignment(wrap_text=True, vertical="top")
    centro = Alignment(horizontal="center", vertical="center", wrap_text=True)

    def cabecera(ws, fila, textos):
        for j, t in enumerate(textos, 1):
            c = ws.cell(row=fila, column=j, value=t)
            c.fill, c.font, c.alignment, c.border = cab_fill, cab_font, centro, borde

    # --- Hoja Pesos (primero, para referenciarla)
    wp = wb.active
    wp.title = "Matriz"
    ws_pesos = wb.create_sheet("Pesos")
    cabecera(ws_pesos, 1, ["Nivel", "Factor"])
    for i, (k, v) in enumerate(PESOS.items(), 2):
        ws_pesos.cell(row=i, column=1, value=k).border = borde
        ws_pesos.cell(row=i, column=2, value=v).border = borde
    ws_pesos.cell(row=6, column=1, value="peso = factor(credibilidad) × factor(relevancia). Editable: la matriz se recalcula.")
    ws_pesos.column_dimensions["A"].width = 14

    # --- Hoja Matriz
    ws = wp
    ficha = caso["ficha"]
    ws["A1"] = f"Matriz AHC — {ficha['titulo']}"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Pregunta clave: {ficha['pregunta_clave']}"
    ws["A2"].font = Font(italic=True)
    F0 = 4  # fila de cabecera
    col_h0 = 7  # primera columna de hipótesis (G)
    col_diag = col_h0 + nh
    col_aux0 = col_diag + 1
    cabecera(
        ws, F0,
        ["ID", "Evidencia / argumento", "Tipo", "Credibilidad", "Relevancia", "Peso"]
        + [h["id"] for h in hips] + ["Diagnosticidad"] + [f"aux {h['id']}" for h in hips],
    )
    for j, h in enumerate(hips):
        ws.cell(row=F0 - 1, column=col_h0 + j, value=h["enunciado"]).alignment = Alignment(
            wrap_text=True, vertical="bottom", text_rotation=0
        )
    ws.row_dimensions[F0 - 1].height = 60

    dv_val = DataValidation(type="list", formula1='"CC,C,N,I,II,NA"', allow_blank=False)
    dv_niv = DataValidation(type="list", formula1='"Alta,Media,Baja"', allow_blank=False)
    ws.add_data_validation(dv_val)
    ws.add_data_validation(dv_niv)

    L = get_column_letter
    hL0, hL1 = L(col_h0), L(col_h0 + nh - 1)
    for i, e in enumerate(evs):
        r = F0 + 1 + i
        ws.cell(row=r, column=1, value=e["id"])
        ws.cell(row=r, column=2, value=e["descripcion"]).alignment = envolver
        ws.cell(row=r, column=3, value=e["tipo"])
        ws.cell(row=r, column=4, value=e["credibilidad"])
        ws.cell(row=r, column=5, value=e["relevancia"])
        dv_niv.add(f"D{r}:E{r}")
        ws.cell(
            row=r, column=6,
            value=f"=VLOOKUP(D{r},Pesos!$A$2:$B$4,2,FALSE)*VLOOKUP(E{r},Pesos!$A$2:$B$4,2,FALSE)",
        ).number_format = "0.00"
        for j, h in enumerate(hips):
            c = ws.cell(row=r, column=col_h0 + j, value=e["valoraciones"][h["id"]])
            c.alignment = centro
            aux = ws.cell(
                row=r, column=col_aux0 + j,
                value=f'=$F{r}*IF({L(col_h0 + j)}{r}="II",2,IF({L(col_h0 + j)}{r}="I",1,0))',
            )
            aux.number_format = "0.00"
        ws.cell(
            row=r, column=col_diag,
            value=f'=IF(COUNTIF({hL0}{r}:{hL1}{r},{hL0}{r})=COLUMNS({hL0}{r}:{hL1}{r}),"No diagnóstica","Diagnóstica")',
        )
        for col in range(1, col_aux0 + nh):
            ws.cell(row=r, column=col).border = borde
            if col not in range(col_h0, col_h0 + nh):
                ws.cell(row=r, column=col).alignment = envolver
    rf0, rf1 = F0 + 1, F0 + ne
    dv_val.add(f"{hL0}{rf0}:{hL1}{rf1}")

    # Formato condicional por valoración
    for v, color in COLORES.items():
        ws.conditional_formatting.add(
            f"{hL0}{rf0}:{hL1}{rf1}",
            CellIsRule(
                operator="equal", formula=[f'"{v}"'],
                fill=PatternFill("solid", fgColor=color, bgColor=color),
                font=Font(bold=True, color="FFFFFF" if v in TEXTO_BLANCO else "000000"),
            ),
        )
    ws.conditional_formatting.add(
        f"{L(col_diag)}{rf0}:{L(col_diag)}{rf1}",
        CellIsRule(operator="equal", formula=['"No diagnóstica"'],
                   fill=PatternFill("solid", fgColor="FFF2CC", bgColor="FFF2CC")),
    )

    # Totales
    filas_tot = [
        ("Inconsistencia ponderada (menor = más probable)", "inc"),
        ("N.º de valoraciones I / II", "ni"),
        ("N.º de valoraciones C / CC (informativo)", "nc"),
        ("Orden (1 = menos inconsistente)", "rk"),
    ]
    rt0 = rf1 + 2
    for k, (rotulo, tipo) in enumerate(filas_tot):
        r = rt0 + k
        ws.cell(row=r, column=2, value=rotulo).font = negrita
        for j in range(nh):
            hl = L(col_h0 + j)
            al = L(col_aux0 + j)
            if tipo == "inc":
                f = f"=SUM({al}{rf0}:{al}{rf1})"
            elif tipo == "ni":
                f = f'=COUNTIF({hl}{rf0}:{hl}{rf1},"I")+COUNTIF({hl}{rf0}:{hl}{rf1},"II")'
            elif tipo == "nc":
                f = f'=COUNTIF({hl}{rf0}:{hl}{rf1},"C")+COUNTIF({hl}{rf0}:{hl}{rf1},"CC")'
            else:
                f = f"=RANK({hl}{rt0},${hL0}${rt0}:${hL1}${rt0},1)"
            c = ws.cell(row=r, column=col_h0 + j, value=f)
            c.font, c.alignment, c.border = negrita, centro, borde
            if tipo == "inc":
                c.number_format = "0.00"

    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 60
    ws.column_dimensions["C"].width = 12
    for col in "DEF":
        ws.column_dimensions[col].width = 12
    for j in range(nh):
        ws.column_dimensions[L(col_h0 + j)].width = 14
        ws.column_dimensions[L(col_aux0 + j)].hidden = True
    ws.column_dimensions[L(col_diag)].width = 16
    ws.freeze_panes = ws.cell(row=F0 + 1, column=3)

    # Leyenda
    rl = rt0 + len(filas_tot) + 1
    ws.cell(row=rl, column=2, value="Leyenda").font = negrita
    for k, (v, (desc, pts)) in enumerate(VALORACIONES.items(), 1):
        ws.cell(row=rl + k, column=2, value=f"{v} — {desc} (inconsistencia: {pts})")

    # --- Hoja Hipótesis
    wh = wb.create_sheet("Hipótesis")
    cabecera(wh, 1, ["ID", "Enunciado", "Tipo", "Estado", "Razonamiento"])
    evals = {ev["hipotesis"]: ev for ev in caso["evaluacion"]}
    for i, h in enumerate(hips, 2):
        ev = evals.get(h["id"], {})
        for j, v in enumerate([h["id"], h["enunciado"], h["tipo"], ev.get("estado", ""), ev.get("razonamiento", "")], 1):
            c = wh.cell(row=i, column=j, value=v)
            c.alignment, c.border = envolver, borde
    for col, w in zip("ABCDE", (6, 60, 12, 14, 80)):
        wh.column_dimensions[col].width = w

    # --- Hoja Evidencias
    we = wb.create_sheet("Evidencias")
    cols = ["ID", "Descripción", "Tipo", "Fuente", "URL", "Fecha", "Fiabilidad fuente",
            "Credibilidad info", "Código", "Credibilidad", "Relevancia", "Comentario"]
    cabecera(we, 1, cols)
    for i, e in enumerate(evs, 2):
        fila = [e["id"], e["descripcion"], e["tipo"], e["fuente"], e.get("url", ""), e.get("fecha", ""),
                e["fiabilidad_fuente"], str(e["credibilidad_info"]),
                f"{e['fiabilidad_fuente']}{e['credibilidad_info']}", e["credibilidad"], e["relevancia"],
                e.get("comentario", "")]
        for j, v in enumerate(fila, 1):
            c = we.cell(row=i, column=j, value=v)
            c.alignment, c.border = envolver, borde
            if j == 5 and v:
                c.hyperlink = v
                c.font = Font(color="0563C1", underline="single")
    for col, w in zip("ABCDEFGHIJKL", (6, 50, 12, 28, 30, 12, 10, 10, 8, 12, 12, 50)):
        we.column_dimensions[col].width = w

    # --- Hoja Conclusiones
    wc = wb.create_sheet("Conclusiones")
    cabecera(wc, 1, ["Conclusión", "Hipótesis", "Término", "Rango", "Confianza", "Fundamento"])
    for i, c in enumerate(caso["conclusiones_clave"], 2):
        fila = [c["texto"], c.get("hipotesis", ""), c["termino"], ESCALA_PROBABILIDAD[c["termino"]],
                c["confianza"], c["fundamento"]]
        for j, v in enumerate(fila, 1):
            cell = wc.cell(row=i, column=j, value=v)
            cell.alignment, cell.border = envolver, borde
    for col, w in zip("ABCDEF", (60, 10, 26, 10, 10, 60)):
        wc.column_dimensions[col].width = w

    # --- Hoja Escalas
    wz = wb.create_sheet("Escalas")
    r = 1
    for titulo, tabla in (
        ("Escala de probabilidad (OTAN AJP-2.1)", ESCALA_PROBABILIDAD),
        ("Confianza analítica", CONFIANZA),
        ("Almirantazgo — fiabilidad de la fuente", ALMIRANTAZGO_FIABILIDAD),
        ("Almirantazgo — credibilidad de la información", ALMIRANTAZGO_CREDIBILIDAD),
        ("Valoraciones de la matriz", {k: v[0] for k, v in VALORACIONES.items()}),
    ):
        wz.cell(row=r, column=1, value=titulo).font = negrita
        r += 1
        for k, v in tabla.items():
            wz.cell(row=r, column=1, value=k)
            wz.cell(row=r, column=2, value=v)
            r += 1
        r += 1
    wz.column_dimensions["A"].width = 30
    wz.column_dimensions["B"].width = 90

    wb.save(ruta)


# ---------------------------------------------------------------------------
# Word
# ---------------------------------------------------------------------------

def generar_docx(caso: dict, calc: dict, ruta: Path) -> None:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    ficha = caso["ficha"]
    hips = caso["hipotesis"]
    evs = caso["evidencias"]
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10.5)
    for sec in doc.sections:  # A4, márgenes de 2 cm (17 cm útiles)
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2)

    def sombrear(celda, hex_color):
        tcPr = celda._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hex_color)
        tcPr.append(shd)

    def tabla(cabeceras, filas, anchos=None):
        t = doc.add_table(rows=1, cols=len(cabeceras))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, h in enumerate(cabeceras):
            c = t.rows[0].cells[j]
            c.text = ""
            run = c.paragraphs[0].add_run(str(h))
            run.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            sombrear(c, "1F3864")
        for fila in filas:
            cells = t.add_row().cells
            for j, v in enumerate(fila):
                cells[j].text = "" if v is None else str(v)
        if anchos:
            t.autofit = False
            for j, w in enumerate(anchos):
                t.columns[j].width = Cm(w)
            for row in t.rows:
                for j, w in enumerate(anchos):
                    row.cells[j].width = Cm(w)
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    for run in p.runs:
                        run.font.size = Pt(9)
        doc.add_paragraph()
        return t

    def vacio(motivo="Sin contenido en este análisis."):
        doc.add_paragraph().add_run(motivo).italic = True

    # Portada / ficha
    tit = doc.add_heading(ficha["titulo"], level=0)
    tit.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p = doc.add_paragraph()
    p.add_run("Informe de Análisis de Hipótesis en Competencia (AHC)").italic = True
    tabla(
        ["Campo", "Valor"],
        [
            ("Fecha del informe", ficha["fecha"]),
            ("Fecha de corte de la información", ficha["fecha_corte"]),
            ("Analista", ficha["analista"]),
            ("Solicitante", ficha.get("solicitante", "—")),
            ("Difusión", ficha["difusion"]),
            ("Horizonte temporal", ficha.get("horizonte_temporal", "—")),
        ],
        [5.5, 11.5],
    )

    # 1 BLUF
    doc.add_heading("1. Conclusiones clave", level=1)
    for c in caso["conclusiones_clave"]:
        par = doc.add_paragraph(style="List Bullet")
        par.add_run(f"{c['termino']} ({ESCALA_PROBABILIDAD[c['termino']]}). ").bold = True
        par.add_run(c["texto"])
        par.add_run(f" Confianza: {c['confianza']}.").italic = True
        sub = doc.add_paragraph(f"Fundamento: {c['fundamento']}")
        sub.paragraph_format.left_indent = Pt(18)
        for run in sub.runs:
            run.font.size = Pt(9)

    # 2 Pregunta
    doc.add_heading("2. Pregunta clave y alcance", level=1)
    p = doc.add_paragraph()
    p.add_run("Pregunta clave: ").bold = True
    p.add_run(ficha["pregunta_clave"])
    if ficha.get("alcance"):
        doc.add_paragraph(ficha["alcance"])

    # 3 Hipótesis
    doc.add_heading("3. Hipótesis", level=1)
    tabla(["ID", "Enunciado", "Tipo"], [(h["id"], h["enunciado"], h["tipo"]) for h in hips], [1.2, 12.8, 3])
    if caso.get("engano_no_aplica"):
        p = doc.add_paragraph()
        p.add_run("Hipótesis de engaño no considerada: ").bold = True
        p.add_run(caso["engano_no_aplica"])

    # 4 Evidencias
    doc.add_heading("4. Evidencias y argumentos", level=1)
    tabla(
        ["ID", "Descripción", "Tipo", "Fuente", "Fecha", "Código", "Cred.", "Relev."],
        [
            (e["id"], e["descripcion"], e["tipo"], e["fuente"], e.get("fecha", ""),
             f"{e['fiabilidad_fuente']}{e['credibilidad_info']}", e["credibilidad"], e["relevancia"])
            for e in evs
        ],
        [0.9, 5.4, 1.8, 2.8, 1.9, 1.3, 1.45, 1.45],
    )

    # 5 Matriz
    doc.add_heading("5. Matriz AHC", level=1)
    doc.add_paragraph(
        "Valoraciones: CC muy consistente · C consistente · N neutra · NA no aplica · "
        "I inconsistente · II muy inconsistente. La matriz completa, con fórmulas, figura en el "
        "fichero Excel adjunto."
    )
    t = tabla(
        ["Evidencia", "Peso"] + [h["id"] for h in hips],
        [(e["id"], f"{calc['pesos'][e['id']]:.2f}", *[e["valoraciones"][h["id"]] for h in hips]) for e in evs]
        + [("Inconsistencia ponderada", "", *[f"{calc['inconsistencia'][h['id']]:.2f}" for h in hips])]
        + [("Orden", "", *[str(calc["orden"].index(h["id"]) + 1) for h in hips])],
    )
    for i, e in enumerate(evs, 1):
        for j, h in enumerate(hips):
            v = e["valoraciones"][h["id"]]
            celda = t.rows[i].cells[2 + j]
            sombrear(celda, COLORES[v])
            celda.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in celda.paragraphs[0].runs:
                run.bold = True
                if v in TEXTO_BLANCO:
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for row in t.rows[-2:]:
        for c in row.cells:
            for run in c.paragraphs[0].runs:
                run.bold = True

    # 6 Diagnosticidad
    doc.add_heading("6. Diagnosticidad y refinamiento", level=1)
    if calc["no_diagnosticas"]:
        doc.add_paragraph(
            "Evidencias no diagnósticas (misma valoración en todas las hipótesis; no discriminan): "
            + ", ".join(calc["no_diagnosticas"]) + "."
        )
    else:
        doc.add_paragraph("Todas las evidencias discriminan entre al menos dos hipótesis.")
    doc.add_paragraph(caso["refinamiento"])

    # 7 Evaluación
    doc.add_heading("7. Evaluación de las hipótesis", level=1)
    evals = {ev["hipotesis"]: ev for ev in caso["evaluacion"]}
    for hid in calc["orden"]:
        h = next(x for x in hips if x["id"] == hid)
        ev = evals[hid]
        p = doc.add_paragraph()
        p.add_run(f"{hid} — {ev['estado']} ").bold = True
        p.add_run(f"(inconsistencia ponderada {calc['inconsistencia'][hid]:.2f}). ").italic = True
        p.add_run(h["enunciado"])
        doc.add_paragraph(ev["razonamiento"])

    # 8 Sensibilidad
    doc.add_heading("8. Análisis de sensibilidad", level=1)
    tabla(
        ["Evidencias", "Riesgo", "Efecto sobre la conclusión"],
        [(", ".join(s.get("evidencias") or []) or "—", s["riesgo"], s["efecto"]) for s in caso["sensibilidad"]],
        [2.2, 7.4, 7.4],
    )

    # 9 Indicadores
    doc.add_heading("9. Indicadores y señales a vigilar", level=1)
    if caso.get("indicadores"):
        tabla(
            ["Hipótesis", "Indicador", "Sentido", "Plazo"],
            [(i.get("hipotesis", ""), i["indicador"], i.get("sentido", "Refuerza"), i.get("plazo", "—"))
             for i in caso["indicadores"]],
            [2, 10, 2.5, 2.5],
        )
    else:
        vacio()

    # 10 Lagunas
    doc.add_heading("10. Lagunas de información y requerimientos", level=1)
    if caso.get("lagunas"):
        tabla(["Laguna", "Requerimiento"], [(lg["laguna"], lg.get("requerimiento", "—")) for lg in caso["lagunas"]])
    else:
        vacio("No se han identificado lagunas relevantes.")

    # 11 Fuentes
    doc.add_heading("11. Fuentes", level=1)
    for e in evs:
        linea = f"[{e['id']}] {e['fuente']}"
        if e.get("fecha"):
            linea += f" ({e['fecha']})"
        if e.get("url"):
            linea += f". {e['url']}"
        doc.add_paragraph(linea, style="List Number")

    # 12 Nota metodológica
    doc.add_heading("12. Nota metodológica", level=1)
    doc.add_paragraph(
        "Análisis de Hipótesis en Competencia según Heuer (Psychology of Intelligence Analysis, 1999, cap. 8), "
        "con extensiones: hipótesis de engaño, ponderación de evidencias por credibilidad y relevancia "
        "(factores Alta 1,0 · Media 0,7 · Baja 0,4), código del Almirantazgo para fuentes e información, "
        "escala de probabilidad OTAN (AJP-2.1) y confianza analítica evaluada por separado. "
        "Las hipótesis se ordenan por inconsistencia ponderada: la más probable es la que acumula menos "
        "evidencia en contra. La puntuación orienta, pero no sustituye, el juicio del analista."
    )
    tabla(["Término", "Rango"], list(ESCALA_PROBABILIDAD.items()))
    if caso.get("nota_metodologica"):
        p = doc.add_paragraph()
        p.add_run("Desviaciones u observaciones: ").bold = True
        p.add_run(caso["nota_metodologica"])

    if ficha.get("nota_ia", True):
        doc.add_heading("Nota sobre el uso de inteligencia artificial", level=2)
        doc.add_paragraph(NOTA_IA).runs[0].italic = True

    # Pie
    sec = doc.sections[0]
    pie = sec.footer.paragraphs[0]
    pie.text = f"{ficha['difusion']} · {ficha['titulo']} · AHC"
    pie.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.save(ruta)


# ---------------------------------------------------------------------------

def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:60] or "caso-ahc"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("caso", type=Path, help="Fichero caso.json")
    ap.add_argument("--salida", type=Path, default=None, help="Directorio de salida (por defecto, el del caso)")
    ap.add_argument("--solo-validar", action="store_true", help="Valida sin generar ficheros")
    args = ap.parse_args()

    try:
        caso = json.loads(args.caso.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: no se puede leer {args.caso}: {exc}", file=sys.stderr)
        return 2

    errores, avisos, calc = validar(caso)
    for a in avisos:
        print(f"AVISO: {a}")
    if errores:
        for e in errores:
            print(f"ERROR: {e}", file=sys.stderr)
        print(f"\n{len(errores)} error(es). No se ha generado nada.", file=sys.stderr)
        return 1

    print("Orden por inconsistencia ponderada: "
          + " < ".join(f"{h} ({calc['inconsistencia'][h]:.2f})" for h in calc["orden"]))
    if args.solo_validar:
        print("Validación correcta.")
        return 0

    try:
        import docx  # noqa: F401
        import openpyxl  # noqa: F401
    except ImportError as exc:
        print(f"ERROR: falta una dependencia ({exc}). Instala: pip install python-docx openpyxl", file=sys.stderr)
        return 2

    salida = args.salida or args.caso.resolve().parent
    salida.mkdir(parents=True, exist_ok=True)
    base = f"{_dt.date.today():%Y%m%d}_{slug(caso['ficha']['titulo'])}"
    rx = salida / f"{base}_matriz.xlsx"
    rd = salida / f"{base}_informe.docx"
    generar_xlsx(caso, calc, rx)
    generar_docx(caso, calc, rd)
    print(f"Generado: {rd}")
    print(f"Generado: {rx}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
