// «Cambiar mis datos» (T13, CONTRATO §6 `correccion`): formulario local tras los resultados.
// Se marca con las creencias de GET /sesion/{id} y envía solo las claves que difieren. No decide
// nada: la lista blanca, el registro y el nuevo cálculo los hace el servidor (Prolog decide).

import { crear } from "./dom.js";
import { OPCIONES_NIVEL, crearGrupoNiveles, nivelDeValor, valorDeNivel } from "./habilidades.js";

const TEXTO_SIN_CAMBIOS = "No cambiaste ningún dato.";

function casilla(tipo, nombreCampo, valor, texto) {
  const entrada = crear("input", { atributos: { type: tipo, name: nombreCampo, value: valor } });
  return { entrada, etiqueta: crear("label", { clase: "habilidad-opcion" }, [entrada, crear("span", { texto })]) };
}

function grupoDeOpciones(tipo, nombreCampo, titulo, nombres) {
  const opciones = Object.entries(nombres).map(([valor, texto]) => casilla(tipo, nombreCampo, valor, texto));
  const elemento = crear("fieldset", { clase: "habilidad" }, [
    crear("legend", { texto: titulo }),
    crear("div", { clase: "habilidad-opciones" }, opciones.map((opcion) => opcion.etiqueta)),
  ]);
  return { elemento, entradas: opciones.map((opcion) => opcion.entrada) };
}

function seccion(titulo, hijos) {
  return crear("fieldset", { clase: "correccion-seccion" }, [crear("legend", { texto: titulo }), ...hijos]);
}

const mismoConjunto = (a, b) => a.length === b.length && a.every((valor) => b.includes(valor));

/** `alEnviar(correccion)` recibe solo las claves cambiadas, con átomos y niveles. */
export function crearCorreccion(etiquetas, alEnviar) {
  const intereses = Object.entries(etiquetas.areas).map(([atomo, nombre]) =>
    crearGrupoNiveles(`correccion-interes-${atomo}`, atomo, nombre, OPCIONES_NIVEL));
  const habilidades = Object.entries(etiquetas.habilidades).map(([atomo, nombre]) =>
    crearGrupoNiveles(`correccion-habilidad-${atomo}`, atomo, nombre));
  // D143: solo las metas que se ofrecen; las demás que el estudiante escribió se conservan.
  const ofrecidas = etiquetas.metas_ofrecidas ?? etiquetas.metas;
  const metas = grupoDeOpciones("checkbox", "correccion-meta", "Metas", ofrecidas);
  const formacion = grupoDeOpciones("radio", "correccion-formacion", "Formación", etiquetas.formacion);
  const movilidad = grupoDeOpciones("radio", "correccion-movilidad", "Dónde estudiarías", etiquetas.movilidad);
  const estadoTexto = crear("p", { clase: "correccion-estado", atributos: { role: "status" } });
  const aplicar = crear("button", { clase: "boton boton-principal", texto: "Aplicar cambios", atributos: { type: "submit" } });
  const cancelar = crear("button", { clase: "boton correccion-cancelar", texto: "Cancelar", atributos: { type: "button" } });
  const formulario = crear("form", { clase: "habilidades correccion-formulario", atributos: { "aria-label": "Cambiar mis datos" } }, [
    seccion("Tus intereses", intereses.map((grupo) => grupo.elemento)),
    seccion("Tus habilidades", habilidades.map((grupo) => grupo.elemento)),
    seccion("Metas y contexto", [metas.elemento, formacion.elemento, movilidad.elemento]),
    crear("div", { clase: "habilidades-pie" }, [estadoTexto, cancelar, aplicar]),
  ]);
  const elemento = crear("section", { clase: "correccion", atributos: { id: "correccion", "aria-label": "Cambiar mis datos" } }, [
    crear("h2", { clase: "correccion-titulo", texto: "Cambiar mis datos" }),
    formulario,
  ]);
  elemento.hidden = true;
  let creencias = {};
  let ocupado = false;

  const elegido = (grupo) => grupo.entradas.find((entrada) => entrada.checked)?.value;
  const metasMarcadas = () => metas.entradas.filter((entrada) => entrada.checked).map((entrada) => entrada.value);

  function marcar() {
    for (const grupo of intereses) {
      const nivel = creencias.intereses?.[grupo.atomo];
      grupo.marcar(nivel === undefined ? null : String(nivel));
    }
    for (const grupo of habilidades) {
      const nivel = creencias.habilidades?.[grupo.atomo];
      grupo.marcar(nivel === undefined ? null : valorDeNivel(nivel));
    }
    for (const entrada of metas.entradas) entrada.checked = (creencias.metas ?? []).includes(entrada.value);
    for (const entrada of formacion.entradas) entrada.checked = entrada.value === creencias.formacion;
    for (const entrada of movilidad.entradas) entrada.checked = entrada.value === creencias.movilidad;
  }

  function cambiosDeNiveles(grupos, previos, aValorRadio) {
    const cambios = {};
    for (const grupo of grupos) {
      const radio = grupo.marcado();
      const previo = previos?.[grupo.atomo];
      if (radio && (previo === undefined || radio.value !== aValorRadio(previo))) {
        cambios[grupo.atomo] = nivelDeValor(radio.value);
      }
    }
    return cambios;
  }

  /** Solo lo que difiere de las creencias con las que se abrió. */
  function cambios() {
    const resultado = {};
    const niveles = {
      intereses: cambiosDeNiveles(intereses, creencias.intereses, String),
      habilidades: cambiosDeNiveles(habilidades, creencias.habilidades, valorDeNivel),
    };
    for (const [clave, valor] of Object.entries(niveles)) if (Object.keys(valor).length) resultado[clave] = valor;
    const previas = creencias.metas ?? [];
    if (!mismoConjunto(metasMarcadas(), previas.filter((meta) => meta in ofrecidas))) {
      resultado.metas = [...metasMarcadas(), ...previas.filter((meta) => !(meta in ofrecidas))];
    }
    for (const [clave, grupo] of [["formacion", formacion], ["movilidad", movilidad]]) {
      const valor = elegido(grupo);
      if (valor && valor !== creencias[clave]) resultado[clave] = valor;
    }
    return resultado;
  }

  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    if (ocupado) return;
    const correccion = cambios();
    if (Object.keys(correccion).length === 0) {
      estadoTexto.textContent = TEXTO_SIN_CAMBIOS;
      return;
    }
    estadoTexto.textContent = "";
    alEnviar(correccion);
  });

  const api = {
    elemento,
    get visible() {
      return !elemento.hidden;
    },
    /** Abre el formulario marcado con `creenciasActuales` (las de GET /sesion/{id}). */
    abrir(creenciasActuales) {
      creencias = creenciasActuales ?? {};
      estadoTexto.textContent = "";
      marcar();
      elemento.hidden = false;
    },
    cerrar() {
      elemento.hidden = true;
      estadoTexto.textContent = "";
    },
    bloquear(valor) {
      ocupado = valor;
      for (const campo of formulario.querySelectorAll("fieldset")) campo.disabled = valor;
      aplicar.disabled = valor;
    },
  };
  cancelar.addEventListener("click", () => api.cerrar());
  return api;
}
