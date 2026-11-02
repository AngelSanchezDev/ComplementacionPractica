"""Modelo: lectura de KML/KMZ (por ejemplo, exportados de Google My Maps) a capas GeoJSON.

Un KML ajeno es una entrada no confiable: se rechazan DOCTYPE/ENTITY (ademas de parsear
con defusedxml), se limita el tamaño y las descripciones se convierten a texto plano
(nunca se devuelve HTML).
"""

from __future__ import annotations

import contextlib
import html
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from typing import Any

from defusedxml import DefusedXmlException
from defusedxml.ElementTree import fromstring as _parsear_seguro

from validator_app.models.errors import ValidationError

MAX_KML_BYTES = 25 * 1024 * 1024
MAX_DESCRIPCION = 2000
COLOR_DEFECTO = "#3388ff"
_PELIGROSO = re.compile(r"<!\s*(DOCTYPE|ENTITY)", re.IGNORECASE)
_TIPOS_GEOMETRIA = ("Point", "LineString", "Polygon")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _hijos(elemento: ET.Element, nombre: str) -> list[ET.Element]:
    return [h for h in elemento if _local(h.tag) == nombre]


def _hijo(elemento: ET.Element, nombre: str) -> ET.Element | None:
    return next(iter(_hijos(elemento, nombre)), None)


def _descendientes(elemento: ET.Element, nombre: str) -> list[ET.Element]:
    return [e for e in elemento.iter() if _local(e.tag) == nombre]


def _texto(elemento: ET.Element, nombre: str) -> str:
    hijo = _hijo(elemento, nombre)
    return (hijo.text or "").strip() if hijo is not None else ""


def _texto_plano(contenido: str) -> str:
    """Quita etiquetas HTML (también las que llegan escapadas) y deja solo texto."""
    sin_saltos = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>", "\n", contenido)
    texto = re.sub(r"<[^>]*>", "", html.unescape(re.sub(r"<[^>]*>", "", sin_saltos)))
    lineas = [" ".join(linea.split()) for linea in texto.splitlines()]
    return "\n".join(linea for linea in lineas if linea)[:MAX_DESCRIPCION]


def _color(valor: str) -> tuple[str, float] | None:
    """Color KML `aabbggrr` -> (`#rrggbb`, opacidad 0..1)."""
    v = valor.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{8}", v):
        return None
    alfa, azul, verde, rojo = v[0:2], v[2:4], v[4:6], v[6:8]
    return f"#{rojo}{verde}{azul}".lower(), int(alfa, 16) / 255


def _leer_estilo(elemento: ET.Element) -> dict[str, Any]:
    estilo: dict[str, Any] = {}
    linea = _hijo(elemento, "LineStyle")
    if linea is not None:
        if (c := _color(_texto(linea, "color"))) is not None:
            estilo["color"], estilo["opacity"] = c
        with contextlib.suppress(ValueError):
            estilo["weight"] = float(_texto(linea, "width"))
    poligono = _hijo(elemento, "PolyStyle")
    if poligono is not None:
        if (c := _color(_texto(poligono, "color"))) is not None:
            estilo["fillColor"], estilo["fillOpacity"] = c
        if _texto(poligono, "fill") == "0":
            estilo["fill"] = False
        if _texto(poligono, "outline") == "0":
            estilo["stroke"] = False
    icono = _hijo(elemento, "IconStyle")
    if icono is not None and (c := _color(_texto(icono, "color"))) is not None:
        estilo["iconColor"] = c[0]
    return estilo


def _tabla_estilos(raiz: ET.Element) -> dict[str, dict[str, Any]]:
    estilos = {e.get("id"): _leer_estilo(e) for e in _descendientes(raiz, "Style") if e.get("id")}
    for mapa in _descendientes(raiz, "StyleMap"):
        for par in _hijos(mapa, "Pair"):
            if _texto(par, "key") == "normal" and mapa.get("id"):
                referencia = _texto(par, "styleUrl").lstrip("#")
                estilos[mapa.get("id")] = dict(estilos.get(referencia, {}))
    return estilos


def _estilo_de(placemark: ET.Element, estilos: dict[str, dict[str, Any]]) -> dict[str, Any]:
    propio = _hijo(placemark, "Style")
    if propio is not None:
        return _leer_estilo(propio)
    referencia = _texto(placemark, "styleUrl")
    return estilos.get(referencia.rsplit("#", 1)[-1], {}) if "#" in referencia else {}


def _estilo_final(tipo: str, base: dict[str, Any]) -> dict[str, Any]:
    if tipo == "Point":
        return {"color": base.get("iconColor", COLOR_DEFECTO)}
    color = base.get("color", COLOR_DEFECTO)
    estilo = {"color": color, "opacity": base.get("opacity", 1.0), "weight": base.get("weight", 3)}
    if tipo == "Polygon":
        estilo["fillColor"] = base.get("fillColor", color)
        estilo["fillOpacity"] = base.get("fillOpacity", 0.25)
        estilo["fill"] = base.get("fill", True)
        estilo["stroke"] = base.get("stroke", True)
    return estilo


def _coordenadas(texto: str) -> list[list[float]]:
    puntos = []
    for token in re.sub(r"\s*,\s*", ",", texto.strip()).split():
        partes = token.split(",")
        if len(partes) < 2:
            raise ValueError("coordenada incompleta")
        lon, lat = float(partes[0]), float(partes[1])
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError("coordenada fuera de rango")
        puntos.append([lon, lat])
    return puntos


