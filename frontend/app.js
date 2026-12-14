// VocAcción: conversación, chips, proceso, resultados, historial y reinicio.
// Orquesta api.js, trazo.js, resultados.js, habilidades.js, correccion.js, proceso.js,
// historial.js y paneles.js.

import {
  ErrorApi, FALLO_LIMITE, FALLO_RED, FALLO_SESION, borrarSesion, crearSesion, enviarMensaje,
  leerSesion, obtenerEtiquetas,
} from "./api.js";
import { crear, enfocar, prefiereSinMovimiento, simbolo } from "./dom.js";
import { crearCorreccion } from "./correccion.js";
import {
  borrarConsulta, borrarTodas, carreraPrincipal, fechaLegible, guardarConsulta, leerConsultas,
  nuevoIdConsulta,
} from "./historial.js";
import { crearPantalla } from "./habilidades.js";
import { crearPaneles } from "./paneles.js";
import { crearProceso } from "./proceso.js";
import { mostrarResultados } from "./resultados.js";
import { crearTrazo } from "./trazo.js";

const ACCION_RESULTADOS = "MOSTRAR_RESULTADOS";
const FASE_RESULTADOS = "RESULTADOS";
const FASE_HABILIDADES = "HABILIDADES";
// La pantalla de habilidades sustituye a estos chips.
const PREFIJO_CHIP_HABILIDAD = "habilidad:";
const RETARDO_CHIP_MS = 30;
// Nombres visibles de los 4 pasos del progreso (CONTRATO §6, `progreso.paso` 1..4).
const NOMBRES_PASOS = ["Intereses", "Habilidades", "Metas y contexto", "Resultados"];
const SIMBOLO_CHIP = { interes: ["●", "gusto"], habilidad: ["■", "practica"] };
const TEXTO_FALLA = {
  [FALLO_RED]: "No pude conectar con el servidor. Revisa tu conexión y pulsa «Reintentar»: tu respuesta no se perdió.",
  [FALLO_SESION]: "Tu consulta se cerró por inactividad.",
  servidor: "Algo salió mal de nuestro lado. Pulsa «Reintentar» en un momento: tu respuesta no se perdió.",
};
const textoLimite = (segundos) =>
  `Vas muy rápido. Espera ${segundos} segundos y vuelve a intentarlo: no perdiste nada.`;
const TEXTO_FIN_ESPERA = "Ya puedes volver a intentarlo.";
const TEXTO_NO_ENVIADO = "No se envió";
// T13: la caja sigue visible tras los resultados para pedir un cambio por texto.
const PLACEHOLDER_CONVERSACION = "Escribe tu respuesta…";
const PLACEHOLDER_RESULTADOS = "¿Quieres cambiar algo? Escríbelo aquí.";
const TEXTO_IA = {
  live: "Asistente de lenguaje activo.",
  mock: "Modo de prueba: respuestas de IA guardadas.",
  respaldo: "Asistente de lenguaje con respaldo.",
  off: "Modo sin IA: respuestas con plantillas.",
};

const $ = (id) => document.getElementById(id);
const ui = {
  marco: $("marco"), centro: $("centro"), desplazable: $("desplazable"), pasosHilo: $("pasos-hilo"),
  inicio: $("inicio"), inicioMensaje: $("inicio-mensaje"), inicioProceso: $("inicio-proceso"),
  conversacion: $("conversacion"), hilo: $("hilo-conversacion"), anuncio: $("anuncio"),
  falla: $("falla"), fallaTexto: $("falla-texto"), reintentar: $("btn-reintentar"),
  fallaReiniciar: $("btn-falla-reiniciar"), reintentarResultados: $("btn-reintentar-resultados"),
  resultados: $("resultados"), resultadosMensaje: $("resultados-mensaje"), antigua: $("antigua"), antiguaTitulo: $("antigua-titulo"),
  antiguaResultados: $("antigua-resultados"), volverActual: $("btn-volver-actual"),
  chips: $("chips"), formulario: $("formulario"), texto: $("texto"),
  enviar: $("btn-enviar"), contador: $("contador"), textoError: $("texto-error"),
  nueva: $("btn-nueva"), confirmarNueva: $("confirmar-nueva"), siNueva: $("btn-confirmar-nueva"),
  noNueva: $("btn-cancelar-nueva"), listaConsultas: $("lista-consultas"),
  consultasVacio: $("consultas-vacio"), tituloConsultas: $("titulo-consultas"),
  borrarTodo: $("btn-borrar-todo"), confirmarBorrarTodo: $("confirmar-borrar-todo"),
  siBorrarTodo: $("btn-confirmar-borrar-todo"), noBorrarTodo: $("btn-cancelar-borrar-todo"),
  listaCarreras: $("lista-carreras"), tituloCarreras: $("titulo-carreras"), iaEstado: $("ia-estado"), perfilNota: $("perfil-nota"),
  trazoContenido: $("trazo-contenido"),
  btnMenu: $("btn-menu"), btnPlegarBarra: $("btn-plegar-barra"), btnPerfil: $("btn-perfil"),
  btnCerrarPerfil: $("btn-cerrar-perfil"), btnTema: $("btn-tema"), velo: $("velo"),
};

