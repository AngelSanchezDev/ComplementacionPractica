import io
import urllib.error
import urllib.request

import pytest

from validator_app.models import mymaps
from validator_app.models.errors import ValidationError

MID = "1AbCdEfGhIjKlMnOpQrStUvWxYz012"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.google.com/maps/d/viewer?mid={MID}&ll=-12.04%2C-77.03&z=10",
        f"https://www.google.com/maps/d/u/0/edit?mid={MID}&usp=sharing",
        f"https://www.google.com/maps/d/kml?mid={MID}&forcekml=1",
        f"https://www.google.com/maps/d/u/0/kml?mid={MID}",
        f"  https://google.com/maps/d/viewer?mid={MID}  ",
        f"https://www.google.com.pe/maps/d/viewer?mid={MID}",
    ],
)
def test_extraer_mid_de_las_formas_habituales(url):
    assert mymaps.extraer_mid(url) == MID


@pytest.mark.parametrize(
    "url",
    [
        f"http://www.google.com/maps/d/viewer?mid={MID}",
        f"https://evil.com/maps/d/viewer?mid={MID}",
        f"https://www.google.com.evil.com/maps/d/viewer?mid={MID}",
        f"https://evilgoogle.com/maps/d/viewer?mid={MID}",
        f"https://www.google.com/search?mid={MID}",
        "https://www.google.com/maps/d/viewer",
        "https://www.google.com/maps/d/viewer?mid=../../etc",
        "https://www.google.com/maps/d/viewer?mid=corto",
        "no es una url",
        "",
    ],
)
def test_extraer_mid_rechaza_enlaces_no_validos(url):
    with pytest.raises(ValidationError):
        mymaps.extraer_mid(url)


def test_url_descarga_es_siempre_la_canonica():
    assert mymaps.url_descarga(MID) == f"https://www.google.com/maps/d/kml?mid={MID}&forcekml=1"


class _Respuesta:
    def __init__(self, cuerpo: bytes):
        self._flujo = io.BytesIO(cuerpo)

    def read(self, n=-1):
        return self._flujo.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def _abrir_devolviendo(cuerpo: bytes, pedidos: list | None = None):
    def abrir(req, timeout=None):
        if pedidos is not None:
            pedidos.append(req)
        return _Respuesta(cuerpo)

    return abrir


def _abrir_con_error(error: Exception):
    def abrir(req, timeout=None):
        raise error

    return abrir


def test_descargar_pide_solo_la_url_canonica_con_user_agent():
    pedidos = []
    url = f"https://www.google.com/maps/d/viewer?mid={MID}&otra=cosa#fragmento"
    datos = mymaps.descargar(url, abrir=_abrir_devolviendo(b"<kml/>", pedidos))
    assert datos == b"<kml/>"
    assert pedidos[0].full_url == mymaps.url_descarga(MID)
    assert "ComplementacionPractica" in pedidos[0].get_header("User-agent")


def test_descargar_acepta_kmz():
    datos = mymaps.descargar(
        f"https://www.google.com/maps/d/viewer?mid={MID}",
        abrir=_abrir_devolviendo(b"PK\x03\x04abc"),
    )
    assert datos.startswith(b"PK")


@pytest.mark.parametrize("codigo", [401, 403, 404])
def test_descargar_explica_como_compartir_el_mapa(codigo):
    error = urllib.error.HTTPError("u", codigo, "x", {}, None)
    with pytest.raises(ValidationError, match="cualquier persona con el enlace"):
        mymaps.descargar(
            f"https://www.google.com/maps/d/viewer?mid={MID}", abrir=_abrir_con_error(error)
        )


def test_descargar_otro_error_http():
    error = urllib.error.HTTPError("u", 500, "x", {}, None)
    with pytest.raises(ValidationError, match="500"):
        mymaps.descargar(
            f"https://www.google.com/maps/d/viewer?mid={MID}", abrir=_abrir_con_error(error)
        )


@pytest.mark.parametrize("error", [urllib.error.URLError("sin red"), TimeoutError(), OSError()])
def test_descargar_sin_conexion(error):
    with pytest.raises(ValidationError, match="conectar"):
        mymaps.descargar(
            f"https://www.google.com/maps/d/viewer?mid={MID}", abrir=_abrir_con_error(error)
        )


@pytest.mark.parametrize("pagina", [b"<!DOCTYPE html><html>login</html>", b"  <html><body>"])
def test_descargar_detecta_pagina_web_en_vez_del_mapa(pagina):
    with pytest.raises(ValidationError, match="cualquier persona con el enlace"):
        mymaps.descargar(
            f"https://www.google.com/maps/d/viewer?mid={MID}", abrir=_abrir_devolviendo(pagina)
        )


def test_descargar_respeta_el_tope_de_tamano(monkeypatch):
    monkeypatch.setattr(mymaps, "MAX_BYTES", 100)
    with pytest.raises(ValidationError, match="supera"):
        mymaps.descargar(
            f"https://www.google.com/maps/d/viewer?mid={MID}",
            abrir=_abrir_devolviendo(b"<kml>" + b"a" * 500),
        )


def _redireccion(destino: str):
    manejador = mymaps._RedireccionSegura()
    req = urllib.request.Request(mymaps.url_descarga(MID))
    return manejador.redirect_request(req, io.BytesIO(), 302, "Found", {}, destino)


def test_redireccion_a_host_permitido_continua():
    nuevo = _redireccion("https://mymaps.usercontent.google.com/algo")
    assert nuevo.full_url == "https://mymaps.usercontent.google.com/algo"


@pytest.mark.parametrize(
    "destino",
    ["https://evil.com/x", "http://www.google.com/x", "https://google.com.evil.com/x", "file:///c:/x"],
)
def test_redireccion_a_destino_no_permitido_se_rechaza(destino):
    with pytest.raises(ValidationError, match="no permitido"):
        _redireccion(destino)
