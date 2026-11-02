// Diálogos modales basados en <dialog>.
import { h } from "./util.js";
import { icono } from "./iconos.js";

// Abre un <dialog> con el contenido dado y lo retira del DOM al cerrarse.
export function abrirModal({ titulo, cuerpo, pie }) {
  const dialogo = h("dialog", { class: "modal" },
    h("div", { class: "modal-cabeza" },
      h("h2", {}, titulo),
      h("button", { class: "btn-icono", type: "button", "aria-label": "Cerrar",
        onClick: () => dialogo.close("cancelar") }, icono("cerrar", 18))),
    h("div", { class: "modal-cuerpo" }, cuerpo),
    pie ? h("div", { class: "modal-pie" }, pie) : null);
  dialogo.addEventListener("close", () => dialogo.remove());
  document.body.append(dialogo);
  dialogo.showModal();
  return dialogo;
}

// Pregunta de confirmación; resuelve true si el usuario acepta.
export function confirmar({ titulo, mensaje, aceptar = "Aceptar", peligro = false }) {
  return new Promise((resolver) => {
    const dialogo = abrirModal({
      titulo,
      cuerpo: h("p", {}, mensaje),
      pie: [
        h("button", { class: "btn btn-borde", type: "button",
          onClick: () => dialogo.close("cancelar") }, "Cancelar"),
        h("button", { class: `btn ${peligro ? "btn-peligro" : ""}`, type: "button",
          onClick: () => dialogo.close("aceptar") }, aceptar),
      ],
    });
    dialogo.addEventListener("close", () => resolver(dialogo.returnValue === "aceptar"));
  });
}
