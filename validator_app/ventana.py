"""Ventana de escritorio: abre la interfaz web (validator_app/web) con pywebview.

pywebview usa el WebView2 de Windows (el motor de Edge), asi que el .exe no trae un
navegador propio. Si WebView2 no esta instalado se avisa con un mensaje claro.
"""

from __future__ import annotations

import ctypes
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from validator_app import __version__
from validator_app.api import Api
from validator_app.models import database

WEB = Path(__file__).resolve().parent / "web"
TITULO = "JSConnect Win Coverage"
URL_WEBVIEW2 = "https://developer.microsoft.com/microsoft-edge/webview2/"
_GUID_WEBVIEW2 = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


def webview2_instalado() -> bool:
    """True si el runtime de WebView2 figura en el registro de Windows."""
    try:
        import winreg
    except ImportError:  # no es Windows
        return False
    clientes = rf"Microsoft\EdgeUpdate\Clients\{_GUID_WEBVIEW2}"
    ubicaciones = (
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\{clientes}"),
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\{clientes}"),
        (winreg.HKEY_CURRENT_USER, rf"Software\{clientes}"),
    )
    for raiz, ruta in ubicaciones:
        try:
            with winreg.OpenKey(raiz, ruta) as clave:
                version, _ = winreg.QueryValueEx(clave, "pv")
        except OSError:
            continue
        if version and version != "0.0.0.0":
            return True
    return False


def _avisar_sin_webview2() -> None:
    texto = (
        "Esta aplicación necesita Microsoft Edge WebView2 para mostrar su interfaz.\n\n"
        "Viene incluido en Windows 11 y en la mayoría de equipos con Windows 10 actualizado.\n"
        f"Puedes descargarlo gratis desde:\n{URL_WEBVIEW2}"
    )
    ctypes.windll.user32.MessageBoxW(0, texto, TITULO, 0x10)  # MB_ICONERROR


def _configurar_registro(carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    manejador = RotatingFileHandler(
        carpeta / "app.log", maxBytes=512 * 1024, backupCount=1, encoding="utf-8"
    )
    manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[manejador])


def main() -> int:
    carpeta_datos = database.ruta_bd().parent
    _configurar_registro(carpeta_datos)
    logging.getLogger(__name__).info("Inicio de la aplicacion %s", __version__)
    if not webview2_instalado():
        logging.getLogger(__name__).error("WebView2 no esta instalado")
        _avisar_sin_webview2()
        return 1

    import webview

    api = Api()
    ventana = webview.create_window(
        TITULO, url=str(WEB / "index.html"), js_api=api, width=1360, height=860,
        min_size=(900, 600), background_color="#0d1516",
    )
    api._asignar_ventana(ventana)
    # El perfil de WebView2 va dentro de `datos`, para que el tema elegido persista y todo
    # lo de la aplicacion quede junto al .exe.
    webview.start(
        gui="edgechromium", http_server=True, private_mode=False,
        storage_path=str(carpeta_datos / "webview"),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
