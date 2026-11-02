import { h, limpiar, copiar, debounce, avisar, numero } from "../util.js";
import { icono } from "../iconos.js";
import { llamar, pedir } from "../api.js";
import { abrirModal, confirmar } from "../modal.js";

const TAMANO = 50;

function pildoraRiesgo(c) {
  return h("span", { class: "pildora", style: { "--c": c.color || "var(--tinta-3)" } },
    c.riesgo ? `${c.riesgo} · ${c.calificacion}` : "Sin clasificar");
}

export async function montar(raiz, ctx) {
  const st = { texto: "", riesgo: ctx.params.riesgo || "", desplazamiento: 0, total: 0, peticion: 0 };

  const buscador = h("input", { class: "entrada", type: "search", "aria-label": "Buscar clientes",
    placeholder: "Buscar por DNI o nombre" });
  const chips = h("div", { class: "chips", role: "group", "aria-label": "Filtrar por riesgo" });
  const cuerpoTabla = h("tbody");
  const resumen = h("span");
  const anterior = h("button", { class: "btn btn-borde btn-chico", type: "button",
    onClick: () => { st.desplazamiento -= TAMANO; cargar(); } }, icono("atras", 16), "Anterior");
  const siguiente = h("button", { class: "btn btn-borde btn-chico", type: "button",
    onClick: () => { st.desplazamiento += TAMANO; cargar(); } }, "Siguiente", icono("adelante", 16));
  const vacio = h("div", { class: "vacio", hidden: true }, icono("buscar", 36),
    h("h3", {}, "Sin resultados"), h("p", {}, "Prueba con otro DNI, otro nombre o quita el filtro."));
  const tabla = h("div", { class: "tabla-caja" },
    h("table", { class: "tabla" },
      h("thead", {}, h("tr", {}, h("th", {}, "DNI"), h("th", {}, "Nombre"),
        h("th", { class: "num" }, "Score"), h("th", {}, "Riesgo"), h("th", {}))),
      cuerpoTabla),
    vacio);

  function chip(texto, valor, color) {
    return h("button", { class: "chip", type: "button", "aria-pressed": String(st.riesgo === valor),
      style: color ? { "--c": color } : {},
      onClick: () => { st.riesgo = valor; st.desplazamiento = 0; pintarChips(); cargar(); } },
    color ? h("span", { class: "punto" }) : null, texto);
  }
  function pintarChips() {
    limpiar(chips).append(chip("Todos", ""), ...ctx.rangos.map((r) => chip(r.riesgo, r.riesgo, r.color)));
  }

  function fila(c) {
    return h("tr", {},
      h("td", { class: "mono" }, c.dni),
      h("td", {}, c.nombre),
      h("td", { class: "num" }, String(c.score),
        h("span", { class: "barrita" }, h("i", { style: { width: `${c.score / 10}%`, "--c": c.color } }))),
      h("td", {}, pildoraRiesgo(c)),
      h("td", { class: "acciones" },
        h("button", { class: "btn-icono", type: "button", title: "Copiar DNI", "aria-label": "Copiar DNI",
          onClick: () => copiar(c.dni, "DNI copiado") }, icono("copiar", 16)),
        h("button", { class: "btn-icono", type: "button", title: "Editar", "aria-label": "Editar cliente",
          onClick: () => formulario(c) }, icono("editar", 16)),
        h("button", { class: "btn-icono peligro", type: "button", title: "Eliminar",
          "aria-label": "Eliminar cliente", onClick: () => eliminar(c) }, icono("borrar", 16))));
  }

  async function cargar() {
    const peticion = ++st.peticion;
    const respuesta = await llamar("clientes_buscar", st.texto, st.riesgo || null, TAMANO,
      st.desplazamiento);
    if (peticion !== st.peticion) return;
    if (!respuesta.ok) { avisar(respuesta.error, "error"); return; }
    const { filas, total } = respuesta.data;
    st.total = total;
    limpiar(cuerpoTabla).append(...filas.map(fila));
    vacio.hidden = filas.length > 0;
    const desde = filas.length ? st.desplazamiento + 1 : 0;
    resumen.textContent = `Mostrando ${numero(desde)}–${numero(st.desplazamiento + filas.length)} de ${numero(total)}`;
    anterior.disabled = st.desplazamiento === 0;
    siguiente.disabled = st.desplazamiento + TAMANO >= total;
  }

  async function eliminar(c) {
    const acepta = await confirmar({ titulo: "Eliminar cliente",
      mensaje: `¿Eliminar a ${c.nombre} (DNI ${c.dni})? Esta acción no se puede deshacer.`,
      aceptar: "Eliminar", peligro: true });
    if (!acepta) return;
    const respuesta = await llamar("cliente_eliminar", c.dni);
    if (!respuesta.ok) { avisar(respuesta.error, "error"); return; }
    avisar("Cliente eliminado", "ok");
    cargar();
  }

  function formulario(cliente, dniInicial = "") {
    const edicion = Boolean(cliente);
    const dni = h("input", { class: "entrada mono", id: "c-dni", inputmode: "numeric", maxlength: 8,
      autocomplete: "off", value: cliente?.dni || dniInicial, readonly: edicion });
    const nombre = h("input", { class: "entrada", id: "c-nombre", autocomplete: "off",
      placeholder: "Nombres y apellidos", value: cliente?.nombre || "" });
    const score = h("input", { class: "entrada mono", id: "c-score", inputmode: "numeric", maxlength: 4,
      autocomplete: "off", placeholder: "0 – 1000", value: cliente ? String(cliente.score) : "" });
    const ayudaDni = h("p", { class: "ayuda" });
    const vistaScore = h("div", { class: "score-vista" });
    const error = h("p", { class: "ayuda error", role: "alert" });

    const revisarDni = debounce(async () => {
      if (edicion) return;
      const valor = dni.value;
      if (valor.length !== 8) { ayudaDni.textContent = ""; return; }
      const respuesta = await llamar("cliente_existe", valor);
      if (valor !== dni.value || !respuesta.ok) return;
      ayudaDni.className = `ayuda ${respuesta.data ? "error" : "ok"}`;
      ayudaDni.textContent = respuesta.data ? "El DNI ya está registrado." : "DNI disponible.";
    }, 180);
    const revisarScore = debounce(async () => {
      const valor = score.value;
      const respuesta = valor ? await llamar("cliente_clasificar", valor) : { ok: true, data: null };
      if (valor !== score.value) return;
      limpiar(vistaScore);
      if (respuesta.ok && respuesta.data) vistaScore.append(pildoraRiesgo(
        { ...respuesta.data, riesgo: respuesta.data.riesgo }));
    }, 120);

    dni.addEventListener("input", () => { dni.value = dni.value.replace(/\D/g, "").slice(0, 8); revisarDni(); });
    score.addEventListener("input", () => { score.value = score.value.replace(/\D/g, "").slice(0, 4); revisarScore(); });

    const enviar = async () => {
      error.textContent = "";
      guardar.disabled = true;
      const respuesta = await llamar(edicion ? "cliente_actualizar" : "cliente_crear",
        dni.value, nombre.value, score.value);
      guardar.disabled = false;
      if (!respuesta.ok) { error.textContent = respuesta.error; return; }
      dialogo.close("guardado");
      avisar(edicion ? "Cliente actualizado" : "Cliente registrado", "ok");
      cargar();
    };
    const guardar = h("button", { class: "btn", type: "button", onClick: enviar }, "Guardar");
    const dialogo = abrirModal({
      titulo: edicion ? "Editar cliente" : "Nuevo cliente",
      cuerpo: h("form", { class: "modal-cuerpo", style: { padding: "0" }, novalidate: true,
        onSubmit: (evento) => { evento.preventDefault(); enviar(); } },
      h("div", { class: "campo" }, h("label", { for: "c-dni" }, "DNI"), dni, ayudaDni),
      h("div", { class: "campo" }, h("label", { for: "c-nombre" }, "Nombre completo"), nombre),
      h("div", { class: "campo" }, h("label", { for: "c-score" }, "Score (0 a 1000)"), score, vistaScore),
      error),
      pie: [h("button", { class: "btn btn-borde", type: "button",
        onClick: () => dialogo.close("cancelar") }, "Cancelar"), guardar],
    });
    revisarScore();
    (edicion ? nombre : dni.value ? nombre : dni).focus();
  }

  buscador.addEventListener("input", debounce(() => {
    st.texto = buscador.value.trim();
    st.desplazamiento = 0;
    cargar();
  }, 250));

  raiz.append(
    h("header", { class: "vista-cab" }, h("span", { class: "etiqueta" }, "04 · Clientes"),
      h("h1", {}, "Clientes"),
      h("p", { class: "sub" }, "Busca, filtra y administra los clientes y su score.")),
    h("div", { class: "herramientas" },
      h("div", { class: "buscador" }, icono("buscar", 18), buscador), chips,
      h("button", { class: "btn", type: "button", onClick: () => formulario(null) },
        icono("mas", 18), "Nuevo cliente")),
    h("section", { class: "tarjeta", style: { overflow: "hidden" } }, tabla,
      h("div", { class: "pie-tabla" }, resumen, h("div", { class: "paginas" }, anterior, siguiente))));
  pintarChips();
  await cargar();
  if (ctx.params.nuevoDni) formulario(null, ctx.params.nuevoDni);
}
