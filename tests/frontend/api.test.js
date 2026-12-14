// api.js (T12): errores tipados por estado HTTP, sin eco del cuerpo de la respuesta.

import { afterEach, beforeEach, describe, expect, it } from "vitest";
import {
  ErrorApi, FALLO_LIMITE, FALLO_RED, FALLO_SERVIDOR, FALLO_SESION, borrarSesion, crearSesion,
  enviarMensaje,
} from "../../frontend/api.js";
import { crearServidor, fixture } from "./ayudas.js";

const SECRETO = "TEXTO_DEL_SERVIDOR_QUE_NO_DEBE_VERSE";
const ID = "sesion-de-prueba";

/** El error que lanza la promesa (falla si se resuelve). */
async function errorDe(promesa) {
  try {
    await promesa;
  } catch (error) {
    return error;
  }
  throw new Error("se esperaba un error");
}

/** Ninguna propiedad del error contiene el cuerpo que mandó el servidor. */
function sinEco(error) {
  const visible = JSON.stringify({ ...error, message: error.message, stack: error.stack });
  expect(visible).not.toContain(SECRETO);
}

describe("api.js", () => {
  let servidor;
  beforeEach(() => {
    servidor = crearServidor();
  });
  afterEach(() => servidor.comprobar());

  it("devuelve el JSON de una respuesta correcta", async () => {
    servidor.responder("POST /sesion", { cuerpo: fixture("sesion") });
    await expect(crearSesion()).resolves.toEqual(fixture("sesion"));
  });

  it("404 → FALLO_SESION, sin eco del cuerpo", async () => {
    servidor.responder("POST /mensaje", { estado: 404, cuerpo: { detalle: SECRETO } });
    const error = await errorDe(enviarMensaje(ID, { texto: "hola" }));
    expect(error).toBeInstanceOf(ErrorApi);
    expect(error.tipo).toBe(FALLO_SESION);
    sinEco(error);
  });

  it("429 con Retry-After → FALLO_LIMITE con esa espera", async () => {
    servidor.responder("POST /mensaje", {
      estado: 429, cuerpo: { detalle: SECRETO }, cabeceras: { "Retry-After": "7" },
    });
    const error = await errorDe(enviarMensaje(ID, { texto: "hola" }));
    expect(error.tipo).toBe(FALLO_LIMITE);
    expect(error.esperaS).toBe(7);
    sinEco(error);
  });

  it("429 sin Retry-After válido → espera por defecto de 60 s", async () => {
    servidor.responder("POST /mensaje", { estado: 429, cabeceras: { "Retry-After": "mañana" } });
    const error = await errorDe(enviarMensaje(ID, { texto: "hola" }));
    expect(error.tipo).toBe(FALLO_LIMITE);
    expect(error.esperaS).toBe(60);
  });

  it("500 → FALLO_SERVIDOR, sin eco del cuerpo", async () => {
    servidor.responder("POST /mensaje", { estado: 500, cuerpo: { detalle: SECRETO } });
    const error = await errorDe(enviarMensaje(ID, { texto: "hola" }));
    expect(error.tipo).toBe(FALLO_SERVIDOR);
    sinEco(error);
  });

  it("fallo de red → FALLO_RED", async () => {
    servidor.responder("POST /mensaje", { red: true });
    const error = await errorDe(enviarMensaje(ID, { texto: "hola" }));
    expect(error.tipo).toBe(FALLO_RED);
  });

  it("envía session_id y la entrada como JSON", async () => {
    servidor.responder("POST /mensaje", { cuerpo: fixture("mensaje_intereses") });
    await enviarMensaje(ID, { chip: "omitir" });
    expect(servidor.de("POST /mensaje")[0].cuerpo).toEqual({ session_id: ID, chip: "omitir" });
  });

  it("una petición no prevista hace fallar el test aunque api.js la convierta en fallo de red", async () => {
    const otro = crearServidor();
    const error = await errorDe(crearSesion());
    expect(error.tipo).toBe(FALLO_RED);
    expect(() => otro.comprobar()).toThrow(/peticiones no previstas/);
  });

  it("borrarSesion: un 404 cuenta como éxito; un 500 no", async () => {
    servidor.responder(`DELETE /sesion/${ID}`, { estado: 404, cuerpo: fixture("error_404") }, { estado: 500 });
    await expect(borrarSesion(ID)).resolves.toBeUndefined();
    const error = await errorDe(borrarSesion(ID));
    expect(error.tipo).toBe(FALLO_SERVIDOR);
  });
});
