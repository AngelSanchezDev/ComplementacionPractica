# JSConnect Win Coverage — Proyecto escolar

| | |
|---|---|
| **Institución** | SENATI |
| **Proyecto** | Complementación práctica — proyecto final de fin de ciclo |
| **Integrante(s)** | _(completar)_ |
| **Instructor** | _(completar)_ |
| **Fecha** | _(completar)_ |

Aplicación de escritorio para Windows (Python + una interfaz web en HTML/CSS/JS dentro
de una ventana de [pywebview](https://pywebview.flowrl.com)) que simula la validación de
clientes de un proveedor de internet:

1. **Inicio de sesión**: los usuarios se autentican contra una base de datos
   **SQLite local** (contraseñas guardadas con hash PBKDF2).
2. **Cobertura**: se ingresan coordenadas (latitud, longitud); la cobertura es
   simulada y **siempre responde "SI"**.
3. **Score crediticio**: se ingresa un **DNI de 8 dígitos** y se muestra el
   score, nivel de riesgo y nombre registrados en la base de datos, con una
   escala 0–1000 coloreada por riesgo.
4. **Mapa del Perú**: mapa de OpenStreetMap **limitado a Perú**, con capas que se
   cargan desde un archivo **KMZ/KML** o desde el enlace de un mapa de **Google My
   Maps**. Un clic en el mapa muestra en qué polígonos cae el punto y permite
   validarlo; también hay búsqueda de direcciones. Ver [`docs/mapa.md`](docs/mapa.md).
5. **Clientes (CRUD)**: explorador con búsqueda, filtro por nivel de riesgo,
   paginación y copiar DNI, para crear, editar y eliminar clientes con
   validación de DNI único, nombre y score.
6. **Historial**: registro de las validaciones hechas por cada usuario.
7. **Dashboard**: porcentaje de clientes por nivel de riesgo; un clic en un
   nivel lleva al explorador de clientes ya filtrado.
8. **Consultas SQL**: catálogo de 5 consultas predefinidas que muestran
   distintos tipos de `JOIN` (INNER, LEFT, antijoin, múltiple, con
   agregación), con el SQL visible y el resultado en una tabla.
9. **Reportes e informes**: genera un PDF a elección del usuario: reporte de
   clientes por riesgo, reporte de validaciones por fechas o un informe
   ejecutivo con gráfico y conclusiones (ejemplos en `docs/ejemplos/`).

Tiene tema **claro y oscuro**, y funciona sin internet salvo el mapa base (los tiles de
OpenStreetMap), las capas de My Maps y la búsqueda de direcciones.

## Limitaciones conocidas
- La **cobertura es simulada** (siempre "SI"): no consulta a ningún proveedor real.
- Un solo usuario a la vez y **sin roles**: cualquier usuario autenticado puede editar clientes
  y capas del mapa. No hay pantalla para cambiar contraseñas ni limitar intentos de acceso.
- El usuario de demostración `admin / admin123` se muestra a propósito; en un uso real habría
  que quitarlo.
- Las coordenadas se validan como latitud/longitud globales, no solo dentro de Perú.
- El mapa base, My Maps y la búsqueda de direcciones necesitan Internet.
- Solo Windows (requiere Edge WebView2).

## Rangos de riesgo

| Score | Riesgo | Calificación |
|---|---|---|
| 0 – 299 | Muy Alto | Malo |
| 300 – 549 | Alto | Regular |
| 550 – 749 | Medio | Bueno |
| 750 – 899 | Bajo | Muy Bueno |
| 900 – 1000 | Muy Bajo | Excelente |

Esta tabla vive en la propia base de datos (`rangos_riesgo`), no en el código:
ver `docs/base-de-datos.md`.

## Requisitos
- Python 3.12+ en Windows.
- Microsoft Edge **WebView2** (viene incluido en Windows 11 y en casi todo Windows 10
  actualizado; si falta, la aplicación lo avisa).

## Instalación
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## Uso
```powershell
python main.py
```
La primera vez se crea `datos/jsconnect.db` con datos de prueba:

| Usuario | Contraseña |
|---------|------------|
| admin   | admin123   |

...y **1 000 clientes** generados automáticamente (5 fijos, entre ellos el DNI
`12345678`, más el resto aleatorio), repartidos entre los cinco rangos de riesgo. Se
siembran solo cuando la tabla está vacía: los clientes que elimines no se vuelven a crear.

Para usar otra base de datos, define la variable de entorno `JSCONNECT_DB` con
su ruta. Para probar el mapa hay un archivo de demostración en
`docs/ejemplos/lima-demo.kmz`.

### Cargar más datos desde la línea de comandos
```powershell
python tools/seed.py usuario <usuario> <contraseña> [nombre]
python tools/seed.py cliente <dni> <score> <nombre>
python tools/seed.py generar <cantidad>
```

## Estructura
Patrón MVC (Modelo-Vista-Controlador), con la interfaz web como Vista:
```
main.py                              punto de entrada
validator_app/ventana.py             ventana de pywebview (+ aviso si falta WebView2)
validator_app/api.py                 acciones que la interfaz web puede llamar
validator_app/models/                Modelo: base SQLite y reglas de negocio
  database.py                         conexion, esquema y arranque de la base
  usuarios.py clientes.py             usuarios (hash PBKDF2) y clientes (CRUD)
  riesgo.py consultas.py              rangos de riesgo, historial y catalogo de JOIN
  reportes.py                         datos y conclusiones de los reportes
  kml.py mymaps.py                    lectura de KML/KMZ y descarga desde My Maps
  capas_mapa.py geocodificacion.py    capas guardadas (punto en poligono) y busqueda
validator_app/controllers/           Controlador: valida entradas y llama al Modelo
  validaciones.py                     coordenadas, DNI, nombre, score y fechas
  *_controller.py                     uno por pantalla
validator_app/views/reportes_pdf.py  generacion de los PDF (reportlab)
validator_app/web/                   Vista: interfaz HTML/CSS/JS
  index.html css/ js/ js/vistas/      una vista JavaScript por pantalla
  vendor/ fonts/                      Leaflet y fuentes, incluidos en local (sin CDN)
tools/seed.py                        CLI para agregar usuarios y clientes
tools/dev_server.py                  sirve la interfaz en un navegador (solo desarrollo)
tools/crear_kmz_demo.py              genera docs/ejemplos/lima-demo.kmz
tests/                                pruebas con pytest
docs/
  proceso-elaboracion.md             bitacora del desarrollo, por etapas
  base-de-datos.md                   diagrama, diccionario de datos, SQL de ejemplo
  manual-usuario.md                  guia de uso paso a paso
  mapa.md                            capas KMZ/KML, My Maps y limite a Peru
  distribucion.md                    como se distribuye la aplicacion (.exe)
  guia-tecnica-y-exposicion.docx     guia Word: arquitectura, UML, pruebas y guion de exposicion
  diagramas-interactivos.html        los 19 diagramas, navegables en el navegador
  uml/                               fuentes PlantUML (.puml) y sus PNG/SVG; render.ps1 los regenera
  capturas/                          capturas de pantalla de la aplicacion
  generar_guia.py                    genera el .docx y el .html a partir de uml/ y capturas/
  ejemplos/                          PDF de ejemplo y un KMZ de demostracion
build.ps1                            genera el .exe y el .zip con PyInstaller
```

## Documentación
- [`docs/guia-tecnica-y-exposicion.docx`](docs/guia-tecnica-y-exposicion.docx) — guía
  completa del proyecto (requisitos, arquitectura, base de datos, 14 diagramas UML,
  seguridad, pruebas, limitaciones, revisión final y guion de exposición).
- [`docs/diagramas-interactivos.html`](docs/diagramas-interactivos.html) — los diagramas
  UML en el navegador (clic para ampliar).
- [`docs/proceso-elaboracion.md`](docs/proceso-elaboracion.md) — cómo se
  construyó el proyecto, etapa por etapa.
- [`docs/base-de-datos.md`](docs/base-de-datos.md) — diagrama
  entidad-relación, diccionario de datos y consultas SQL de ejemplo.
- [`docs/manual-usuario.md`](docs/manual-usuario.md) — guía de uso de la
  aplicación.
- [`docs/mapa.md`](docs/mapa.md) — cómo cargar capas y qué límites tiene el mapa.
- [`docs/distribucion.md`](docs/distribucion.md) — cómo se distribuye la
  aplicación como `.exe` en Windows.

## Desarrollo
- Tests: `pytest`
- Lint: `ruff check .`
- Probar la interfaz en un navegador: `python tools/dev_server.py` y abrir
  `http://127.0.0.1:8765/?dev=1`
- Regenerar diagramas: `powershell -File docs\uml\render.ps1 -Jar <plantuml.jar>` (necesita
  Java y [plantuml.jar](https://plantuml.com/download)); luego `python docs/generar_guia.py`
  reconstruye el Word y el HTML.
- Ejecutable y `.zip` para enviar: `powershell -ExecutionPolicy Bypass -File build.ps1`

## Créditos y licencias
Mapa base © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.
[Leaflet](https://leafletjs.com) (BSD-2) y las fuentes Fraunces, Instrument Sans y
JetBrains Mono (SIL OFL) se incluyen con su licencia en `validator_app/web/vendor/licencias/`.