const estado = {
  sessionId: null,
  etiquetas: null,
  trazo: null,
  pantalla: null,
  correccion: null, // formulario «Cambiar mis datos» (T13)
  ocupado: false,
  reintento: null,
  espera: null, // temporizador abierto tras un 429: mientras exista no se envía nada
  creencias: {},
  turnos: 0,
  actual: null, // {mensaje, pasos} del último mensaje del agente
  enResultados: false, // la vista de resultados está abierta
  faseResultados: false, // la última respuesta fue de RESULTADOS: caja sin chips (T13)
  entradaVisible: true,
  consultaId: null, // id local de la consulta de esta sesión en «Mis consultas» (T13, D128)
  viendo: null, // id de la consulta guardada abierta en solo lectura
  textoPendiente: null, // texto de un envío que recibió 404: vuelve a la caja de la sesión nueva
};

const paneles = crearPaneles(ui);

// --- Progreso ---

function pintarPasos(progreso) {
  const actual = Math.max(progreso.paso, 1);
  ui.pasosHilo.setAttribute("aria-label", `Progreso de la consulta: paso ${actual} de ${progreso.total}`);
  const pasos = NOMBRES_PASOS.map((nombre, indice) => {
    const numero = indice + 1;
    const clase = numero < actual ? "paso paso-hecho" : numero === actual ? "paso paso-actual" : "paso";
    const estadoPaso = numero < actual ? " (hecho)" : numero === actual ? " (actual)" : "";
    const item = crear("li", { clase }, [
      crear("span", { clase: "paso-nudo", atributos: { "aria-hidden": "true" } }),
      crear("span", { clase: "paso-nombre", texto: nombre }, [crear("span", { clase: "vh", texto: estadoPaso })]),
    ]);
    if (numero === actual) item.setAttribute("aria-current", "step");
    return item;
  });
  ui.pasosHilo.replaceChildren(...pasos);
}

// --- Conversación ---

const animar = () => !prefiereSinMovimiento();

// Baja hasta la respuesta nueva: si cabe, hasta el final; si es más alta que la vista, a su comienzo.
function bajarHastaRespuesta() {
  const actual = ui.hilo.querySelector(".mensaje-agente.actual");
  const vista = ui.desplazable;
  // Con la pantalla de habilidades debajo, la pregunta queda arriba de la vista.
  if (!actual || (!estado.pantalla.visible && actual.offsetHeight <= vista.clientHeight)) return desplazarAlFinal();
  const tope = vista.scrollTop + actual.getBoundingClientRect().top - vista.getBoundingClientRect().top;
  vista.scrollTo({ top: tope, behavior: animar() ? "smooth" : "auto" });
}

function desplazarAlFinal() {
  ui.desplazable.scrollTo({ top: ui.desplazable.scrollHeight, behavior: animar() ? "smooth" : "auto" });
}

function mensajeAgente({ mensaje, pasos }, esActual) {
  const clases = ["mensaje-agente"];
  if (esActual) clases.push("actual");
  if (esActual && animar()) clases.push("aparece");
  const item = crear("li", { clase: clases.join(" ") }, [crear("p", { clase: "mensaje-texto", texto: mensaje })]);
  const proceso = crearProceso(pasos);
  if (proceso) item.append(proceso);
  return item;
}

