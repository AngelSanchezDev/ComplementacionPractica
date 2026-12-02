# ruff: noqa: E501, RUF001
"""Genera la guía Word y el HTML de diagramas de JSConnect Win Coverage.

Usa los PNG/SVG de docs/uml (PlantUML) y las capturas de docs/capturas.
Uso:  python docs/generar_guia.py [--pruebas N]
Después se recomienda abrir el .docx en Word y actualizar el índice (clic derecho > Actualizar campo).
"""

from __future__ import annotations

import argparse
import html
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"
UML_PNG = DOCS / "uml" / "png"
CAPTURAS = DOCS / "capturas"
SALIDA = DOCS / "guia-tecnica-y-exposicion.docx"
HTML_SALIDA = DOCS / "diagramas-interactivos.html"

TEAL = RGBColor(0x0D, 0x73, 0x77)
OSCURO = RGBColor(0x12, 0x34, 0x3B)
COLORES_ESTADO = {
    "Listo": RGBColor(0x1E, 0x7B, 0x4A),
    "Pendiente": RGBColor(0xC0, 0x39, 0x2B),
    "Mejora": RGBColor(0x1F, 0x5F, 0xA8),
}
ANCHO_MAX = 6.5  # pulgadas
ALTO_MAX = 8.0

# ---------------------------------------------------------------------------
# Diagramas UML: (archivo, título, explicación, elementos clave)
# ---------------------------------------------------------------------------
UML = [
    ("01_clases", "Diagrama de clases",
     "Muestra la única clase que JavaScript puede invocar (Api), los ocho controladores, el buscador de direcciones y la jerarquía de errores. Api crea un controlador por llamada y devuelve siempre un sobre {ok, data} o {ok:false, error, codigo}. Los modelos son módulos de funciones, no clases, por eso no aparecen aquí.",
     "Api, LoginController, ValidarController, ClientesController, DashboardController, HistorialController, ConsultasController, MapaController, ReportesController, Buscador, APIError y sus tres subclases."),
    ("02_objetos", "Diagrama de objetos",
     "Instantánea de una validación real con el DNI 12345678: la Api con la sesión del usuario admin, el controlador, la conexión SQLite y las filas que intervienen. El cliente, el rango y la consulta son filas proyectadas por SQL, no clases persistentes.",
     "api:Api, validador:ValidarController, conn:Connection, filas de clientes, rangos_riesgo y consultas."),
    ("03_componentes", "Diagrama de componentes",
     "Separa la interfaz web (HTML/CSS/JavaScript y Leaflet), el puente pywebview, el código Python (api, controllers, models, views), la base SQLite y los servicios externos de mapas. Los servicios externos solo se usan para el mapa base, la búsqueda de direcciones y My Maps.",
     "Interfaz web, pywebview, api.py, controllers, models, reportes PDF, SQLite, OpenStreetMap, Nominatim, Google My Maps."),
    ("04_despliegue", "Diagrama de despliegue",
     "Representa el equipo Windows del usuario final: el EXE de PyInstaller (con intérprete, bibliotecas y la carpeta web), el runtime de WebView2 instalado en el sistema y la carpeta datos/ junto al EXE con la base, el log y el perfil del navegador embebido. WebView2 no viaja dentro del EXE.",
     "PC Windows, JSConnect-Win-Coverage.exe, WebView2, datos/ (jsconnect.db, app.log, webview/), Internet."),
    ("05_paquetes", "Diagrama de paquetes",
     "Organización del código y sus dependencias: la vista web usa la Api; la Api usa controladores; los controladores usan modelos y las vistas PDF. tools y tests dependen del código de la aplicación; build.ps1 empaqueta la carpeta web.",
     "validator_app (web, api, controllers, models, views, ventana), tools, tests, build.ps1."),
    ("06_estructura_compuesta", "Diagrama de estructura compuesta",
     "Vista interna de la clase Api: el puerto de entrada que recibe las llamadas de JavaScript, el método _ejecutar (sesión, candado y sobre de respuesta), el estado de sesión, el candado RLock, los controladores creados por llamada y el único Buscador compartido.",
     "Puertos js_api, sqlite y dialogos/red; partes _ejecutar, _usuario, _candado, Controladores y Buscador."),
    ("07_perfil", "Diagrama de perfil",
     "Define estereotipos propios que nombran las capas del sistema: «vista», «puente», «controlador» y «modelo». Es un perfil didáctico para explicar la arquitectura; no existe como perfil UML formal dentro del código.",
     "Estereotipos vista, puente, controlador, modelo; metaclases Class y Component."),
    ("08_casos_uso", "Diagrama de casos de uso",
     "Un solo actor humano, el Operador, y tres sistemas externos. Casi todos los casos requieren iniciar sesión. Importar capas, importar desde My Maps y buscar una dirección extienden la consulta del mapa, cuyo mapa base proviene de OpenStreetMap.",
     "Operador; casos de validar, clientes, dashboard, historial, consultas SQL, reportes, mapa, tema; actores OSM, Nominatim y My Maps."),
    ("09_secuencia", "Diagrama de secuencia",
     "Orden temporal de los mensajes de una validación: desde la pantalla hasta SQLite y de regreso. Muestra la rama de error (datos inválidos) y la rama normal (cobertura simulada, búsqueda del cliente con su rango e inserción en el historial).",
     "Operador, validar.js, api.js, Api, ValidarController, validaciones, models.consultas, SQLite."),
    ("10_actividades", "Diagrama de actividades",
     "Flujo de la validación con calles por responsable (operador, interfaz, API/controlador, modelo/SQLite) y las decisiones: sesión activa, datos válidos y DNI registrado.",
     "Decisiones: ¿Hay sesión?, ¿Datos válidos?, ¿DNI registrado?; acciones de cada capa."),
    ("11_estados", "Diagrama de máquina de estados",
     "Estados de la sesión (sin sesión, autenticando, sesión activa) y, dentro de la sesión activa, la navegación entre las ocho pantallas mediante rutas hash.",
     "Sin sesión, Autenticando, Sesión activa; subestados Validar, Mapa, Dashboard, Clientes, Historial, Consultas SQL, Reportes."),
    ("12_comunicacion", "Diagrama de comunicación",
     "Los mismos colaboradores de la secuencia, pero organizados por sus enlaces; el orden se expresa con mensajes numerados (1, 1.1, 1.1.1, 1.1.2…) y la respuesta final con el número 2.",
     "validar.js, Api, ValidarController, validaciones, models.consultas, SQLite."),
    ("13_resumen_interaccion", "Diagrama de resumen de interacción",
     "Visión de alto nivel de una sesión de uso: inicio de sesión, validación y, en paralelo y en cualquier orden, mapa, clientes y consultas; reporte opcional y cierre de sesión. Cada nodo «ref» remite a un diagrama detallado.",
     "Nodos ref sd, decisión de credenciales, bifurcación paralela, reporte opcional."),
    ("14_tiempos", "Diagrama de tiempos",
     "Evolución de estado de la vista, el puente, el controlador y SQLite durante una llamada validar(). El eje es lógico: el proyecto no mide ni garantiza latencias.",
     "Líneas de vida Vista JS, Puente/Api, Controlador y SQLite (SELECT e INSERT)."),
]

