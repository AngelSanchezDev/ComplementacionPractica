from validator_app.models import consultas, reportes


def test_clientes_por_riesgo_todos_y_filtrado(conn):
    todos = reportes.clientes_por_riesgo(conn)
    medio = reportes.clientes_por_riesgo(conn, "Medio")
    assert len(todos) > 0
    assert 0 < len(medio) < len(todos)
    assert {f["riesgo"] for f in medio} == {"Medio"}
    scores = [f["score"] for f in todos]
    assert scores == sorted(scores, reverse=True)


def test_validaciones_filtra_por_usuario_y_fechas(conn):
    consultas.validar(conn, -11.95, -77.04, "87654321", usuario_id=1)
    consultas.validar(conn, -11.95, -77.04, "12345678", usuario_id=None)
    hoy = conn.execute("SELECT date('now', 'localtime')").fetchone()[0]
    assert len(reportes.validaciones(conn, 1, hoy, hoy)) == 1
    assert reportes.validaciones(conn, 1, "2000-01-01", "2000-01-02") == []
    assert len(reportes.validaciones(conn, None, hoy, hoy)) == 1


def test_datos_informe_suma_porcentajes_100(conn):
    datos = reportes.datos_informe(conn, usuario_id=1)
    assert datos["total_clientes"] == sum(n["total"] for n in datos["niveles"])
    assert abs(sum(n["porcentaje"] for n in datos["niveles"]) - 100) < 1e-6
    assert datos["validaciones"] == 0


def _datos(totales):
    niveles = [
        {"riesgo": r, "calificacion": c, "total": t, "porcentaje": t / sum(totales) * 100}
        for (r, c), t in zip(
            [("Muy Alto", "Malo"), ("Alto", "Regular"), ("Medio", "Bueno"),
             ("Bajo", "Muy Bueno"), ("Muy Bajo", "Excelente")],
            totales, strict=True,
        )
    ]
    return {"total_clientes": sum(totales), "score_promedio": 500.0, "validaciones": 0,
            "niveles": niveles}


def test_conclusiones_recomienda_reforzar_con_riesgo_alto():
    textos = reportes.conclusiones(_datos([30, 30, 20, 10, 10]))
    assert "reforzar" in textos[-1]
    assert "Muy Alto" in textos[0] or "Alto" in textos[0]


def test_conclusiones_recomienda_monitorear_en_nivel_intermedio():
    assert "monitorear" in reportes.conclusiones(_datos([10, 15, 40, 20, 15]))[-1]


def test_conclusiones_recomienda_mantener_con_riesgo_bajo():
    assert "mantener" in reportes.conclusiones(_datos([2, 3, 40, 30, 25]))[-1]


def test_conclusiones_sin_clientes():
    datos = {"total_clientes": 0, "score_promedio": 0.0, "validaciones": 0, "niveles": []}
    assert len(reportes.conclusiones(datos)) == 1