function burbujaEstudiante(texto) {
  return crear("li", { clase: animar() ? "mensaje-estudiante aparece" : "mensaje-estudiante" }, [
    crear("span", { clase: "vh", texto: "Tú: " }),
    document.createTextNode(texto),
  ]);
}

// T11 (E2): tras un fallo con reintento la burbuja queda visible y atenuada; con éxito vuelve
// a la normalidad (la misma burbuja: «Reintentar» no la duplica).
function marcarNoEnviada(burbuja, noEnviada) {
  if (!burbuja) return;
  burbuja.classList.toggle("no-enviado", noEnviada);
  burbuja.querySelector(".no-enviado-etiqueta")?.remove();
  if (noEnviada) burbuja.append(crear("span", { clase: "no-enviado-etiqueta", texto: TEXTO_NO_ENVIADO }));
}

// La rejilla centrada es solo del inicio: una consulta guardada usa todo el alto.
function pintarDisposicion() {
  ui.centro.classList.toggle("es-inicio", !ui.inicio.hidden && estado.viendo === null);
}

function salirDelInicio() {
  if (ui.inicio.hidden) return;
  ui.inicio.hidden = true;
  pintarDisposicion();
  if (estado.actual) ui.hilo.append(mensajeAgente(estado.actual, false));
}

function pintarInicio(respuesta) {
  ui.inicio.hidden = false;
  pintarDisposicion();
  ui.inicioMensaje.textContent = respuesta.mensaje;
  ui.inicioProceso.replaceChildren(...[crearProceso(respuesta.pasos)].filter(Boolean));
  estado.actual = { mensaje: respuesta.mensaje, pasos: respuesta.pasos };
  ui.anuncio.textContent = respuesta.mensaje;
}

function pintarMensaje(respuesta) {
  salirDelInicio();
  ui.hilo.querySelector(".mensaje-agente.actual")?.classList.remove("actual", "aparece");
  estado.actual = { mensaje: respuesta.mensaje, pasos: respuesta.pasos };
  ui.hilo.append(mensajeAgente(estado.actual, true));
  ui.anuncio.textContent = respuesta.mensaje;
}

function mostrarPensando(visible) {
  ui.hilo.querySelector(".pensando")?.remove();
  if (!visible) return;
  ui.hilo.append(crear("li", { clase: "pensando", atributos: { role: "status" } }, [
    crear("span", { clase: "pensando-rombo", atributos: { "aria-hidden": "true" } }),
    document.createTextNode("Pensando…"),
  ]));
  desplazarAlFinal();
}

function pintarChips(chips) {
  const botones = chips.map((chip, indice) => {
    const [tipo] = chip.id.split(":");
    const [caracter, clase] = SIMBOLO_CHIP[tipo] ?? [null, null];
    const boton = crear("button", { clase: animar() ? "chip entra" : "chip", atributos: { type: "button" } });
    boton.style.animationDelay = `${indice * RETARDO_CHIP_MS}ms`;
    if (caracter) boton.append(simbolo(caracter, clase));
    boton.append(document.createTextNode(chip.texto));
    boton.addEventListener("click", () => turno({ chip: chip.id }, chip.texto, "chip"));
    return boton;
  });
  ui.chips.classList.remove("saliendo");
  ui.chips.replaceChildren(...botones);
}

// Oculta chips y caja, nunca el aviso exploratorio y de datos, que sigue en el pie.
// En RESULTADOS (T13) la caja sigue visible y sin chips.
function mostrarEntrada(visible) {
  estado.entradaVisible = visible;
  const oculta = !visible || estado.viendo !== null;
  ui.chips.hidden = oculta || estado.faseResultados;
  ui.formulario.hidden = oculta;
  ui.texto.placeholder = estado.faseResultados ? PLACEHOLDER_RESULTADOS : PLACEHOLDER_CONVERSACION;
}

