import json
import threading

import pytest

from validator_app.api import Api
from validator_app.models import clientes

MID = "1AbCdEfGhIjKlMnOpQrStUvWxYz012"


class _BuscadorFalso:
    def buscar(self, texto):
        return [{"nombre": texto, "lat": -12.04, "lon": -77.03}]


@pytest.fixture
def entorno(tmp_path, monkeypatch, kml_minimo):
    monkeypatch.setattr(clientes, "CANTIDAD_DEMO", 20)
    kml_path = tmp_path / "zonas.kml"
    kml_path.write_text(kml_minimo, encoding="utf-8")
    estado = {"archivo": str(kml_path), "guardar": True, "abiertos": [], "navegador": []}

    def elegir_guardado(nombre):
        return str(tmp_path / nombre) if estado["guardar"] else None

    api = Api(
        tmp_path / "api.db",
        elegir_archivo=lambda: estado["archivo"],
        elegir_guardado=elegir_guardado,
        abrir_archivo=estado["abiertos"].append,
        descargar=lambda url: kml_minimo.encode("utf-8"),
        buscador=_BuscadorFalso(),
        abrir_navegador=estado["navegador"].append,
    )
    estado["api"] = api
    return estado


@pytest.fixture
def api(entorno):
    return entorno["api"]


def test_api_reutiliza_un_unico_buscador(tmp_path, monkeypatch):
    """Sin buscador inyectado, todas las busquedas comparten uno (limite de 1 solicitud/s)."""
    monkeypatch.setattr(clientes, "CANTIDAD_DEMO", 20)
    api = Api(tmp_path / "b.db")
    assert api._mapa()._buscador is api._mapa()._buscador


@pytest.fixture
def sesion(api):
    assert api.iniciar_sesion("admin", "admin123")["ok"]
    return api


def test_sin_sesion_ninguna_accion_funciona(api):
    for respuesta in (
        api.validar("-12, -77", "12345678"),
        api.clientes_buscar(),
        api.historial(),
        api.mapa_capas(),
        api.mapa_importar_url("https://www.google.com/maps/d/viewer?mid=" + MID),
    ):
        assert respuesta["ok"] is False
        assert respuesta["codigo"] == "ERR_LOGIN"


def test_login_correcto_incorrecto_y_cierre(api):
    malo = api.iniciar_sesion("admin", "mal")
    assert malo["ok"] is False
    assert "incorrectos" in malo["error"]
    assert api.sesion()["data"]["usuario"] is None

    bueno = api.iniciar_sesion("admin", "admin123")
    assert bueno["ok"] is True
    assert bueno["data"]["usuario"] == {"id": 1, "usuario": "admin", "nombre": "Administrador"}
    assert "password" not in json.dumps(bueno)
    assert api.sesion()["data"]["usuario"]["usuario"] == "admin"

    assert api.cerrar_sesion()["ok"] is True
    assert api.sesion()["data"]["usuario"] is None
    assert api.historial()["ok"] is False


def test_validar_guarda_en_el_historial(sesion):
    respuesta = sesion.validar("-11.95, -77.04", "12345678")
    assert respuesta["ok"] is True
    assert respuesta["data"]["cobertura"]["cobertura"] == "SI"
    assert respuesta["data"]["score"]["valor"] == 720
    historial = sesion.historial()["data"]
    assert historial[0]["dni"] == "12345678"


def test_validar_con_datos_invalidos(sesion):
    respuesta = sesion.validar("no son coordenadas", "12345678")
    assert respuesta["ok"] is False
    assert respuesta["codigo"] == "ERR_VALIDATION"


def test_dashboard_y_rangos(sesion):
    niveles = sesion.dashboard()["data"]
    assert [n["riesgo"] for n in niveles] == ["Muy Alto", "Alto", "Medio", "Bajo", "Muy Bajo"]
    assert len(sesion.rangos_riesgo()["data"]) == 5


def test_ciclo_completo_de_un_cliente(sesion):
    assert sesion.cliente_existe("40000001")["data"] is False
    assert sesion.cliente_clasificar("650")["data"]["riesgo"] == "Medio"
    assert sesion.cliente_clasificar("abc")["data"] is None

    assert sesion.cliente_crear("40000001", "Ana Perez", "650")["ok"] is True
    duplicado = sesion.cliente_crear("40000001", "Otra Persona", "100")
    assert (duplicado["ok"], duplicado["codigo"]) == (False, "ERR_DNI_DUPLICADO")
    assert sesion.cliente_existe("40000001")["data"] is True

    assert sesion.cliente_actualizar("40000001", "Ana Perez", "910")["ok"] is True
    assert sesion.cliente_obtener("40000001")["data"]["riesgo"] == "Muy Bajo"

    encontrado = sesion.clientes_buscar("Ana Perez")["data"]
    assert encontrado["total"] >= 1
    assert any(f["dni"] == "40000001" for f in encontrado["filas"])

    assert sesion.cliente_eliminar("40000001")["ok"] is True
    assert sesion.cliente_obtener("40000001")["data"] is None


