// Aplica el tema guardado (o el del sistema) antes de pintar, para evitar un destello.
(function () {
  var tema = null;
  try { tema = localStorage.getItem("jsc-tema"); } catch (e) { /* sin almacenamiento */ }
  if (tema !== "claro" && tema !== "oscuro") {
    tema = matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro";
  }
  document.documentElement.dataset.tema = tema;
})();