function bloquear(ocupado) {
  estado.ocupado = ocupado;
  ui.conversacion.setAttribute("aria-busy", String(ocupado));
  ui.texto.readOnly = ocupado;
  ui.chips.classList.toggle("saliendo", ocupado && ui.chips.childElementCount > 0);
  const sinEnvio = ocupado || estado.espera !== null;
  pintarEnviar();
  ui.reintentar.disabled = sinEnvio;
  ui.reintentarResultados.disabled = sinEnvio;
  for (const boton of ui.chips.querySelectorAll("button")) boton.disabled = sinEnvio;
  estado.pantalla?.bloquear(sinEnvio);
  estado.correccion?.bloquear(sinEnvio);
  // Un 429 al crear la sesión: pedir otra solo alargaría la espera.
  ui.nueva.disabled = estado.espera !== null && estado.sessionId === null;
}

function pintarRespuesta(respuesta) {
  pintarPasos(respuesta.progreso);
  if (respuesta.ia_estado) ui.iaEstado.textContent = TEXTO_IA[respuesta.ia_estado] ?? "";
  const enResultados = respuesta.progreso.fase === FASE_RESULTADOS || respuesta.accion === ACCION_RESULTADOS;
  const enHabilidades = respuesta.progreso.fase === FASE_HABILIDADES;
  const chips = enHabilidades
    ? respuesta.chips.filter((chip) => !chip.id.startsWith(PREFIJO_CHIP_HABILIDAD))
    : respuesta.chips;
  pintarChips(enResultados ? [] : chips);
  estado.pantalla.mostrar(enHabilidades);
  estado.faseResultados = enResultados;
  mostrarEntrada(true);
  ui.reintentarResultados.hidden = !(respuesta.accion === ACCION_RESULTADOS && !respuesta.resultados);
}

// --- Errores ---

function cancelarEspera() {
  clearTimeout(estado.espera);
  estado.espera = null;
}

function esperar(segundos) {
  cancelarEspera();
  estado.espera = setTimeout(() => {
    estado.espera = null;
    bloquear(estado.ocupado);
    if (ui.falla.hidden) return;
    ui.fallaTexto.textContent = TEXTO_FIN_ESPERA;
    if (estado.viendo === null) enfocar(ui.reintentar);
  }, segundos * 1000);
  bloquear(estado.ocupado);
}

// La sesión ya no existe en el servidor: solo queda empezar de nuevo.
function descartarSesion() {
  estado.sessionId = null;
  pintarChips([]);
  estado.pantalla?.mostrar(false);
  estado.correccion?.cerrar();
  mostrarEntrada(false);
  ui.reintentarResultados.hidden = true;
}

function ocultarFalla() {
  ui.falla.hidden = true;
  estado.reintento = null;
}

function mostrarFalla(error, reintento) {
  const tipo = error instanceof ErrorApi ? error.tipo : "servidor";
  const sinSesion = tipo === FALLO_SESION;
  ui.fallaTexto.textContent = tipo === FALLO_LIMITE
    ? textoLimite(error.esperaS)
    : TEXTO_FALLA[tipo] ?? TEXTO_FALLA.servidor;
  if (sinSesion) descartarSesion();
  ui.reintentar.hidden = sinSesion;
  ui.fallaReiniciar.hidden = !sinSesion;
  estado.reintento = sinSesion ? null : reintento;
  ui.falla.hidden = false;
  if (tipo === FALLO_LIMITE) esperar(error.esperaS);
  desplazarAlFinal();
  // Durante la espera «Reintentar» está apagado: el foco va al mensaje.
  const destino = tipo === FALLO_LIMITE ? ui.fallaTexto : ui.reintentar;
  enfocar(sinSesion ? ui.fallaReiniciar : destino);
}

// --- Turnos ---

async function refrescarPerfil() {
  try {
    const sesion = await leerSesion(estado.sessionId);
    estado.creencias = sesion.creencias ?? {};
    if (estado.viendo === null) estado.trazo.actualizar(estado.creencias);
  } catch (error) {
    // El perfil es informativo: si falla, conserva el último dibujo y el turno sigue,
    // salvo que la sesión ya no exista.
    if (error instanceof ErrorApi && error.tipo === FALLO_SESION) mostrarFalla(error);
  }
}

