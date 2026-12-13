// Cliente de la API de VocAcción (CONTRATO §6). Solo rutas relativas al mismo origen.

const TIEMPO_MAXIMO_MS = 20000;
const CODIGO_SIN_SESION = 404;
const CODIGO_SIN_CONTENIDO = 204;
const CODIGO_LIMITE = 429;
// Espera tras un 429 si la respuesta no trae un Retry-After válido.
const ESPERA_POR_DEFECTO_S = 60;

// Tipos de fallo que la interfaz distingue.
export const FALLO_RED = "red";
export const FALLO_SESION = "sesion";
export const FALLO_SERVIDOR = "servidor";
export const FALLO_LIMITE = "limite";

export class ErrorApi extends Error {
  constructor(tipo, esperaS = 0) {
    super(tipo);
    this.name = "ErrorApi";
    this.tipo = tipo;
    this.esperaS = esperaS;
  }
}

async function llamar(metodo, ruta, cuerpo) {
  const controlador = new AbortController();
  const temporizador = setTimeout(() => controlador.abort(), TIEMPO_MAXIMO_MS);
  const opciones = { method: metodo, signal: controlador.signal, headers: {} };
  if (cuerpo !== undefined) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(cuerpo);
  }
  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new ErrorApi(FALLO_RED);
  } finally {
    clearTimeout(temporizador);
  }
  if (respuesta.status === CODIGO_SIN_SESION) throw new ErrorApi(FALLO_SESION);
  if (respuesta.status === CODIGO_LIMITE) {
    const segundos = Number(respuesta.headers.get("Retry-After"));
    throw new ErrorApi(FALLO_LIMITE, segundos > 0 ? segundos : ESPERA_POR_DEFECTO_S);
  }
  if (!respuesta.ok) throw new ErrorApi(FALLO_SERVIDOR);
  if (respuesta.status === CODIGO_SIN_CONTENIDO) return null;
  try {
    return await respuesta.json();
  } catch {
    throw new ErrorApi(FALLO_SERVIDOR);
  }
}

export function obtenerEtiquetas() {
  return llamar("GET", "/etiquetas");
}

export function crearSesion() {
  return llamar("POST", "/sesion");
}

/** Envía un turno: `entrada` es {texto}, {chip}, {habilidades} o {} (reintento sin datos). */
export function enviarMensaje(sessionId, entrada) {
  return llamar("POST", "/mensaje", { session_id: sessionId, ...entrada });
}

export function leerSesion(sessionId) {
  return llamar("GET", `/sesion/${encodeURIComponent(sessionId)}`);
}

/** Borra la sesión; si ya no existía, no es un error para quien reinicia. */
export async function borrarSesion(sessionId) {
  try {
    await llamar("DELETE", `/sesion/${encodeURIComponent(sessionId)}`);
  } catch (error) {
    if (!(error instanceof ErrorApi) || error.tipo !== FALLO_SESION) throw error;
  }
}
