"""Modelo: descarga de un mapa de Google My Maps como KML/KMZ.

Solo se pide la URL canonica construida a partir del identificador `mid`: lo que pega
el usuario nunca se usa tal cual como destino de la peticion, y las redirecciones se
siguen unicamente hacia hosts de Google.
"""

from __future__ import annotations

import re
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import parse_qs, urlparse

from validator_app.models import kml
from validator_app.models.errors import ValidationError

HOSTS_PERMITIDOS = ("google.com", "google.com.pe", "googleusercontent.com")
MAX_BYTES = kml.MAX_KML_BYTES
TIMEOUT_S = 20
USER_AGENT = "ComplementacionPractica/0.1 (proyecto escolar SENATI)"
_MID = re.compile(r"[A-Za-z0-9_-]{10,}")
_MENSAJE_COMPARTIR = (
    "No se pudo descargar el mapa. Comprueba que esté compartido para "
    "«cualquier persona con el enlace»."
)


def _host_permitido(host: str) -> bool:
    host = host.lower()
    return any(host == h or host.endswith("." + h) for h in HOSTS_PERMITIDOS)


def extraer_mid(url: str) -> str:
    """Identificador del mapa a partir de un enlace de My Maps (viewer, edit o kml)."""
    try:
        partes = urlparse(url.strip())
        host = partes.hostname
    except ValueError:
        raise ValidationError("El enlace no es válido.") from None
    if partes.scheme != "https":
        raise ValidationError("El enlace debe empezar con https://")
    if not host or not _host_permitido(host) or not partes.path.startswith("/maps/d/"):
        raise ValidationError("El enlace debe ser de Google My Maps (google.com/maps/d/...).")
    mid = (parse_qs(partes.query).get("mid") or [""])[0]
    if not _MID.fullmatch(mid):
        raise ValidationError("No se encontró el identificador del mapa (mid=...) en el enlace.")
    return mid


def url_descarga(mid: str) -> str:
    return f"https://www.google.com/maps/d/kml?mid={mid}&forcekml=1"


def _validar_destino(url: str) -> None:
    partes = urlparse(url)
    if partes.scheme != "https" or not partes.hostname or not _host_permitido(partes.hostname):
        raise ValidationError("Redirección a un destino no permitido.")


class _RedireccionSegura(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validar_destino(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def descargar(url: str, abrir: Callable[..., Any] | None = None) -> bytes:
    """Descarga el KML/KMZ del mapa. `abrir` permite simular la red en las pruebas."""
    mid = extraer_mid(url)
    peticion = urllib.request.Request(
        url_descarga(mid),
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.google-earth.kml+xml, application/vnd.google-earth.kmz, */*",
        },
    )
    abrir = abrir or urllib.request.build_opener(_RedireccionSegura).open
    try:
        with abrir(peticion, timeout=TIMEOUT_S) as respuesta:
            datos = respuesta.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 404):
            raise ValidationError(_MENSAJE_COMPARTIR) from None
        raise ValidationError(f"Google My Maps respondió con el error {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ValidationError(
            "No se pudo conectar con Google My Maps. Revisa tu conexión a internet."
        ) from None
    if len(datos) > MAX_BYTES:
        raise ValidationError("El mapa supera el tamaño máximo permitido (25 MB).")
    inicio = datos.lstrip()[:15].lower()
    if not kml.es_kmz(datos) and inicio.startswith((b"<!doctype html", b"<html")):
        raise ValidationError(_MENSAJE_COMPARTIR)
    return datos
