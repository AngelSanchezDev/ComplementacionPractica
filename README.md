# JSConnect Win Coverage — Proyecto escolar

Aplicación de escritorio (Python + CustomTkinter) que simula la validación de
clientes de un proveedor de internet:

1. **Inicio de sesión**: los usuarios se autentican contra una base de datos
   **SQLite local** (contraseñas guardadas con hash PBKDF2).
2. **Cobertura**: se ingresan coordenadas (latitud, longitud); la cobertura es
   simulada y **siempre responde "SI"**.
3. **Score crediticio**: se ingresa un **DNI de 8 dígitos** y se muestra el
   score, nivel de riesgo y nombre registrados en la base de datos, con una
   tarjeta de resultado (color según riesgo, barra de progreso 0–1000).
4. **Clientes (CRUD)**: explorador con búsqueda, filtro por nivel de riesgo,
   paginación con barra de desplazamiento y copiar DNI, para crear, editar y
   eliminar clientes con validación de DNI único, nombre y score.
5. **Historial**: registro de las validaciones hechas por cada usuario.
6. **Dashboard**: gráfico (matplotlib) con el porcentaje de clientes por nivel
   de riesgo; un clic en una barra o tarjeta lleva al explorador de clientes
   ya filtrado por ese nivel.
7. **Consultas SQL**: catálogo de 5 consultas predefinidas que muestran
   distintos tipos de `JOIN` (INNER, LEFT, antijoin, múltiple, con
   agregación), con el SQL visible y el resultado en una tabla.

8. **Reportes e informes**: genera un PDF a elección del usuario: reporte de
   clientes por riesgo, reporte de validaciones por fechas o un informe
   ejecutivo con gráfico y conclusiones (ejemplos en `docs/ejemplos/`).

No necesita internet: solo la librería estándar de Python más
`customtkinter` (interfaz), `matplotlib` (dashboard y gráfico del informe) y
`reportlab` (PDF).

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

...y **1 000 clientes** generados automáticamente (más 5 clientes fijos, entre
ellos el DNI `12345678`), repartidos entre los cinco rangos de riesgo.

Para usar otra base de datos, define la variable de entorno `JSCONNECT_DB` con
su ruta.

### Cargar más datos desde la línea de comandos
```powershell
python tools/seed.py usuario <usuario> <contraseña> [nombre]
python tools/seed.py cliente <dni> <score> <nombre>
python tools/seed.py generar <cantidad>
```

## Estructura
Patrón MVC (Modelo-Vista-Controlador):
```
main.py                              punto de entrada
validator_app/models/                Modelo: base SQLite y reglas de negocio
  database.py                         conexion, esquema y arranque de la base
  usuarios.py clientes.py             usuarios (hash PBKDF2) y clientes (CRUD)
  riesgo.py consultas.py              rangos de riesgo, historial y catalogo de JOIN
  reportes.py                         datos y conclusiones de los reportes
validator_app/controllers/           Controlador: valida entradas y llama al Modelo
  validaciones.py                     coordenadas, DNI, nombre, score y fechas
  *_controller.py                     uno por pantalla
validator_app/views/                 Vista: pantallas CustomTkinter
  main_window.py                      ventana principal + barra lateral
  validar_view.py clientes_view.py    validar, explorador de clientes, formulario
  historial_view.py dashboard_view.py consultas_view.py
  reportes_view.py reportes_pdf.py    pantalla de reportes y generacion del PDF
tools/seed.py                        CLI para agregar usuarios y clientes
tests/                                pruebas con pytest
docs/
  proceso-elaboracion.md             bitacora del desarrollo, por etapas
  base-de-datos.md                   diagrama, diccionario de datos, SQL de ejemplo
  manual-usuario.md                  guia de uso paso a paso
  distribucion.md                    como se distribuye la aplicacion (.exe)
  ejemplos/                          PDF de ejemplo de un reporte y un informe
build.ps1                            genera el .exe y el .zip con PyInstaller
```

## Documentación
- [`docs/proceso-elaboracion.md`](docs/proceso-elaboracion.md) — cómo se
  construyó el proyecto, etapa por etapa.
- [`docs/base-de-datos.md`](docs/base-de-datos.md) — diagrama
  entidad-relación, diccionario de datos y consultas SQL de ejemplo.
- [`docs/manual-usuario.md`](docs/manual-usuario.md) — guía de uso de la
  aplicación.
- [`docs/distribucion.md`](docs/distribucion.md) — cómo se distribuye la
  aplicación como `.exe` en Windows.

## Desarrollo
- Tests: `pytest`
- Lint: `ruff check .`
- Ejecutable y `.zip` para enviar: `powershell -ExecutionPolicy Bypass -File build.ps1`
