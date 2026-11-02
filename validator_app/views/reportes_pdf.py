"""Vista: generacion de reportes e informes en PDF (reportlab). Sin dependencia de Tk."""

from __future__ import annotations

import io
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

TITULO_APP = "JSConnect Win Coverage"
COLOR_CABECERA = colors.HexColor("#1f538d")
COLOR_FILA_ALT = colors.HexColor("#f2f5fa")

_ESTILOS = getSampleStyleSheet()
_TITULO = ParagraphStyle("Titulo", parent=_ESTILOS["Title"], fontSize=20, spaceAfter=6)
_SUBTITULO = ParagraphStyle("Subtitulo", parent=_ESTILOS["Normal"], textColor=colors.grey)
_SECCION = ParagraphStyle("Seccion", parent=_ESTILOS["Heading2"], spaceBefore=14, spaceAfter=6)
_CUERPO = ParagraphStyle("Cuerpo", parent=_ESTILOS["BodyText"], leading=15, spaceAfter=4)


def _pie_de_pagina(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, TITULO_APP)
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


def _documento(ruta: Path | str, titulo: str, autor: str) -> SimpleDocTemplate:
    return SimpleDocTemplate(
        str(ruta), pagesize=A4, title=titulo, author=autor,
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
    )


def _encabezado(titulo: str, usuario: str, ahora: datetime) -> list[Any]:
    return [
        Paragraph(titulo, _TITULO),
        Paragraph(
            f"{TITULO_APP} · Generado por {usuario} el {ahora:%d/%m/%Y a las %H:%M}", _SUBTITULO
        ),
        Spacer(1, 0.5 * cm),
    ]


def _tabla(
    cabecera: Sequence[str], filas: Sequence[Sequence[Any]], anchos: Sequence[float]
) -> Table:
    """Tabla con la cabecera repetida en cada pagina y filas alternadas."""
    tabla = Table([list(cabecera), *[list(f) for f in filas]], colWidths=anchos, repeatRows=1)
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_CABECERA),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_FILA_ALT]),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return tabla


def _texto_riesgo(fila: dict[str, Any]) -> str:
    return f"{fila['riesgo']} · {fila['calificacion']}" if fila.get("riesgo") else "—"


def generar_reporte_clientes(
    ruta: Path | str, filas: list[dict[str, Any]], riesgo: str | None,
    usuario: str, ahora: datetime | None = None,
) -> None:
    """Reporte (solo hechos): clientes con su nivel de riesgo."""
    ahora = ahora or datetime.now()
    contenido = _encabezado("Reporte de clientes por riesgo", usuario, ahora)
    contenido.append(Paragraph(f"<b>Filtro:</b> nivel de riesgo = {riesgo or 'Todos'}", _CUERPO))
    contenido.append(Spacer(1, 0.3 * cm))
    datos = [(f["dni"], f["nombre"], f["score"], _texto_riesgo(f)) for f in filas]
    contenido.append(
        _tabla(("DNI", "Nombre", "Score", "Riesgo"), datos, (2.8 * cm, 7 * cm, 2 * cm, 5.2 * cm))
    )
    contenido.append(Spacer(1, 0.4 * cm))
    contenido.append(Paragraph(f"<b>Total de clientes:</b> {len(filas)}", _CUERPO))
    _documento(ruta, "Reporte de clientes por riesgo", usuario).build(
        contenido, onFirstPage=_pie_de_pagina, onLaterPages=_pie_de_pagina
    )


def generar_reporte_validaciones(
    ruta: Path | str, filas: list[dict[str, Any]], desde: str, hasta: str,
    usuario: str, ahora: datetime | None = None,
) -> None:
    """Reporte (solo hechos): validaciones del usuario en un rango de fechas."""
    ahora = ahora or datetime.now()
    contenido = _encabezado("Reporte de validaciones", usuario, ahora)
    contenido.append(Paragraph(f"<b>Periodo:</b> {desde} al {hasta}", _CUERPO))
    contenido.append(Spacer(1, 0.3 * cm))
    datos = [
        (f["fecha"], f["dni"], f["cobertura"], f["score"] if f["score"] is not None else "—",
         _texto_riesgo(f))
        for f in filas
    ]
    contenido.append(
        _tabla(
            ("Fecha", "DNI", "Cobertura", "Score", "Riesgo"), datos,
            (4 * cm, 2.8 * cm, 2.4 * cm, 1.8 * cm, 6 * cm),
        )
    )
    contenido.append(Spacer(1, 0.4 * cm))
    contenido.append(Paragraph(f"<b>Total de validaciones:</b> {len(filas)}", _CUERPO))
    _documento(ruta, "Reporte de validaciones", usuario).build(
        contenido, onFirstPage=_pie_de_pagina, onLaterPages=_pie_de_pagina
    )


