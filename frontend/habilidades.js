// Pantalla de habilidades (CONTRATO §6): un grupo de radios por habilidad. No decide nada:
// solo recoge lo marcado; el avance lo decide el servidor.

import { crear } from "./dom.js";

const SIN_EXPERIENCIA = "sin_experiencia";
const NIVEL_DESCONOCIDO = "desconocido";
const OPCIONES = [
  ["0", "Nada"],
  ["1", "Un poco"],
  ["2", "Regular"],
  ["3", "Bastante"],
  ["4", "Mucho"],
  [SIN_EXPERIENCIA, "Nunca lo probé"],
];

/** `alEnviar(habilidades, resumen)` recibe {atomo: 0..4 | "sin_experiencia"} y un texto visible. */
export function crearPantalla(nombres, alEnviar) {
  const grupos = Object.entries(nombres).map(([atomo, nombre]) => {
    const radios = OPCIONES.map(([valor, texto]) => {
      const radio = crear("input", { atributos: { type: "radio", name: `habilidad-${atomo}`, value: valor } });
      return { radio, etiqueta: crear("label", { clase: "habilidad-opcion" }, [radio, crear("span", { texto })]) };
    });
    const elemento = crear("fieldset", { clase: "habilidad" }, [
      crear("legend", { texto: nombre }),
      crear("div", { clase: "habilidad-opciones" }, radios.map((opcion) => opcion.etiqueta)),
    ]);
    return { atomo, nombre, elemento, radios: radios.map((opcion) => opcion.radio) };
  });
  const enviar = crear("button", { clase: "boton boton-principal", texto: "Enviar", atributos: { type: "submit" } });
  const formulario = crear("form", { clase: "habilidades", atributos: { "aria-label": "Tus habilidades" } }, [
    ...grupos.map((grupo) => grupo.elemento),
    crear("div", { clase: "habilidades-pie" }, [enviar]),
  ]);
  formulario.hidden = true;
  let ocupado = false;

  const marcado = (grupo) => grupo.radios.find((radio) => radio.checked);
  const pintarEnviar = () => {
    enviar.disabled = ocupado || !grupos.every(marcado);
  };

  formulario.addEventListener("change", pintarEnviar);
  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    if (enviar.disabled) return;
    const elegidas = grupos.map((grupo) => ({ grupo, radio: marcado(grupo) }));
    const habilidades = Object.fromEntries(
      elegidas.map(({ grupo, radio }) => [grupo.atomo, radio.value === SIN_EXPERIENCIA ? radio.value : Number(radio.value)]),
    );
    const resumen = elegidas
      .map(({ grupo, radio }) => `${grupo.nombre}: ${radio.parentElement.textContent}`)
      .join(" · ");
    alEnviar(habilidades, resumen);
  });
  pintarEnviar();

  return {
    elemento: formulario,
    get visible() {
      return !formulario.hidden;
    },
    /** Muestra u oculta la pantalla; al ocultarla olvida lo marcado. */
    mostrar(visible) {
      formulario.hidden = !visible;
      if (!visible) formulario.reset();
      pintarEnviar();
    },
    /** Marca lo que ya está en las creencias, sin pisar lo que el estudiante marcó. */
    actualizar(creencias) {
      if (formulario.hidden) return;
      for (const grupo of grupos) {
        const nivel = creencias.habilidades?.[grupo.atomo];
        if (nivel === undefined || marcado(grupo)) continue;
        const valor = nivel === NIVEL_DESCONOCIDO ? SIN_EXPERIENCIA : String(nivel);
        const radio = grupo.radios.find((candidato) => candidato.value === valor);
        if (radio) radio.checked = true;
      }
      pintarEnviar();
    },
    bloquear(valor) {
      ocupado = valor;
      for (const grupo of grupos) grupo.elemento.disabled = valor;
      pintarEnviar();
    },
  };
}
