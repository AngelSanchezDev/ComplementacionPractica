import io
import json
import urllib.error
from urllib.parse import parse_qs, urlparse

import pytest

from validator_app.models import geocodificacion
from validator_app.models.errors import ValidationError

PLAZA = {"display_name": "Plaza Mayor, Lima, Perú", "lat": "-12.0464", "lon": "-77.0300"}
MADRID = {"display_name": "Plaza Mayor, Madrid, España", "lat": "40.4155", "lon": "-3.7074"}


class _Respuesta:
    def __init__(self, cuerpo: bytes):
        self._flujo = io.BytesIO(cuerpo)

    def read(self, n=-1):
        return self._flujo.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def _abrir(contenido, pedidos=None):
    cuerpo = contenido if isinstance(contenido, bytes) else json.dumps(contenido).encode()

    def abrir(req, timeout=None):
        if pedidos is not None:
            pedidos.append(req)
        return _Respuesta(cuerpo)

    return abrir


def _abrir_con_error(error):
    def abrir(req, timeout=None):
        raise error

    return abrir


def test_buscar_devuelve_nombre_y_coordenadas():
    buscador = geocodificacion.Buscador(abrir=_abrir([PLAZA]))
    assert buscador.buscar("Plaza Mayor") == [
        {"nombre": "Plaza Mayor, Lima, Perú", "lat": -12.0464, "lon": -77.03}
    ]


def test_la_consulta_se_limita_a_peru_y_se_identifica():
    pedidos = []
    geocodificacion.Buscador(abrir=_abrir([PLAZA], pedidos)).buscar("  Plaza   Mayor ")
    peticion = pedidos[0]
    partes = urlparse(peticion.full_url)
    consulta = parse_qs(partes.query)
    assert (partes.scheme, partes.hostname) == ("https", "nominatim.openstreetmap.org")
    assert consulta["q"] == ["Plaza Mayor"]
    assert consulta["countrycodes"] == ["pe"]
    assert consulta["bounded"] == ["1"]
    assert consulta["limit"] == ["5"]
    assert consulta["viewbox"] == ["-81.5,0.2,-68.5,-18.5"]
    assert "ComplementacionPractica" in peticion.get_header("User-agent")


def test_descarta_resultados_fuera_de_peru():
    buscador = geocodificacion.Buscador(abrir=_abrir([MADRID, PLAZA]))
    assert [r["nombre"] for r in buscador.buscar("Plaza Mayor")] == ["Plaza Mayor, Lima, Perú"]


def test_sin_resultados_devuelve_lista_vacia():
    assert geocodificacion.Buscador(abrir=_abrir([])).buscar("zzzzzz") == []


def test_ignora_elementos_mal_formados():
    mezcla = [{"display_name": "x"}, {"lat": "abc", "lon": "1"}, "texto", PLAZA]
    assert len(geocodificacion.Buscador(abrir=_abrir(mezcla)).buscar("Plaza")) == 1


@pytest.mark.parametrize("texto", ["", "  ", "ab", "x" * 201])
def test_rechaza_textos_no_validos(texto):
    with pytest.raises(ValidationError):
        geocodificacion.Buscador(abrir=_abrir([])).buscar(texto)


def test_error_http_429_pide_esperar():
    error = urllib.error.HTTPError("u", 429, "x", {}, None)
    with pytest.raises(ValidationError, match="espera"):
        geocodificacion.Buscador(abrir=_abrir_con_error(error)).buscar("Plaza")


def test_otro_error_http():
    error = urllib.error.HTTPError("u", 500, "x", {}, None)
    with pytest.raises(ValidationError, match="500"):
        geocodificacion.Buscador(abrir=_abrir_con_error(error)).buscar("Plaza")


@pytest.mark.parametrize("error", [urllib.error.URLError("x"), TimeoutError(), OSError()])
def test_sin_conexion(error):
    with pytest.raises(ValidationError, match="conectar"):
        geocodificacion.Buscador(abrir=_abrir_con_error(error)).buscar("Plaza")


@pytest.mark.parametrize("cuerpo", [b"no es json", b'{"a": 1}'])
def test_respuesta_no_valida(cuerpo):
    with pytest.raises(ValidationError, match="no válida"):
        geocodificacion.Buscador(abrir=_abrir(cuerpo)).buscar("Plaza")


def test_respeta_el_intervalo_minimo_entre_consultas():
    class Reloj:
        t = 0.0

        def __call__(self):
            return self.t

    reloj, pausas = Reloj(), []

    def dormir(segundos):
        pausas.append(segundos)
        reloj.t += segundos

    buscador = geocodificacion.Buscador(abrir=_abrir([PLAZA]), reloj=reloj, dormir=dormir)
    buscador.buscar("Plaza")
    assert pausas == []
    reloj.t = 0.3
    buscador.buscar("Plaza")
    assert pausas == [pytest.approx(0.7)]
    reloj.t = 10.0
    buscador.buscar("Plaza")
    assert len(pausas) == 1
