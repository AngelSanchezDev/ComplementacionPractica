// Utilidades de interfaz. Todo el DOM se construye con `h()`: los datos (nombres de capas,
// descripciones de un KML, etc.) siempre entran como texto, nunca como HTML.

const NS_SVG = "http://www.w3.org/2000/svg";

export function anexar(padre, hijos) {
  for (const hijo of hijos.flat(Infinity)) {
    if (hijo == null || hijo === false) continue;
    padre.append(hijo instanceof Node ? hijo : document.createTextNode(String(hijo)));
  }
  return padre;
}

export function h(etiqueta, props = {}, ...hijos) {
  const el = document.createElement(etiqueta);
  for (const [clave, valor] of Object.entries(props || {})) {
    if (valor == null || valor === false) continue;
    if (clave === "class") el.className = valor;
    else if (clave === "style" && typeof valor === "object") {
      for (const [k, v] of Object.entries(valor)) {
        if (k.startsWith("--")) el.style.setProperty(k, v);
        else el.style[k] = v;
      }
    } else if (clave.startsWith("on") && typeof valor === "function") {
      el.addEventListener(clave.slice(2).toLowerCase(), valor);
    } else if (clave in el && clave !== "list") el[clave] = valor;
    else el.setAttribute(clave, valor === true ? "" : valor);
  }
  return anexar(el, hijos);
}

export function svg(etiqueta, atributos = {}, ...hijos) {
  const el = document.createElementNS(NS_SVG, etiqueta);
  for (const [k, v] of Object.entries(atributos)) el.setAttribute(k, v);
  for (const hijo of hijos) el.append(hijo);
  return el;
}

export function limpiar(el) {
  el.replaceChildren();
  return el;
}

export function esperar(ms) {
  return new Promise((resolver) => setTimeout(resolver, ms));
}

export function debounce(funcion, ms = 250) {
  let temporizador;
  return (...args) => {
    clearTimeout(temporizador);
    temporizador = setTimeout(() => funcion(...args), ms);
  };
}

export function numero(valor) {
  return Number(valor).toLocaleString("es-PE");
}

export function porcentaje(valor, decimales = 1) {
  return `${Number(valor).toLocaleString("es-PE", {
    minimumFractionDigits: decimales, maximumFractionDigits: decimales })}%`;
}

export function avisar(texto, tipo = "info") {
  const contenedor = document.getElementById("avisos");
  const aviso = h("div", { class: `aviso ${tipo}`, role: "status" }, texto);
  contenedor.append(aviso);
  const retirar = () => {
    aviso.classList.add("saliendo");
    setTimeout(() => aviso.remove(), 280);
  };
  setTimeout(retirar, tipo === "error" ? 6500 : 3800);
  aviso.addEventListener("click", retirar);
}

export async function copiar(texto, mensaje = "Copiado al portapapeles") {
  try {
    await navigator.clipboard.writeText(texto);
  } catch {
    const area = h("textarea", { value: texto, style: { position: "fixed", opacity: "0" } });
    document.body.append(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
  avisar(mensaje, "ok");
}

// Resalta palabras clave de SQL construyendo nodos (sin HTML).
const PATRON_SQL = new RegExp(
  "(\\b(?:SELECT|FROM|INNER|LEFT|JOIN|ON|WHERE|GROUP BY|ORDER BY|LIMIT|AS|AND|OR|IS|NOT|NULL|"
  + "BETWEEN|COUNT|AVG|ROUND|DESC|ASC)\\b)|('[^']*')|(\\b\\d+(?:\\.\\d+)?\\b)", "gi");

export function resaltarSql(texto) {
  const nodos = [];
  let ultimo = 0;
  for (const m of texto.matchAll(PATRON_SQL)) {
    if (m.index > ultimo) nodos.push(texto.slice(ultimo, m.index));
    const clase = m[1] ? "kw" : m[2] ? "str" : "num";
    nodos.push(h("span", { class: clase }, m[0]));
    ultimo = m.index + m[0].length;
  }
  if (ultimo < texto.length) nodos.push(texto.slice(ultimo));
  return nodos;
}
