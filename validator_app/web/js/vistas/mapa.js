// Mapa de Perú (OpenStreetMap + Leaflet) con capas importadas de KMZ/KML o de Google My Maps.
import { h, limpiar, avisar, copiar } from "../util.js";
import { icono } from "../iconos.js";
import { llamar, pedir } from "../api.js";
import { confirmar } from "../modal.js";

const L = window.L;
const LIMA = [-12.0464, -77.0428];
const COLOR_DEFECTO = "#3388ff";

// Estilo Leaflet de un elemento del KML, atenuado por la opacidad que eligió el usuario.
function estilo(elemento, opacidad) {
  const e = elemento.properties.estilo || {};
  const tipo = elemento.geometry.type;
  if (tipo === "Point") {
    return { radius: 7, color: "#ffffff", weight: 2, opacity: opacidad,
      fillColor: e.color || COLOR_DEFECTO, fillOpacity: 0.95 * opacidad };
  }
  const base = { color: e.color || COLOR_DEFECTO, weight: e.weight || 3,
    opacity: (e.opacity ?? 1) * opacidad };
  if (tipo === "Polygon") {
    Object.assign(base, { fill: e.fill !== false, stroke: e.stroke !== false,
      fillColor: e.fillColor || base.color, fillOpacity: (e.fillOpacity ?? 0.25) * opacidad });
  }
  return base;
}

function colorMuestra(capa) {
  const e = capa.geojson.features[0]?.properties.estilo || {};
  return e.fillColor || e.color || COLOR_DEFECTO;
}

function contenidoElemento(elemento) {
  const { nombre, descripcion } = elemento.properties;
  return h("div", {}, h("div", { class: "feature-titulo" }, nombre || "Sin nombre"),
    descripcion ? h("div", { class: "feature-texto" }, descripcion) : h("div", { style: { height: "1rem" } }));
}