// `mensajeTurno`: el mensaje de un turno enviado ya en RESULTADOS (corrección o texto, T13).
function abrirResultados(resultados, mensajeTurno = null) {
  estado.enResultados = true;
  ui.conversacion.hidden = true;
  ui.resultados.hidden = false;
  estado.correccion.cerrar();
  ui.resultadosMensaje.textContent = mensajeTurno ?? "";
  ui.resultadosMensaje.hidden = !mensajeTurno;
  mostrarResultados(ui.resultados, resultados, estado.etiquetas, { alCambiar: abrirCorreccion });
  // Una consulta por sesión: tras una corrección se reemplaza, no se duplica (D128).
  estado.consultaId ??= nuevoIdConsulta();
  guardarConsulta(resultados, estado.creencias, estado.consultaId);
  pintarConsultas();
}

function abrirCorreccion() {
  if (estado.ocupado || estado.viendo !== null) return;
  estado.correccion.abrir(estado.creencias);
  estado.correccion.elemento.scrollIntoView({ behavior: animar() ? "smooth" : "auto", block: "start" });
  enfocar(estado.correccion.elemento.querySelector("input"));
}

function enfocarTrasTurno(origen) {
  if (!ui.reintentarResultados.hidden) return enfocar(ui.reintentarResultados);
  if (origen === "chip" || origen === "pantalla") return enfocar(ui.chips.querySelector("button") ?? ui.texto);
  if (origen === "texto") ui.texto.focus();
}

/** Envía un turno: `entrada` es {texto}, {chip}, {habilidades} o {} (reintento de resultados).
 *  `burbujaPrevia`: la burbuja atenuada de un envío fallido que se reintenta. */
async function turno(entrada, textoVisible, origen, burbujaPrevia = null) {
  if (estado.ocupado || estado.espera !== null || estado.viendo !== null) return;
  bloquear(true);
  ocultarFalla();
  salirDelInicio();
  const yaEnResultados = estado.enResultados;
  const burbuja = burbujaPrevia ?? (textoVisible ? burbujaEstudiante(textoVisible) : null);
  if (burbuja && !burbujaPrevia) ui.hilo.append(burbuja);
  mostrarPensando(true);
  // La caja se vacía al enviar; si falla, el mensaje queda en `entrada` para «Reintentar».
  // En un reintento no se borra lo que el estudiante haya escrito después.
  if (origen === "texto" && ui.texto.value.trim() === entrada.texto) {
    ui.texto.value = "";
    ajustarCaja();
  }
  try {
    const respuesta = await enviarMensaje(estado.sessionId, entrada);
    mostrarPensando(false);
    marcarNoEnviada(burbuja, false);
    estado.turnos += 1;
    pintarMensaje(respuesta);
    pintarRespuesta(respuesta);
    bajarHastaRespuesta();
    await refrescarPerfil();
    if (estado.sessionId === null) return;
    estado.pantalla.actualizar(estado.creencias);
    if (respuesta.accion === ACCION_RESULTADOS && respuesta.resultados) {
      abrirResultados(respuesta.resultados, yaEnResultados ? respuesta.mensaje : null);
    } else {
      bajarHastaRespuesta();
      enfocarTrasTurno(origen);
    }
  } catch (error) {
    mostrarPensando(false);
    if (error instanceof ErrorApi && error.tipo === FALLO_SESION) {
      // La sesión ya no existe: el texto vuelve a la caja de la nueva, sin enviarse solo.
      burbuja?.remove();
      if (origen === "texto") estado.textoPendiente = entrada.texto;
    } else {
      marcarNoEnviada(burbuja, true);
    }
    mostrarFalla(error, () => turno(entrada, textoVisible, origen, burbuja));
  } finally {
    bloquear(false);
  }
}

function enviarTexto(evento) {
  evento.preventDefault();
  if (estado.ocupado || estado.espera !== null) return;
  const texto = ui.texto.value.trim();
  ui.textoError.hidden = texto.length > 0;
  if (!texto) {
    ui.texto.focus();
    return;
  }
  // Con los resultados a la vista la conversación está oculta: no hay burbuja que pintar.
  turno({ texto }, estado.enResultados ? null : texto, "texto");
}

// El botón redondo se apaga sin texto o mientras espera; Enter sigue enviando (y avisa si está vacío).
function pintarEnviar() {
  ui.enviar.disabled = estado.ocupado || estado.espera !== null || ui.texto.value.trim().length === 0;
}

