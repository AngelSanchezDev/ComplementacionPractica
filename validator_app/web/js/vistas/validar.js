import { h, limpiar, copiar } from "../util.js";
import { icono } from "../iconos.js";
import { llamar } from "../api.js";

export async function montar(raiz, ctx) {
  const coordenadas = h("input", { class: "entrada mono", id: "v-coordenadas", autocomplete: "off",
    placeholder: "-11.956037, -77.040653", value: ctx.params.coordenadas || "" });
  const dni = h("input", { class: "entrada mono", id: "v-dni", inputmode: "numeric", maxlength: 8,
    autocomplete: "off", placeholder: "12345678" });
  dni.addEventListener("input", () => { dni.value = dni.value.replace(/\D/g, "").slice(0, 8); });
  const error = h("p", { class: "ayuda error", role: "alert" });
  const boton = h("button", { class: "btn btn-bloque", type: "submit" }, icono("validar", 18), "Validar");
  const panel = h("section", { class: "tarjeta resultado", "aria-live": "polite" });

  function vacio() {
    limpiar(panel).append(h("div", { class: "resultado-vacio" }, h("div", { class: "vacio" },
      icono("señal", 40), h("h3", {}, "Aquí aparecerá el resultado"),
      h("p", {}, "Escribe las coordenadas y el DNI, o elige un punto en el mapa."))));
  }

  function escala(rangos, valor) {
    const segmentos = rangos.map((r) => h("i", {
      class: valor >= r.score_min && valor <= r.score_max ? "activo" : "",
      style: { flexGrow: String(r.score_max - r.score_min + 1), "--c": r.color } }));
    const pin = h("span", { class: "escala-pin" });
    requestAnimationFrame(() => requestAnimationFrame(() => {
      pin.style.left = `calc(${(valor / 1000) * 100}% - 1px)`;
    }));
    const etiquetas = h("div", { class: "escala-etiquetas" },
      ...rangos.map((r, i) => h("span", {
        style: { left: `${(r.score_min / 1001) * 100}%`, transform: i === 0 ? "none" : "" } },
      String(r.score_min))),
      h("span", { style: { left: "100%", transform: "translateX(-100%)" } }, "1000"));
    return [h("div", { class: "escala" }, ...segmentos, pin), etiquetas];
  }

  function pintar(resultado, textoCoordenadas) {
    const { cobertura, score } = resultado;
    const cabecera = h("div", { class: "resultado-cab" },
      h("span", { class: `pildora ${cobertura.hay_cobertura ? "ok" : "error"}` },
        `Cobertura: ${cobertura.cobertura}`),
      h("span", { class: "coords mono" }, textoCoordenadas));
    if (!score) {
      limpiar(panel).append(h("div", { class: "resultado-cuerpo" }, cabecera,
        h("div", { class: "vacio" }, icono("usuariovacio", 40), h("h3", {}, "DNI no registrado"),
          h("p", {}, "Hay cobertura, pero este DNI no está en la base de clientes."),
          h("button", { class: "btn btn-acento", type: "button",
            onClick: () => ctx.navegar("clientes", { nuevoDni: dni.value }) },
          icono("mas", 18), "Registrar cliente"))));
      return;
    }
    const accionMapa = () => {
      const [lat, lon] = textoCoordenadas.replace(";", ",").split(",").map(Number);
      ctx.navegar("mapa", { lat, lon });
    };
    limpiar(panel).append(h("div", { class: "resultado-cuerpo", style: { "--c": score.color } },
      cabecera,
      h("div", { class: "score-bloque" },
        h("div", { class: "score-num" }, String(score.valor), h("small", {}, "/ 1000")),
        h("div", { class: "score-riesgo" },
          h("span", { class: "pildora", style: { "--c": score.color } }, `Riesgo ${score.riesgo}`),
          h("b", {}, score.calificacion), h("span", {}, "Calificación crediticia"))),
      ...escala(ctx.rangos, score.valor),
      h("div", { class: "cliente-linea" },
        h("div", {}, h("strong", {}, score.nombre),
          h("div", { class: "dni mono" }, score.documento,
            h("button", { class: "btn-icono", type: "button", "aria-label": "Copiar DNI",
              onClick: () => copiar(score.documento, "DNI copiado") }, icono("copiar", 16)))),
        h("button", { class: "btn btn-borde btn-chico", type: "button", onClick: accionMapa },
          icono("pin", 16), "Ver en el mapa"))));
  }

  const formulario = h("form", { class: "validar-form", novalidate: true,
    onSubmit: async (evento) => {
      evento.preventDefault();
      error.textContent = "";
      boton.disabled = true;
      const respuesta = await llamar("validar", coordenadas.value, dni.value);
      boton.disabled = false;
      if (!respuesta.ok) { error.textContent = respuesta.error; return; }
      pintar(respuesta.data, coordenadas.value.trim());
    } },
  h("div", { class: "campo" }, h("label", { for: "v-coordenadas" }, "Coordenadas (latitud, longitud)"),
    coordenadas),
  h("div", { class: "campo" }, h("label", { for: "v-dni" }, "DNI del cliente"), dni),
  error, boton);

  raiz.append(
    h("header", { class: "vista-cab" }, h("span", { class: "etiqueta" }, "01 · Validación"),
      h("h1", {}, "Validar cobertura y score"),
      h("p", { class: "sub" }, "Comprueba si hay cobertura en una ubicación y consulta el score del cliente.")),
    h("div", { class: "validar-grid" }, h("section", { class: "tarjeta tarjeta-pad" }, formulario), panel));
  vacio();
  (ctx.params.coordenadas ? dni : coordenadas).focus();
}
