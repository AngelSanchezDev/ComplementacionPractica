// Puente con Python. Dentro de la aplicación usa `window.pywebview.api`; con `?dev=1`
// (servidor de desarrollo, solo para pruebas) llama a `/api/<accion>` por HTTP.

const DESARROLLO = new URLSearchParams(location.search).has("dev");

export function listo() {
  if (DESARROLLO || window.pywebview?.api) return Promise.resolve();
  return new Promise((resolver) =>
    window.addEventListener("pywebviewready", resolver, { once: true }));
}

export async function llamar(nombre, ...args) {
  try {
    if (DESARROLLO) {
      const respuesta = await fetch(`/api/${nombre}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ args }),
      });
      return await respuesta.json();
    }
    return await window.pywebview.api[nombre](...args);
  } catch {
    return { ok: false, error: "No se pudo comunicar con la aplicación.", codigo: "ERR_PUENTE" };
  }
}

export class ErrorApi extends Error {
  constructor(respuesta) {
    super(respuesta.error);
    this.codigo = respuesta.codigo;
  }
}

// Como `llamar`, pero devuelve solo los datos y lanza ErrorApi si algo falla.
export async function pedir(nombre, ...args) {
  const respuesta = await llamar(nombre, ...args);
  if (!respuesta.ok) throw new ErrorApi(respuesta);
  return respuesta.data;
}
