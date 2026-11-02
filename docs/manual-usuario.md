# Manual de usuario

La aplicación tiene una **barra lateral** con las secciones (Validar, Mapa, Dashboard,
Clientes, Historial, Consultas SQL y Reportes), y abajo tu usuario, el botón de **tema
claro/oscuro** y **Cerrar sesión**. El tema que elijas se recuerda la próxima vez que
abras la aplicación. En ventanas angostas la barra lateral se reduce a iconos.

## 1. Iniciar sesión

Al abrir la aplicación aparece la pantalla de acceso con **Usuario** y **Contraseña**.

- Usuario de prueba: `admin` / `admin123`.
- El botón con forma de ojo, dentro del campo de contraseña, la muestra u oculta.
- Si los datos son incorrectos aparece en rojo *"Usuario o contraseña
  incorrectos."*; la contraseña escrita se borra y hay que intentar de nuevo.

## 2. Validar un cliente

Es la pantalla que aparece al entrar (opción **Validar**).

1. Escribe las **coordenadas** como `latitud, longitud`, por ejemplo
   `-11.956037, -77.040653`. Si el formato no es válido (falta la coma, no son
   números, o están fuera de rango), aparece el motivo debajo del formulario.
2. Escribe el **DNI** (8 dígitos). El campo solo acepta números y no deja
   escribir más de 8 caracteres.
3. Presiona **Validar** (o Enter).

**Resultado con cobertura y DNI registrado:** la tarjeta de resultado muestra
"Cobertura: SI", el score en grande con el color de su riesgo, una **escala de 0 a
1000** dividida en los cinco rangos con un marcador en el score del cliente, el nivel de
riesgo con su calificación (por ejemplo "Riesgo Medio · Bueno") y el nombre del cliente.
Junto al DNI hay un botón para **copiarlo**, y el botón **Ver en el mapa** abre la sección
Mapa centrada en esas coordenadas.

**Resultado con un DNI no registrado:** la tarjeta muestra "DNI no registrado" y un botón
**Registrar cliente** que abre el formulario de creación con ese DNI ya escrito.

Cada validación (tenga o no cobertura, exista o no el DNI) queda guardada en el
**Historial**.

## 3. Mapa

Mapa de OpenStreetMap limitado a Perú, con capas propias. Está explicado con detalle en
[`mapa.md`](mapa.md); lo esencial:

- **Capas:** el panel de la derecha permite **abrir un archivo KMZ/KML** o **descargar un
  mapa de Google My Maps** pegando su enlace (el mapa debe estar compartido para «cualquier
  persona con el enlace»). Cada capa se puede mostrar u ocultar, atenuar con el control de
  opacidad, centrar con el botón de la mira y quitar. Las capas se guardan: siguen ahí la
  próxima vez que abras la aplicación.
- **Hacer clic en el mapa** coloca un alfiler y muestra las coordenadas, en qué polígonos de
  las capas visibles cae el punto, y el botón **Validar esta ubicación**, que abre *Validar*
  con las coordenadas ya escritas.
- **Buscar una dirección:** el cuadro de arriba a la izquierda busca en Perú al pulsar
  Enter (máximo 5 resultados); al elegir uno, el mapa se acerca y abre esa ubicación.
- Para probar hay un archivo de ejemplo: `docs/ejemplos/lima-demo.kmz`.

## 4. Dashboard

Muestra cuántos clientes hay en total, el nivel de riesgo predominante, una **franja** con
la proporción de cada nivel y una tarjeta por nivel con su conteo y su porcentaje. **Haz
clic en la franja o en una tarjeta** para ir al explorador de Clientes, ya filtrado por ese
nivel de riesgo.

## 5. Explorador de clientes (CRUD)

Opción **Clientes**.

- **Buscar:** escribe un número para buscar por DNI (coincidencia desde el inicio) o un
  texto para buscar por nombre. La búsqueda se actualiza sola mientras escribes.
- **Filtrar por riesgo:** los botones junto al buscador limitan la lista a un solo nivel
  ("Todos" lo quita). Se combina con la búsqueda por texto. Al llegar desde el Dashboard, el
  filtro ya viene puesto.
- **Paginación:** la tabla muestra 50 clientes a la vez; los botones "Anterior" y
  "Siguiente" cambian de página y el contador ("Mostrando 1–50 de 1 000") indica dónde estás.
- **Copiar DNI**, **Editar** y **Eliminar** son los tres iconos al final de cada fila. El DNI
  no se puede cambiar al editar. Eliminar pide confirmación y no se puede deshacer.
- **Nuevo cliente:** abre el formulario en blanco.

### Formulario de cliente

- **DNI:** 8 dígitos numéricos. Mientras escribes, si ya existe un cliente con ese DNI
  aparece de inmediato *"El DNI ya está registrado."*; si está libre, *"DNI disponible."*
- **Nombre completo:** solo letras y espacios, mínimo 3 caracteres.
- **Score:** un número entre 0 y 1000. Mientras escribes, debajo aparece en vivo a qué nivel
  de riesgo corresponde (por ejemplo "Bajo · Muy Bueno"), con el mismo color que se ve en la
  tabla y en el resultado de validación.
- Cualquier error de validación aparece en rojo en el propio formulario.

## 6. Historial

Muestra, de la más reciente a la más antigua, cada validación hecha por el usuario que tiene
la sesión abierta: fecha, DNI consultado, cobertura, score (si el DNI estaba registrado) y su
riesgo.

## 7. Consultas SQL

Pensada para explicar cómo está armada la base de datos: una lista de 5 consultas ya
escritas, cada una usando un tipo distinto de `JOIN` (INNER, LEFT, antijoin, múltiple sobre 3
tablas, y con agregación). Al elegir una se ve su tipo de JOIN, una explicación breve, el SQL
con las palabras clave resaltadas y, al presionar **Ejecutar consulta**, el resultado en una
tabla. El detalle de cada consulta está en [`base-de-datos.md`](base-de-datos.md).

## 8. Reportes e informes

Genera un documento **PDF** a elección del usuario. La diferencia entre ambos: el *reporte*
presenta datos directos (tablas), mientras que el *informe* añade un gráfico y conclusiones
calculadas a partir de los datos.

1. Elige el **documento** entre las tres tarjetas:
   - **Reporte de clientes por riesgo:** lista de clientes con su score y nivel de riesgo.
     Opcionalmente se filtra por un nivel de riesgo.
   - **Reporte de validaciones:** las validaciones del usuario con sesión abierta entre dos
     fechas (ambas inclusive; por defecto, los últimos 30 días).
   - **Informe ejecutivo de cartera:** introducción, tabla y gráfico por nivel de riesgo,
     conclusiones con una recomendación y un anexo con los rangos de riesgo.
2. Ajusta los filtros que aparecen (cambian según el documento).
3. Presiona **Generar PDF**, elige dónde guardarlo y el archivo se abre para revisarlo o
   imprimirlo.

Si no hay datos para los filtros elegidos aparece un mensaje en rojo y no se crea el archivo.
Si el PDF ya está abierto en otro programa, hay que cerrarlo antes de volver a guardarlo con
el mismo nombre. Ejemplos de salida en [`docs/ejemplos/`](ejemplos/).