function ajustarCaja() {
  ui.texto.style.height = "auto";
  // Con la caja oculta (resultados) scrollHeight es 0: se deja la altura natural.
  if (ui.texto.scrollHeight) ui.texto.style.height = `${ui.texto.scrollHeight}px`;
  ui.contador.textContent = String(ui.texto.value.length);
  if (ui.texto.value.trim()) ui.textoError.hidden = true;
  pintarEnviar();
}

// --- Historial (solo lectura) ---

function pintarConsultas() {
  const consultas = leerConsultas();
  const items = consultas.map((consulta) => {
    const fecha = fechaLegible(consulta.fecha);
    const abrir = crear("button", { clase: "consulta-abrir", atributos: { type: "button" } }, [
      crear("span", { clase: "consulta-carrera", texto: carreraPrincipal(consulta) }),
      crear("span", { clase: "consulta-fecha", texto: fecha }),
    ]);
    if (consulta.id === estado.viendo) abrir.setAttribute("aria-current", "true");
    abrir.addEventListener("click", () => abrirConsulta(consulta));
    const borrar = crear("button", {
      clase: "boton-icono consulta-borrar",
      texto: "✕",
      atributos: { type: "button", "aria-label": `Borrar la consulta del ${fecha}` },
    });
    borrar.addEventListener("click", () => quitarConsulta(consulta.id));
    return crear("li", { clase: "consulta" }, [abrir, borrar]);
  });
  ui.listaConsultas.replaceChildren(...items);
  ui.consultasVacio.hidden = items.length > 0;
  ui.borrarTodo.hidden = items.length === 0;
  if (items.length === 0) ui.confirmarBorrarTodo.hidden = true;
}

function abrirConsulta(consulta) {
  estado.viendo = consulta.id;
  pintarDisposicion();
  ui.conversacion.hidden = true;
  ui.resultados.hidden = true;
  mostrarEntrada(estado.entradaVisible); // con `viendo` puesto, oculta chips y caja
  estado.correccion.cerrar();
  ui.resultadosMensaje.hidden = true;
  ui.antigua.hidden = false;
  ui.antiguaTitulo.textContent = `Consulta del ${fechaLegible(consulta.fecha)} · solo lectura`;
  mostrarResultados(ui.antiguaResultados, consulta.resultados, estado.etiquetas, { animar: false, enfocarTitulo: false });
  estado.trazo.mostrarFijo(consulta.creencias);
  ui.perfilNota.hidden = false;
  pintarConsultas();
  paneles.cerrarMovil();
  ui.desplazable.scrollTop = 0;
  enfocar(ui.antiguaTitulo);
}

function volverALaActual() {
  if (estado.viendo === null) return;
  estado.viendo = null;
  pintarDisposicion();
  ui.antigua.hidden = true;
  ui.antiguaResultados.replaceChildren();
  ui.perfilNota.hidden = true;
  estado.trazo.mostrarFijo(estado.creencias);
  ui.conversacion.hidden = estado.enResultados;
  ui.resultados.hidden = !estado.enResultados;
  mostrarEntrada(estado.entradaVisible);
  pintarConsultas();
  const titulo = ui.resultados.querySelector(".vista:not([hidden]) .vista-titulo");
  enfocar(estado.enResultados ? titulo : ui.formulario.hidden ? ui.reintentarResultados : ui.texto);
}

function quitarConsulta(id) {
  borrarConsulta(id);
  if (estado.viendo === id) volverALaActual();
  pintarConsultas();
  enfocar(ui.tituloConsultas);
}

// --- Sesión y reinicio ---

function limpiarPantalla() {
  volverALaActual();
  ui.hilo.replaceChildren();
  ui.resultados.replaceChildren();
  ui.resultados.hidden = true;
  ui.resultadosMensaje.hidden = true;
  ui.resultadosMensaje.textContent = "";
  estado.correccion.cerrar();
  estado.consultaId = null;
  ui.conversacion.hidden = false;
  ui.reintentarResultados.hidden = true;
  ui.textoError.hidden = true;
  ui.texto.value = "";
  ajustarCaja();
  estado.turnos = 0;
  estado.enResultados = false;
  estado.faseResultados = false;
  estado.creencias = {};
  estado.actual = null;
  estado.trazo.reiniciar();
  estado.pantalla.mostrar(false);
  pintarChips([]);
  mostrarEntrada(false); // vuelve cuando haya sesión nueva
}

