"""Modelo: datos y conclusiones para los reportes e informes (sin PDF ni Tk)."""

from __future__ import annotations

import sqlite3
from typing import Any

from validator_app.models import riesgo as riesgo_modelo

NIVELES_CRITICOS = ("Alto", "Muy Alto")
UMBRAL_REFORZAR = 40.0
UMBRAL_MONITOREAR = 20.0


def clientes_por_riesgo(
    conn: sqlite3.Connection, riesgo: str | None = None
) -> list[dict[str, Any]]:
    """Clientes con su nivel de riesgo; todos o solo los de `riesgo`."""
    sql = (
        "SELECT c.dni, c.nombre, c.score, r.riesgo, r.calificacion "
        "FROM clientes c LEFT JOIN rangos_riesgo r "
        "ON c.score BETWEEN r.score_min AND r.score_max"
    )
    params: tuple[Any, ...] = ()
    if riesgo:
        sql += " WHERE r.riesgo = ?"
        params = (riesgo,)
    sql += " ORDER BY c.score DESC, c.nombre"
    return [dict(fila) for fila in conn.execute(sql, params).fetchall()]


def validaciones(
    conn: sqlite3.Connection, usuario_id: int | None, desde: str, hasta: str
) -> list[dict[str, Any]]:
    """Validaciones del usuario entre dos fechas AAAA-MM-DD (ambas inclusive)."""
    filas = conn.execute(
        "SELECT q.fecha, q.dni, q.cobertura, q.score, r.riesgo, r.calificacion "
        "FROM consultas q LEFT JOIN rangos_riesgo r "
        "ON q.score BETWEEN r.score_min AND r.score_max "
        "WHERE q.usuario_id IS ? AND date(q.fecha) BETWEEN ? AND ? "
        "ORDER BY q.id DESC",
        (usuario_id, desde, hasta),
    ).fetchall()
    return [dict(fila) for fila in filas]


def datos_informe(conn: sqlite3.Connection, usuario_id: int | None) -> dict[str, Any]:
    """Totales, porcentajes por nivel, score promedio y validaciones del usuario."""
    niveles = riesgo_modelo.resumen_por_riesgo(conn)
    total = sum(n["total"] for n in niveles)
    for nivel in niveles:
        nivel["porcentaje"] = nivel["total"] / total * 100 if total else 0.0
    promedio = conn.execute("SELECT AVG(score) FROM clientes").fetchone()[0]
    validaciones_hechas = conn.execute(
        "SELECT COUNT(*) FROM consultas WHERE usuario_id IS ?", (usuario_id,)
    ).fetchone()[0]
    return {
        "total_clientes": total,
        "score_promedio": round(promedio, 1) if promedio is not None else 0.0,
        "validaciones": validaciones_hechas,
        "niveles": niveles,
    }


def conclusiones(datos: dict[str, Any]) -> list[str]:
    """Conclusiones y recomendación calculadas con reglas fijas sobre `datos`."""
    total = datos["total_clientes"]
    if total == 0:
        return ["No hay clientes registrados, por lo que no se pueden extraer conclusiones."]

    niveles = datos["niveles"]
    predominante = max(niveles, key=lambda n: n["total"])
    pct_critico = sum(n["porcentaje"] for n in niveles if n["riesgo"] in NIVELES_CRITICOS)

    textos = [
        f"El nivel de riesgo predominante es {predominante['riesgo']} "
        f"({predominante['calificacion']}), con {predominante['total']} de {total} clientes "
        f"({predominante['porcentaje']:.1f}%).",
        f"El score promedio de la cartera es {datos['score_promedio']} sobre 1000.",
        f"Los clientes en riesgo Alto o Muy Alto suman el {pct_critico:.1f}% de la cartera.",
    ]
    if pct_critico >= UMBRAL_REFORZAR:
        textos.append(
            "Recomendación: reforzar la evaluación crediticia antes de ofrecer el servicio, "
            "porque una parte importante de la cartera tiene riesgo elevado."
        )
    elif pct_critico >= UMBRAL_MONITOREAR:
        textos.append(
            "Recomendación: monitorear periódicamente los clientes de riesgo Alto y Muy Alto."
        )
    else:
        textos.append(
            "Recomendación: mantener los criterios actuales; el riesgo elevado es reducido."
        )
    return textos
