import pytest

from validator_app.controllers.reportes_controller import ReportesController
from validator_app.models import consultas
from validator_app.models.errors import ValidationError


@pytest.fixture
def controller(conn):
    return ReportesController(conn, {"id": 1, "usuario": "admin"})


@pytest.mark.parametrize("clave", ["clientes", "informe"])
def test_genera_pdf_de_clientes_e_informe(controller, tmp_path, clave):
    ruta = tmp_path / f"{clave}.pdf"
    assert controller.generar(clave, ruta) > 0
    assert ruta.read_bytes().startswith(b"%PDF")


def test_genera_reporte_de_validaciones(controller, conn, tmp_path):
    consultas.validar(conn, -11.95, -77.04, "87654321", usuario_id=1)
    hoy = conn.execute("SELECT date('now', 'localtime')").fetchone()[0]
    ruta = tmp_path / "v.pdf"
    assert controller.generar("validaciones", ruta, desde=hoy, hasta=hoy) == 1
    assert ruta.read_bytes().startswith(b"%PDF")


def test_validaciones_sin_datos_no_crea_archivo(controller, tmp_path):
    ruta = tmp_path / "v.pdf"
    with pytest.raises(ValidationError, match="No hay datos"):
        controller.generar("validaciones", ruta, desde="2000-01-01", hasta="2000-01-02")
    assert not ruta.exists()


@pytest.mark.parametrize(
    ("desde", "hasta"), [("hoy", "2026-01-01"), ("2026-02-30", "2026-03-01"),
                         ("2026-05-02", "2026-05-01")],
)
def test_fechas_invalidas(controller, tmp_path, desde, hasta):
    with pytest.raises(ValidationError):
        controller.generar("validaciones", tmp_path / "v.pdf", desde=desde, hasta=hasta)


def test_documento_inexistente(controller, tmp_path):
    with pytest.raises(ValidationError):
        controller.generar("nada", tmp_path / "x.pdf")
