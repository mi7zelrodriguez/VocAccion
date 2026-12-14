// T15b: 19 carreras. Lista plegable en la barra, resumen con las 5 primeras y «Ver las demás»,
// impresión con todas y consultas guardadas con carreras que ya no están en el catálogo.

import { afterEach, beforeEach, describe, expect, it } from "vitest";
import {
  $, cargarPagina, crearServidor, escribirYEnviar, fixture, importarApp, prepararArranque,
} from "./ayudas.js";

const ID = "sesion-de-prueba";
const CLAVE_HISTORIAL = "vocaccion.consultas.v1";

const resumen = () => $("resultados").querySelector(".vista-resumen");
const carrerasDelResumen = () => [...resumen().querySelectorAll(".carrera-nombre, .fila-nombre")];
const visibles = () => carrerasDelResumen().filter((nodo) => !nodo.closest("[hidden]"));
const botonDemas = () => resumen().querySelector(".ver-demas");

/** Respuesta de resultados con las n primeras carreras del catálogo, las `empatadas` primeras
 *  unidas por empate. */
function resultados(n, empatadas = 0) {
  const respuesta = fixture("mensaje_resultados");
  const modelo = respuesta.resultados.nucleo[0];
  respuesta.resultados.nucleo = Object.entries(fixture("etiquetas").carreras).slice(0, n)
    .map(([carrera, nombre], i) => ({
      ...modelo, carrera, nombre, base: i < empatadas ? 0.9 : 0.8 - i / 100,
      etiquetas: i < empatadas ? ["empate"] : [], nota: null,
    }));
  return respuesta;
}

describe("catálogo de 19 carreras", () => {
  let servidor;

  beforeEach(() => {
    cargarPagina();
    servidor = crearServidor();
  });

  afterEach(() => servidor.comprobar());

  async function mostrar(respuesta) {
    prepararArranque(servidor);
    await importarApp();
    servidor
      .responder("POST /mensaje", { cuerpo: respuesta })
      .responder(`GET /sesion/${ID}`, { cuerpo: { ...fixture("estado_sesion"), session_id: ID } });
    await escribirYEnviar("me gusta programar");
  }

  it("la lista de la barra está plegada y dice cuántas son", async () => {
    prepararArranque(servidor);
    await importarApp();
    const plegable = $("lista-carreras").closest("details");
    expect(plegable.open).toBe(false);
    expect(plegable.querySelector("summary").textContent).toBe("Carreras (19)");
    expect($("lista-carreras").childElementCount).toBe(19);
  });

  it.each([0, 3, 13])("19 resultados (%i empatadas): 5 a la vista, en el orden en que llegan", async (empatadas) => {
    const respuesta = resultados(19, empatadas);
    const nombres = respuesta.resultados.nucleo.map((item) => item.nombre);
    await mostrar(respuesta);

    expect(visibles().map((nodo) => nodo.textContent)).toEqual(nombres.slice(0, 5));
    expect(carrerasDelResumen().map((nodo) => nodo.textContent)).toEqual(nombres);
    expect(botonDemas().textContent).toBe("Ver las demás (14)");

    botonDemas().click();
    expect(visibles().map((nodo) => nodo.textContent)).toEqual(nombres);
    expect(botonDemas()).toBeNull();
  });

  it("con 5 o menos no hay botón", async () => {
    await mostrar(resultados(5));
    expect(botonDemas()).toBeNull();
    expect(visibles()).toHaveLength(5);
  });

  it("al imprimir salen todas y después se vuelven a plegar", async () => {
    await mostrar(resultados(19, 13));
    window.dispatchEvent(new Event("beforeprint"));
    expect(visibles()).toHaveLength(19);
    window.dispatchEvent(new Event("afterprint"));
    expect(visibles()).toHaveLength(5);
  });

  it("una consulta guardada con carreras que salieron del catálogo se sigue abriendo", async () => {
    const antigua = fixture("mensaje_resultados").resultados;
    const modelo = antigua.nucleo[0];
    antigua.nucleo = [
      { ...modelo, carrera: "administracion", nombre: "Administración", etiquetas: [], nota: null },
      { ...modelo, carrera: "diseno_grafico", nombre: "Diseño Profesional Gráfico", etiquetas: [], nota: null },
    ];
    antigua.insuficientes = [];
    window.localStorage.setItem(CLAVE_HISTORIAL, JSON.stringify([
      { id: "vieja", fecha: "2026-12-01T10:00:00Z", resultados: antigua, creencias: {} },
    ]));
    prepararArranque(servidor);
    await importarApp();

    $("lista-consultas").querySelector("button").click();

    const texto = $("antigua-resultados").textContent;
    expect($("antigua").hidden).toBe(false);
    expect(texto).toContain("Administración");
    expect(texto).toContain("Diseño Profesional Gráfico");
  });
});