def test_clientes_buscar_acota_limite_y_offset(sesion):
    datos = sesion.clientes_buscar("", None, 100000, -5)["data"]
    assert len(datos["filas"]) <= 200
    assert datos["total"] == clientes.CANTIDAD_DEMO
    assert len(sesion.clientes_buscar("", "Muy Alto", 10, 0)["data"]["filas"]) <= 10


def test_consultas_sql(sesion):
    catalogo = sesion.consultas_catalogo()["data"]
    assert len(catalogo) == 5
    assert {"clave", "titulo", "tipo_join", "descripcion", "sql"} <= set(catalogo[0])
    resultado = sesion.consulta_ejecutar(catalogo[0]["clave"])["data"]
    assert resultado["columnas"]
    assert isinstance(resultado["filas"][0], list)
    assert sesion.consulta_ejecutar("no-existe")["ok"] is False


def test_reportes(entorno, sesion, tmp_path):
    opciones = sesion.reportes_opciones()["data"]
    assert set(opciones["documentos"]) == {"clientes", "validaciones", "informe"}
    assert "Bajo" in opciones["niveles"]

    respuesta = sesion.reporte_generar("clientes", "Bajo")
    assert respuesta["ok"] is True
    ruta = tmp_path / respuesta["data"]["ruta"].rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
    assert ruta.read_bytes().startswith(b"%PDF")
    assert entorno["abiertos"] == [respuesta["data"]["ruta"]]


def test_reporte_cancelado_no_genera_nada(entorno, sesion):
    entorno["guardar"] = False
    respuesta = sesion.reporte_generar("informe")
    assert respuesta == {"ok": True, "data": None}
    assert entorno["abiertos"] == []


def test_reporte_sin_datos_es_un_error_amable(sesion):
    respuesta = sesion.reporte_generar("validaciones", None, "2000-01-01", "2000-01-02")
    assert respuesta["ok"] is False
    assert "No hay datos" in respuesta["error"]


def test_mapa_importar_archivo_y_consultar(sesion):
    assert sesion.mapa_config()["data"]["bbox"] == [0.2, -81.5, -18.5, -68.5]
    importadas = sesion.mapa_importar_archivo()["data"]
    assert [c["nombre"] for c in importadas] == ["Zonas", "Tiendas"]

    capas = sesion.mapa_capas()["data"]
    assert [c["nombre"] for c in capas] == ["Zonas", "Tiendas"]
    assert capas[0]["geojson"]["features"][0]["geometry"]["type"] == "Polygon"

    dentro = sesion.mapa_en_punto(-12.04, -77.03)["data"]
    assert [d["capa"] for d in dentro] == ["Zonas"]
    assert sesion.mapa_en_punto(-12.5, -77.5)["data"] == []

    assert sesion.mapa_visible(capas[0]["id"], False)["ok"] is True
    assert sesion.mapa_en_punto(-12.04, -77.03)["data"] == []
    assert sesion.mapa_quitar(capas[0]["id"])["ok"] is True
    assert [c["nombre"] for c in sesion.mapa_capas()["data"]] == ["Tiendas"]


def test_mapa_importar_archivo_cancelado(entorno, sesion):
    entorno["archivo"] = None
    assert sesion.mapa_importar_archivo() == {"ok": True, "data": None}
    assert sesion.mapa_capas()["data"] == []


def test_mapa_importar_url_y_buscar(sesion):
    resumen = sesion.mapa_importar_url("https://www.google.com/maps/d/viewer?mid=" + MID)
    assert len(resumen["data"]) == 2
    assert sesion.mapa_importar_url("https://evil.com/maps/d/viewer?mid=" + MID)["ok"] is False
    assert sesion.mapa_buscar("Plaza Mayor")["data"][0]["lat"] == -12.04


