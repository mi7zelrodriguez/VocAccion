// Construcción segura del DOM: todo texto entra con textContent, nunca como HTML.

export const SVG_NS = "http://www.w3.org/2000/svg";
const PROTOCOLOS_PERMITIDOS = new Set(["http:", "https:"]);

/** Crea un elemento con clase, texto y atributos opcionales. */
export function crear(etiqueta, { clase, texto, atributos } = {}, hijos = []) {
  const elemento = document.createElement(etiqueta);
  if (clase) elemento.className = clase;
  if (texto !== undefined && texto !== null) elemento.textContent = String(texto);
  for (const [nombre, valor] of Object.entries(atributos ?? {})) {
    elemento.setAttribute(nombre, valor);
  }
  elemento.append(...hijos);
  return elemento;
}

/** Crea un elemento SVG con atributos. */
export function crearSvg(etiqueta, atributos = {}) {
  const elemento = document.createElementNS(SVG_NS, etiqueta);
  for (const [nombre, valor] of Object.entries(atributos)) {
    elemento.setAttribute(nombre, String(valor));
  }
  return elemento;
}

/** Símbolo decorativo que acompaña al texto (el color nunca va solo). */
export function simbolo(caracter, clase) {
  return crear("span", { clase: `simbolo ${clase}`, texto: caracter, atributos: { "aria-hidden": "true" } });
}

/** Devuelve la URL si su protocolo es http o https; si no, null. */
export function urlSegura(valor) {
  try {
    const url = new URL(valor);
    return PROTOCOLOS_PERMITIDOS.has(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
}

/** Enlace externo seguro, o solo el texto si la URL no es http(s). */
export function enlace(texto, url) {
  const href = urlSegura(url);
  if (!href) return crear("span", { texto });
  return crear(
    "a",
    { texto, atributos: { href, rel: "noopener noreferrer", target: "_blank" } },
    [crear("span", { clase: "vh", texto: " (se abre en otra pestaña)" })],
  );
}

export const prefiereSinMovimiento = () =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Lleva el foco a un elemento (lo hace enfocable por programa si hace falta). */
export function enfocar(elemento) {
  if (!elemento) return;
  if (!elemento.hasAttribute("tabindex") && !elemento.matches("a, button, input, textarea, summary")) {
    elemento.setAttribute("tabindex", "-1");
  }
  elemento.focus({ preventScroll: true });
  elemento.scrollIntoView({ block: "nearest", behavior: prefiereSinMovimiento() ? "auto" : "smooth" });
}
