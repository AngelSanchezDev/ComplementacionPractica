"""API que pywebview expone a la interfaz web (JavaScript).

Cada metodo publico es una accion que la interfaz puede llamar y devuelve siempre un
sobre JSON: `{"ok": True, "data": ...}` o `{"ok": False, "error": "...", "codigo": "..."}`.
Todo lo que no es una accion lleva guion bajo para que pywebview no lo exponga.
"""

from __future__ import annotations

import logging
import os
import sqlite3
import threading
import webbrowser
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from validator_app.controllers.clientes_controller import ClientesController
from validator_app.controllers.consultas_controller import ConsultasController
from validator_app.controllers.dashboard_controller import DashboardController
from validator_app.controllers.historial_controller import HistorialController
from validator_app.controllers.login_controller import LoginController
from validator_app.controllers.mapa_controller import MapaController
from validator_app.controllers.reportes_controller import ReportesController
from validator_app.controllers.validar_controller import ValidarController
from validator_app.models import database, mymaps, riesgo
from validator_app.models.errors import APIError, LoginError, ValidationError
from validator_app.models.geocodificacion import Buscador

log = logging.getLogger("validator_app.api")

MAX_FILAS_CLIENTES = 200
MAX_FILAS_HISTORIAL = 500
SOLO_ESCRITORIO = "Esta acción solo está disponible en la aplicación de escritorio."
ENLACES_PERMITIDOS = ("www.openstreetmap.org", "openstreetmap.org", "leafletjs.com")


def _texto(valor: Any) -> str:
    return "" if valor is None else str(valor)


def _entero(valor: Any, nombre: str) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise ValidationError(f"{nombre} no es válido.") from None


def _abrir_con_el_sistema(ruta: str) -> None:
    if hasattr(os, "startfile"):
        os.startfile(ruta)


