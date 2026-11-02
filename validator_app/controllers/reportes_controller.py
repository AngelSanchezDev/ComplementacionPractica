"""Controlador de la pantalla de reportes e informes."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

from validator_app.controllers import validaciones
from validator_app.models import reportes, riesgo
from validator_app.models.errors import ValidationError
from validator_app.views import reportes_pdf

DOCUMENTOS = {
    "clientes": "Reporte de clientes por riesgo",
    "validaciones": "Reporte de validaciones",
    "informe": "Informe ejecutivo de cartera",
}


class ReportesController:
    def __init__(self, conn: sqlite3.Connection, usuario: dict[str, Any] | None):
        self.conn = conn
        self.usuario = usuario

    def documentos(self) -> dict[str, str]:
        return DOCUMENTOS

    def niveles_riesgo(self) -> list[str]:
        return [r["riesgo"] for r in riesgo.rangos_riesgo(self.conn)]

    def nombre_sugerido(self, clave: str) -> str:
        if clave not in DOCUMENTOS:
            raise ValidationError(f"Documento '{clave}' no existe.")
        return f"{clave}_{date.today():%Y-%m-%d}.pdf"

    def generar(
        self, clave: str, ruta: str | Path, nivel_riesgo: str | None = None,
        desde: str = "", hasta: str = "",
    ) -> int:
        """Genera el PDF en `ruta` y devuelve cuantas filas incluye."""
        if clave not in DOCUMENTOS:
            raise ValidationError(f"Documento '{clave}' no existe.")
        usuario_id = self.usuario["id"] if self.usuario else None
        nombre = self.usuario["usuario"] if self.usuario else "—"

        if clave == "clientes":
            filas = reportes.clientes_por_riesgo(self.conn, nivel_riesgo)
            self._exigir_filas(filas)
            reportes_pdf.generar_reporte_clientes(ruta, filas, nivel_riesgo, nombre)
            return len(filas)

        if clave == "validaciones":
            try:
                d, h = validaciones.validar_rango_fechas(desde, hasta)
            except ValueError as exc:
                raise ValidationError(str(exc)) from exc
            filas = reportes.validaciones(self.conn, usuario_id, d, h)
            self._exigir_filas(filas)
            reportes_pdf.generar_reporte_validaciones(ruta, filas, d, h, nombre)
            return len(filas)

        datos = reportes.datos_informe(self.conn, usuario_id)
        self._exigir_filas(datos["niveles"] if datos["total_clientes"] else [])
        reportes_pdf.generar_informe(
            ruta, datos, reportes.conclusiones(datos), riesgo.rangos_riesgo(self.conn), nombre
        )
        return datos["total_clientes"]

    @staticmethod
    def _exigir_filas(filas: list[Any]) -> None:
        if not filas:
            raise ValidationError("No hay datos para los filtros elegidos.")
