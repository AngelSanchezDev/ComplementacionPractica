import io
import zipfile

import pytest

from validator_app.models import kml
from validator_app.models.errors import ValidationError

KML_EJEMPLO = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
<Document>
  <name>Mapa de prueba</name>
  <Style id="icono-normal"><IconStyle><color>ffd18802</color>
    <Icon><href>https://example.com/icono.png</href></Icon></IconStyle></Style>
  <StyleMap id="poligono">
    <Pair><key>normal</key><styleUrl>#poligono-normal</styleUrl></Pair>
    <Pair><key>highlight</key><styleUrl>#poligono-resaltado</styleUrl></Pair>
  </StyleMap>
  <Style id="poligono-normal">
    <LineStyle><color>ff0000ff</color><width>2</width></LineStyle>
    <PolyStyle><color>7f00ff00</color><fill>1</fill><outline>1</outline></PolyStyle>
  </Style>
  <Style id="poligono-resaltado"><LineStyle><color>ffffffff</color></LineStyle></Style>
  <Folder><name>Zonas</name>
    <Placemark><name>Zona A</name>
      <description><![CDATA[Zona <b>norte</b><br>segunda linea]]></description>
      <styleUrl>#poligono</styleUrl>
      <Polygon>
        <outerBoundaryIs><LinearRing><coordinates>
          -77.05,-12.05,0 -77.00,-12.05,0 -77.00,-12.00,0 -77.05,-12.00,0 -77.05,-12.05,0
        </coordinates></LinearRing></outerBoundaryIs>
        <innerBoundaryIs><LinearRing><coordinates>
          -77.03,-12.03,0 -77.02,-12.03,0 -77.02,-12.02,0 -77.03,-12.02,0 -77.03,-12.03,0
        </coordinates></LinearRing></innerBoundaryIs>
      </Polygon>
    </Placemark>
  </Folder>
  <Folder><name>Puntos</name>
    <Placemark><name>Tienda</name><styleUrl>#icono-normal</styleUrl>
      <Point><coordinates>-77.03,-12.04,0</coordinates></Point></Placemark>
    <Placemark><name>Ruta</name>
      <LineString><coordinates>-77.05,-12.05 -77.0,-12.0</coordinates></LineString></Placemark>
  </Folder>
  <Folder><name>Vacia</name></Folder>
