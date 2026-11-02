import { h } from "../util.js";
import { icono } from "../iconos.js";
import { pedir } from "../api.js";
import { numero, porcentaje } from "../util.js";

export async function montar(raiz, ctx) {
  const niveles = await pedir("dashboard");
  const total = niveles.reduce((suma, n) => suma + n.total, 0);

  raiz.append(h("header", { class: "vista-cab" }, h("span", { class: "etiqueta" }, "03 · Cartera"),
    h("h1", {}, "Panorama de riesgo"),
    h("p", { class: "sub" }, "Cómo se reparten los clientes según su nivel de riesgo crediticio. "
      + "Elige un nivel para ver sus clientes.")));

  if (total === 0) {
    raiz.append(h("div", { class: "vacio" }, icono("dashboard", 40), h("h3", {}, "Aún no hay clientes"),
      h("p", {}, "Registra clientes para ver su distribución por riesgo.")));
    return;
  }

  const predominante = niveles.reduce((a, b) => (b.total > a.total ? b : a));
  const abrir = (nivel) => ctx.navegar("clientes", { riesgo: nivel.riesgo });

  raiz.append(
    h("div", { class: "stat-fila" },
      h("div", { class: "stat" }, h("b", {}, numero(total)), h("span", {}, "clientes registrados")),
      h("div", { class: "stat" }, h("b", { style: { color: predominante.color } }, predominante.riesgo),
        h("span", {}, `nivel predominante · ${porcentaje((predominante.total / total) * 100)}`))),
    h("div", { class: "franja", role: "img",
      "aria-label": "Distribución de clientes por nivel de riesgo" },
    ...niveles.map((n, i) => h("button", { type: "button", title: `${n.riesgo}: ${numero(n.total)}`,
      style: { "--p": String(n.total), "--c": n.color, animationDelay: `${i * 90}ms` },
      onClick: () => abrir(n) }, n.total / total >= 0.07 ? porcentaje((n.total / total) * 100, 0) : ""))),
    h("div", { class: "niveles" }, ...niveles.map((n) => h("button", { class: "nivel", type: "button",
      style: { "--c": n.color }, onClick: () => abrir(n) },
    h("span", { class: "ir" }, icono("flecha", 18)),
    h("span", { class: "nombre" }, n.riesgo),
    h("span", { class: "num" }, numero(n.total)),
    h("span", { class: "pct" }, porcentaje((n.total / total) * 100)),
    h("span", { class: "rango" }, n.calificacion)))));
}
