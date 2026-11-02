"""Modelo: capas del mapa (GeoJSON importado de KML/KMZ) guardadas en SQLite."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from validator_app.models.errors import ValidationError

# (lat norte, lon oeste, lat sur, lon este), con un pequeño margen sobre la frontera.
PERU_BBOX = (0.2, -81.5, -18.5, -68.5)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS capas_mapa (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL,
    origen TEXT NOT NULL,
    geojson TEXT NOT NULL,
    visible INTEGER NOT NULL DEFAULT 1 CHECK (visible IN (0, 1)),
    creada TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""


def _capa(fila: sqlite3.Row) -> dict[str, Any]:
    geojson = json.loads(fila["geojson"])
    return {
        "id": fila["id"],
        "nombre": fila["nombre"],
        "origen": fila["origen"],
        "visible": bool(fila["visible"]),
        "elementos": len(geojson["features"]),
        "geojson": geojson,
    }


def _insertar(conn: sqlite3.Connection, nombre: str, origen: str, geojson: dict[str, Any]) -> int:
    cursor = conn.execute(
        "INSERT INTO capas_mapa (nombre, origen, geojson) VALUES (?, ?, ?)",
        (nombre, origen, json.dumps(geojson, separators=(",", ":"))),
    )
    return cursor.lastrowid


def agregar(conn: sqlite3.Connection, nombre: str, origen: str, geojson: dict[str, Any]) -> int:
    with conn:
        return _insertar(conn, nombre, origen, geojson)


def reemplazar(
    conn: sqlite3.Connection, origen: str, capas: list[dict[str, Any]]
) -> list[int]:
    """Sustituye, en una sola transacción, las capas guardadas desde `origen`."""
    with conn:
        conn.execute("DELETE FROM capas_mapa WHERE origen = ?", (origen,))
        return [_insertar(conn, c["nombre"], origen, c["geojson"]) for c in capas]


def listar(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    filas = conn.execute(
        "SELECT id, nombre, origen, geojson, visible FROM capas_mapa ORDER BY id"
    ).fetchall()
    return [_capa(fila) for fila in filas]


def eliminar(conn: sqlite3.Connection, capa_id: int) -> None:
    with conn:
        cursor = conn.execute("DELETE FROM capas_mapa WHERE id = ?", (capa_id,))
    if cursor.rowcount == 0:
        raise ValidationError("La capa no existe.")


def cambiar_visible(conn: sqlite3.Connection, capa_id: int, visible: bool) -> None:
    with conn:
        cursor = conn.execute(
            "UPDATE capas_mapa SET visible = ? WHERE id = ?", (1 if visible else 0, capa_id)
        )
    if cursor.rowcount == 0:
        raise ValidationError("La capa no existe.")


def _en_anillo(lon: float, lat: float, anillo: list[list[float]]) -> bool:
    """Punto en polígono por trazado de rayo (lon = x, lat = y)."""
    dentro = False
    anterior = anillo[-1]
    for actual in anillo:
        (xi, yi), (xj, yj) = actual, anterior
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            dentro = not dentro
        anterior = actual
    return dentro


def _en_poligono(lon: float, lat: float, anillos: list[list[list[float]]]) -> bool:
    """Dentro del anillo exterior y fuera de todos los huecos."""
    return _en_anillo(lon, lat, anillos[0]) and not any(
        _en_anillo(lon, lat, hueco) for hueco in anillos[1:]
    )


def capas_en_punto(conn: sqlite3.Connection, lat: float, lon: float) -> list[dict[str, Any]]:
    """Polígonos de las capas visibles que contienen el punto (lat, lon)."""
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValidationError("Coordenadas fuera de rango.")
    resultado = []
    for fila in conn.execute(
        "SELECT id, nombre, geojson FROM capas_mapa WHERE visible = 1 ORDER BY id"
    ).fetchall():
        for feature in json.loads(fila["geojson"])["features"]:
            geometria = feature["geometry"]
            if geometria["type"] == "Polygon" and _en_poligono(lon, lat, geometria["coordinates"]):
                resultado.append(
                    {
                        "capa_id": fila["id"],
                        "capa": fila["nombre"],
                        "nombre": feature["properties"].get("nombre", ""),
                        "descripcion": feature["properties"].get("descripcion", ""),
                    }
                )
    return resultado
