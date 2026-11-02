"""Genera docs/ejemplos/lima-demo.kmz: capas inventadas sobre Lima para probar y demostrar el mapa.

Los poligonos son figuras aproximadas, sin relacion con datos reales de ninguna empresa.

Uso:
    python tools/crear_kmz_demo.py [ruta_de_salida]
"""

import sys
import zipfile
from pathlib import Path

SALIDA = Path(__file__).resolve().parents[1] / "docs" / "ejemplos" / "lima-demo.kmz"


def anillo(puntos):
    cerrado = [*puntos, puntos[0]]
    return " ".join(f"{lon},{lat},0" for lon, lat in cerrado)


def poligono(nombre, descripcion, estilo, exterior, huecos=()):
    interiores = "".join(
        f"<innerBoundaryIs><LinearRing><coordinates>{anillo(h)}</coordinates></LinearRing>"
        "</innerBoundaryIs>"
        for h in huecos
    )
    return (
        f"<Placemark><name>{nombre}</name><description><![CDATA[{descripcion}]]></description>"
        f"<styleUrl>#{estilo}</styleUrl><Polygon><outerBoundaryIs><LinearRing>"
        f"<coordinates>{anillo(exterior)}</coordinates></LinearRing></outerBoundaryIs>"
        f"{interiores}</Polygon></Placemark>"
    )


def punto(nombre, descripcion, lon, lat):
    return (
        f"<Placemark><name>{nombre}</name><description>{descripcion}</description>"
        f"<styleUrl>#tienda</styleUrl><Point><coordinates>{lon},{lat},0</coordinates></Point>"
        "</Placemark>"
    )


KML = f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Lima (demostración)</name>
<Style id="cobertura"><LineStyle><color>ff50b000</color><width>2</width></LineStyle>
  <PolyStyle><color>6650b000</color></PolyStyle></Style>
<Style id="restringida"><LineStyle><color>ff2d2dd9</color><width>2.5</width></LineStyle>
  <PolyStyle><color>7f2d2dd9</color></PolyStyle></Style>
<Style id="tienda"><IconStyle><color>ffd18802</color></IconStyle></Style>
<Folder><name>Cobertura (demo)</name>
{poligono("Miraflores", "Zona de ejemplo<br>Sin relación con datos reales", "cobertura",
          [(-77.058, -12.130), (-77.020, -12.128), (-77.022, -12.100), (-77.055, -12.098)])}
{poligono("San Isidro", "Zona de ejemplo", "cobertura",
          [(-77.055, -12.110), (-77.015, -12.108), (-77.018, -12.085), (-77.052, -12.083)])}
{poligono("Lima Centro", "Zona de ejemplo", "cobertura",
          [(-77.050, -12.065), (-77.010, -12.063), (-77.012, -12.032), (-77.048, -12.034)])}
</Folder>
<Folder><name>Zonas restringidas (demo)</name>
{poligono("Centro histórico", "Tiene un hueco: un punto dentro de él no pertenece a la zona",
          "restringida",
          [(-77.040, -12.060), (-77.025, -12.060), (-77.025, -12.045), (-77.040, -12.045)],
          [[(-77.035, -12.055), (-77.030, -12.055), (-77.030, -12.050), (-77.035, -12.050)]])}
</Folder>
<Folder><name>Puntos de venta (demo)</name>
{punto("Plaza de Armas", "Punto de ejemplo", -77.0300, -12.0464)}
{punto("Larcomar", "Punto de ejemplo", -77.0282, -12.1219)}
{punto("Parque Kennedy", "Punto de ejemplo", -77.0300, -12.1211)}
</Folder>
</Document></kml>"""


def main() -> None:
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else SALIDA
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as kmz:
        kmz.writestr("doc.kml", KML)
    print(f"Creado {destino}")


if __name__ == "__main__":
    main()
