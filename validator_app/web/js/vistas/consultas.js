import { h, limpiar, avisar, resaltarSql } from "../util.js";
import { icono } from "../iconos.js";
import { llamar, pedir } from "../api.js";

export async function montar(raiz) {
  const catalogo = await pedir("consultas_catalogo");
  let actual = catalogo[0];

  const lista = h("div", { class: "consulta-lista", role: "listbox", "aria-label": "Consultas" });
  const detalle = h("div", { class: "consulta-detalle" });
  const resultado = h("section", { class: "tarjeta resultado-sql", hidden: true });

  function pintarLista() {
    limpiar(lista).append(...catalogo.map((c) => h("button", { class: "consulta-item", type: "button",
      role: "option", "aria-selected": String(c.clave === actual.clave),
      onClick: () => { actual = c; pintarLista(); pintarDetalle(); resultado.hidden = true; } },
    h("span", { class: "insignia" }, c.tipo_join), h("b", {}, c.titulo))));
  }

  function pintarDetalle() {
    limpiar(detalle).append(
      h("div", {}, h("h2", {}, actual.titulo), h("p", { class: "sub", style: { marginTop: ".5rem" } },
        actual.descripcion)),
      h("pre", { class: "sql", tabindex: "0", "aria-label": "Código SQL" }, ...resaltarSql(actual.sql)),
      h("div", {}, h("button", { class: "btn", type: "button", onClick: ejecutar },
        icono("flecha", 18), "Ejecutar consulta")));
  }

  async function ejecutar() {
    const respuesta = await llamar("consulta_ejecutar", actual.clave);
    if (!respuesta.ok) { avisar(respuesta.error, "error"); return; }
    const { columnas, filas } = respuesta.data;
    limpiar(resultado).append(
      h("div", { class: "tabla-caja" }, h("table", { class: "tabla" },
        h("thead", {}, h("tr", {}, ...columnas.map((c, i) => h("th", {
          class: typeof filas[0]?.[i] === "number" ? "num" : "" }, c)))),
        h("tbody", {}, ...filas.map((fila) => h("tr", {},
          ...fila.map((valor) => h("td", { class: typeof valor === "number" ? "num" : "" }, valor ?? "—"))))))),
      h("div", { class: "pie-tabla" }, h("span", {}, `${filas.length} fila(s)`)));
    resultado.hidden = false;
    resultado.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  raiz.append(
    h("header", { class: "vista-cab" }, h("span", { class: "etiqueta" }, "06 · Base de datos"),
      h("h1", {}, "Consultas SQL"),
      h("p", { class: "sub" }, "Cinco consultas con distintos tipos de JOIN, con el SQL a la vista "
        + "y su resultado real sobre la base.")),
    h("div", { class: "consultas-grid" }, lista, h("div", { class: "consulta-detalle" }, detalle, resultado)));
  pintarLista();
  pintarDetalle();
}
