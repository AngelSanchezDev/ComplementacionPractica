"""Modelo: búsqueda de direcciones en Perú con Nominatim (OpenStreetMap).

Cumple la política de uso de OSM: User-Agent propio, un máximo de una consulta por
segundo y búsqueda solo bajo petición (nunca autocompletado). El texto buscado sale de
la PC hacia nominatim.openstreetmap.org.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import urlencode

from validator_app.models.capas_mapa import PERU_BBOX
from validator_app.models.errors import ValidationError

URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "ComplementacionPractica/0.1 (proyecto escolar SENATI)"
INTERVALO_S = 1.0
TIMEOUT_S = 10
MAX_RESULTADOS = 5
MAX_RESPUESTA = 1024 * 1024


class Buscador:
    """Busca direcciones respetando el intervalo mínimo entre consultas."""

    def __init__(
        self,
        abrir: Callable[..., Any] | None = None,
        reloj: Callable[[], float] = time.monotonic,
        dormir: Callable[[float], None] = time.sleep,
        intervalo_s: float = INTERVALO_S,
    ):
        self._abrir = abrir or urllib.request.urlopen
        self._reloj = reloj
        self._dormir = dormir
        self._intervalo_s = intervalo_s
        self._ultimo: float | None = None
        self._candado = threading.Lock()

    def buscar(self, texto: str) -> list[dict[str, Any]]:
        consulta = " ".join(texto.split())
        if len(consulta) < 3:
            raise ValidationError("Escribe al menos 3 caracteres para buscar.")
        if len(consulta) > 200:
            raise ValidationError("La búsqueda es demasiado larga.")
        with self._candado:
            self._esperar_turno()
            datos = self._pedir(consulta)
        if not isinstance(datos, list):
            raise ValidationError("El servicio de búsqueda devolvió una respuesta no válida.")
        return [r for r in (self._resultado(item) for item in datos[:MAX_RESULTADOS]) if r]

    def _esperar_turno(self) -> None:
        if self._ultimo is not None:
            restante = self._intervalo_s - (self._reloj() - self._ultimo)
            if restante > 0:
                self._dormir(restante)
        self._ultimo = self._reloj()

    def _pedir(self, consulta: str) -> Any:
        norte, oeste, sur, este = PERU_BBOX
        parametros = urlencode(
            {
                "format": "jsonv2",
                "q": consulta,
                "countrycodes": "pe",
                "limit": MAX_RESULTADOS,
                "bounded": 1,
                "viewbox": f"{oeste},{norte},{este},{sur}",
                "accept-language": "es",
            }
        )
        peticion = urllib.request.Request(
            f"{URL}?{parametros}",
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        )
        try:
            with self._abrir(peticion, timeout=TIMEOUT_S) as respuesta:
                cuerpo = respuesta.read(MAX_RESPUESTA + 1)
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise ValidationError(
                    "Demasiadas búsquedas seguidas; espera unos segundos."
                ) from None
            raise ValidationError(
                f"El servicio de búsqueda respondió con el error {exc.code}."
            ) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ValidationError("No se pudo conectar con el servicio de búsqueda.") from None
        try:
            if len(cuerpo) > MAX_RESPUESTA:
                raise ValueError("respuesta demasiado grande")
            return json.loads(cuerpo)
        except ValueError:
            raise ValidationError(
                "El servicio de búsqueda devolvió una respuesta no válida."
            ) from None

    @staticmethod
    def _resultado(item: Any) -> dict[str, Any] | None:
        try:
            lat, lon = float(item["lat"]), float(item["lon"])
            nombre = str(item.get("display_name", ""))[:200]
        except (KeyError, TypeError, ValueError, AttributeError):
            return None
        norte, oeste, sur, este = PERU_BBOX
        if not (sur <= lat <= norte and oeste <= lon <= este):
            return None
        return {"nombre": nombre, "lat": lat, "lon": lon}
