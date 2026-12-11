// Panel "trazo": dibuja las creencias de GET /sesion/{id} como dos hilos con nudos.
// Intereses en el hilo del gusto (●), habilidades en el de la práctica (■).
// Los niveles 0 no se dibujan y "desconocido" nunca se muestra como cero.

import { crear, prefiereSinMovimiento, simbolo } from "./dom.js";

const NIVEL_DESCONOCIDO = "desconocido";
const TAMANO_NUDO_BASE_PX = 6;
const TAMANO_NUDO_PASO_PX = 3;

function tamanoNudo(nivel) {
  return `${TAMANO_NUDO_BASE_PX + nivel * TAMANO_NUDO_PASO_PX}px`;
}

function nudo(nombre, nivel, esNuevo) {
  const marca = crear("span", { clase: "nudo-marca", atributos: { "aria-hidden": "true" } });
  marca.style.width = tamanoNudo(nivel);
  marca.style.height = tamanoNudo(nivel);
  return crear("li", { clase: esNuevo ? "nudo nudo-nuevo" : "nudo" }, [
    marca,
    crear("span", { clase: "nudo-nombre", texto: nombre }),
    crear("span", { clase: "nudo-nivel", texto: `nivel ${nivel}` }),
  ]);
}

function hilo({ clase, caracter, titulo, valores, nombres, vistos, tipo }) {
  const nudos = crear("ol", { clase: "nudos" });
  for (const [atomo, nivel] of Object.entries(valores)) {
    if (typeof nivel !== "number" || nivel <= 0) continue;
    const clave = `${tipo}:${atomo}`;
    const esNuevo = vistos !== null && !vistos.has(clave);
    nudos.append(nudo(nombres[atomo] ?? atomo, nivel, esNuevo));
  }
  const encabezado = crear("h3", { clase: "hilo-titulo" }, [
    simbolo(caracter, clase),
    document.createTextNode(` ${titulo}`),
  ]);
  return { seccion: crear("section", { clase: `hilo hilo-${clase}` }, [encabezado, nudos]), nudos };
}

function sinInformacion(habilidades, nombres) {
  const desconocidas = Object.entries(habilidades)
    .filter(([, nivel]) => nivel === NIVEL_DESCONOCIDO)
    .map(([atomo]) => nombres[atomo] ?? atomo);
  if (desconocidas.length === 0) return null;
  return crear("p", { clase: "sin-informacion", texto: `Sin información: ${desconocidas.join(", ")}` });
}

function listaContexto(creencias, etiquetas) {
  const filas = [];
  const metas = (creencias.metas ?? []).map((meta) => etiquetas.metas[meta] ?? meta);
  if (metas.length) filas.push(["Metas", metas.join(", ")]);
  if (creencias.formacion) {
    filas.push(["Formación", etiquetas.formacion[creencias.formacion] ?? creencias.formacion]);
  }
  if (creencias.movilidad) {
    filas.push(["Dónde estudiar", etiquetas.movilidad[creencias.movilidad] ?? creencias.movilidad]);
  }
  if (filas.length === 0) return null;
  const lista = crear("dl", { clase: "trazo-contexto" });
  for (const [termino, valor] of filas) {
    lista.append(crear("dt", { texto: termino }), crear("dd", { texto: valor }));
  }
  return lista;
}

/** Crea el panel en `contenedor`; `actualizar(creencias)` lo redibuja tras cada turno.
 *  `mostrarFijo(creencias)` dibuja otras creencias (consulta guardada) sin animar ni
 *  alterar lo ya visto de la consulta actual. */
export function crearTrazo(contenedor, etiquetas) {
  let vistos = new Set();

  function dibujar(creencias, animar) {
    const intereses = creencias.intereses ?? {};
    const habilidades = creencias.habilidades ?? {};
    const gusto = hilo({
      clase: "gusto", caracter: "●", titulo: "Lo que te gusta", tipo: "interes",
      valores: intereses, nombres: etiquetas.areas, vistos: animar ? vistos : null,
    });
    const practica = hilo({
      clase: "practica", caracter: "■", titulo: "Lo que ya haces", tipo: "habilidad",
      valores: habilidades, nombres: etiquetas.habilidades, vistos: animar ? vistos : null,
    });
    const desconocidas = sinInformacion(habilidades, etiquetas.habilidades);
    if (desconocidas) practica.seccion.append(desconocidas);
    const contexto = listaContexto(creencias, etiquetas);
    const hayNudos = gusto.nudos.childElementCount + practica.nudos.childElementCount > 0;
    const vacio = !hayNudos && !desconocidas && !contexto;
    const hilos = crear("div", { clase: vacio ? "hilos hilos-vacios" : "hilos" }, [
      gusto.seccion,
      practica.seccion,
    ]);
    const partes = [hilos];
    if (vacio) partes.push(crear("p", { clase: "trazo-vacio", texto: "Aquí aparecerá lo que entienda de ti" }));
    if (contexto) partes.push(contexto);
    contenedor.replaceChildren(...partes);
  }

  function actualizar(creencias = {}) {
    dibujar(creencias, !prefiereSinMovimiento());
    vistos = clavesDibujadas(creencias.intereses ?? {}, creencias.habilidades ?? {});
  }

  function mostrarFijo(creencias = {}) {
    dibujar(creencias, false);
  }

  function reiniciar() {
    vistos = new Set();
    actualizar({});
  }

  return { actualizar, mostrarFijo, reiniciar };
}

function clavesDibujadas(intereses, habilidades) {
  const claves = new Set();
  for (const [atomo, nivel] of Object.entries(intereses)) {
    if (typeof nivel === "number" && nivel > 0) claves.add(`interes:${atomo}`);
  }
  for (const [atomo, nivel] of Object.entries(habilidades)) {
    if (typeof nivel === "number" && nivel > 0) claves.add(`habilidad:${atomo}`);
  }
  return claves;
}
