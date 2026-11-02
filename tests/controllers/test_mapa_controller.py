import pytest

from validator_app.controllers.mapa_controller import MapaController
from validator_app.models import kml
from validator_app.models.errors import ValidationError

MID = "1AbCdEfGhIjKlMnOpQrStUvWxYz012"
URL = f"https://www.google.com/maps/d/viewer?mid={MID}"


class _BuscadorFalso:
    def buscar(self, texto):
        return [{"nombre": texto, "lat": -12.04, "lon": -77.03}]


@pytest.fixture
def controller(conn, kml_minimo):
    pedidos = []

    def descargar(url):
        pedidos.append(url)
        return kml_minimo.encode("utf-8")

    controlador = MapaController(conn, descargar=descargar, buscador=_BuscadorFalso())
    controlador.pedidos = pedidos
    return controlador


def test_config_expone_el_limite_de_peru(controller):
    assert controller.config() == {"bbox": [0.2, -81.5, -18.5, -68.5]}


def test_importar_kml(controller, tmp_path, kml_minimo):
    ruta = tmp_path / "zonas.kml"
    ruta.write_text(kml_minimo, encoding="utf-8")
    resumen = controller.importar_archivo(ruta)
    assert [(r["nombre"], r["elementos"], r["omitidos"]) for r in resumen] == [
        ("Zonas", 1, 0), ("Tiendas", 1, 0),
    ]
    assert {c["origen"] for c in controller.listar()} == {"zonas.kml"}


def test_importar_kmz(controller, tmp_path, kmz_minimo):
    ruta = tmp_path / "zonas.kmz"
    ruta.write_bytes(kmz_minimo)
    assert len(controller.importar_archivo(ruta)) == 2


def test_reimportar_el_mismo_archivo_reemplaza_sus_capas(controller, tmp_path, kml_minimo):
    ruta = tmp_path / "zonas.kml"
    ruta.write_text(kml_minimo, encoding="utf-8")
    controller.importar_archivo(ruta)
    controller.importar_archivo(ruta)
    assert len(controller.listar()) == 2


def test_importar_archivo_con_extension_no_valida(controller, tmp_path):
    ruta = tmp_path / "datos.txt"
    ruta.write_text("x")
    with pytest.raises(ValidationError, match=r"\.kmz o \.kml"):
        controller.importar_archivo(ruta)


def test_importar_archivo_inexistente(controller, tmp_path):
    with pytest.raises(ValidationError, match="leer"):
        controller.importar_archivo(tmp_path / "no_existe.kml")


def test_importar_archivo_demasiado_grande(controller, tmp_path, monkeypatch):
    ruta = tmp_path / "grande.kml"
    ruta.write_text("<kml>" + "a" * 500 + "</kml>")
    monkeypatch.setattr(kml, "MAX_KML_BYTES", 100)
    with pytest.raises(ValidationError, match="grande"):
        controller.importar_archivo(ruta)


def test_importar_un_kml_sin_elementos_dibujables(controller, tmp_path):
    ruta = tmp_path / "vacio.kml"
    ruta.write_text(
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Folder><name>F</name></Folder>'
        "</Document></kml>",
        encoding="utf-8",
    )
    with pytest.raises(ValidationError, match="dibujables"):
        controller.importar_archivo(ruta)
    assert controller.listar() == []


def test_importar_url_descarga_y_guarda_con_el_mid_como_origen(controller):
    resumen = controller.importar_url(URL)
    assert len(resumen) == 2
    assert controller.pedidos == [URL]
    assert {c["origen"] for c in controller.listar()} == {f"My Maps {MID}"}


def test_importar_url_con_enlace_invalido_no_descarga(controller):
    with pytest.raises(ValidationError):
        controller.importar_url("https://evil.com/maps/d/viewer?mid=" + MID)
    assert controller.pedidos == []


def test_quitar_y_visibilidad(controller):
    controller.importar_url(URL)
    zonas = next(c for c in controller.listar() if c["nombre"] == "Zonas")
    controller.cambiar_visible(zonas["id"], False)
    assert controller.capas_en_punto(-12.04, -77.03) == []
    controller.cambiar_visible(zonas["id"], True)
    assert [r["capa"] for r in controller.capas_en_punto(-12.04, -77.03)] == ["Zonas"]
    controller.quitar(zonas["id"])
    assert [c["nombre"] for c in controller.listar()] == ["Tiendas"]


@pytest.mark.parametrize("lat,lon", [("abc", 0), (None, 0), (0, "x")])
def test_capas_en_punto_con_coordenadas_no_numericas(controller, lat, lon):
    with pytest.raises(ValidationError):
        controller.capas_en_punto(lat, lon)


def test_buscar_direccion_delega_en_el_buscador(controller):
    assert controller.buscar_direccion("Plaza Mayor")[0]["nombre"] == "Plaza Mayor"
