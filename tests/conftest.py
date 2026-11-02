import io
import zipfile

import pytest

KML_MINIMO = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Doc</name>
<Folder><name>Zonas</name>
  <Placemark><name>Zona A</name><Polygon><outerBoundaryIs><LinearRing><coordinates>
    -77.05,-12.05 -77.00,-12.05 -77.00,-12.00 -77.05,-12.00 -77.05,-12.05
  </coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
</Folder>
<Folder><name>Tiendas</name>
  <Placemark><name>T1</name><Point><coordinates>-77.03,-12.04</coordinates></Point></Placemark>
</Folder>
</Document></kml>"""


@pytest.fixture
def kml_minimo() -> str:
    """KML con una capa de polígono (Zonas) y otra de puntos (Tiendas), en Lima."""
    return KML_MINIMO


@pytest.fixture
def kmz_minimo() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zip_:
        zip_.writestr("doc.kml", KML_MINIMO)
    return buffer.getvalue()