</Document>
</kml>"""


def _kml(cuerpo: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Doc</name>{cuerpo}'
        "</Document></kml>"
    )


def _capa(capas, nombre):
    return next(c for c in capas if c["nombre"] == nombre)


def test_cada_folder_es_una_capa_y_se_descartan_las_vacias():
    capas = kml.parse_kml(KML_EJEMPLO)
    assert [c["nombre"] for c in capas] == ["Zonas", "Puntos"]
    assert all(c["geojson"]["type"] == "FeatureCollection" for c in capas)


def test_poligono_con_hueco_y_estilo_desde_stylemap():
    feature = _capa(kml.parse_kml(KML_EJEMPLO), "Zonas")["geojson"]["features"][0]
    anillos = feature["geometry"]["coordinates"]
    assert feature["geometry"]["type"] == "Polygon"
    assert len(anillos) == 2
    assert anillos[0][0] == [-77.05, -12.05]
    assert anillos[0][0] == anillos[0][-1]
    estilo = feature["properties"]["estilo"]
    assert estilo["color"] == "#ff0000"
    assert estilo["weight"] == 2
    assert estilo["fillColor"] == "#00ff00"
    assert estilo["fillOpacity"] == pytest.approx(127 / 255, abs=0.01)


def test_punto_linea_y_color_de_icono_en_formato_aabbggrr():
    features = _capa(kml.parse_kml(KML_EJEMPLO), "Puntos")["geojson"]["features"]
    punto = next(f for f in features if f["geometry"]["type"] == "Point")
    linea = next(f for f in features if f["geometry"]["type"] == "LineString")
    assert punto["geometry"]["coordinates"] == [-77.03, -12.04]
    assert punto["properties"]["estilo"]["color"] == "#0288d1"
    assert linea["geometry"]["coordinates"] == [[-77.05, -12.05], [-77.0, -12.0]]


def test_la_descripcion_se_convierte_a_texto_plano():
    feature = _capa(kml.parse_kml(KML_EJEMPLO), "Zonas")["geojson"]["features"][0]
    assert feature["properties"]["descripcion"] == "Zona norte\nsegunda linea"


def test_la_descripcion_nunca_contiene_html():
    xml = _kml(
        "<Placemark><name>x</name><description><![CDATA[<script>alert(1)</script>"
        '<img src=x onerror=alert(2)>Hola]]></description>'
        "<Point><coordinates>-77,-12</coordinates></Point></Placemark>"
    )
    descripcion = kml.parse_kml(xml)[0]["geojson"]["features"][0]["properties"]["descripcion"]
    assert "<" not in descripcion
    assert ">" not in descripcion


def test_placemarks_sueltos_forman_una_capa_con_el_nombre_del_documento():
    xml = _kml(
        "<Placemark><name>P</name><Point><coordinates>-77,-12</coordinates></Point></Placemark>"
    )
    capas = kml.parse_kml(xml)
    assert [c["nombre"] for c in capas] == ["Doc"]


def test_multigeometry_genera_un_feature_por_geometria():
    xml = _kml(
        "<Folder><name>F</name><Placemark><name>M</name><MultiGeometry>"
        "<Point><coordinates>-77,-12</coordinates></Point>"
        "<Point><coordinates>-76,-11</coordinates></Point>"
        "</MultiGeometry></Placemark></Folder>"
    )
    assert len(kml.parse_kml(xml)[0]["geojson"]["features"]) == 2


def test_geometrias_invalidas_se_omiten_y_se_cuentan():
    xml = _kml(
        "<Folder><name>F</name>"
        "<Placemark><name>bien</name><Point><coordinates>-77,-12</coordinates></Point></Placemark>"
        "<Placemark><name>letras</name><Point><coordinates>abc,def</coordinates></Point></Placemark>"
        "<Placemark><name>fuera</name><Point><coordinates>200,-12</coordinates></Point></Placemark>"
        "</Folder>"
    )
    capa = kml.parse_kml(xml)[0]
    assert len(capa["geojson"]["features"]) == 1
    assert capa["omitidos"] == 2


def test_un_poligono_sin_anillo_exterior_se_omite():
    xml = _kml(
        "<Folder><name>F</name><Placemark><name>x</name><Polygon></Polygon></Placemark>"
        "<Placemark><name>y</name><Point><coordinates>-77,-12</coordinates></Point></Placemark>"
        "</Folder>"
    )
    assert kml.parse_kml(xml)[0]["omitidos"] == 1


def test_rechaza_doctype_y_entidades():
    peligroso = (
        '<?xml version="1.0"?><!DOCTYPE kml [<!ENTITY a "aaaa">]>'
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document/></kml>'
    )
    with pytest.raises(ValidationError, match="no permitidas"):
        kml.parse_kml(peligroso)


@pytest.mark.parametrize("contenido", ["esto no es xml", "<html><body/></html>", ""])
def test_rechaza_lo_que_no_es_kml(contenido):
    with pytest.raises(ValidationError):
        kml.parse_kml(contenido)


def test_acepta_bytes_con_bom_utf8():
    capas = kml.parse_kml(b"\xef\xbb\xbf" + KML_EJEMPLO.encode("utf-8"))
    assert len(capas) == 2


def test_rechaza_bytes_que_no_son_utf8():
    with pytest.raises(ValidationError, match="UTF-8"):
        kml.parse_kml("<kml/>".encode("utf-16"))


def _kmz(archivos: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, contenido in archivos.items():
            z.writestr(nombre, contenido)
    return buffer.getvalue()


def test_kmz_lee_doc_kml():
    capas = kml.parse_kmz(_kmz({"doc.kml": KML_EJEMPLO, "images/icono.png": "x"}))
    assert [c["nombre"] for c in capas] == ["Zonas", "Puntos"]


def test_kmz_usa_el_primer_kml_si_no_hay_doc_kml():
    assert len(kml.parse_kmz(_kmz({"otro.kml": KML_EJEMPLO}))) == 2


def test_kmz_sin_kml():
    with pytest.raises(ValidationError, match="no contiene"):
        kml.parse_kmz(_kmz({"leeme.txt": "hola"}))


def test_kmz_que_no_es_zip():
    with pytest.raises(ValidationError, match="KMZ"):
        kml.parse_kmz(b"esto no es un zip")


def test_kmz_demasiado_grande_al_descomprimir(monkeypatch):
    monkeypatch.setattr(kml, "MAX_KML_BYTES", 1000)
    with pytest.raises(ValidationError, match="demasiado grande"):
        kml.parse_kmz(_kmz({"doc.kml": "<kml>" + "a" * 5000 + "</kml>"}))


def test_es_kmz_detecta_por_los_bytes_pk():
    assert kml.es_kmz(_kmz({"doc.kml": KML_EJEMPLO})) is True
    assert kml.es_kmz(KML_EJEMPLO.encode()) is False