class Api:
    def __init__(
        self,
        ruta_bd: str | Path | None = None,
        *,
        elegir_archivo: Callable[[], str | None] | None = None,
        elegir_guardado: Callable[[str], str | None] | None = None,
        abrir_archivo: Callable[[str], None] | None = None,
        descargar: Callable[[str], bytes] | None = None,
        buscador: Any = None,
        abrir_navegador: Callable[[str], Any] | None = None,
    ):
        """Los parametros opcionales permiten sustituir dialogos, red y apertura de archivos
        (pruebas y servidor de desarrollo); por defecto se usan los reales."""
        self._conn: sqlite3.Connection = database.conectar(ruta_bd, compartida=True)
        self._candado = threading.RLock()
        self._usuario: dict[str, Any] | None = None
        self._ventana: Any = None
        self._elegir_archivo = elegir_archivo or self._dialogo_abrir
        self._elegir_guardado = elegir_guardado or self._dialogo_guardar
        self._abrir_archivo = abrir_archivo or _abrir_con_el_sistema
        self._descargar = descargar or mymaps.descargar
        # Un unico Buscador para toda la sesion: su espera de 1 solicitud por segundo
        # (politica de Nominatim) solo funciona si no se crea uno nuevo en cada llamada.
        self._buscador = buscador or Buscador()
        self._abrir_navegador = abrir_navegador or webbrowser.open

    # ---------- infraestructura (no expuesta a JS) ----------
    def _asignar_ventana(self, ventana: Any) -> None:
        self._ventana = ventana

    def _ejecutar(
        self, accion: Callable[[], Any], *, requiere_sesion: bool = True, bloquear: bool = True
    ) -> dict[str, Any]:
        candado = self._candado if bloquear else _SinCandado()
        with candado:
            try:
                if requiere_sesion and self._usuario is None:
                    raise LoginError("Inicia sesión para continuar.")
                return {"ok": True, "data": accion()}
            except APIError as exc:
                return {"ok": False, "error": str(exc), "codigo": exc.code}
            except Exception:
                log.exception("Error inesperado en la API")
                return {
                    "ok": False,
                    "error": "Ocurrió un error inesperado.",
                    "codigo": "ERR_UNKNOWN",
                }

    def _mapa(self) -> MapaController:
        return MapaController(self._conn, self._descargar, self._buscador)

    def _reportes(self) -> ReportesController:
        return ReportesController(self._conn, self._usuario)

    def _ventana_activa(self) -> Any:
        if self._ventana is None:
            raise ValidationError(SOLO_ESCRITORIO)
        return self._ventana

    def _dialogo_abrir(self) -> str | None:
        import webview

        elegido = self._ventana_activa().create_file_dialog(
            webview.FileDialog.OPEN, file_types=("Mapas KMZ y KML (*.kmz;*.kml)",)
        )
        return elegido[0] if elegido else None

    def _dialogo_guardar(self, nombre: str) -> str | None:
        import webview

        elegido = self._ventana_activa().create_file_dialog(
            webview.FileDialog.SAVE, save_filename=nombre, file_types=("Documento PDF (*.pdf)",)
        )
        if not elegido:
            return None
        ruta = elegido if isinstance(elegido, str) else elegido[0]
        return ruta if ruta.lower().endswith(".pdf") else ruta + ".pdf"

    # ---------- sesion ----------
    def sesion(self) -> dict[str, Any]:
        return self._ejecutar(lambda: {"usuario": self._usuario}, requiere_sesion=False)

    def iniciar_sesion(self, usuario: str, password: str) -> dict[str, Any]:
        def accion():
            self._usuario = LoginController(self._conn).iniciar_sesion(
                _texto(usuario), _texto(password)
            )
            return {"usuario": self._usuario}

        return self._ejecutar(accion, requiere_sesion=False)

    def cerrar_sesion(self) -> dict[str, Any]:
        def accion():
            self._usuario = None

        return self._ejecutar(accion, requiere_sesion=False)

    # ---------- validar, dashboard, historial ----------
    def validar(self, coordenadas: str, dni: str) -> dict[str, Any]:
        return self._ejecutar(
            lambda: ValidarController(self._conn, self._usuario).validar(
                _texto(coordenadas), _texto(dni)
            )
        )

    def dashboard(self) -> dict[str, Any]:
        return self._ejecutar(lambda: DashboardController(self._conn).resumen())

    def rangos_riesgo(self) -> dict[str, Any]:
        return self._ejecutar(lambda: riesgo.rangos_riesgo(self._conn))

    def historial(self, limite: int = 100) -> dict[str, Any]:
        def accion():
            tope = max(1, min(_entero(limite, "El límite"), MAX_FILAS_HISTORIAL))
            return HistorialController(self._conn, self._usuario).listar(tope)

        return self._ejecutar(accion)

    # ---------- clientes ----------
    def clientes_buscar(
        self, texto: str = "", riesgo: str | None = None, limite: int = 50, offset: int = 0
    ) -> dict[str, Any]:
        def accion():
            tope = max(1, min(_entero(limite, "El límite"), MAX_FILAS_CLIENTES))
            desde = max(0, _entero(offset, "El desplazamiento"))
            filas, total = ClientesController(self._conn).buscar(
                _texto(texto), riesgo or None, tope, desde
            )
            return {"filas": filas, "total": total}

        return self._ejecutar(accion)

    def cliente_obtener(self, dni: str) -> dict[str, Any]:
        return self._ejecutar(lambda: ClientesController(self._conn).obtener(_texto(dni)))

    def cliente_existe(self, dni: str) -> dict[str, Any]:
        return self._ejecutar(lambda: ClientesController(self._conn).existe(_texto(dni)))

    def cliente_clasificar(self, score: Any) -> dict[str, Any]:
        return self._ejecutar(
            lambda: ClientesController(self._conn).clasificar_preview(_texto(score))
        )

    def cliente_crear(self, dni: str, nombre: str, score: Any) -> dict[str, Any]:
        return self._ejecutar(
            lambda: ClientesController(self._conn).crear(_texto(dni), _texto(nombre), _texto(score))
        )

    def cliente_actualizar(self, dni: str, nombre: str, score: Any) -> dict[str, Any]:
        return self._ejecutar(
            lambda: ClientesController(self._conn).actualizar(
                _texto(dni), _texto(nombre), _texto(score)
            )
        )

    def cliente_eliminar(self, dni: str) -> dict[str, Any]:
        return self._ejecutar(lambda: ClientesController(self._conn).eliminar(_texto(dni)))

    # ---------- consultas SQL ----------
    def consultas_catalogo(self) -> dict[str, Any]:
        def accion():
            catalogo = ConsultasController(self._conn).catalogo()
            return [{"clave": clave, **datos} for clave, datos in catalogo.items()]

        return self._ejecutar(accion)

    def consulta_ejecutar(self, clave: str) -> dict[str, Any]:
        def accion():
            columnas, filas = ConsultasController(self._conn).ejecutar(_texto(clave))
            return {"columnas": columnas, "filas": [list(fila) for fila in filas]}

        return self._ejecutar(accion)

    # ---------- reportes ----------
    def reportes_opciones(self) -> dict[str, Any]:
        return self._ejecutar(
            lambda: {
                "documentos": self._reportes().documentos(),
                "niveles": self._reportes().niveles_riesgo(),
            }
        )

    def reporte_generar(
        self, clave: str, nivel: str | None = None, desde: str = "", hasta: str = ""
    ) -> dict[str, Any]:
        sugerido = self._ejecutar(lambda: self._reportes().nombre_sugerido(_texto(clave)))
        if not sugerido["ok"]:
            return sugerido
        elegido = self._ejecutar(
            lambda: self._elegir_guardado(sugerido["data"]), bloquear=False
        )
        if not elegido["ok"] or not elegido["data"]:
            return elegido if not elegido["ok"] else {"ok": True, "data": None}
        ruta = elegido["data"]

        def accion():
            try:
                filas = self._reportes().generar(
                    _texto(clave), ruta, nivel or None, _texto(desde), _texto(hasta)
                )
            except PermissionError:
                raise ValidationError(
                    "No se pudo escribir el archivo. Ciérralo si está abierto."
                ) from None
            self._abrir_archivo(ruta)
            return {"ruta": ruta, "filas": filas}

        return self._ejecutar(accion)

    # ---------- enlaces externos ----------
    def abrir_enlace(self, url: str) -> dict[str, Any]:
        """Abre en el navegador del sistema un enlace de la lista permitida (atribuciones)."""

        def accion():
            partes = urlparse(_texto(url))
            if partes.scheme != "https" or partes.hostname not in ENLACES_PERMITIDOS:
                raise ValidationError("Ese enlace no está permitido.")
            self._abrir_navegador(partes.geturl())

        return self._ejecutar(accion)

    # ---------- mapa ----------
    def mapa_config(self) -> dict[str, Any]:
        return self._ejecutar(lambda: self._mapa().config())

    def mapa_capas(self) -> dict[str, Any]:
        return self._ejecutar(lambda: self._mapa().listar())

    def mapa_importar_archivo(self) -> dict[str, Any]:
        elegido = self._ejecutar(self._elegir_archivo, bloquear=False)
        if not elegido["ok"] or not elegido["data"]:
            return elegido if not elegido["ok"] else {"ok": True, "data": None}
        return self._ejecutar(lambda: self._mapa().importar_archivo(elegido["data"]))

    def mapa_importar_url(self, url: str) -> dict[str, Any]:
        return self._ejecutar(lambda: self._mapa().importar_url(_texto(url)))

    def mapa_quitar(self, capa_id: int) -> dict[str, Any]:
        return self._ejecutar(lambda: self._mapa().quitar(_entero(capa_id, "La capa")))

    def mapa_visible(self, capa_id: int, visible: bool) -> dict[str, Any]:
        return self._ejecutar(
            lambda: self._mapa().cambiar_visible(_entero(capa_id, "La capa"), bool(visible))
        )

    def mapa_en_punto(self, lat: float, lon: float) -> dict[str, Any]:
        return self._ejecutar(lambda: self._mapa().capas_en_punto(lat, lon))

    def mapa_buscar(self, texto: str) -> dict[str, Any]:
        return self._ejecutar(lambda: self._mapa().buscar_direccion(_texto(texto)))


class _SinCandado:
    """Contexto vacio para las acciones que esperan al usuario (dialogos de archivo)."""

    def __enter__(self) -> None:
        return None

    def __exit__(self, *_exc: object) -> bool:
        return False
