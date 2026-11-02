import { h, limpiar } from "../util.js";
import { icono } from "../iconos.js";
import { llamar, pedir } from "../api.js";

const DETALLE = {
  clientes: { tipo: "Reporte", icono: "clientes",
    texto: "Tabla de clientes con su score y nivel de riesgo. Se puede filtrar por nivel." },
  validaciones: { tipo: "Reporte", icono: "historial",
    texto: "Tus validaciones entre dos fechas, con su cobertura, score y riesgo." },
  informe: { tipo: "Informe", icono: "dashboard",
    texto: "Documento con introducción, gráfico, conclusiones y una recomendación." },
};

const aFecha = (fecha) => `${fecha.getFullYear()}-${String(fecha.getMonth() + 1).padStart(2, "0")}-${String(fecha.getDate()).padStart(2, "0")}`;

export async function montar(raiz) {
  const { documentos, niveles } = await pedir("reportes_opciones");
  let clave = "clientes";

  const nivel = h("select", { class: "entrada", id: "r-nivel" }, h("option", { value: "" }, "Todos los niveles"),
    ...niveles.map((n) => h("option", { value: n }, n)));
  const hoy = new Date();
  const desde = h("input", { class: "entrada", id: "r-desde", type: "date",
    value: aFecha(new Date(hoy.getTime() - 30 * 86400000)) });
  const hasta = h("input", { class: "entrada", id: "r-hasta", type: "date", value: aFecha(hoy) });
  const filtros = h("div");
  const mensaje = h("p", { class: "ayuda", role: "status" });
  const boton = h("button", { class: "btn", type: "button", onClick: generar },
    icono("reportes", 18), "Generar PDF");
  const opciones = h("div", { class: "doc-opciones", role: "radiogroup", "aria-label": "Documento" });

  function pintarOpciones() {
    limpiar(opciones).append(...Object.entries(documentos).map(([k, titulo]) => h("button", {
      class: "doc-opcion", type: "button", role: "radio", "aria-checked": String(k === clave),
      onClick: () => { clave = k; pintarOpciones(); pintarFiltros(); } },
    icono(DETALLE[k].icono, 26), h("span", { class: "etiqueta" }, DETALLE[k].tipo),
    h("b", {}, titulo), h("p", {}, DETALLE[k].texto))));
  }

  function pintarFiltros() {
    mensaje.textContent = "";
    limpiar(filtros);
    if (clave === "clientes") {
      filtros.append(h("div", { class: "campo" }, h("label", { for: "r-nivel" }, "Nivel de riesgo"), nivel));
    } else if (clave === "validaciones") {
      filtros.append(h("div", { class: "fila-doble" },
        h("div", { class: "campo" }, h("label", { for: "r-desde" }, "Desde"), desde),
        h("div", { class: "campo" }, h("label", { for: "r-hasta" }, "Hasta"), hasta)));
    } else {
      filtros.append(h("p", { class: "ayuda" }, "El informe resume toda la cartera; no necesita filtros."));
    }
  }

  async function generar() {
    mensaje.className = "ayuda";
    mensaje.textContent = "";
    boton.disabled = true;
    const respuesta = await llamar("reporte_generar", clave, nivel.value || null, desde.value, hasta.value);
    boton.disabled = false;
    if (!respuesta.ok) { mensaje.className = "ayuda error"; mensaje.textContent = respuesta.error; return; }
    if (!respuesta.data) return;
    mensaje.className = "ayuda ok msg-ruta";
    mensaje.textContent = `Documento generado (${respuesta.data.filas} fila(s)): ${respuesta.data.ruta}`;
  }

  raiz.append(
    h("header", { class: "vista-cab" }, h("span", { class: "etiqueta" }, "07 · Documentos"),
      h("h1", {}, "Reportes e informes"),
      h("p", { class: "sub" }, "Un reporte presenta datos directos; un informe añade gráfico y conclusiones. "
        + "Elige uno y se generará un PDF listo para imprimir.")),
    opciones,
    h("section", { class: "tarjeta tarjeta-pad reporte-panel" }, filtros, h("div", {}, boton), mensaje));
  pintarOpciones();
  pintarFiltros();
}