export async function montar(raiz, ctx) {
  const config = await pedir("mapa_config");
  const [norte, oeste, sur, este] = config.bbox;
  const limites = L.latLngBounds([sur, oeste], [norte, este]);
  const capas = new Map(); // id -> { meta, grupo, opacidad }

  // ---------- estructura ----------
  const lienzo = h("div", { id: "mapa" });
  const entradaBusqueda = h("input", { class: "entrada", type: "search", autocomplete: "off",
    placeholder: "Buscar una dirección en Perú", "aria-label": "Buscar dirección" });
  const botonBuscar = h("button", { class: "btn btn-chico", type: "submit", "aria-label": "Buscar",
    style: { height: "40px" } }, icono("buscar", 18));
  const resultados = h("ul", { class: "resultados-busqueda", hidden: true });
  const listaCapas = h("ul", { class: "capas-lista" });
  const cuenta = h("span", { class: "cuenta" });
  const entradaUrl = h("input", { class: "entrada mono", type: "url", autocomplete: "off",
    placeholder: "https://www.google.com/maps/d/…", "aria-label": "Enlace de Google My Maps" });
  const botonUrl = h("button", { class: "btn btn-chico", type: "submit" }, "Descargar");
  const formUrl = h("form", { class: "form-url", hidden: true, novalidate: true },
    h("div", { class: "fila" }, entradaUrl, botonUrl),
    h("p", { class: "ayuda" }, "El mapa debe estar compartido para «cualquier persona con el enlace»."));
  const cuerpoCapas = h("div", { class: "capas-cuerpo" });
  const botonArchivo = h("button", { class: "btn btn-borde btn-chico", type: "button" },
    icono("subir", 16), "Abrir KMZ/KML");
  const botonMyMaps = h("button", { class: "btn btn-borde btn-chico", type: "button" },
    icono("enlace", 16), "Desde My Maps");
  let plegado = false;
  const botonPlegar = h("button", { class: "btn-icono", type: "button", "aria-label": "Plegar panel" },
    icono("capas", 18));

  cuerpoCapas.append(h("div", { class: "capas-acciones" }, botonArchivo, botonMyMaps), formUrl, listaCapas);
  const panelCapas = h("section", { class: "panel-flotante mapa-capas", "aria-label": "Capas del mapa" },
    h("div", { class: "capas-cab" }, h("h2", {}, icono("capas", 20), "Capas"), cuenta, botonPlegar),
    cuerpoCapas);
  const panelBusqueda = h("section", { class: "panel-flotante mapa-busqueda" },
    h("form", { novalidate: true, id: "form-busqueda" }, entradaBusqueda, botonBuscar), resultados);
  raiz.append(h("div", { class: "mapa-pagina" }, lienzo, panelBusqueda, panelCapas));

  // ---------- mapa ----------
  const mapa = L.map(lienzo, { maxBounds: limites, maxBoundsViscosity: 1, minZoom: 5,
    zoomControl: false, attributionControl: false, preferCanvas: true });
  L.control.zoom({ position: "bottomright", zoomInTitle: "Acercar", zoomOutTitle: "Alejar" }).addTo(mapa);
  L.control.attribution({ position: "bottomleft", prefix: false }).addTo(mapa);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, bounds: limites,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' })
    .addTo(mapa);

  const marcador = L.marker(LIMA, { interactive: false, keyboard: false,
    icon: L.divIcon({ className: "pin", html: "<span></span>", iconSize: [28, 36], iconAnchor: [14, 36] }) });
  // el globo se eleva sobre el alfiler (36 px de alto) para no taparlo
  const globo = L.popup({ maxWidth: 300, autoPanPadding: [30, 30], offset: [0, -34] });
  mapa.on("popupclose", (evento) => { if (evento.popup === globo) marcador.remove(); });

  // ---------- punto elegido ----------
  function abrirPunto(latlng) {
    const lat = Number(latlng.lat.toFixed(6));
    const lon = Number(latlng.lng.toFixed(6));
    const texto = `${lat}, ${lon}`;
    marcador.setLatLng(latlng).addTo(mapa);
    const zonas = h("div", { class: "punto-capas" }, h("span", { class: "punto-nota" }, "Buscando capas…"));
    globo.setLatLng(latlng).setContent(h("div", { class: "punto-info" },
      h("div", { class: "punto-coords" }, h("code", {}, texto),
        h("button", { class: "btn-icono", type: "button", "aria-label": "Copiar coordenadas",
          onClick: () => copiar(texto, "Coordenadas copiadas") }, icono("copiar", 16))),
      zonas,
      h("button", { class: "btn btn-bloque btn-chico", type: "button",
        onClick: () => ctx.navegar("validar", { coordenadas: texto }) },
      icono("validar", 16), "Validar esta ubicación"))).openOn(mapa);
    llamar("mapa_en_punto", lat, lon).then((respuesta) => {
      limpiar(zonas);
      if (!respuesta.ok) { zonas.append(h("span", { class: "punto-nota" }, respuesta.error)); return; }
      if (respuesta.data.length > 0) {
        zonas.append(...respuesta.data.map((z) => h("div", { class: "punto-capa" },
          h("b", {}, z.nombre || "Sin nombre"),
          h("small", {}, z.descripcion ? `${z.capa} · ${z.descripcion}` : z.capa))));
      } else if (capas.size === 0) {
        zonas.append(h("span", { class: "punto-nota" }, "Aún no hay capas cargadas."));
      } else {
        zonas.append(h("span", { class: "punto-nota" },
          "Este punto no cae dentro de ningún polígono de las capas visibles."));
      }
    });
  }

  mapa.on("click", (evento) => { resultados.hidden = true; abrirPunto(evento.latlng); });

  // ---------- capas ----------
  function crearGrupo(capa, opacidad) {
    return L.geoJSON(capa.geojson, {
      style: (elemento) => estilo(elemento, opacidad),
      pointToLayer: (elemento, latlng) => L.circleMarker(latlng, estilo(elemento, opacidad)),
      onEachFeature: (elemento, capaLeaflet) => {
        if (elemento.geometry.type === "Polygon") return;
        capaLeaflet.options.bubblingMouseEvents = false;
        capaLeaflet.bindTooltip(h("span", {}, elemento.properties.nombre || "Sin nombre"), { sticky: true });
        capaLeaflet.bindPopup(contenidoElemento(elemento), { maxWidth: 300 });
      },
    });
  }

  function pintarCapas() {
    cuenta.textContent = capas.size ? `${capas.size} cargada(s)` : "";
    limpiar(listaCapas);
    if (capas.size === 0) {
      listaCapas.append(h("li", { class: "capas-vacio" }, icono("capas", 28),
        "Aún no hay capas. Abre un archivo KMZ/KML o descarga un mapa de My Maps."));
      return;
    }
    for (const [id, entrada] of capas) {
      const { meta } = entrada;
      const visible = h("input", { type: "checkbox", checked: meta.visible,
        "aria-label": `Mostrar ${meta.nombre}`,
        onChange: async (evento) => {
          const marcar = evento.target.checked;
          const respuesta = await llamar("mapa_visible", id, marcar);
          if (!respuesta.ok) { avisar(respuesta.error, "error"); evento.target.checked = !marcar; return; }
          meta.visible = marcar;
          if (marcar) entrada.grupo.addTo(mapa); else entrada.grupo.remove();
        } });
      const opacidad = h("input", { type: "range", min: 10, max: 100, value: Math.round(entrada.opacidad * 100),
        "aria-label": `Opacidad de ${meta.nombre}`,
        onInput: (evento) => {
          entrada.opacidad = evento.target.value / 100;
          entrada.grupo.setStyle((elemento) => estilo(elemento, entrada.opacidad));
        } });
      listaCapas.append(h("li", { class: "capa-item" },
        h("div", { class: "capa-fila" },
          h("label", { class: "interruptor" }, visible, h("span", {})),
          h("span", { class: "capa-muestra", style: { "--c": colorMuestra(meta) } }),
          h("div", { class: "capa-datos" }, h("b", { title: meta.nombre }, meta.nombre),
            h("small", { title: meta.origen }, `${meta.elementos} elemento(s) · ${meta.origen}`)),
          h("button", { class: "btn-icono", type: "button", title: "Ir a la capa", "aria-label": "Ir a la capa",
            onClick: () => irA(entrada.grupo) }, icono("objetivo", 16)),
          h("button", { class: "btn-icono peligro", type: "button", title: "Quitar capa",
            "aria-label": "Quitar capa", onClick: () => quitar(id, meta) }, icono("borrar", 16))),
        h("div", { class: "capa-opacidad" }, "Opacidad", opacidad)));
    }
  }

  function irA(grupo) {
    const limitesCapa = grupo.getBounds();
    if (!limitesCapa.isValid()) return;
    if (!limites.intersects(limitesCapa)) {
      avisar("Esta capa queda fuera de Perú: el mapa no puede mostrarla.", "alerta");
      return;
    }
    mapa.fitBounds(limitesCapa.pad(0.1));
  }

  async function cargarCapas() {
    const guardadas = await pedir("mapa_capas");
    const ids = new Set(guardadas.map((c) => c.id));
    for (const [id, entrada] of capas) {
      if (!ids.has(id)) { entrada.grupo.remove(); capas.delete(id); }
    }
    for (const meta of guardadas) {
      const existente = capas.get(meta.id);
      if (existente) { existente.meta = meta; continue; }
      const grupo = crearGrupo(meta, 1);
      if (meta.visible) grupo.addTo(mapa);
      capas.set(meta.id, { meta, grupo, opacidad: 1 });
    }
    pintarCapas();
  }

  async function quitar(id, meta) {
    const acepta = await confirmar({ titulo: "Quitar capa", mensaje: `¿Quitar la capa «${meta.nombre}»?`,
      aceptar: "Quitar", peligro: true });
    if (!acepta) return;
    const respuesta = await llamar("mapa_quitar", id);
    if (!respuesta.ok) { avisar(respuesta.error, "error"); return; }
    capas.get(id)?.grupo.remove();
    capas.delete(id);
    pintarCapas();
  }

  async function tras(importacion) {
    const respuesta = await importacion;
    if (!respuesta.ok) { avisar(respuesta.error, "error"); return false; }
    if (!respuesta.data) return false; // el usuario canceló el diálogo
    const nuevas = respuesta.data;
    await cargarCapas();
    const omitidos = nuevas.reduce((suma, c) => suma + c.omitidos, 0);
    avisar(`${nuevas.length} capa(s) importada(s)`
      + (omitidos ? ` · ${omitidos} elemento(s) omitidos por datos no válidos` : ""),
    omitidos ? "alerta" : "ok");
    const area = L.featureGroup(nuevas.map((c) => capas.get(c.id)?.grupo).filter(Boolean)).getBounds();
    if (area.isValid() && limites.intersects(area)) mapa.fitBounds(area.pad(0.1));
    else if (area.isValid()) avisar("La capa queda fuera de Perú: el mapa no puede mostrarla.", "alerta");
    return true;
  }

  botonArchivo.addEventListener("click", async () => {
    botonArchivo.disabled = true;
    await tras(llamar("mapa_importar_archivo"));
    botonArchivo.disabled = false;
  });
  botonMyMaps.addEventListener("click", () => {
    formUrl.hidden = !formUrl.hidden;
    if (!formUrl.hidden) entradaUrl.focus();
  });
  formUrl.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    botonUrl.disabled = true;
    botonUrl.replaceChildren(h("span", { class: "giro" }));
    if (await tras(llamar("mapa_importar_url", entradaUrl.value))) {
      entradaUrl.value = "";
      formUrl.hidden = true;
    }
    botonUrl.disabled = false;
    botonUrl.replaceChildren("Descargar");
  });
  botonPlegar.addEventListener("click", () => {
    plegado = !plegado;
    cuerpoCapas.hidden = plegado;
  });

  // ---------- búsqueda de direcciones ----------
  function pintarResultados(lista) {
    limpiar(resultados);
    resultados.hidden = false;
    if (lista.length === 0) {
      resultados.append(h("li", { class: "nada" }, "Sin resultados en Perú."));
      return;
    }
    resultados.append(...lista.map((r) => h("li", {}, h("button", { type: "button",
      onClick: () => {
        resultados.hidden = true;
        mapa.setView([r.lat, r.lon], 17);
        abrirPunto(L.latLng(r.lat, r.lon));
      } }, icono("pin", 16), r.nombre))));
  }
  panelBusqueda.querySelector("form").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    botonBuscar.disabled = true;
    const respuesta = await llamar("mapa_buscar", entradaBusqueda.value);
    botonBuscar.disabled = false;
    if (!respuesta.ok) { avisar(respuesta.error, "error"); return; }
    pintarResultados(respuesta.data);
  });
  entradaBusqueda.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape") resultados.hidden = true;
  });

  // ---------- arranque ----------
  // Las capas se cargan antes de abrir el punto inicial para que el globo ya las conozca.
  await cargarCapas();
  const { lat, lon } = ctx.params;
  if (Number.isFinite(lat) && Number.isFinite(lon)) {
    mapa.setView([lat, lon], 17);
    abrirPunto(L.latLng(lat, lon));
  } else {
    mapa.setView(LIMA, 11);
  }
  requestAnimationFrame(() => mapa.invalidateSize());
  return () => mapa.remove();
}