def _grafico_png(niveles: list[dict[str, Any]]) -> io.BytesIO:
    """Barras horizontales con el porcentaje por nivel, en PNG en memoria (backend Agg)."""
    figura = Figure(figsize=(6.4, 3.2), dpi=150)
    FigureCanvasAgg(figura)
    ejes = figura.add_subplot(111)
    nombres = [n["riesgo"] for n in niveles]
    porcentajes = [n["porcentaje"] for n in niveles]
    barras = ejes.barh(nombres, porcentajes, color=[n["color"] for n in niveles])
    for barra, pct in zip(barras, porcentajes, strict=True):
        ejes.text(
            barra.get_width() + 0.8, barra.get_y() + barra.get_height() / 2,
            f"{pct:.1f}%", va="center", fontsize=9,
        )
    ejes.set_xlim(0, max(porcentajes, default=0) + 10)
    ejes.invert_yaxis()
    ejes.set_xlabel("Porcentaje de clientes")
    ejes.spines[["top", "right"]].set_visible(False)
    figura.tight_layout()
    buffer = io.BytesIO()
    figura.savefig(buffer, format="png")
    buffer.seek(0)
    return buffer


def generar_informe(
    ruta: Path | str, datos: dict[str, Any], conclusiones: list[str],
    rangos: list[dict[str, Any]], usuario: str, ahora: datetime | None = None,
) -> None:
    """Informe ejecutivo: introduccion, desarrollo (tabla + grafico), conclusiones y anexo."""
    ahora = ahora or datetime.now()
    contenido = _encabezado("Informe ejecutivo de cartera de clientes", usuario, ahora)

    contenido.append(Paragraph("1. Introducción", _SECCION))
    contenido.append(
        Paragraph(
            "Este informe resume la distribución de los clientes registrados según su nivel de "
            "riesgo crediticio. Los datos provienen de la base SQLite local de la aplicación y "
            "cada cliente se clasifica según el rango en que cae su score (0 a 1000).",
            _CUERPO,
        )
    )

    contenido.append(Paragraph("2. Desarrollo", _SECCION))
    contenido.append(
        Paragraph(
            f"Clientes registrados: <b>{datos['total_clientes']}</b> · "
            f"Score promedio: <b>{datos['score_promedio']}</b> · "
            f"Validaciones realizadas por el usuario: <b>{datos['validaciones']}</b>.",
            _CUERPO,
        )
    )
    contenido.append(Spacer(1, 0.2 * cm))
    filas = [
        (n["riesgo"], n["calificacion"], n["total"], f"{n['porcentaje']:.1f}%")
        for n in datos["niveles"]
    ]
    contenido.append(
        _tabla(("Riesgo", "Calificación", "Clientes", "Porcentaje"), filas,
               (4 * cm, 4 * cm, 4 * cm, 5 * cm))
    )
    contenido.append(Spacer(1, 0.4 * cm))
    contenido.append(Image(_grafico_png(datos["niveles"]), width=15 * cm, height=7.5 * cm))

    contenido.append(Paragraph("3. Conclusiones", _SECCION))
    contenido.extend(Paragraph(f"• {texto}", _CUERPO) for texto in conclusiones)

    anexo = [
        (f"{r['score_min']} a {r['score_max']}", r["riesgo"], r["calificacion"]) for r in rangos
    ]
    contenido.append(
        KeepTogether(
            [
                Paragraph("4. Anexo: rangos de riesgo", _SECCION),
                _tabla(("Score", "Riesgo", "Calificación"), anexo, (4 * cm, 6 * cm, 7 * cm)),
            ]
        )
    )
    _documento(ruta, "Informe ejecutivo de cartera de clientes", usuario).build(
        contenido, onFirstPage=_pie_de_pagina, onLaterPages=_pie_de_pagina
    )
