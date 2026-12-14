// app.js (T12): el app.js real sobre el body real de index.html, con fetch simulado y sin red.
// Casos: sesión expirada (404), límite de tasa (429), red y error de servidor, reinicio y resultados.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  $, cargarPagina, crearServidor, escribirYEnviar, esperarHasta, fixture, importarApp, ociosa, prepararArranque,
  pulsar,
} from "./ayudas.js";

const ID = "sesion-de-prueba";
const ID_NUEVA = "sesion-nueva";
const TEXTO = "Me encanta programar y también me gusta la matemática";
const CLAVE_HISTORIAL = "vocaccion.consultas.v1";
const LISTAS_RESULTADOS = ["nucleo", "contexto", "fuentes", "insuficientes", "avisos"];
const CLAVES_CREENCIAS = ["intereses", "habilidades", "metas", "formacion", "movilidad"];
const TEXTO_CAMBIAR_DATOS = "Cambiar mis datos";
const PLACEHOLDER_RESULTADOS = "¿Quieres cambiar algo? Escríbelo aquí.";
const ESPERA_S = 3;
const MS = 1000;

const burbujas = () => [...$("hilo-conversacion").querySelectorAll(".mensaje-estudiante")];
// El texto del chip va tras su símbolo decorativo (span aria-hidden).
const textosChips = () => [...$("chips").querySelectorAll("button")].map((boton) => boton.lastChild.textContent);
const sesionNueva = () => ({ ...fixture("sesion"), session_id: ID_NUEVA });

/** Respuestas de un turno correcto: POST /mensaje y la lectura del perfil que le sigue. */
function turnoCorrecto(servidor, respuesta = fixture("mensaje_intereses"), id = ID) {
  servidor
    .responder("POST /mensaje", { cuerpo: respuesta })
    .responder(`GET /sesion/${id}`, { cuerpo: { ...fixture("estado_sesion"), session_id: id } });
}

