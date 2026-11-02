import { h } from "../util.js";
import { icono } from "../iconos.js";
import { pedir } from "../api.js";

export async function montar(raiz) {
  const filas = await pedir("historial", 100);

  raiz.append(h("header", { class: "vista-cab" }, h("span", { class: "etiqueta" }, "05 · Actividad"),
    h("h1", {}, "Historial de validaciones"),
    h("p", { class: "sub" }, "Las últimas validaciones que hiciste con tu usuario, de la más reciente a la más antigua.")));

  if (filas.length === 0) {
    raiz.append(h("div", { class: "vacio" }, icono("historial", 40), h("h3", {}, "Todavía no validaste a nadie"),
      h("p", {}, "Cada validación que hagas quedará registrada aquí.")));
    return;
  }

  raiz.append(h("section", { class: "tarjeta", style: { overflow: "hidden" } },
    h("div", { class: "tabla-caja", style: { maxHeight: "calc(100vh - 17rem)" } },
      h("table", { class: "tabla" },
        h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), h("th", {}, "DNI"), h("th", {}, "Cobertura"),
          h("th", { class: "num" }, "Score"), h("th", {}, "Riesgo"))),
        h("tbody", {}, ...filas.map((f) => h("tr", {},
          h("td", { class: "mono" }, f.fecha),
          h("td", { class: "mono" }, f.dni),
          h("td", {}, h("span", { class: `pildora ${f.cobertura === "SI" ? "ok" : "error"}` }, f.cobertura)),
          h("td", { class: "num" }, f.score ?? "—"),
          h("td", {}, f.riesgo ? `${f.riesgo} · ${f.calificacion}` : "—")))))),
    h("div", { class: "pie-tabla" }, h("span", {}, `${filas.length} validación(es) mostradas`))));
}
