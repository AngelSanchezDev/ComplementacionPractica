import { h, limpiar } from "../util.js";
import { icono, logo } from "../iconos.js";
import { llamar } from "../api.js";

export function montar(raiz, { alIniciar }) {
  const usuario = h("input", { class: "entrada", id: "login-usuario", autocomplete: "username",
    placeholder: "usuario", required: true });
  const clave = h("input", { class: "entrada", id: "login-clave", type: "password",
    autocomplete: "current-password", placeholder: "••••••••", required: true });
  const ojo = h("button", { class: "btn-icono", type: "button", "aria-label": "Mostrar contraseña",
    onClick: () => {
      const ver = clave.type === "password";
      clave.type = ver ? "text" : "password";
      limpiar(ojo).append(icono(ver ? "ojo-no" : "ojo", 18));
      ojo.setAttribute("aria-label", ver ? "Ocultar contraseña" : "Mostrar contraseña");
    } }, icono("ojo", 18));
  const error = h("p", { class: "login-error", role: "alert" });
  const boton = h("button", { class: "btn btn-bloque", type: "submit" }, "Ingresar", icono("flecha", 18));

  const formulario = h("form", { class: "login-form", novalidate: true,
    onSubmit: async (evento) => {
      evento.preventDefault();
      error.textContent = "";
      boton.disabled = true;
      const respuesta = await llamar("iniciar_sesion", usuario.value, clave.value);
      boton.disabled = false;
      if (respuesta.ok) return alIniciar(respuesta.data.usuario);
      error.textContent = respuesta.error;
      clave.value = "";
      clave.focus();
    } },
  h("span", { class: "etiqueta" }, "Acceso"),
  h("h2", {}, "Bienvenido de vuelta"),
  h("p", { class: "sub" }, "Ingresa con tu usuario para validar clientes."),
  h("div", { class: "campo" }, h("label", { for: "login-usuario" }, "Usuario"), usuario),
  h("div", { class: "campo" }, h("label", { for: "login-clave" }, "Contraseña"),
    h("div", { class: "entrada-con-boton" }, clave, ojo)),
  error,
  boton,
  h("div", { class: "pista" }, icono("señal", 18), h("span", {}, "Usuario de prueba: ",
    h("b", {}, "admin"), " / ", h("b", {}, "admin123"))));

  limpiar(raiz).append(h("div", { class: "login" },
    h("section", { class: "login-hero" },
      h("div", { class: "marca" }, logo(44),
        h("div", { class: "marca-texto" }, h("b", {}, "JSConnect"), h("small", {}, "Win Coverage"))),
      h("div", {},
        h("h1", {}, "Cobertura y score, ", h("em", {}, "en un vistazo.")),
        h("p", {}, "Valida la cobertura de una ubicación y el riesgo crediticio de un cliente "
          + "sin salir de una sola pantalla.")),
      h("ul", { class: "hechos" },
        h("li", {}, icono("mapa", 20), "Mapa del Perú con capas KMZ y My Maps"),
        h("li", {}, icono("validar", 20), "Score y nivel de riesgo por DNI"),
        h("li", {}, icono("reportes", 20), "Reportes e informes listos para imprimir"))),
    h("section", { class: "login-panel" }, formulario)));
  setTimeout(() => usuario.focus(), 50);
}
