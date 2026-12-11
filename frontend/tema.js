// Se carga en <head> sin defer para aplicar el modo guardado antes de pintar (sin parpadeo).
// Sin elección guardada, manda prefers-color-scheme (tokens.css).
(function () {
  "use strict";
  var guardado = null;
  try {
    guardado = window.localStorage.getItem("vocaccion.tema");
  } catch (error) {
    guardado = null;
  }
  if (guardado === "claro" || guardado === "oscuro") {
    document.documentElement.setAttribute("data-tema", guardado);
  }
})();