describe("app.js", () => {
  let servidor;

  beforeEach(() => {
    cargarPagina();
    servidor = crearServidor();
  });

  afterEach(() => {
    servidor.comprobar();
    vi.useRealTimers();
  });

  it("arranca: pide etiquetas y sesión y pinta los chips de la bienvenida", async () => {
    prepararArranque(servidor);
    await importarApp();
    expect(textosChips()).toEqual(fixture("sesion").chips.map((chip) => chip.texto));
    expect($("inicio-mensaje").textContent).toBe(fixture("sesion").mensaje);
  });

  it("404 de sesión: avisa, no deja la burbuja y el texto vuelve a la caja de la sesión nueva", async () => {
    prepararArranque(servidor);
    await importarApp();
    servidor.responder("POST /mensaje", { estado: 404, cuerpo: fixture("error_404") });

    await escribirYEnviar(TEXTO);

    expect($("falla").hidden).toBe(false);
    expect($("falla-texto").textContent).toBe("Tu consulta se cerró por inactividad.");
    expect($("btn-falla-reiniciar").hidden).toBe(false);
    expect($("btn-reintentar").hidden).toBe(true);
    expect(burbujas()).toHaveLength(0);

    servidor.responder("POST /sesion", { cuerpo: sesionNueva() });
    await pulsar("btn-falla-reiniciar");

    expect($("texto").value).toBe(TEXTO);
    expect($("falla").hidden).toBe(true);
    expect(servidor.de("POST /mensaje")).toHaveLength(1); // no se reenvía solo
    expect(servidor.de(`DELETE /sesion/${ID}`)).toHaveLength(0); // ya no existía
  });

  it("429: burbuja «No se envió», espera Retry-After con todo apagado y un solo reintento", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    prepararArranque(servidor);
    await importarApp();
    servidor.responder("POST /mensaje", {
      estado: 429, cuerpo: { detalle: "x" }, cabeceras: { "Retry-After": String(ESPERA_S) },
    });

    await escribirYEnviar(TEXTO);

    const [burbuja] = burbujas();
    expect(burbuja.classList.contains("no-enviado")).toBe(true);
    expect(burbuja.querySelector(".no-enviado-etiqueta").textContent).toBe("No se envió");
    expect($("falla-texto").textContent).toContain(`Espera ${ESPERA_S} segundos`);
    expect($("btn-reintentar").disabled).toBe(true);
    for (const boton of $("chips").querySelectorAll("button")) expect(boton.disabled).toBe(true);

    // Mientras dura la espera no se envía nada, tampoco escribiendo de nuevo.
    await escribirYEnviar("otro texto");
    expect(servidor.de("POST /mensaje")).toHaveLength(1);

    await vi.advanceTimersByTimeAsync(ESPERA_S * MS - 1);
    expect($("btn-reintentar").disabled).toBe(true);
    await vi.advanceTimersByTimeAsync(1);
    expect($("btn-reintentar").disabled).toBe(false);
    expect($("falla-texto").textContent).toBe("Ya puedes volver a intentarlo.");

    turnoCorrecto(servidor);
    $("btn-reintentar").click();
    $("btn-reintentar").click(); // el segundo clic no envía otra vez
    await esperarHasta(ociosa, "fin del reintento");

    const envios = servidor.de("POST /mensaje");
    expect(envios).toHaveLength(2);
    expect(envios[1].cuerpo).toEqual({ session_id: ID, texto: TEXTO });
    expect(burbujas()).toEqual([burbuja]);
    expect(burbuja.classList.contains("no-enviado")).toBe(false);
    expect($("falla").hidden).toBe(true);
  });

  it("429 al crear la sesión: «Nueva consulta» desactivada mientras dura la espera", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    servidor
      .responder("GET /etiquetas", { cuerpo: fixture("etiquetas") })
      .responder("POST /sesion", { estado: 429, cabeceras: { "Retry-After": String(ESPERA_S) } });
    await importarApp();

    expect($("falla").hidden).toBe(false);
    expect($("btn-nueva").disabled).toBe(true);
    await vi.advanceTimersByTimeAsync(ESPERA_S * MS - 1);
    expect($("btn-nueva").disabled).toBe(true);
    await vi.advanceTimersByTimeAsync(1);
    expect($("btn-nueva").disabled).toBe(false);
    expect($("btn-reintentar").disabled).toBe(false);
  });

  it.each([
    ["red", { red: true }, "No pude conectar con el servidor"],
    ["500", { estado: 500, cuerpo: { detalle: "x" } }, "Algo salió mal de nuestro lado"],
  ])("%s: burbuja no enviada y «Reintentar» reutiliza la misma burbuja y el mismo texto", async (_, fallo, aviso) => {
    prepararArranque(servidor);
    await importarApp();
    servidor.responder("POST /mensaje", fallo);

    await escribirYEnviar(TEXTO);

    const [burbuja] = burbujas();
    expect(burbuja.classList.contains("no-enviado")).toBe(true);
    expect(burbuja.textContent).toContain("No se envió");
    expect($("falla-texto").textContent).toContain(aviso);
    expect($("btn-reintentar").disabled).toBe(false);

    turnoCorrecto(servidor);
    await pulsar("btn-reintentar");

    const envios = servidor.de("POST /mensaje");
    expect(envios).toHaveLength(2);
    expect(envios[1].cuerpo).toEqual(envios[0].cuerpo);
    expect(envios[1].cuerpo).toEqual({ session_id: ID, texto: TEXTO });
    expect(burbujas()).toEqual([burbuja]);
    expect(burbuja.classList.contains("no-enviado")).toBe(false);
    expect(burbuja.textContent).not.toContain("No se envió");
    expect($("falla").hidden).toBe(true);
  });

  it("reinicio: DELETE (un 404 cuenta como éxito), chips y caja vacíos y sesión nueva", async () => {
    prepararArranque(servidor);
    await importarApp();
    turnoCorrecto(servidor);
    await escribirYEnviar(TEXTO);
    $("texto").value = "a medio escribir";

    await pulsar("btn-nueva");
    expect($("confirmar-nueva").hidden).toBe(false); // hubo un turno: pide confirmación
    servidor
      .responder(`DELETE /sesion/${ID}`, { estado: 404, cuerpo: fixture("error_404") })
      .responder("POST /sesion", { cuerpo: sesionNueva() });
    await pulsar("btn-confirmar-nueva");

    expect(servidor.de(`DELETE /sesion/${ID}`)).toHaveLength(1);
    expect($("falla").hidden).toBe(true);
    expect($("hilo-conversacion").childElementCount).toBe(0);
    expect($("texto").value).toBe("");
    expect(textosChips()).toEqual(fixture("sesion").chips.map((chip) => chip.texto));
    expect($("inicio").hidden).toBe(false);

    turnoCorrecto(servidor, fixture("mensaje_intereses"), ID_NUEVA);
    await escribirYEnviar(TEXTO);
    expect(servidor.de("POST /mensaje").at(-1).cuerpo.session_id).toBe(ID_NUEVA);
  });

  it("resultados: Resumen pintado tal cual llega y un único guardado con resultados y creencias", async () => {
    prepararArranque(servidor);
    await importarApp();
    // Orden invertido a propósito: la app no reordena ni recalcula, pinta lo que llega.
    const respuesta = fixture("mensaje_resultados");
    respuesta.resultados.nucleo.reverse();
    const nombres = respuesta.resultados.nucleo.map((item) => item.nombre);
    turnoCorrecto(servidor, respuesta);

    await escribirYEnviar(TEXTO);

    expect($("resultados").hidden).toBe(false);
    expect($("conversacion").hidden).toBe(true);
    expect($("formulario").hidden).toBe(false); // T13: la caja sigue visible en RESULTADOS
    expect($("chips").hidden).toBe(true);
    expect($("texto").placeholder).toBe(PLACEHOLDER_RESULTADOS);
    const resumen = $("resultados").querySelector(".vista-resumen");
    expect(resumen.hidden).toBe(false);
    const texto = resumen.textContent;
    const posiciones = nombres.map((nombre) => texto.indexOf(nombre));
    expect(posiciones.every((posicion) => posicion >= 0)).toBe(true);
    expect(posiciones).toEqual([...posiciones].sort((a, b) => a - b));
    expect(resumen.querySelector(".resumen-cambiar").textContent).toBe(TEXTO_CAMBIAR_DATOS);

    const guardadas = JSON.parse(window.localStorage.getItem(CLAVE_HISTORIAL));
    expect(guardadas).toHaveLength(1);
    const [consulta] = guardadas;
    expect(Object.keys(consulta).sort()).toEqual(["creencias", "fecha", "id", "resultados"]);
    expect(consulta.resultados).toEqual(
      Object.fromEntries(LISTAS_RESULTADOS.map((clave) => [clave, respuesta.resultados[clave]])),
    );
    const creencias = fixture("estado_sesion").creencias;
    expect(consulta.creencias).toEqual(
      Object.fromEntries(CLAVES_CREENCIAS.map((clave) => [clave, creencias[clave]])),
    );
    expect(JSON.stringify(guardadas)).not.toContain(TEXTO);
    expect($("lista-consultas").childElementCount).toBe(1);
  });

  // --- T13: R1, D127 y corrección puntual ---

  it("R1: Enter durante la espera tras un 429 no envía", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    prepararArranque(servidor);
    await importarApp();
    servidor.responder("POST /mensaje", {
      estado: 429, cuerpo: { detalle: "x" }, cabeceras: { "Retry-After": String(ESPERA_S) },
    });
    await escribirYEnviar(TEXTO);

    $("texto").value = "otra cosa";
    $("texto").dispatchEvent(new Event("input", { bubbles: true }));
    $("texto").dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true }));
    await esperarHasta(ociosa, "tras Enter");

    expect(servidor.de("POST /mensaje")).toHaveLength(1);
    expect($("texto").value).toBe("otra cosa"); // no se vació: no se envió
  });

  it("D127: tras un 429 en /mensaje «Nueva consulta» sigue activa", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    prepararArranque(servidor);
    await importarApp();
    servidor.responder("POST /mensaje", {
      estado: 429, cuerpo: { detalle: "x" }, cabeceras: { "Retry-After": String(ESPERA_S) },
    });
    await escribirYEnviar(TEXTO);

    expect($("btn-reintentar").disabled).toBe(true); // la espera está en curso
    expect($("btn-nueva").disabled).toBe(false);
  });

  /** Llega a los resultados con la fixture y devuelve la respuesta pintada. */
  async function hastaResultados() {
    prepararArranque(servidor);
    await importarApp();
    turnoCorrecto(servidor, fixture("mensaje_resultados"));
    await escribirYEnviar(TEXTO);
    expect($("resultados").hidden).toBe(false);
  }

  const botonCambiar = () => $("resultados").querySelector(".resumen-cambiar");
  const formularioCorreccion = () => $("correccion").querySelector("form");
  const marcar = (nombre, valor) => {
    $("correccion").querySelector(`input[name="${nombre}"][value="${valor}"]`).checked = true;
  };

  it("«Cambiar mis datos»: abre el formulario marcado, envía solo lo cambiado y vuelve a pintar", async () => {
    await hastaResultados();
    expect($("correccion").hidden).toBe(true);
    botonCambiar().click();
    expect($("correccion").hidden).toBe(false);
    const informatica = $("correccion").querySelector('input[name="correccion-interes-informatica"][value="4"]');
    expect(informatica.checked).toBe(true);

    marcar("correccion-interes-arte_diseno", "4");
    turnoCorrecto(servidor, fixture("mensaje_correccion"));
    formularioCorreccion().requestSubmit();
    await esperarHasta(ociosa, "fin de la corrección");

    const envio = servidor.de("POST /mensaje").at(-1);
    expect(envio.cuerpo).toEqual({ session_id: ID, correccion: { intereses: { arte_diseno: 4 } } });
    const respuesta = fixture("mensaje_correccion");
    expect($("resultados-mensaje").textContent).toBe(respuesta.mensaje);
    expect($("correccion").hidden).toBe(true);
    const nombre = respuesta.resultados.nucleo[0].nombre;
    expect($("resultados").querySelector(".vista-resumen").textContent).toContain(nombre);
    expect(botonCambiar()).not.toBeNull();
  });

  it("«Cambiar mis datos» sin cambios no envía nada", async () => {
    await hastaResultados();
    botonCambiar().click();
    formularioCorreccion().requestSubmit();
    expect(servidor.de("POST /mensaje")).toHaveLength(1);
    expect($("correccion").querySelector(".correccion-estado").textContent).toBe("No cambiaste ningún dato.");
  });

  it("«Mis consultas» reemplaza la consulta de la sesión tras corregir, sin duplicarla", async () => {
    await hastaResultados();
    const [antes] = JSON.parse(window.localStorage.getItem(CLAVE_HISTORIAL));
    botonCambiar().click();
    marcar("correccion-interes-arte_diseno", "4");
    turnoCorrecto(servidor, fixture("mensaje_correccion"));
    formularioCorreccion().requestSubmit();
    await esperarHasta(ociosa, "fin de la corrección");

    const guardadas = JSON.parse(window.localStorage.getItem(CLAVE_HISTORIAL));
    expect(guardadas).toHaveLength(1);
    expect(guardadas[0].id).toBe(antes.id);
    expect(guardadas[0].resultados.nucleo).toEqual(fixture("mensaje_correccion").resultados.nucleo);
    expect($("lista-consultas").childElementCount).toBe(1);
  });

  it("una consulta nueva guarda aparte: no reemplaza la de la sesión anterior", async () => {
    await hastaResultados();
    await pulsar("btn-nueva");
    servidor
      .responder(`DELETE /sesion/${ID}`, { estado: 204 })
      .responder("POST /sesion", { cuerpo: sesionNueva() });
    await pulsar("btn-confirmar-nueva");
    turnoCorrecto(servidor, fixture("mensaje_resultados"), ID_NUEVA);
    await escribirYEnviar(TEXTO);
    expect(JSON.parse(window.localStorage.getItem(CLAVE_HISTORIAL))).toHaveLength(2);
  });

  it("caja en RESULTADOS: el texto se envía y el mensaje aparece sobre los resultados", async () => {
    await hastaResultados();
    const respuesta = { ...fixture("mensaje_correccion"), mensaje: "No encontré un dato." };
    turnoCorrecto(servidor, respuesta);
    await escribirYEnviar("ya no me gusta el arte");

    expect(servidor.de("POST /mensaje").at(-1).cuerpo).toEqual({ session_id: ID, texto: "ya no me gusta el arte" });
    expect($("resultados-mensaje").textContent).toBe("No encontré un dato.");
    expect($("resultados").hidden).toBe(false);
    expect($("formulario").hidden).toBe(false);
    expect($("texto").value).toBe("");
  });

  it("429 durante la corrección: aviso visible, espera y un solo reintento con el mismo cuerpo", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    await hastaResultados();
    botonCambiar().click();
    marcar("correccion-formacion", "tecnica");
    servidor.responder("POST /mensaje", {
      estado: 429, cuerpo: { detalle: "x" }, cabeceras: { "Retry-After": String(ESPERA_S) },
    });
    formularioCorreccion().requestSubmit();
    await esperarHasta(ociosa, "fin del 429");

    expect($("falla").hidden).toBe(false);
    expect($("falla").closest("[hidden]")).toBeNull(); // visible también con los resultados
    expect($("btn-reintentar").disabled).toBe(true);
    await vi.advanceTimersByTimeAsync(ESPERA_S * MS);
    turnoCorrecto(servidor, fixture("mensaje_correccion"));
    $("btn-reintentar").click();
    $("btn-reintentar").click();
    await esperarHasta(ociosa, "fin del reintento");

    const envios = servidor.de("POST /mensaje");
    expect(envios).toHaveLength(3);
    expect(envios[2].cuerpo).toEqual(envios[1].cuerpo);
    expect(envios[2].cuerpo).toEqual({ session_id: ID, correccion: { formacion: "tecnica" } });
    expect($("falla").hidden).toBe(true);
  });
});