async function iniciar() {
  if (estado.ocupado) return;
  cancelarEspera(); // una sesión nueva no hereda la espera de la anterior
  bloquear(true);
  ocultarFalla();
  try {
    if (!estado.etiquetas) {
      estado.etiquetas = await obtenerEtiquetas();
      estado.trazo = crearTrazo(ui.trazoContenido, estado.etiquetas);
      estado.pantalla = crearPantalla(estado.etiquetas.habilidades, (habilidades, resumen) =>
        turno({ habilidades }, resumen, "pantalla"));
      ui.hilo.after(estado.pantalla.elemento);
      estado.correccion = crearCorreccion(estado.etiquetas, (correccion) =>
        turno({ correccion }, null, "correccion"));
      ui.resultados.after(estado.correccion.elemento);
      const carreras = Object.values(estado.etiquetas.carreras);
      ui.tituloCarreras.textContent = `Carreras (${carreras.length})`;
      ui.listaCarreras.replaceChildren(...carreras.map((nombre) => crear("li", { texto: nombre })));
      pintarConsultas();
    }
    const anterior = estado.sessionId;
    if (anterior) await borrarSesion(anterior);
    estado.sessionId = null;
    limpiarPantalla();
    const respuesta = await crearSesion();
    estado.sessionId = respuesta.session_id;
    pintarInicio(respuesta);
    pintarRespuesta(respuesta);
    if (estado.textoPendiente) {
      ui.texto.value = estado.textoPendiente;
      estado.textoPendiente = null;
      ajustarCaja();
    }
    ui.texto.focus({ preventScroll: true });
  } catch (error) {
    mostrarFalla(error, iniciar);
  } finally {
    bloquear(false);
  }
}

function pedirNuevaConsulta() {
  if (estado.turnos === 0) {  // nada que perder: empieza de inmediato
    paneles.cerrarMovil();
    iniciar();
    return;
  }
  ui.confirmarNueva.hidden = false;
  ui.nueva.hidden = true;
  ui.noNueva.focus();
}

function cerrarConfirmacion(panel, boton) {
  panel.hidden = true;
  boton.hidden = false;
  boton.focus();
}

// --- Arranque ---

function conectarEventos() {
  ui.formulario.addEventListener("submit", enviarTexto);
  ui.texto.addEventListener("keydown", (evento) => {
    if (evento.key === "Enter" && !evento.shiftKey && !evento.isComposing) {
      evento.preventDefault();
      ui.formulario.requestSubmit();
    }
  });
  ui.texto.addEventListener("input", ajustarCaja);
  ui.reintentar.addEventListener("click", () => {
    const reintento = estado.reintento;
    estado.reintento = null; // un solo envío por fallo
    reintento?.();
  });
  ui.fallaReiniciar.addEventListener("click", iniciar);
  ui.reintentarResultados.addEventListener("click", () => turno({}, null, "reintento"));
  ui.volverActual.addEventListener("click", volverALaActual);
  ui.nueva.addEventListener("click", pedirNuevaConsulta);
  ui.noNueva.addEventListener("click", () => cerrarConfirmacion(ui.confirmarNueva, ui.nueva));
  ui.siNueva.addEventListener("click", () => {
    ui.confirmarNueva.hidden = true;
    ui.nueva.hidden = false;
    paneles.cerrarMovil();
    iniciar();
  });
  ui.borrarTodo.addEventListener("click", () => {
    ui.confirmarBorrarTodo.hidden = false;
    ui.borrarTodo.hidden = true;
    ui.noBorrarTodo.focus();
  });
  ui.noBorrarTodo.addEventListener("click", () => cerrarConfirmacion(ui.confirmarBorrarTodo, ui.borrarTodo));
  ui.siBorrarTodo.addEventListener("click", () => {
    borrarTodas();
    ui.confirmarBorrarTodo.hidden = true;
    volverALaActual();
    pintarConsultas();
    enfocar(ui.tituloConsultas);
  });
  for (const [panel, boton] of [[ui.confirmarNueva, ui.nueva], [ui.confirmarBorrarTodo, ui.borrarTodo]]) {
    panel.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape") {
        evento.stopPropagation();
        cerrarConfirmacion(panel, boton);
      }
    });
  }
}

conectarEventos();
iniciar();
