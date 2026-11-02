from datetime import datetime

from validator_app.views import reportes_pdf


def _paginas(ruta):
    return ruta.read_bytes().count(b"/Type /Page\n") or ruta.read_bytes().count(b"/Type /Page ")


def test_tabla_de_1000_filas_ocupa_varias_paginas(tmp_path):
    filas = [
        {"dni": f"{i:08d}", "nombre": f"Cliente Número {i}", "score": i % 1001,
         "riesgo": "Medio", "calificacion": "Bueno"}
        for i in range(1000)
    ]
    ruta = tmp_path / "grande.pdf"
    reportes_pdf.generar_reporte_clientes(ruta, filas, None, "admin", datetime(2026, 1, 1))
    assert ruta.read_bytes().startswith(b"%PDF")
    assert _paginas(ruta) > 5


def test_reporte_con_tildes_y_enie_no_falla(tmp_path):
    filas = [{"dni": "12345678", "nombre": "Ñandú Peña", "score": 800,
              "riesgo": "Bajo", "calificacion": "Muy Bueno"}]
    ruta = tmp_path / "tildes.pdf"
    reportes_pdf.generar_reporte_clientes(ruta, filas, "Bajo", "admin")
    assert ruta.stat().st_size > 1000