EXTRA = [
    ("00_arquitectura", "Arquitectura por capas",
     "Vista web, puente Api, controladores, modelos y SQLite. ventana.py abre la vista dentro de WebView2 y JavaScript conversa con Python por window.pywebview.api."),
    ("15_er", "Modelo entidad-relación",
     "Cinco tablas. usuarios se relaciona con consultas mediante una clave foránea; clientes y consultas se clasifican con rangos_riesgo por un JOIN de intervalo (score BETWEEN score_min AND score_max), no por clave foránea."),
    ("16_inicio", "Inicio de la aplicación",
     "Del main.py a la pantalla de login: registro de eventos, comprobación de WebView2, base de datos, ventana pywebview y consulta de sesión."),
    ("17_mapa", "Importación de capas del mapa",
     "Del archivo KMZ/KML o enlace de My Maps a la capa dibujada: validaciones, parser seguro, GeoJSON y SQLite."),
    ("18_build", "Construcción y distribución del EXE",
     "build.ps1 ejecuta PyInstaller con la carpeta web incluida y tkinter excluido, y comprime el resultado en un ZIP."),
]

CAPTURAS_DATOS = {
    "01_login": "Pantalla de inicio de sesión",
    "02_validar_registrado": "Validar: cliente registrado (DNI 12345678, score 720, riesgo Medio)",
    "03_validar_no_registrado": "Validar: DNI no registrado (cobertura sí, sin score)",
    "04_mapa": "Mapa del Perú con las tres capas de la demostración (lima-demo.kmz)",
    "05_dashboard": "Dashboard: clientes por nivel de riesgo",
    "06_clientes": "Clientes: búsqueda, filtros, paginación y CRUD",
    "07_historial": "Historial de validaciones del usuario",
    "08_consultas": "Consultas SQL: LEFT JOIN con su resultado real",
    "09_reportes": "Reportes e informes en PDF",
    "10_tema_oscuro": "Tema oscuro (dashboard)",
}


