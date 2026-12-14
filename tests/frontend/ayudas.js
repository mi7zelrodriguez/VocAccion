// Ayudas de los tests del frontend (T12): página real, fetch simulado sin red y espera activa.
// Nada de esto reimplementa lógica de app.js: solo prepara el navegador que app.js espera.

import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, vi } from "vitest";

// Rutas con node:path: en jsdom el URL global es el de jsdom, que fileURLToPath no acepta.
const DIR_TESTS = dirname(fileURLToPath(import.meta.url));
const RUTA_INDEX = join(DIR_TESTS, "..", "..", "frontend", "index.html");
const DIR_FIXTURES = join(DIR_TESTS, "fixtures");
// Capturado antes de cualquier reloj falso: la espera activa no debe mover el tiempo simulado.
const siguienteVuelta = globalThis.setImmediate.bind(globalThis);
const VUELTAS_MAXIMAS = 500;

/** Copia nueva de una fixture generada por scripts/generar_fixtures_frontend.py. */
export function fixture(nombre) {
  return JSON.parse(readFileSync(join(DIR_FIXTURES, `${nombre}.json`), "utf-8"));
}

/** Pone el <body> real de frontend/index.html y simula lo que jsdom no trae. */
export function cargarPagina() {
  const html = readFileSync(RUTA_INDEX, "utf-8");
  const documento = new DOMParser().parseFromString(html, "text/html");
  document.body.replaceChildren(...[...documento.body.childNodes].map((nodo) => document.importNode(nodo, true)));
  window.localStorage.clear();
  vi.stubGlobal("matchMedia", (consulta) => ({
    media: consulta,
    matches: false,
    addEventListener() {},
    removeEventListener() {},
    addListener() {},
    removeListener() {},
  }));
  vi.stubGlobal("requestAnimationFrame", (llamada) => siguienteVuelta(() => llamada(Date.now())));
  vi.stubGlobal("scrollTo", () => {});
  Element.prototype.scrollIntoView = () => {};
  Element.prototype.scrollTo = () => {};
}

/**
 * fetch simulado. Cada clave «MÉTODO ruta» tiene una cola de respuestas; una petición sin
 * respuesta prevista se apunta en `inesperadas` (lanzar no basta: api.js convertiría el error
 * en un fallo de red y el test seguiría) y `comprobar()` la hace fallar.
 * Respuesta: {estado, cuerpo, cabeceras} o {red: true} (fetch rechaza, como sin conexión).
 */
export function crearServidor() {
  const colas = new Map();
  const llamadas = [];
  const inesperadas = [];

  const fetch = vi.fn(async (ruta, opciones = {}) => {
    const clave = `${opciones.method ?? "GET"} ${ruta}`;
    const cuerpo = opciones.body === undefined ? undefined : JSON.parse(opciones.body);
    llamadas.push({ clave, cuerpo });
    const respuesta = colas.get(clave)?.shift();
    if (!respuesta) {
      inesperadas.push(clave);
      throw new TypeError(`petición no prevista: ${clave}`);
    }
    if (respuesta.red) throw new TypeError("Failed to fetch");
    const estado = respuesta.estado ?? 200;
    const texto = estado === 204 || respuesta.cuerpo === undefined ? null : JSON.stringify(respuesta.cuerpo);
    return new Response(texto, { status: estado, headers: respuesta.cabeceras ?? {} });
  });
  vi.stubGlobal("fetch", fetch);

  return {
    llamadas,
    /** Añade respuestas, en orden, para `clave`. */
    responder(clave, ...respuestas) {
      colas.set(clave, [...(colas.get(clave) ?? []), ...respuestas]);
      return this;
    },
    /** Llamadas hechas a `clave`, con su cuerpo JSON. */
    de(clave) {
      return llamadas.filter((llamada) => llamada.clave === clave);
    },
    /** Falla si hubo una petición no prevista. */
    comprobar() {
      expect(inesperadas, "peticiones no previstas").toEqual([]);
    },
  };
}

/** Respuestas de arranque: /etiquetas y POST /sesion con la fixture (u otra sesión). */
export function prepararArranque(servidor, sesion = fixture("sesion")) {
  return servidor
    .responder("GET /etiquetas", { cuerpo: fixture("etiquetas") })
    .responder("POST /sesion", { cuerpo: sesion });
}

/** Da vueltas al bucle de eventos (sin mover relojes falsos) hasta que `condicion()` se cumpla. */
export async function esperarHasta(condicion, descripcion = "condición") {
  for (let vuelta = 0; vuelta < VUELTAS_MAXIMAS; vuelta++) {
    if (condicion()) return;
    await new Promise((resolver) => siguienteVuelta(resolver));
  }
  throw new Error(`no se cumplió: ${descripcion}`);
}

const $ = (id) => document.getElementById(id);

/** La app no tiene ningún envío en curso. */
export const ociosa = () => $("conversacion").getAttribute("aria-busy") === "false";

/** Importa de nuevo el app.js real (se ejecuta al importarse) y espera a que acabe iniciar(). */
export async function importarApp() {
  vi.resetModules();
  await import("../../frontend/app.js");
  await esperarHasta(ociosa, "fin del arranque");
}

/** Escribe en la caja y envía con el botón, como el estudiante. */
export async function escribirYEnviar(texto) {
  $("texto").value = texto;
  $("texto").dispatchEvent(new Event("input", { bubbles: true }));
  $("btn-enviar").click();
  await esperarHasta(ociosa, "fin del turno");
}

/** Pulsa un botón y espera a que la app quede libre. */
export async function pulsar(id) {
  $(id).click();
  await esperarHasta(ociosa, `fin tras pulsar ${id}`);
}

export { $ };
