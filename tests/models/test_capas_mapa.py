import pytest

from validator_app.models import capas_mapa
from validator_app.models.errors import ValidationError

ANILLO_EXTERIOR = [[-77.05, -12.05], [-77.00, -12.05], [-77.00, -12.00], [-77.05, -12.00],
                   [-77.05, -12.05]]
ANILLO_HUECO = [[-77.03, -12.03], [-77.02, -12.03], [-77.02, -12.02], [-77.03, -12.02],
                [-77.03, -12.03]]


def _geojson(*features):
    return {"type": "FeatureCollection", "features": list(features)}


def _poligono(nombre, *anillos):
    return {
        "type": "Feature",
        "properties": {"nombre": nombre, "descripcion": "", "estilo": {}},
        "geometry": {"type": "Polygon", "coordinates": list(anillos)},
    }


def _punto(nombre, lon, lat):
    return {
        "type": "Feature",
        "properties": {"nombre": nombre, "descripcion": "", "estilo": {}},
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
    }


def test_el_esquema_queda_en_la_version_3(conn):
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 3


def test_peru_bbox_es_la_unica_fuente_del_limite():
    assert capas_mapa.PERU_BBOX == (0.2, -81.5, -18.5, -68.5)


def test_agregar_y_listar(conn):
    capa_id = capas_mapa.agregar(
        conn, "Zonas", "zonas.kmz", _geojson(_poligono("A", ANILLO_EXTERIOR))
    )
    capas = capas_mapa.listar(conn)
    assert len(capas) == 1
    capa = capas[0]
    assert capa["id"] == capa_id
    assert (capa["nombre"], capa["origen"], capa["visible"], capa["elementos"]) == (
        "Zonas", "zonas.kmz", True, 1,
    )
    assert capa["geojson"]["features"][0]["properties"]["nombre"] == "A"


def test_eliminar_y_eliminar_inexistente(conn):
    capa_id = capas_mapa.agregar(conn, "Z", "o", _geojson())
    capas_mapa.eliminar(conn, capa_id)
    assert capas_mapa.listar(conn) == []
    with pytest.raises(ValidationError):
        capas_mapa.eliminar(conn, capa_id)


def test_cambiar_visible(conn):
    capa_id = capas_mapa.agregar(conn, "Z", "o", _geojson())
    capas_mapa.cambiar_visible(conn, capa_id, False)
    assert capas_mapa.listar(conn)[0]["visible"] is False
    capas_mapa.cambiar_visible(conn, capa_id, True)
    assert capas_mapa.listar(conn)[0]["visible"] is True
    with pytest.raises(ValidationError):
        capas_mapa.cambiar_visible(conn, 999, True)


def test_reemplazar_sustituye_solo_las_capas_del_mismo_origen(conn):
    capas_mapa.agregar(conn, "Ajena", "otro.kmz", _geojson())
    primeras = [{"nombre": "A", "geojson": _geojson()}, {"nombre": "B", "geojson": _geojson()}]
    capas_mapa.reemplazar(conn, "mapa.kmz", primeras)
    ids = capas_mapa.reemplazar(conn, "mapa.kmz", [{"nombre": "C", "geojson": _geojson()}])
    nombres = [c["nombre"] for c in capas_mapa.listar(conn)]
    assert nombres == ["Ajena", "C"]
    assert len(ids) == 1


def test_capas_en_punto_respeta_los_huecos(conn):
    capas_mapa.agregar(
        conn, "Zonas", "o",
        _geojson(_poligono("Con hueco", ANILLO_EXTERIOR, ANILLO_HUECO)),
    )
    dentro = capas_mapa.capas_en_punto(conn, -12.04, -77.04)
    assert [(d["capa"], d["nombre"]) for d in dentro] == [("Zonas", "Con hueco")]
    assert capas_mapa.capas_en_punto(conn, -12.025, -77.025) == []
    assert capas_mapa.capas_en_punto(conn, -12.5, -77.5) == []


def test_capas_en_punto_ignora_ocultas_puntos_y_lineas(conn):
    oculta = capas_mapa.agregar(conn, "Oculta", "o", _geojson(_poligono("X", ANILLO_EXTERIOR)))
    capas_mapa.cambiar_visible(conn, oculta, False)
    capas_mapa.agregar(conn, "Puntos", "o", _geojson(_punto("P", -77.04, -12.04)))
    assert capas_mapa.capas_en_punto(conn, -12.04, -77.04) == []


def test_capas_en_punto_devuelve_varias_capas(conn):
    capas_mapa.agregar(conn, "Uno", "o", _geojson(_poligono("A", ANILLO_EXTERIOR)))
    capas_mapa.agregar(conn, "Dos", "o", _geojson(_poligono("B", ANILLO_EXTERIOR)))
    assert [d["capa"] for d in capas_mapa.capas_en_punto(conn, -12.04, -77.04)] == ["Uno", "Dos"]


@pytest.mark.parametrize("lat,lon", [(91, 0), (-91, 0), (0, 181), (0, -181)])
def test_capas_en_punto_valida_el_rango(conn, lat, lon):
    with pytest.raises(ValidationError):
        capas_mapa.capas_en_punto(conn, lat, lon)
