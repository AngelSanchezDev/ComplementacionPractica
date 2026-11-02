// Iconos de trazo (24x24) construidos como nodos SVG, sin HTML en cadena.
import { h, svg } from "./util.js";

const FORMAS = {
  validar: [["circle", { cx: 12, cy: 12, r: 9 }], ["path", { d: "M8 12.5l2.7 2.7L16.2 9.6" }]],
  mapa: [["path", { d: "M9 4 3 6.2v13.6L9 17.6l6 2.2 6-2.2V4.2L15 6.4z" }], ["path", { d: "M9 4v13.6M15 6.4v13.4" }]],
  dashboard: [["path", { d: "M5 20V11M12 20V4M19 20v-6" }]],
  clientes: [["circle", { cx: 9, cy: 8, r: 3.5 }], ["path", { d: "M2.6 20c.5-3.6 3-5.6 6.4-5.6s5.9 2 6.4 5.6" }],
    ["circle", { cx: 17.2, cy: 9, r: 2.5 }], ["path", { d: "M17.4 14.3c2.3.2 3.7 1.7 4.1 4" }]],
  historial: [["circle", { cx: 12, cy: 12, r: 9 }], ["path", { d: "M12 7v5.2l3.6 2" }]],
  consultas: [["ellipse", { cx: 12, cy: 6, rx: 7, ry: 3 }],
    ["path", { d: "M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3" }]],
  reportes: [["path", { d: "M6 3h8l4 4v14H6z" }], ["path", { d: "M14 3v4h4M9 13h6M9 17h6" }]],
  sol: [["circle", { cx: 12, cy: 12, r: 4 }],
    ["path", { d: "M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6" }]],
  luna: [["path", { d: "M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z" }]],
  salir: [["path", { d: "M10 4H5v16h5M15 8l4 4-4 4M19 12H9" }]],
  buscar: [["circle", { cx: 11, cy: 11, r: 6.5 }], ["path", { d: "M20 20l-4.2-4.2" }]],
  mas: [["path", { d: "M12 5v14M5 12h14" }]],
  editar: [["path", { d: "M4 20h4L19 9l-4-4L4 16z" }], ["path", { d: "M13 7l4 4" }]],
  borrar: [["path", { d: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6" }]],
  copiar: [["rect", { x: 8, y: 8, width: 12, height: 12, rx: 2 }], ["path", { d: "M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3" }]],
  cerrar: [["path", { d: "M6 6l12 12M18 6L6 18" }]],
  capas: [["path", { d: "M12 3l9 5-9 5-9-5z" }], ["path", { d: "M3 13l9 5 9-5M3 17.5l9 5 9-5" }]],
  subir: [["path", { d: "M12 16V4M7 9l5-5 5 5M4 16v4h16v-4" }]],
  enlace: [["path", { d: "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" }]],
  objetivo: [["circle", { cx: 12, cy: 12, r: 8 }], ["circle", { cx: 12, cy: 12, r: 2 }], ["path", { d: "M12 2v4M12 18v4M2 12h4M18 12h4" }]],
  flecha: [["path", { d: "M5 12h14M13 6l6 6-6 6" }]],
  atras: [["path", { d: "M15 6l-6 6 6 6" }]],
  adelante: [["path", { d: "M9 6l6 6-6 6" }]],
  ojo: [["path", { d: "M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" }], ["circle", { cx: 12, cy: 12, r: 3 }]],
  "ojo-no": [["path", { d: "M3 3l18 18M10.6 5.2A9.6 9.6 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3.2 4M6.5 6.6C3.7 8.4 2 12 2 12s3.6 7 10 7c1.6 0 3-.4 4.3-1" }]],
  alerta: [["path", { d: "M12 3l10 18H2z" }], ["path", { d: "M12 10v5M12 18v.01" }]],
  pin: [["path", { d: "M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z" }], ["circle", { cx: 12, cy: 9.5, r: 2.5 }]],
  usuariovacio: [["circle", { cx: 12, cy: 9, r: 4 }], ["path", { d: "M4 21c.8-4.4 4-6.5 8-6.5s7.2 2.1 8 6.5" }]],
  archivo: [["path", { d: "M6 3h8l4 4v14H6z" }], ["path", { d: "M14 3v4h4" }]],
  señal: [["circle", { cx: 6, cy: 18, r: 1.6 }], ["path", { d: "M6 11a7 7 0 0 1 7 7M6 5a13 13 0 0 1 13 13" }]],
};

export function icono(nombre, tam = 20, extra = {}) {
  const el = svg("svg", {
    width: tam, height: tam, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
    "stroke-width": 1.8, "stroke-linecap": "round", "stroke-linejoin": "round",
    "aria-hidden": "true", class: "icono", ...extra,
  }, ...(FORMAS[nombre] || []).map(([etiqueta, atributos]) => svg(etiqueta, atributos)));
  return el;
}

// Marca de la aplicación: tres arcos de señal sobre un punto.
export function logo(tam = 40) {
  const arcos = svg("svg", { width: tam * 0.62, height: tam * 0.62, viewBox: "0 0 32 32", fill: "none",
    stroke: "currentColor", "stroke-width": 3, "stroke-linecap": "round", "aria-hidden": "true" },
  svg("circle", { cx: 7, cy: 25, r: 2.6, fill: "currentColor", stroke: "none" }),
  svg("path", { d: "M7 16a9 9 0 0 1 9 9" }),
  svg("path", { d: "M7 8a17 17 0 0 1 17 17" }));
  return h("span", { class: "logo", style: { width: `${tam}px`, height: `${tam}px` } }, arcos);
}