def test_las_respuestas_se_pueden_serializar_a_json(sesion):
    sesion.mapa_importar_archivo()
    for respuesta in (
        sesion.mapa_capas(), sesion.historial(), sesion.dashboard(),
        sesion.clientes_buscar(), sesion.consultas_catalogo(),
    ):
        json.dumps(respuesta)


def test_funciona_desde_otro_hilo(sesion):
    resultado = {}

    def tarea():
        resultado["r"] = sesion.clientes_buscar("")

    hilo = threading.Thread(target=tarea)
    hilo.start()
    hilo.join()
    assert resultado["r"]["ok"] is True


def test_un_error_inesperado_no_filtra_detalles(sesion, monkeypatch):
    def falla(*_args, **_kwargs):
        raise RuntimeError("detalle interno secreto")

    monkeypatch.setattr(clientes, "buscar_clientes", falla)
    respuesta = sesion.clientes_buscar()
    assert respuesta["ok"] is False
    assert respuesta["codigo"] == "ERR_UNKNOWN"
    assert "secreto" not in respuesta["error"]


def test_solo_los_metodos_son_publicos(api):
    publicos = [n for n in dir(api) if not n.startswith("_")]
    assert publicos
    assert all(callable(getattr(api, n)) for n in publicos)
    assert not {"conn", "usuario", "lock", "ventana"} & set(publicos)


def test_abrir_enlace_solo_acepta_la_lista_permitida(entorno, sesion):
    assert sesion.abrir_enlace("https://www.openstreetmap.org/copyright")["ok"] is True
    assert entorno["navegador"] == ["https://www.openstreetmap.org/copyright"]
    for url in (
        "https://evil.com/",
        "http://www.openstreetmap.org/copyright",
        "https://www.openstreetmap.org.evil.com/",
        "file:///c:/windows/system32/calc.exe",
        "",
    ):
        assert sesion.abrir_enlace(url)["ok"] is False
    assert len(entorno["navegador"]) == 1


def test_capas_en_punto_incluye_la_descripcion(sesion):
    sesion.mapa_importar_archivo()
    punto = sesion.mapa_en_punto(-12.04, -77.03)["data"][0]
    assert set(punto) == {"capa_id", "capa", "nombre", "descripcion"}


class _VentanaFalsa:
    """Imita Window.create_file_dialog, incluida la validacion de filtros de pywebview."""

    def __init__(self, respuesta):
        self.respuesta = respuesta
        self.llamadas = []

    def create_file_dialog(self, dialog_type=10, directory="", allow_multiple=False,
                           save_filename="", file_types=()):
        from webview.util import parse_file_type

        for filtro in file_types:
            parse_file_type(filtro)  # lanza ValueError si el filtro no es valido
        self.llamadas.append((dialog_type, save_filename, tuple(file_types)))
        return self.respuesta


@pytest.fixture
def api_con_dialogos(tmp_path, monkeypatch):
    monkeypatch.setattr(clientes, "CANTIDAD_DEMO", 20)
    return Api(tmp_path / "dialogos.db")


def test_dialogo_abrir_usa_un_filtro_valido_y_devuelve_la_ruta(api_con_dialogos):
    ventana = _VentanaFalsa(("C:/mapas/lima.kmz",))
    api_con_dialogos._asignar_ventana(ventana)
    assert api_con_dialogos._dialogo_abrir() == "C:/mapas/lima.kmz"
    assert "*.kmz" in ventana.llamadas[0][2][0]


def test_dialogo_abrir_cancelado(api_con_dialogos):
    api_con_dialogos._asignar_ventana(_VentanaFalsa(None))
    assert api_con_dialogos._dialogo_abrir() is None


@pytest.mark.parametrize(
    ("respuesta", "esperada"),
    [(("C:/info/me.pdf",), "C:/info/me.pdf"), ("C:/info/me", "C:/info/me.pdf"),
     (("C:/info/me.PDF",), "C:/info/me.PDF"), (None, None), ((), None)],
)
def test_dialogo_guardar_normaliza_la_ruta(api_con_dialogos, respuesta, esperada):
    ventana = _VentanaFalsa(respuesta)
    api_con_dialogos._asignar_ventana(ventana)
    assert api_con_dialogos._dialogo_guardar("informe_2026-11-01.pdf") == esperada
    assert ventana.llamadas[0][1] == "informe_2026-11-01.pdf"


def test_los_dialogos_sin_ventana_explican_el_problema(api_con_dialogos):
    from validator_app.models.errors import ValidationError

    with pytest.raises(ValidationError, match="escritorio"):
        api_con_dialogos._dialogo_abrir()
