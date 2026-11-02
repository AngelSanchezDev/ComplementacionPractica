"""Controlador del mapa: capas importadas de KMZ/KML o de My Maps, y búsqueda de direcciones."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

from validator_app.models import capas_mapa, kml, mymaps
from validator_app.models.errors import ValidationError
from validator_app.models.geocodificacion import Buscador


class MapaController:
    def __init__(
        self,
        conn: sqlite3.Connection,
        descargar: Callable[[str], bytes] = mymaps.descargar,
        buscador: Buscador | None = None,
    ):
        self.conn = conn
        self._descargar = descargar
        self._buscador = buscador or Buscador()

    def config(self) -> dict[str, Any]:
        return {"bbox": list(capas_mapa.PERU_BBOX)}

    def listar(self) -> list[dict[str, Any]]:
        return capas_mapa.listar(self.conn)

    def importar_archivo(self, ruta: str | Path) -> list[dict[str, Any]]:
        ruta = Path(ruta)
        if ruta.suffix.lower() not in (".kmz", ".kml"):
            raise ValidationError("Elige un archivo .kmz o .kml.")
        try:
            if ruta.stat().st_size > kml.MAX_KML_BYTES:
                raise ValidationError("El archivo es demasiado grande (máximo 25 MB).")
            datos = ruta.read_bytes()
        except OSError:
            raise ValidationError("No se pudo leer el archivo.") from None
        return self._guardar(ruta.name, datos)

    def importar_url(self, url: str) -> list[dict[str, Any]]:
        mid = mymaps.extraer_mid(url)
        return self._guardar(f"My Maps {mid}", self._descargar(url))

    def quitar(self, capa_id: int) -> None:
        capas_mapa.eliminar(self.conn, capa_id)

    def cambiar_visible(self, capa_id: int, visible: bool) -> None:
        capas_mapa.cambiar_visible(self.conn, capa_id, bool(visible))

    def capas_en_punto(self, lat: Any, lon: Any) -> list[dict[str, Any]]:
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError):
            raise ValidationError("Las coordenadas deben ser números.") from None
        return capas_mapa.capas_en_punto(self.conn, lat, lon)

    def buscar_direccion(self, texto: str) -> list[dict[str, Any]]:
        return self._buscador.buscar(texto)

    def _guardar(self, origen: str, datos: bytes) -> list[dict[str, Any]]:
        capas = kml.parse_kmz(datos) if kml.es_kmz(datos) else kml.parse_kml(datos)
        if not capas:
            raise ValidationError(
                "El archivo no contiene capas con elementos dibujables "
                "(puntos, líneas o polígonos)."
            )
        ids = capas_mapa.reemplazar(self.conn, origen, capas)
        return [
            {
                "id": capa_id,
                "nombre": capa["nombre"],
                "elementos": len(capa["geojson"]["features"]),
                "omitidos": capa["omitidos"],
            }
            for capa_id, capa in zip(ids, capas, strict=True)
        ]
