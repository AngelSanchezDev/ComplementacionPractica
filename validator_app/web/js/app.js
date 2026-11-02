// Punto de entrada: carcasa de la aplicación, enrutador por hash y tema.
import { h, limpiar, avisar } from "./util.js";
import { icono, logo } from "./iconos.js";
import { llamar, pedir, listo } from "./api.js";
import * as vLogin from "./vistas/login.js";
import * as vValidar from "./vistas/validar.js";
import * as vMapa from "./vistas/mapa.js";
import * as vDashboard from "./vistas/dashboard.js";
import * as vClientes from "./vistas/clientes.js";
import * as vHistorial from "./vistas/historial.js";
import * as vConsultas from "./vistas/consultas.js";
import * as vReportes from "./vistas/reportes.js";

const VISTAS = [
  { ruta: "validar", titulo: "Validar", icono: "validar", modulo: vValidar },
  { ruta: "mapa", titulo: "Mapa", icono: "mapa", modulo: vMapa, sinMargen: true },
  { ruta: "dashboard", titulo: "Dashboard", icono: "dashboard", modulo: vDashboard },
  { ruta: "clientes", titulo: "Clientes", icono: "clientes", modulo: vClientes },
  { ruta: "historial", titulo: "Historial", icono: "historial", modulo: vHistorial },
  { ruta: "consultas", titulo: "Consultas SQL", icono: "consultas", modulo: vConsultas },
  { ruta: "reportes", titulo: "Reportes", icono: "reportes", modulo: vReportes },
];

const estado = { usuario: null, rangos: [], params: {}, limpieza: null, montaje: 0 };
const raiz = document.getElementById("app");
let contenido = null;

// ---------- navegación ----------
export function navegar(ruta, params = {}) {
  estado.params = params;
  if (location.hash === `#/${ruta}`) mostrar();
  else location.hash = `#/${ruta}`;
}

function rutaActual() {
  const ruta = location.hash.replace(/^#\//, "");
  return VISTAS.find((v) => v.ruta === ruta) || VISTAS[0];
}

async function mostrar() {
  if (!estado.usuario || !contenido) return;
  const vista = rutaActual();
  const montaje = ++estado.montaje;
  if (estado.limpieza) {
    try { estado.limpieza(); } catch { /* la vista anterior ya no existe */ }
    estado.limpieza = null;
  }
  document.querySelectorAll(".nav a").forEach((enlace) => {
    if (enlace.dataset.ruta === vista.ruta) enlace.setAttribute("aria-current", "page");
    else enlace.removeAttribute("aria-current");
  });
  contenido.classList.toggle("sin-margen", Boolean(vista.sinMargen));
  const cuerpo = limpiar(contenido).appendChild(h("div", { class: "vista" }));
  const ctx = { usuario: estado.usuario, rangos: estado.rangos, params: estado.params, navegar };
  estado.params = {};
  try {
    const limpieza = await vista.modulo.montar(cuerpo, ctx);
    if (montaje === estado.montaje) estado.limpieza = limpieza || null;
    else if (limpieza) limpieza();
  } catch (error) {
    if (montaje !== estado.montaje) return;
    limpiar(cuerpo).append(h("div", { class: "vacio" }, icono("alerta", 36),
      h("h3", {}, "No se pudo abrir esta sección"), h("p", {}, error.message || "Error inesperado.")));
  }
}

// ---------- tema ----------
function alternarTema() {
  const siguiente = document.documentElement.dataset.tema === "oscuro" ? "claro" : "oscuro";
  document.documentElement.dataset.tema = siguiente;
  try { localStorage.setItem("jsc-tema", siguiente); } catch { /* sin almacenamiento */ }
  actualizarBotonTema();
}

function actualizarBotonTema() {
  const boton = document.getElementById("boton-tema");
  if (!boton) return;
  const oscuro = document.documentElement.dataset.tema === "oscuro";
  limpiar(boton).append(icono(oscuro ? "sol" : "luna", 18));
  boton.setAttribute("aria-label", oscuro ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
  boton.title = oscuro ? "Tema claro" : "Tema oscuro";
}

// ---------- carcasa ----------
function construirShell() {
  const nav = h("nav", { class: "nav", "aria-label": "Secciones" },
    ...VISTAS.map((v) => h("a", { href: `#/${v.ruta}`, "data-ruta": v.ruta, title: v.titulo },
      icono(v.icono, 20), h("span", {}, v.titulo))));
  const inicial = (estado.usuario.nombre || estado.usuario.usuario || "?").charAt(0).toUpperCase();
  const riel = h("aside", { class: "riel" },
    h("div", { class: "marca" }, logo(40),
      h("div", { class: "marca-texto" }, h("b", {}, "JSConnect"), h("small", {}, "Win Coverage"))),
    nav,
    h("div", { class: "riel-pie" },
      h("div", { class: "usuario" }, h("span", { class: "avatar" }, inicial),
        h("div", { class: "usuario-datos" },
          h("b", {}, estado.usuario.nombre || estado.usuario.usuario),
          h("small", {}, `@${estado.usuario.usuario}`))),
      h("div", { class: "riel-botones" },
        h("button", { class: "btn-icono", id: "boton-tema", type: "button", onClick: alternarTema }),
        h("button", { class: "btn-icono salir", type: "button", onClick: cerrarSesion },
          icono("salir", 18), h("span", {}, "Cerrar sesión")))));
  contenido = h("main", { class: "contenido", id: "contenido" });
  limpiar(raiz).append(h("div", { class: "shell" }, riel, contenido));
  actualizarBotonTema();
}

async function cerrarSesion() {
  await llamar("cerrar_sesion");
  estado.usuario = null;
  contenido = null;
  if (estado.limpieza) { estado.limpieza(); estado.limpieza = null; }
  history.replaceState(null, "", location.pathname + location.search);
  mostrarLogin();
}

function mostrarLogin() {
  vLogin.montar(limpiar(raiz), { alIniciar: entrar });
}

async function entrar(usuario) {
  estado.usuario = usuario;
  try {
    estado.rangos = await pedir("rangos_riesgo");
  } catch (error) {
    avisar(error.message, "error");
  }
  construirShell();
  mostrar();
}

// ---------- protecciones de la ventana ----------
// Un enlace externo nunca debe reemplazar la aplicación: se abre en el navegador del sistema.
document.addEventListener("click", (evento) => {
  const enlace = evento.target.closest?.("a[href]");
  if (!enlace) return;
  const destino = new URL(enlace.href, location.href);
  if (destino.origin !== location.origin && /^https?:$/.test(destino.protocol)) {
    evento.preventDefault();
    llamar("abrir_enlace", destino.href);
  }
});
// Soltar un archivo sobre la ventana no debe abrirlo ni salir de la aplicación.
for (const tipo of ["dragover", "drop"]) {
  window.addEventListener(tipo, (evento) => evento.preventDefault());
}
window.addEventListener("hashchange", mostrar);

// ---------- arranque ----------
(async function iniciar() {
  await listo();
  const respuesta = await llamar("sesion");
  if (respuesta.ok && respuesta.data.usuario) entrar(respuesta.data.usuario);
  else mostrarLogin();
})();
