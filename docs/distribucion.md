# Distribución de la aplicación

## Plataforma elegida

**Windows de 64 bits (escritorio).** La aplicación está hecha en Python con
CustomTkinter, y se distribuye como **un solo archivo `.exe`** que no necesita
instalar Python ni ninguna librería: todo va dentro del ejecutable.

En la terminología del curso (.NET), esto equivale a una **publicación
independiente** (`dotnet publish -r win-x64 --self-contained true`): el
ejecutable lleva consigo su propio entorno de ejecución (aquí, el intérprete de
Python y las librerías), por lo que la PC que lo recibe no necesita nada
preinstalado. La alternativa, la publicación *dependiente de la plataforma*,
exigiría instalar Python en cada PC y se descartó por ser más difícil de
entregar a un usuario común.

**Dependencias nativas:** CustomTkinter usa Tkinter y la API de Windows, y el
`.exe` se compila para `win-x64`. Por eso **solo corre en Windows**; para Linux o
macOS habría que compilar un ejecutable distinto en cada sistema.

## Cómo se genera el ejecutable

Se usa **PyInstaller** en modo `--onefile --windowed` (sin ventana de consola):

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

El script produce dos archivos en `dist\`:

| Archivo | Tamaño aprox. | Para qué sirve |
|---|---|---|
| `JSConnect-Win-Coverage.exe` | 40 MB | el ejecutable |
| `JSConnect-Win-Coverage.zip` | 40 MB | **lo que se envía** (contiene el `.exe`) |

## Cómo se entrega

Se envía el **`.zip`** por WhatsApp, correo o memoria USB. En WhatsApp debe
mandarse **como documento** (clip → Documento), no como foto ni video. El límite
de WhatsApp para documentos es de 2 GB, muy por encima de los 40 MB del archivo.

Se envía comprimido porque muchos servicios de mensajería y correo bloquean o
alteran los archivos `.exe` sueltos.

## Pasos para quien lo recibe

1. Descargar el `.zip`.
2. **Extraerlo en una carpeta propia** (clic derecho → *Extraer todo*), por
   ejemplo `Documentos\JSConnect`. **No abrir el `.exe` desde dentro del ZIP**: Windows
   lo ejecutaría desde una carpeta temporal y los datos se perderían.
3. Elegir una carpeta donde se pueda escribir (Documentos o Escritorio; evitar
   `C:\Program Files`).
4. Abrir `JSConnect-Win-Coverage.exe`.
5. Iniciar sesión con `admin` / `admin123`.

### Qué pasa la primera vez

Al abrirse por primera vez, la aplicación **crea sola** la carpeta `datos\` junto al
`.exe`, con la base SQLite `jsconnect.db` y datos de ejemplo (el usuario `admin`
y 1 000 clientes). Desde entonces el historial y los clientes **se conservan al cerrar
y volver a abrir** la aplicación. Para llevar los datos a otra PC basta copiar la
carpeta `datos\`. Para empezar de cero, se borra esa carpeta.

### Advertencias que pueden aparecer

- **Windows SmartScreen** ("Windows protegió su PC"): el ejecutable no está firmado
  digitalmente, algo que requiere un certificado de pago. Se continúa con
  **Más información → Ejecutar de todas formas**.
- **Antivirus:** los ejecutables creados con PyInstaller a veces generan falsos
  positivos. Si ocurre, se puede agregar una excepción para el archivo.

## Verificación realizada

- Se extrajo el `.zip` en una carpeta limpia y se abrió el `.exe`: se creó
  `datos\jsconnect.db` (unos 124 KB) y un segundo arranque reutilizó el mismo
  archivo, sin recrearlo.
- Un ejecutable de prueba, compilado con las mismas opciones, generó el reporte y el
  informe en PDF desde dentro del binario empaquetado, sin errores.
- No se probó el envío real por WhatsApp ni el aviso de SmartScreen en otra PC.