def _coordenadas_de(elemento: ET.Element) -> list[list[float]]:
    campo = next(iter(_descendientes(elemento, "coordinates")), None)
    if campo is None:
        raise ValueError("sin coordenadas")
    return _coordenadas(campo.text or "")


def _anillo(contenedor: ET.Element) -> list[list[float]]:
    puntos = _coordenadas_de(contenedor)
    if len(puntos) < 3:
        raise ValueError("anillo con menos de 3 puntos")
    if puntos[0] != puntos[-1]:
        puntos.append(puntos[0])
    return puntos


def _geometria(elemento: ET.Element) -> dict[str, Any]:
    tipo = _local(elemento.tag)
    if tipo == "Point":
        puntos = _coordenadas_de(elemento)
        if len(puntos) != 1:
            raise ValueError("un Point debe tener una coordenada")
        return {"type": "Point", "coordinates": puntos[0]}
    if tipo == "LineString":
        puntos = _coordenadas_de(elemento)
        if len(puntos) < 2:
            raise ValueError("una línea necesita 2 puntos")
        return {"type": "LineString", "coordinates": puntos}
    exterior = _hijo(elemento, "outerBoundaryIs")
    if exterior is None:
        raise ValueError("polígono sin anillo exterior")
    huecos = [_anillo(h) for h in _hijos(elemento, "innerBoundaryIs")]
    return {"type": "Polygon", "coordinates": [_anillo(exterior), *huecos]}


def _elementos_geometria(elemento: ET.Element) -> Iterator[ET.Element]:
    for hijo in elemento:
        etiqueta = _local(hijo.tag)
        if etiqueta in _TIPOS_GEOMETRIA:
            yield hijo
        elif etiqueta == "MultiGeometry":
            yield from _elementos_geometria(hijo)


def _capa(
    nombre: str, placemarks: list[ET.Element], estilos: dict[str, dict[str, Any]]
) -> dict[str, Any] | None:
    features: list[dict[str, Any]] = []
    omitidos = 0
    for placemark in placemarks:
        base = _estilo_de(placemark, estilos)
        propiedades = {
            "nombre": _texto(placemark, "name"),
            "descripcion": _texto_plano(_texto(placemark, "description")),
        }
        for elemento in _elementos_geometria(placemark):
            try:
                geometria = _geometria(elemento)
            except ValueError:
                omitidos += 1
                continue
            estilo = _estilo_final(geometria["type"], base)
            features.append(
                {
                    "type": "Feature",
                    "properties": {**propiedades, "estilo": estilo},
                    "geometry": geometria,
                }
            )
    if not features:
        return None
    return {
        "nombre": nombre or "Capa sin nombre",
        "geojson": {"type": "FeatureCollection", "features": features},
        "omitidos": omitidos,
    }


def parse_kml(contenido: str | bytes) -> list[dict[str, Any]]:
    """Convierte un KML en capas `{nombre, geojson, omitidos}`; cada Folder es una capa."""
    if isinstance(contenido, bytes):
        try:
            texto = contenido.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValidationError("El archivo debe estar codificado en UTF-8.") from None
    else:
        texto = contenido.lstrip("﻿")
    if len(texto) > MAX_KML_BYTES:
        raise ValidationError("El archivo es demasiado grande.")
    if _PELIGROSO.search(texto):
        raise ValidationError("El archivo contiene declaraciones XML no permitidas.")
    try:
        raiz = _parsear_seguro(texto, forbid_dtd=True)
    except (ET.ParseError, DefusedXmlException):
        raise ValidationError("El archivo no es un KML válido.") from None
    if _local(raiz.tag) != "kml":
        raise ValidationError("El archivo no es un KML válido.")

    documento = _hijo(raiz, "Document")
    contenedor = documento if documento is not None else raiz
    estilos = _tabla_estilos(raiz)
    capas = []
    sueltos = _hijos(contenedor, "Placemark")
    if sueltos:
        capas.append(_capa(_texto(contenedor, "name"), sueltos, estilos))
    for carpeta in _hijos(contenedor, "Folder"):
        capas.append(_capa(_texto(carpeta, "name"), _descendientes(carpeta, "Placemark"), estilos))
    return [c for c in capas if c is not None]


def es_kmz(datos: bytes) -> bool:
    return datos[:2] == b"PK"


def parse_kmz(datos: bytes) -> list[dict[str, Any]]:
    """Lee el KML principal de un KMZ (un ZIP) con las mismas reglas que `parse_kml`."""
    try:
        with zipfile.ZipFile(io.BytesIO(datos)) as zip_:
            kmls = [i for i in zip_.infolist() if i.filename.lower().endswith(".kml")]
            if not kmls:
                raise ValidationError("El KMZ no contiene ningún archivo .kml.")
            elegido = next((i for i in kmls if i.filename.lower() == "doc.kml"), kmls[0])
            with zip_.open(elegido) as archivo:
                contenido = archivo.read(MAX_KML_BYTES + 1)
    except zipfile.BadZipFile:
        raise ValidationError("El archivo no es un KMZ válido.") from None
    if len(contenido) > MAX_KML_BYTES:
        raise ValidationError("El KML dentro del KMZ es demasiado grande.")
    return parse_kml(contenido)