# ---------------------------------------------------------------------------
# Utilidades de documento
# ---------------------------------------------------------------------------
class Guia:
    def __init__(self) -> None:
        self.doc = Document()
        self.fig = 0
        self.tab = 0
        self._tras_seccion = False
        self._estilos()

    # -- secciones ---------------------------------------------------------
    def _cambiar_seccion(self, apaisada: bool) -> None:
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        if apaisada:
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width, sec.page_height = Inches(11.69), Inches(8.27)
        else:
            sec.orientation = WD_ORIENT.PORTRAIT
            sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
        sec.left_margin = sec.right_margin = Inches(0.9)
        sec.top_margin, sec.bottom_margin = Inches(0.9), Inches(0.8)
        self._tras_seccion = not apaisada

    @contextmanager
    def paisaje(self) -> Iterator[None]:
        """Páginas horizontales para diagramas anchos; al salir vuelve a vertical."""
        self._cambiar_seccion(True)
        try:
            yield
        finally:
            self._cambiar_seccion(False)

    # -- estilos ----------------------------------------------------------
    def _estilos(self) -> None:
        d = self.doc
        sec = d.sections[0]
        sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)  # A4
        sec.left_margin = sec.right_margin = Inches(0.9)
        sec.top_margin, sec.bottom_margin = Inches(0.9), Inches(0.8)
        for nombre, tam, color, antes, despues in [
            ("Normal", 10.5, None, 0, 6),
            ("Heading 1", 18, TEAL, 18, 8),
            ("Heading 2", 13.5, OSCURO, 12, 4),
            ("Heading 3", 11.5, TEAL, 8, 3),
            ("Caption", 9, RGBColor(0x55, 0x65, 0x6A), 2, 10),
            ("Title", 26, OSCURO, 0, 6),
        ]:
            st = d.styles[nombre]
            st.font.name = "Arial"
            st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
            st.element.rPr.rFonts.set(qn("w:ascii"), "Arial")
            st.element.rPr.rFonts.set(qn("w:hAnsi"), "Arial")
            st.font.size = Pt(tam)
            if color is not None:
                st.font.color.rgb = color
            st.paragraph_format.space_before = Pt(antes)
            st.paragraph_format.space_after = Pt(despues)
        d.styles["Normal"].paragraph_format.line_spacing = 1.12
        for nombre in ("Heading 1", "Heading 2", "Heading 3"):
            d.styles[nombre].font.bold = True
            d.styles[nombre].paragraph_format.keep_with_next = True
        d.styles["Caption"].font.italic = True
        d.styles["Caption"].font.bold = False
        d.styles["Caption"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # -- texto -------------------------------------------------------------
    def h1(self, texto: str, salto: bool = True) -> None:
        # Tras un cambio de sección ya se empezó una página nueva: no agregar otra.
        if salto and not self._tras_seccion:
            self.doc.add_page_break()
        self._tras_seccion = False
        self.doc.add_heading(texto, 1)

    def h2(self, texto: str) -> None:
        self.doc.add_heading(texto, 2)

    def h3(self, texto: str) -> None:
        self.doc.add_heading(texto, 3)

    def p(self, texto: str, negrita_inicio: str | None = None, cursiva: bool = False):
        par = self.doc.add_paragraph()
        if negrita_inicio:
            par.add_run(negrita_inicio).bold = True
        r = par.add_run(texto)
        r.italic = cursiva
        return par

    def lista(self, items: list[str], numerada: bool = False) -> None:
        for n, it in enumerate(items, 1):
            if numerada:
                # Numeración propia: el estilo «List Number» continúa entre listas distintas.
                par = self.doc.add_paragraph()
                par.paragraph_format.left_indent = Inches(0.3)
                par.paragraph_format.first_line_indent = Inches(-0.25)
                par.add_run(f"{n}.  ").bold = True
            else:
                par = self.doc.add_paragraph(style="List Bullet")
            if "::" in it:
                a, b = it.split("::", 1)
                par.add_run(a.strip() + ":").bold = True
                par.add_run(" " + b.strip())
            else:
                par.add_run(it)
            par.paragraph_format.space_after = Pt(2)

    def codigo(self, texto: str) -> None:
        par = self.doc.add_paragraph()
        par.paragraph_format.left_indent = Inches(0.2)
        par.paragraph_format.space_after = Pt(6)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:fill"), "EEF3F3")
        par._p.get_or_add_pPr().append(shd)
        for i, linea in enumerate(texto.split("\n")):
            r = par.add_run(linea)
            r.font.name = "Consolas"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
            r.font.size = Pt(9)
            if i < len(texto.split("\n")) - 1:
                r.add_break()

    def nota(self, texto: str) -> None:
        par = self.doc.add_paragraph()
        par.paragraph_format.left_indent = Inches(0.15)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:fill"), "FFF8E1")
        par._p.get_or_add_pPr().append(shd)
        par.add_run("Nota: ").bold = True
        par.add_run(texto)

    # -- figuras y tablas --------------------------------------------------
    def figura(self, ruta: Path, leyenda: str, ancho: float = ANCHO_MAX,
               apaisada: bool = False) -> None:
        with Image.open(ruta) as im:
            w, h = im.size
        ancho_tope, alto_tope = (9.5, 4.6) if apaisada else (ANCHO_MAX, ALTO_MAX)
        ancho_final = min(ancho if not apaisada else ancho_tope, alto_tope * w / h, ancho_tope)
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.paragraph_format.space_after = Pt(2)
        par.add_run().add_picture(str(ruta), width=Inches(ancho_final))
        self.fig += 1
        self.doc.add_paragraph(f"Figura {self.fig}. {leyenda}", style="Caption")

    def tabla(self, cabecera: list[str], filas: list[list[str]], anchos: list[float],
              leyenda: str | None = None, tam: float = 9) -> None:
        if leyenda:
            self.tab += 1
            par = self.doc.add_paragraph(f"Tabla {self.tab}. {leyenda}", style="Caption")
            par.paragraph_format.keep_with_next = True
            par.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            par.paragraph_format.space_after = Pt(3)
        t = self.doc.add_table(rows=1, cols=len(cabecera))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        self._fila(t.rows[0], cabecera, anchos, tam, cab=True)
        trpr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        trpr.append(th)
        for i, fila in enumerate(filas):
            self._fila(t.add_row(), fila, anchos, tam, par_gris=(i % 2 == 1))
        self.doc.add_paragraph().paragraph_format.space_after = Pt(4)

    @staticmethod
    def _fila(fila, valores, anchos, tam, cab=False, par_gris=False) -> None:
        cant = OxmlElement("w:cantSplit")
        fila._tr.get_or_add_trPr().append(cant)
        for celda, valor, ancho in zip(fila.cells, valores, anchos, strict=True):
            celda.width = Inches(ancho)
            celda.text = ""
            par = celda.paragraphs[0]
            par.paragraph_format.space_after = Pt(1)
            par.paragraph_format.space_before = Pt(1)
            r = par.add_run(valor)
            r.font.size = Pt(tam)
            if not cab and valor in COLORES_ESTADO:
                r.bold = True
                r.font.color.rgb = COLORES_ESTADO[valor]
            tc_pr = celda._tc.get_or_add_tcPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            if cab:
                r.bold = True
                r.font.color.rgb = RGBColor(255, 255, 255)
                shd.set(qn("w:fill"), "0D7377")
            elif par_gris:
                shd.set(qn("w:fill"), "F2F7F6")
            else:
                shd.set(qn("w:fill"), "FFFFFF")
            tc_pr.append(shd)

    # -- campos ---------------------------------------------------------------
    def _campo(self, par, instruccion: str, texto_previo: str = "") -> None:
        for tipo in ("begin", None, "separate", "texto", "end"):
            r = par.add_run()
            if tipo is None:
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = instruccion
                r._r.append(it)
            elif tipo == "texto":
                r.text = texto_previo
            else:
                fc = OxmlElement("w:fldChar")
                fc.set(qn("w:fldCharType"), tipo)
                r._r.append(fc)

    def indice(self) -> None:
        par = self.doc.add_paragraph()
        self._campo(par, 'TOC \\o "1-2" \\h \\z \\u',
                    "Haz clic derecho aquí y elige «Actualizar campo» para generar el índice.")

    def pie(self) -> None:
        # Solo la primera sección tiene el pie definido (y la portada sin pie); las secciones
        # siguientes (páginas apaisadas) heredan el pie de la anterior.
        sec = self.doc.sections[0]
        sec.different_first_page_header_footer = True
        par = sec.footer.paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.add_run("JSConnect Win Coverage  ·  SENATI  ·  Página ")
        self._campo(par, "PAGE", "1")
        for run in par.runs:
            run.font.size = Pt(8.5)
            run.font.color.rgb = RGBColor(0x55, 0x65, 0x6A)


# ---------------------------------------------------------------------------
# Contenido
# ---------------------------------------------------------------------------
def portada(g: Guia) -> None:
    d = g.doc
    for _ in range(4):
        d.add_paragraph()
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("SENATI")
    r.bold = True
    r.font.size = Pt(20)
    r.font.color.rgb = TEAL
    p = d.add_paragraph("Complementación práctica · Proyecto final de fin de ciclo")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for _ in range(3):
        d.add_paragraph()
    t = d.add_paragraph(style="Title")
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t.add_run("JSConnect Win Coverage")
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Validación de cobertura y score de clientes con mapa del Perú")
    r.font.size = Pt(14)
    r.font.color.rgb = OSCURO
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Documentación técnica, diagramas UML y guía de exposición")
    r.italic = True
    for _ in range(4):
        d.add_paragraph()
    g.tabla(["Dato", "Detalle"], [
        ["Integrante(s)", "(completar)"],
        ["Instructor", "(completar)"],
        ["Programa / carrera", "(completar)"],
        ["Fecha de entrega", "(completar)"],
    ], [1.9, 4.4], tam=10.5)


def introduccion(g: Guia) -> None:
    g.h1("1. Introducción")
    g.h2("1.1 Contexto y problema")
    g.p("Un proveedor de internet necesita decidir rápidamente si puede ofrecer servicio en una ubicación y evaluar el riesgo crediticio de la persona que lo solicita. Hacerlo manualmente, con hojas de cálculo y mapas separados, es lento y propenso a errores.")
    g.p("JSConnect Win Coverage es una aplicación de escritorio para Windows que reúne en un solo lugar la validación de cobertura por coordenadas, la consulta del score crediticio por DNI, la gestión de clientes, un mapa del Perú con capas geográficas y la generación de reportes en PDF.")
    g.h2("1.2 Objetivos")
    g.p("Desarrollar una aplicación de escritorio para Windows que valide la cobertura de servicio y el riesgo crediticio de clientes, con base de datos local, mapa del Perú y reportes, y que pueda distribuirse como un único ejecutable.", "Objetivo general. ")
    g.p("", "Objetivos específicos:")
    g.lista([
        "Implementar inicio de sesión con contraseñas protegidas mediante PBKDF2.",
        "Validar coordenadas y DNI, clasificar el score en cinco niveles de riesgo y registrar cada consulta en un historial.",
        "Gestionar clientes (crear, consultar, actualizar y eliminar) con búsqueda, filtros y paginación.",
        "Mostrar un mapa de OpenStreetMap limitado a Perú con capas importadas desde KMZ/KML o Google My Maps.",
        "Generar tres documentos PDF: reporte de clientes por riesgo, reporte de validaciones e informe ejecutivo con gráfico.",
        "Aplicar el patrón MVC, probar la lógica con pytest y empaquetar la aplicación con PyInstaller.",
    ])
    g.h2("1.3 Alcance")
    g.p("La aplicación funciona en Windows 10/11 con Edge WebView2, almacena sus datos en SQLite junto al ejecutable y no requiere servidor. La cobertura es una simulación didáctica (siempre responde «SI»): el proyecto no se conecta a ningún proveedor real de cobertura. Las funciones de mapa base, My Maps y búsqueda de direcciones requieren Internet.")


def requisitos(g: Guia) -> None:
    g.h1("2. Requisitos")
    g.tabla(["Código", "Requisito funcional", "Pantalla / módulo"], [
        ["RF01", "Iniciar y cerrar sesión con usuario y contraseña.", "Login · login_controller"],
        ["RF02", "Validar coordenadas (latitud, longitud) y DNI de 8 dígitos; mostrar cobertura, nombre, score y nivel.", "Validar · validar_controller"],
        ["RF03", "Registrar cada validación en un historial por usuario.", "Historial · consultas.py"],
        ["RF04", "Crear, consultar, editar y eliminar clientes con DNI único, nombre y score 0–1000.", "Clientes · clientes_controller"],
        ["RF05", "Buscar clientes por texto y filtrar por nivel de riesgo, con paginación.", "Clientes"],
        ["RF06", "Mostrar la distribución de clientes por nivel de riesgo.", "Dashboard"],
        ["RF07", "Ejecutar un catálogo de cinco consultas con distintos JOIN y mostrar su SQL.", "Consultas SQL"],
        ["RF08", "Importar capas KMZ/KML o de My Maps, mostrarlas y detectar en qué polígonos cae un punto.", "Mapa · mapa_controller"],
        ["RF09", "Buscar direcciones en Perú.", "Mapa · geocodificacion.py"],
        ["RF10", "Generar PDF: reporte de clientes, reporte de validaciones e informe ejecutivo.", "Reportes · reportes_pdf"],
        ["RF11", "Alternar tema claro y oscuro.", "Barra lateral"],
    ], [0.6, 3.8, 1.9], "Requisitos funcionales")
    g.tabla(["Código", "Requisito no funcional", "Cómo se cumple"], [
        ["RNF01", "Funcionar en Windows 10/11 sin instalar Python.", "EXE de PyInstaller; requiere WebView2."],
        ["RNF02", "Almacenamiento local, sin servidor.", "SQLite en datos/jsconnect.db."],
        ["RNF03", "Contraseñas no guardadas en claro.", "PBKDF2-SHA256, 100 000 iteraciones y sal aleatoria."],
        ["RNF04", "Mantenibilidad.", "Patrón MVC, controladores por pantalla y 229 pruebas automáticas."],
        ["RNF05", "Seguridad al leer archivos externos.", "defusedxml, límite de 25 MB y lista de hosts permitidos para My Maps."],
        ["RNF06", "Usabilidad.", "Navegación lateral, validación inmediata, tema claro/oscuro."],
        ["RNF07", "Funcionar sin Internet salvo el mapa.", "Leaflet, fuentes e imágenes incluidos en local."],
    ], [0.6, 2.6, 3.1], "Requisitos no funcionales")


def tecnologias(g: Guia) -> None:
    g.h1("3. Tecnologías utilizadas")
    g.tabla(["Tecnología", "Uso en el proyecto"], [
        ["Python 3.12+", "Lenguaje de toda la lógica: modelos, controladores, API y ventana."],
        ["pywebview 6", "Crea la ventana nativa y expone la clase Api a JavaScript (window.pywebview.api)."],
        ["Microsoft Edge WebView2", "Motor que dibuja la interfaz HTML/CSS/JS; debe estar instalado en Windows."],
        ["HTML, CSS y JavaScript (módulos ES)", "Interfaz: una vista JavaScript por pantalla y un router por rutas hash."],
        ["Leaflet", "Biblioteca del mapa, incluida en validator_app/web/vendor (sin CDN)."],
        ["OpenStreetMap / Nominatim", "Mapa base y búsqueda de direcciones (requieren Internet)."],
        ["SQLite (sqlite3)", "Base de datos local; claves foráneas activadas; consultas parametrizadas."],
        ["defusedxml", "Lectura segura de KML/KMZ."],
        ["ReportLab y matplotlib", "PDF y gráfico del informe ejecutivo (backend Agg, sin ventana)."],
        ["pytest, ruff", "Pruebas automáticas y análisis estático."],
        ["PyInstaller", "Empaquetado en un único EXE sin consola."],
        ["PlantUML", "Diagramas UML de este documento (fuentes en docs/uml)."],
    ], [2.2, 4.1], "Tecnologías y su función")
    g.h2("3.1 ¿Por qué HTML y CSS dentro de una aplicación de escritorio?")
    g.p("La interfaz no usa Tkinter ni CustomTkinter. pywebview abre una ventana nativa y WebView2 muestra la página local validator_app/web/index.html. Python implementa la lógica y SQLite guarda los datos; JavaScript solo dibuja y llama funciones Python. Por eso usar HTML/CSS y luego generar un EXE es coherente: build.ps1 incluye la carpeta web con --add-data y excluye tkinter, que no se usa.")


def arquitectura(g: Guia) -> None:
    g.h1("4. Arquitectura")
    g.p("El sistema sigue el patrón MVC con la interfaz web como Vista y un puente (la clase Api) entre JavaScript y los controladores.")
    g.figura(UML_PNG / "00_arquitectura.png", "Arquitectura por capas.", 4.2)
    g.tabla(["Capa", "Ubicación", "Responsabilidad"], [
        ["Vista", "validator_app/web (index.html, css/, js/, js/vistas/)", "Dibuja las pantallas y recoge las acciones del usuario."],
        ["Puente", "validator_app/api.py", "Comprueba la sesión, usa un candado, convierte errores en {ok, error, codigo}."],
        ["Controlador", "validator_app/controllers/", "Valida entradas (DNI, coordenadas, fechas…) y orquesta los modelos."],
        ["Modelo", "validator_app/models/", "Reglas de negocio y acceso a SQLite; database.py crea y migra el esquema."],
        ["Reportes", "validator_app/views/reportes_pdf.py", "Compone los PDF con ReportLab y matplotlib."],
        ["Arranque", "main.py, validator_app/ventana.py", "Crea la ventana, comprueba WebView2 y configura el registro (log)."],
    ], [1.0, 2.6, 2.7], "Capas del sistema")
    g.figura(UML_PNG / "03_componentes.png", "Componentes y servicios externos.", 4.9)
    g.figura(UML_PNG / "05_paquetes.png", "Paquetes del código.", 4.2)
    with g.paisaje():
        g.h2("4.1 Despliegue en el equipo del usuario")
        g.figura(UML_PNG / "04_despliegue.png", "Despliegue en el equipo del usuario.",
                 apaisada=True)
        g.p("El EXE abre WebView2 mediante pywebview y guarda sus datos en la carpeta datos/. Solo el mapa base, la búsqueda de direcciones y My Maps salen a Internet.")


def base_de_datos(g: Guia) -> None:
    g.h1("5. Base de datos")
    g.p("SQLite se crea sola en datos/jsconnect.db la primera vez que se ejecuta la aplicación (o en la ruta de la variable de entorno JSCONNECT_DB). database.conectar() activa las claves foráneas, crea las tablas, migra el esquema antiguo si lo detecta y siembra los datos de demostración. La versión de esquema es 3.")
    g.figura(UML_PNG / "15_er.png", "Modelo entidad-relación.", 5.2)
    g.h2("5.1 Diccionario de datos")
    anchos = [1.5, 1.4, 3.4]
    g.tabla(["Campo", "Tipo", "Descripción"], [
        ["id", "INTEGER PK", "Identificador."],
        ["usuario", "TEXT UNIQUE", "Nombre de usuario."],
        ["password_hash", "TEXT", "PBKDF2-SHA256 de la contraseña."],
        ["salt", "TEXT", "Sal aleatoria de 16 bytes."],
        ["nombre", "TEXT", "Nombre para mostrar."],
    ], anchos, "Tabla usuarios")
    g.tabla(["Campo", "Tipo", "Descripción"], [
        ["dni", "TEXT PK", "8 dígitos (restricción CHECK)."],
        ["nombre", "TEXT", "Nombre del cliente (no vacío)."],
        ["score", "INTEGER", "Score crediticio de 0 a 1000 (CHECK)."],
    ], anchos, "Tabla clientes (índice por nombre)")
    g.tabla(["Campo", "Tipo", "Descripción"], [
        ["id", "INTEGER PK", "Identificador."],
        ["score_min, score_max", "INTEGER", "Límites del rango (CHECK score_min ≤ score_max)."],
        ["riesgo", "TEXT UNIQUE", "Muy Alto, Alto, Medio, Bajo o Muy Bajo."],
        ["calificacion", "TEXT", "Malo, Regular, Bueno, Muy Bueno o Excelente."],
        ["color", "TEXT", "Color usado en la interfaz."],
    ], anchos, "Tabla rangos_riesgo")
    g.tabla(["Campo", "Tipo", "Descripción"], [
        ["id", "INTEGER PK", "Identificador."],
        ["usuario_id", "INTEGER FK", "Referencia a usuarios (ON DELETE SET NULL)."],
        ["dni", "TEXT", "DNI consultado (puede no existir en clientes)."],
        ["lat, lon", "REAL", "Coordenadas validadas."],
        ["cobertura", "TEXT", "Resultado de la cobertura simulada (SI)."],
        ["score", "INTEGER", "Score hallado; nulo si el DNI no está registrado."],
        ["fecha", "TEXT", "Fecha y hora local."],
    ], anchos, "Tabla consultas (historial)")
    g.tabla(["Campo", "Tipo", "Descripción"], [
        ["id", "INTEGER PK", "Identificador."],
        ["nombre, origen", "TEXT", "Nombre de la capa y archivo o enlace de origen."],
        ["geojson", "TEXT", "Geometrías convertidas desde KML."],
        ["visible", "INTEGER", "1 visible, 0 oculta (CHECK)."],
        ["creada", "TEXT", "Fecha de importación."],
    ], anchos, "Tabla capas_mapa")
    g.h2("5.2 Rangos de riesgo")
    g.tabla(["Score", "Riesgo", "Calificación"], [
        ["0 – 299", "Muy Alto", "Malo"], ["300 – 549", "Alto", "Regular"],
        ["550 – 749", "Medio", "Bueno"], ["750 – 899", "Bajo", "Muy Bueno"],
        ["900 – 1000", "Muy Bajo", "Excelente"],
    ], [1.6, 2.0, 2.7], "Rangos de riesgo (tabla rangos_riesgo)")
    g.p("El nivel no se guarda en clientes: se calcula al consultar con el JOIN c.score BETWEEN r.score_min AND r.score_max. Así, cambiar un rango en la tabla cambia la clasificación sin modificar los clientes.")
    g.h2("5.3 Catálogo de consultas con JOIN")
    g.tabla(["Consulta", "Tipo de JOIN", "Qué muestra"], [
        ["clientes_riesgo", "INNER JOIN", "Cada cliente con su nivel de riesgo."],
        ["clientes por nivel", "LEFT JOIN", "Cuántos clientes hay por nivel; los niveles vacíos aparecen con 0."],
        ["historial completo", "INNER JOIN múltiple (3 tablas)", "Consultas con nombre de cliente y de usuario."],
        ["nunca consultados", "LEFT JOIN (antijoin)", "Clientes que nunca fueron validados."],
        ["score promedio", "INNER JOIN + agregación", "Score promedio por nivel de riesgo."],
    ], [1.7, 2.1, 2.5], "Catálogo de consultas (models/consultas.py)")
    g.p("La pantalla Consultas SQL no es un editor libre: solo ejecuta las sentencias fijas del catálogo, elegidas por clave.")
    g.h2("5.4 Datos de demostración")
    g.p("Al crearse la base se siembran el usuario admin (contraseña admin123, solo para práctica), los cinco rangos, cinco clientes fijos (entre ellos el DNI 12345678) y clientes aleatorios hasta completar 1 000. La siembra ocurre una sola vez: los clientes eliminados no reaparecen al reiniciar.")


def funcionalidad(g: Guia) -> None:
    g.h1("6. Funcionamiento de la aplicación")
    g.h2("6.1 Inicio y sesión")
    g.figura(UML_PNG / "16_inicio.png", "Flujo de inicio de la aplicación.", 3.9)
    g.lista([
        "main.py llama a validator_app.ventana.main().",
        "Se configura datos/app.log (registro rotativo de 512 KB) y se comprueba en el registro de Windows que WebView2 esté instalado; si falta, se avisa y se cierra.",
        "Api() abre la base de datos (crea, migra y siembra si hace falta) y pywebview crea la ventana con index.html.",
        "app.js espera pywebviewready, consulta sesion() y muestra el login o el menú lateral.",
    ], numerada=True)
    g.figura(CAPTURAS / "01_login.png", CAPTURAS_DATOS["01_login"], 5.8)
    g.h2("6.2 Validar cobertura y score")
    g.p("El operador escribe latitud y longitud (por ejemplo «-12.0464, -77.0428») y un DNI de 8 dígitos. JavaScript da ayuda inmediata, pero el controlador repite las validaciones porque nunca se confía en el navegador. La cobertura es simulada (siempre «SI»). Si el DNI existe se muestran nombre, score, nivel y calificación sobre una escala 0–1000 coloreada; si no existe, solo la cobertura. En ambos casos se guarda la consulta en el historial.")
    g.figura(CAPTURAS / "02_validar_registrado.png", CAPTURAS_DATOS["02_validar_registrado"], 5.8)
    g.figura(CAPTURAS / "03_validar_no_registrado.png", CAPTURAS_DATOS["03_validar_no_registrado"], 5.8)
    g.h2("6.3 Mapa del Perú y capas")
    g.p("El mapa usa Leaflet con teselas de OpenStreetMap y el encuadre limitado al territorio peruano. Se pueden importar capas desde un archivo KMZ/KML o desde el enlace de un mapa compartido de Google My Maps; las capas se guardan en SQLite, pueden ocultarse, ajustar su opacidad y quitarse. Un clic sobre el mapa indica en qué polígonos cae el punto (el cálculo punto-en-polígono es local) y permite enviarlo a Validar. También hay búsqueda de direcciones con Nominatim.")
    g.figura(CAPTURAS / "04_mapa.png", CAPTURAS_DATOS["04_mapa"], 6.0)
    g.figura(UML_PNG / "17_mapa.png", "Importación de capas del mapa.", 4.0)
    g.h2("6.4 Dashboard")
    g.p("Muestra el total de clientes, el nivel predominante y la distribución porcentual por nivel de riesgo. Al hacer clic en un nivel se abre Clientes ya filtrado.")
    g.figura(CAPTURAS / "05_dashboard.png", CAPTURAS_DATOS["05_dashboard"], 5.8)
    g.h2("6.5 Clientes (CRUD)")
    g.p("Explorador con búsqueda por DNI o nombre, filtro por nivel, paginación y copia de DNI. Permite crear, editar y eliminar clientes con validación de DNI único, nombre y score.")
    g.figura(CAPTURAS / "06_clientes.png", CAPTURAS_DATOS["06_clientes"], 5.8)
    g.h2("6.6 Historial")
    g.p("Lista las validaciones hechas por el usuario con fecha, coordenadas, DNI, cobertura y score.")
    g.figura(CAPTURAS / "07_historial.png", CAPTURAS_DATOS["07_historial"], 5.8)
    g.h2("6.7 Consultas SQL")
    g.p("Cinco consultas con distintos JOIN: se elige una, se ve el SQL y se ejecuta para mostrar el resultado real.")
    g.figura(CAPTURAS / "08_consultas.png", CAPTURAS_DATOS["08_consultas"], 5.8)
    g.h2("6.8 Reportes e informes en PDF")
    g.p("Se elige entre el reporte de clientes por riesgo (con filtro de nivel), el reporte de validaciones entre dos fechas y el informe ejecutivo con gráfico y conclusiones. ReportesController valida los datos, el modelo los consulta, reportes_pdf compone el documento y la API abre el diálogo de guardado nativo. Los ejemplos están en docs/ejemplos.")
    g.figura(CAPTURAS / "09_reportes.png", CAPTURAS_DATOS["09_reportes"], 5.8)
    g.h2("6.9 Tema oscuro")
    g.figura(CAPTURAS / "10_tema_oscuro.png", CAPTURAS_DATOS["10_tema_oscuro"], 5.8)


def uml(g: Guia) -> None:
    g.h1("7. Diagramas UML")
    g.p("Los catorce diagramas UML se dibujaron con PlantUML a partir del código real; sus fuentes (.puml) están en docs/uml y se regeneran con docs/uml/render.ps1. Cuando un diagrama es una abstracción didáctica y no un elemento literal del código, se indica expresamente.")
    apaisados = {"04_despliegue", "09_secuencia", "14_tiempos"}
    for i, (archivo, titulo, explicacion, elementos) in enumerate(UML, 1):
        apaisada = archivo in apaisados
        with g.paisaje() if apaisada else nullcontext():
            g.h2(f"7.{i} {titulo}")
            g.figura(UML_PNG / f"{archivo}.png", titulo + " de JSConnect Win Coverage.",
                     apaisada=apaisada)
            g.p(explicacion)
            g.p(elementos, "Elementos: ")


def seguridad(g: Guia) -> None:
    g.h1("8. Seguridad")
    g.tabla(["Riesgo", "Medida", "Dónde"], [
        ["Contraseñas expuestas", "PBKDF2-SHA256 con 100 000 iteraciones, sal aleatoria y comparación en tiempo constante (hmac.compare_digest).", "models/usuarios.py"],
        ["Inyección SQL", "Todas las consultas usan parámetros; el catálogo SQL solo ejecuta sentencias fijas elegidas por clave.", "models/*"],
        ["Datos inválidos", "Validación en el servidor (DNI, score, coordenadas, fechas, nombre) además de la del navegador.", "controllers/validaciones.py"],
        ["Archivos KML maliciosos", "Lectura con defusedxml y límite de 25 MB.", "models/kml.py"],
        ["Descargas de My Maps", "Solo hosts permitidos y redirecciones controladas.", "models/mymaps.py"],
        ["Enlaces externos", "abrir_enlace solo abre una lista de dominios permitidos.", "api.py"],
        ["Acciones sin sesión", "Cada método de la Api exige sesión salvo sesion() e iniciar_sesion().", "api.py (_ejecutar)"],
        ["Fugas de detalles", "Los errores inesperados se registran en el log y el usuario recibe un mensaje genérico.", "api.py"],
        ["Contenido de la página", "Política de seguridad de contenido (CSP) con conexiones acotadas; Leaflet y fuentes incluidos en local.", "web/index.html"],
    ], [1.5, 3.4, 1.4], "Medidas de seguridad implementadas")
    g.p("Límites conocidos: no hay roles ni límite de intentos de acceso, y el usuario de demostración se muestra a propósito. Ver la sección 11.")


def pruebas(g: Guia, total: int) -> None:
    g.h1("9. Pruebas")
    g.p(f"El proyecto incluye {total} pruebas automáticas con pytest, que se ejecutan en pocos segundos con «pytest». El análisis estático se hace con «ruff check validator_app tests tools main.py».")
    g.tabla(["Área", "Qué verifican"], [
        ["Modelos", "Autenticación y hash, clientes (CRUD, búsqueda, siembra, migración), rangos de riesgo, historial, capas del mapa, lectura KML/KMZ, My Maps, geocodificación, reportes y base de datos."],
        ["Controladores", "Validaciones de entrada, login, validar, clientes, mapa y reportes."],
        ["API", "Sesión obligatoria, ciclo completo de clientes, límites de consulta, reportes, importación de mapas, respuestas serializables a JSON, uso desde otros hilos, no filtrar detalles internos, lista de enlaces permitidos."],
        ["Vistas PDF", "Tablas de 1 000 filas que ocupan varias páginas; acentos y la letra ñ."],
        ["Herramientas", "CLI de sembrado (tools/seed.py)."],
    ], [1.3, 5.0], "Cobertura de pruebas por área")
    g.p("Sin pruebas automáticas: ventana.py, el código JavaScript, tools/dev_server.py y los controladores de dashboard, historial y consultas (que solo se ejercitan a través de la API). No se mide el porcentaje de cobertura de código.", "Pendiente. ")


def exe(g: Guia) -> None:
    g.h1("10. Construcción y distribución del EXE")
    g.figura(UML_PNG / "18_build.png", "Proceso de empaquetado con build.ps1.", 3.6)
    g.lista([
        "build.ps1 usa .venv\\Scripts\\python.exe si existe; si no, el python del PATH.",
        "Ejecuta python -m PyInstaller con --clean --noconfirm --onefile --windowed.",
        "--add-data \"validator_app\\web;validator_app\\web\" incorpora HTML, CSS, JavaScript, Leaflet, fuentes e imágenes; sin él el EXE no encontraría su interfaz.",
        "--exclude-module tkinter evita empaquetar Tkinter, que no se usa (podría entrar por matplotlib).",
        "El resultado es dist\\JSConnect-Win-Coverage.exe y un ZIP creado con Compress-Archive.",
        "Al ejecutarse, los datos (base, log y perfil de WebView2) se crean en datos/ junto al EXE; por eso el ZIP debe extraerse en una carpeta con permiso de escritura.",
    ], numerada=True)
    g.nota("El EXE incluye Python y las bibliotecas, pero no incluye WebView2 ni mapas sin conexión. Windows 11 y casi todo Windows 10 actualizado ya traen WebView2; si falta, la aplicación avisa.")


def limitaciones(g: Guia) -> None:
    g.h1("11. Limitaciones y trabajo futuro")
    g.tabla(["Limitación", "Impacto", "Mejora propuesta"], [
        ["Cobertura simulada (siempre «SI»).", "No refleja disponibilidad real del servicio.", "Usar las capas KMZ/KML ya importadas: hay cobertura si el punto cae dentro de un polígono (capas_en_punto ya existe)."],
        ["Sin roles ni permisos.", "Cualquier usuario autenticado edita clientes y capas, y las consultas SQL muestran el historial de todos.", "Agregar columna rol (admin/operador) y restringir acciones en la Api."],
        ["Usuario demo admin/admin123 visible.", "Aceptable en una práctica; inaceptable en producción.", "Forzar cambio de contraseña y quitar la pista del login."],
        ["Sin límite de intentos de acceso ni cierre por inactividad.", "Contraseñas atacables por fuerza bruta.", "Contador de intentos con espera y expiración de sesión."],
        ["Coordenadas válidas en todo el mundo.", "Se aceptan puntos fuera de Perú.", "Validar contra PERU_BBOX."],
        ["Si falla abrir el PDF ya generado se muestra un error.", "El usuario cree que no se creó el archivo.", "Separar generación y apertura, informando el éxito del guardado."],
        ["Solo Windows y con WebView2.", "No funciona en otros sistemas.", "Documentado; pywebview admite otros backends."],
        ["Mapa y búsqueda requieren Internet.", "Sin conexión el mapa base no carga.", "Documentado; opcionalmente teselas locales."],
        ["No hay auditoría de cambios en clientes.", "No se sabe quién editó o eliminó.", "Tabla de auditoría con usuario, acción y fecha."],
        ["Sin LICENSE, sin integración continua y sin medición de cobertura de pruebas.", "Menor madurez del repositorio.", "Agregar LICENSE, un flujo de GitHub Actions con pytest y ruff, y pytest-cov."],
    ], [2.0, 2.0, 2.3], "Limitaciones y mejoras")


def revision(g: Guia) -> None:
    g.h1("12. Revisión final: qué está listo y qué falta")
    g.p("Lista de verificación de entrega. «Listo» significa verificado en este repositorio; «Pendiente» requiere una acción del equipo; «Mejora» es opcional pero fortalecería la nota.")
    g.tabla(["Elemento", "Estado", "Comentario"], [
        ["Aplicación funcional (9 módulos)", "Listo", "Verificada en ejecución con capturas reales."],
        ["Pruebas automáticas", "Listo", "229 pruebas pasan; ruff sin errores en el código de la aplicación."],
        ["Documentación técnica", "Listo", "README, manual de usuario, base de datos, mapa, distribución y esta guía."],
        ["Diagramas UML", "Listo", "14 diagramas UML + 5 de apoyo, con fuentes en docs/uml."],
        ["Ejecutable y ZIP", "Listo", "Reconstruidos con build.ps1 con los últimos cambios (dist/JSConnect-Win-Coverage.exe y .zip); el EXE arranca correctamente. Falta solo la prueba en otra PC (fila siguiente)."],
        ["Datos de portada (integrantes, instructor, fecha)", "Pendiente", "Completar en el README y en la portada de este documento."],
        ["Probar el EXE en otra PC", "Pendiente", "Probar en un Windows limpio (con y sin WebView2, y sin Internet) antes de la exposición."],
        ["Ensayar la demostración", "Pendiente", "Seguir la sección 13; llevar un plan B (capturas) por si falla Internet."],
        ["Decidir sobre el usuario demo", "Pendiente", "Explicar en la exposición que admin/admin123 es solo de demostración."],
        ["Cobertura real con capas del mapa", "Mejora", "Es la mejora de mayor valor para la defensa (sección 11)."],
        ["Roles y permisos", "Mejora", "Demuestra criterio de seguridad."],
        ["LICENSE, CI y pytest-cov", "Mejora", "Madurez del repositorio."],
        ["Versionar dependencias", "Mejora", "Fijar versiones (pip freeze) para reproducir el entorno."],
        ["Bitácora proceso-elaboracion.md", "Listo", "Marcada como histórica; la arquitectura vigente es la de la Etapa 9."],
    ], [2.3, 0.8, 3.2], "Estado de entrega")
    g.h2("12.1 Correcciones realizadas durante la revisión")
    g.lista([
        "Búsqueda de direcciones: la Api ahora reutiliza un único Buscador; antes se creaba uno por llamada y la espera de 1 solicitud por segundo exigida por Nominatim nunca se aplicaba.",
        "Siembra de clientes: ya no repone los clientes eliminados al reiniciar la aplicación.",
        "Pruebas nuevas para ambos casos; erratas corregidas («4 tablas», «desaparecería»).",
        "docs/proceso-elaboracion.md marcado como bitácora histórica; .gitignore ignora archivos temporales de Office (~$*); configuración de ruff sin reglas heredadas.",
    ])


def exposicion(g: Guia) -> None:
    g.h1("13. Guion de exposición (5 partes)")
    g.p("Tiempo sugerido: 3 a 4 minutos por parte (15–20 minutos en total). Cada integrante puede encargarse de una parte.")
    partes = [
        ("Parte 1 — Problema, arquitectura e interfaz", [
            "Objetivo:: explicar por qué es una aplicación de escritorio aunque su interfaz use tecnología web.",
            "Temas:: problema y objetivos, MVC, pywebview + WebView2, index.html y app.js, puente Api.",
            "Mostrar:: diagrama de arquitectura (Figura 1) y de componentes.",
            "Frase clave:: «El EXE abre una ventana nativa; dentro, WebView2 muestra HTML. JavaScript llama funciones Python mediante una API controlada».",
        ]),
        ("Parte 2 — Validación y reglas de negocio", [
            "Objetivo:: narrar una validación completa y distinguir lo real de lo simulado.",
            "Temas:: coordenadas, DNI, cobertura simulada, rangos de riesgo, historial.",
            "Mostrar:: diagrama de secuencia y de actividades; demo con DNI 12345678 y con uno inexistente.",
            "Frase clave:: «El sistema valida, simula la cobertura, busca el DNI, clasifica el score y registra la consulta».",
        ]),
        ("Parte 3 — SQLite, usuarios y clientes", [
            "Objetivo:: explicar el almacenamiento y la clasificación por JOIN.",
            "Temas:: esquema de 5 tablas, PBKDF2, CRUD, JOIN por rangos, consultas del catálogo.",
            "Mostrar:: modelo entidad-relación, pantallas Clientes y Consultas SQL.",
            "Frase clave:: «El nivel de riesgo no se guarda: se calcula con un JOIN por intervalo contra rangos_riesgo».",
        ]),
        ("Parte 4 — Mapa y capas geográficas", [
            "Objetivo:: explicar importación, representación y límites de los datos geográficos.",
            "Temas:: Leaflet, OSM, KMZ/KML, My Maps, parser seguro, GeoJSON, punto en polígono.",
            "Mostrar:: importar docs/ejemplos/lima-demo.kmz, clic sobre un polígono y «Validar esta ubicación».",
            "Frase clave:: «El archivo se valida, se convierte a GeoJSON y se guarda; el mapa base y la búsqueda sí necesitan Internet».",
        ]),
        ("Parte 5 — Reportes, pruebas, EXE y cierre", [
            "Objetivo:: mostrar cómo se generan los documentos y cómo se entrega el proyecto.",
            "Temas:: ReportLab y matplotlib, 229 pruebas, build.ps1, PyInstaller, WebView2, limitaciones y mejoras.",
            "Mostrar:: generar un PDF, el diagrama de build y la sección 12.",
            "Frase clave:: «build.ps1 empaqueta la interfaz web dentro del EXE; WebView2 es requisito externo y los datos quedan junto al programa».",
        ]),
    ]
    for titulo, items in partes:
        g.h2(titulo)
        g.lista(items)
    g.h2("13.1 Demostración guiada")
    g.lista([
        "Abrir la aplicación; explicar el login y el usuario de demostración.",
        "Validar -12.0464, -77.0428 con el DNI 12345678 (score 720, riesgo Medio) y luego con un DNI inexistente.",
        "Abrir Historial y mostrar ambos intentos registrados.",
        "Clientes: buscar, filtrar por nivel y crear/editar un cliente de prueba.",
        "Dashboard: hacer clic en un nivel y ver el filtro aplicado.",
        "Consultas SQL: ejecutar el LEFT JOIN y explicar el resultado.",
        "Mapa: importar lima-demo.kmz, hacer clic sobre un polígono y validar la ubicación.",
        "Reportes: generar el informe ejecutivo y abrirlo.",
    ], numerada=True)
    g.h2("13.2 Preguntas probables")
    g.tabla(["Pregunta", "Respuesta breve"], [
        ["¿Por qué HTML/CSS si es un EXE?", "pywebview abre la ventana y WebView2 renderiza la interfaz web incluida en el EXE con --add-data."],
        ["¿Está hecha con Tkinter o CustomTkinter?", "No. Se usó en versiones anteriores (bitácora), pero la actual es web; el build excluye tkinter."],
        ["¿La cobertura es real?", "No, es simulada y siempre responde «SI». La mejora propuesta es usar las capas del mapa."],
        ["¿Dónde se guardan los datos?", "En datos/jsconnect.db junto al EXE; JSCONNECT_DB cambia la ruta."],
        ["¿Funciona sin Internet?", "Todo salvo el mapa base, My Maps y la búsqueda de direcciones."],
        ["¿Cómo protegen las contraseñas?", "PBKDF2-SHA256 con sal aleatoria y 100 000 iteraciones."],
        ["¿Cómo evitan la inyección SQL?", "Consultas parametrizadas; el catálogo solo ejecuta sentencias fijas."],
        ["¿Qué pasa si falta WebView2?", "ventana.py lo detecta en el registro, muestra un aviso y cierra."],
        ["¿Por qué un solo ZIP y no un instalador?", "Es un proyecto escolar; PyInstaller onefile es la forma más simple de distribuirlo."],
        ["¿Qué mejoraría primero?", "Cobertura real con polígonos, roles de usuario y CI con pytest."],
    ], [2.4, 3.9], "Preguntas probables y respuestas")


def cierre(g: Guia) -> None:
    g.h1("14. Conclusiones, glosario y referencias")
    g.h2("14.1 Conclusiones")
    g.lista([
        "Se construyó una aplicación de escritorio completa y probada que integra autenticación, validación, mapa, CRUD, consultas y reportes con una base local.",
        "El patrón MVC y la separación Api/controladores/modelos facilitaron probar la lógica sin la interfaz.",
        "La interfaz web dentro de pywebview permitió un diseño moderno sin abandonar el despliegue como un único EXE.",
        "Las limitaciones (cobertura simulada, sin roles) están identificadas y tienen una mejora concreta propuesta.",
    ])
    g.h2("14.2 Glosario")
    g.tabla(["Término", "Significado"], [
        ["API", "Conjunto de funciones que JavaScript puede pedir a Python."],
        ["CRUD", "Crear, leer, actualizar y eliminar registros."],
        ["GeoJSON", "Formato JSON para geometrías geográficas."],
        ["JOIN", "Operación SQL que combina filas de varias tablas."],
        ["KML / KMZ", "Formatos de Google Earth para mapas; KMZ es KML comprimido."],
        ["MVC", "Modelo-Vista-Controlador: separa datos, interfaz y coordinación."],
        ["PBKDF2", "Algoritmo para derivar un hash seguro de una contraseña."],
        ["PyInstaller", "Empaqueta una aplicación Python como ejecutable."],
        ["pywebview", "Biblioteca que abre una ventana con contenido web y expone una API Python."],
        ["SQLite", "Base de datos en un archivo local, sin servidor."],
        ["UML", "Lenguaje unificado de modelado para diagramar sistemas."],
        ["WebView2", "Control de Microsoft Edge que muestra páginas web dentro de aplicaciones Windows."],
    ], [1.6, 4.7], "Glosario")
    g.h2("14.3 Referencias")
    g.lista([
        "pywebview — https://pywebview.flowrl.com",
        "Microsoft Edge WebView2 — https://developer.microsoft.com/microsoft-edge/webview2",
        "Leaflet — https://leafletjs.com",
        "OpenStreetMap — https://www.openstreetmap.org/copyright",
        "Nominatim, política de uso — https://operations.osmfoundation.org/policies/nominatim/",
        "SQLite — https://www.sqlite.org/docs.html",
        "ReportLab — https://www.reportlab.com/docs/",
        "PyInstaller — https://pyinstaller.org",
        "PlantUML — https://plantuml.com",
        "Código y documentación del repositorio: README.md, docs/*.md",
    ])


# ---------------------------------------------------------------------------
# HTML interactivo
# ---------------------------------------------------------------------------
def generar_html() -> None:
    elementos = [(a, t, e, "") for a, t, e in EXTRA] + [(a, t, e, k) for a, t, e, k in UML]
    elementos.sort(key=lambda x: x[0])
    nav = "\n".join(
        f'<a href="#d{i}">{html.escape(t)}</a>' for i, (_, t, _, _) in enumerate(elementos)
    )
    secciones = []
    for i, (archivo, titulo, expl, elems) in enumerate(elementos):
        extra = f'<p class="elems"><b>Elementos:</b> {html.escape(elems)}</p>' if elems else ""
        secciones.append(
            f'<section id="d{i}"><h2>{html.escape(titulo)}</h2>'
            f"<p>{html.escape(expl)}</p>{extra}"
            f'<div class="lienzo"><img src="uml/svg/{archivo}.svg" alt="{html.escape(titulo)}" '
            'loading="lazy" tabindex="0" title="Clic para ampliar / reducir"></div></section>'
        )
    pagina = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Diagramas · JSConnect Win Coverage</title>
<style>
:root{{--teal:#0d7377;--osc:#12343b;--fondo:#f2f6f5}}
*{{box-sizing:border-box}}
body{{margin:0;font:16px/1.5 system-ui,Segoe UI,Arial,sans-serif;color:#172b32;background:var(--fondo);display:flex}}
nav{{position:sticky;top:0;align-self:flex-start;height:100vh;overflow:auto;width:260px;flex:none;background:var(--osc);padding:1rem .6rem}}
nav h1{{color:#fff;font-size:1rem;margin:.2rem .6rem 1rem}}
nav a{{display:block;color:#cfe6e4;text-decoration:none;padding:.4rem .6rem;border-radius:8px;font-size:.9rem}}
nav a:hover,nav a:focus{{background:var(--teal);color:#fff}}
main{{flex:1;min-width:0;padding:1.5rem clamp(1rem,3vw,3rem)}}
header{{margin-bottom:1rem}} header h1{{margin:0;color:var(--osc)}}
section{{background:#fff;border-radius:14px;padding:1.2rem 1.4rem;margin:1.2rem 0;box-shadow:0 3px 16px #12343b18;scroll-margin-top:1rem}}
h2{{margin:.1rem 0 .4rem;color:var(--teal)}}
.elems{{font-size:.9rem;color:#455}}
.lienzo{{overflow:auto;border:1px solid #dbe7e5;border-radius:10px;padding:.6rem;background:#fff}}
.lienzo img{{max-width:100%;height:auto;cursor:zoom-in;display:block;margin:auto}}
.lienzo img.grande{{max-width:none;cursor:zoom-out}}
@media (max-width:800px){{body{{display:block}}nav{{position:static;width:auto;height:auto}}}}
</style></head><body>
<nav><h1>JSConnect Win Coverage</h1>
{nav}</nav>
<main><header><h1>Diagramas del sistema</h1>
<p>Haz clic en un diagrama para ampliarlo o reducirlo. Se generan con PlantUML desde docs/uml.</p></header>
{chr(10).join(secciones)}
</main>
<script>
document.querySelectorAll('.lienzo img').forEach(i=>{{
  const t=()=>i.classList.toggle('grande');
  i.addEventListener('click',t);
  i.addEventListener('keydown',e=>{{if(e.key==='Enter'||e.key===' '){{e.preventDefault();t();}}}});
}});
</script></body></html>
"""
    HTML_SALIDA.write_text(pagina, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruebas", type=int, default=229, help="cantidad de pruebas pytest")
    args = ap.parse_args()

    g = Guia()
    portada(g)
    g.doc.add_page_break()
    titulo_indice = g.doc.add_paragraph()  # no es Heading 1 para que no aparezca en el índice
    run = titulo_indice.add_run("Índice")
    run.bold = True
    run.font.size = Pt(18)
    run.font.color.rgb = TEAL
    g.indice()
    introduccion(g)
    requisitos(g)
    tecnologias(g)
    arquitectura(g)
    base_de_datos(g)
    funcionalidad(g)
    uml(g)
    seguridad(g)
    pruebas(g, args.pruebas)
    exe(g)
    limitaciones(g)
    revision(g)
    exposicion(g)
    cierre(g)
    g.pie()
    g.doc.core_properties.title = "JSConnect Win Coverage — Guía técnica y de exposición"
    g.doc.core_properties.author = ""
    g.doc.save(SALIDA)
    generar_html()
    print(SALIDA)
    print(HTML_SALIDA)


if __name__ == "__main__":
    main()
