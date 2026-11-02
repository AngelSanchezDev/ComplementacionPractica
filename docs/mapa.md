# Mapa y capas

La pantalla **Mapa** muestra OpenStreetMap, **encerrado en Perú**, y permite superponer
capas que vienen de un archivo KMZ/KML o de un mapa de Google My Maps.

## El límite a Perú

- El mapa no deja arrastrar ni alejarse fuera de Perú (`maxBounds` de Leaflet) y
  **no pide tiles** fuera de ese rectángulo, lo que además reduce la carga sobre los
  servidores de OpenStreetMap.
- El rectángulo vive en un solo lugar, `PERU_BBOX` en `validator_app/models/capas_mapa.py`
  `(0.2, -81.5, -18.5, -68.5)` = (latitud norte, longitud oeste, latitud sur, longitud este),
  con un pequeño margen sobre la frontera. De ahí lo toma el mapa y también la búsqueda de
  direcciones.
- Se comprobó con tráfico real: tras arrastrar el mapa en todas direcciones y alejarlo al
  máximo se pidieron 200 tiles distintos y ninguno quedó fuera de Perú.

## Cargar capas

Panel **Capas**, arriba a la derecha:

| Botón | Qué hace |
|---|---|
| **Abrir KMZ/KML** | Abre el diálogo de Windows para elegir un archivo `.kmz` o `.kml`. |
| **Desde My Maps** | Pide el enlace de un mapa de Google My Maps, lo descarga y lo importa. |

Cada **carpeta** (Folder) del archivo se convierte en una capa. Se admiten puntos, líneas y
polígonos (con huecos), con los colores y grosores del archivo. Las capas **se guardan en la
base** (`capas_mapa`), así que siguen ahí al cerrar y volver a abrir la aplicación.

Cada capa tiene un interruptor de visibilidad, un control de **opacidad**, un botón para
**ir a la capa** y otro para quitarla. Si importas otra vez el mismo archivo o el mismo mapa,
sus capas se **reemplazan** en lugar de duplicarse.

Para probar sin datos propios hay un archivo de demostración:
`docs/ejemplos/lima-demo.kmz` (zonas inventadas sobre Lima; se regenera con
`python tools/crear_kmz_demo.py`).

### Cómo usar un mapa de My Maps

1. En My Maps, abre el mapa y pulsa **Compartir**.
2. Elige **«Cualquier persona con el enlace»** como acceso de lectura.
3. Copia la dirección que aparece en la barra del navegador, por ejemplo
   `https://www.google.com/maps/d/viewer?mid=…`, y pégala en **Desde My Maps**.

Se aceptan los enlaces de visualización (`viewer`), de edición (`edit`) y de descarga
(`kml?mid=…`). Si el mapa es privado, Google responde con un error y la aplicación lo explica
con ese mismo mensaje.

## Consultar un punto

Un clic en el mapa coloca un alfiler y abre una ventana con:

- las **coordenadas** del punto (con botón para copiarlas);
- las **capas y polígonos que contienen el punto** (solo de las capas visibles), con su
  descripción; un punto dentro del hueco de un polígono no cuenta como dentro;
- el botón **Validar esta ubicación**, que abre *Validar* con las coordenadas ya escritas.

Desde *Validar*, el botón **Ver en el mapa** hace el camino inverso.

## Buscar una dirección

El cuadro de búsqueda usa **Nominatim** (el buscador de OpenStreetMap), limitado a Perú,
con un máximo de 5 resultados. Se busca al pulsar Enter, nunca mientras se escribe, y con
al menos un segundo entre consultas, como pide la política de uso de OpenStreetMap. El texto
buscado sale hacia `nominatim.openstreetmap.org`.

## Seguridad

Un KMZ/KML descargado de internet es una entrada no confiable, así que:

- el XML se lee con `defusedxml` y se **rechazan** `DOCTYPE` y `ENTITY` (sin entidades no hay
  ataques de expansión ni de entidades externas);
- el tamaño máximo es de 25 MB, también una vez descomprimido el KMZ;
- los nombres y descripciones se muestran **solo como texto**, nunca como HTML;
- los iconos de imagen del archivo se ignoran: la aplicación nunca descarga imágenes de
  direcciones que traiga un KML;
- el enlace de My Maps solo sirve para extraer el identificador `mid`: la aplicación pide
  siempre la dirección canónica de Google, **solo por https y solo a hosts de Google**, también
  en las redirecciones;
- la ventana tiene una política de contenido (CSP) que solo permite cargar imágenes de sí
  misma y de los tiles de OpenStreetMap, y los enlaces externos se abren en el navegador del
  sistema, nunca dentro de la aplicación.

## Datos de terceros

Las capas reales de una empresa no se incluyen en este repositorio ni se descargan por
defecto: cada persona carga **su** archivo o **su** enlace al usarlo.
