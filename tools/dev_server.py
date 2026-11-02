"""Servidor de desarrollo: sirve la interfaz web en el navegador y enruta /api/<accion> a `Api`.

Solo para probar la interfaz sin la ventana de pywebview (por ejemplo con Playwright).
Escucha unicamente en 127.0.0.1.

Uso:
    python tools/dev_server.py [puerto]          # luego abrir http://127.0.0.1:8765/?dev=1

Variables opcionales:
    JSCONNECT_DB   ruta de la base SQLite (por defecto, datos/jsconnect.db)
    JSC_DEV_KMZ    archivo .kmz/.kml que devolvera el "dialogo" de abrir archivo
    JSC_DEV_PDFS   carpeta donde se guardaran los PDF (en lugar del dialogo de guardar)
"""

import json
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validator_app.api import Api

WEB = Path(__file__).resolve().parents[1] / "validator_app" / "web"
MAX_CUERPO = 1024 * 1024


def crear_api() -> Api:
    archivo = os.environ.get("JSC_DEV_KMZ")
    carpeta = Path(os.environ.get("JSC_DEV_PDFS") or Path.cwd())
    return Api(
        elegir_archivo=(lambda: archivo) if archivo else None,
        elegir_guardado=lambda nombre: str(carpeta / nombre),
        abrir_archivo=lambda ruta: print(f"[dev] PDF generado: {ruta}"),
        abrir_navegador=lambda url: print(f"[dev] enlace externo: {url}"),
    )


class Manejador(SimpleHTTPRequestHandler):
    def __init__(self, *args, api: Api, **kwargs):
        self.api = api
        super().__init__(*args, directory=str(WEB), **kwargs)

    def do_POST(self):
        nombre = self.path.removeprefix("/api/")
        accion = None if nombre.startswith("_") else getattr(self.api, nombre, None)
        if not self.path.startswith("/api/") or not callable(accion):
            self.send_error(404)
            return
        largo = min(int(self.headers.get("Content-Length") or 0), MAX_CUERPO)
        args = json.loads(self.rfile.read(largo) or b"{}").get("args", [])
        cuerpo = json.dumps(accion(*args)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, formato, *args):
        pass


def main() -> None:
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), partial(Manejador, api=crear_api()))
    print(f"Interfaz en http://127.0.0.1:{puerto}/?dev=1  (Ctrl+C para salir)")
    servidor.serve_forever()


if __name__ == "__main__":
    main()
