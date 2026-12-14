// correccion.js (T13): formulario «Cambiar mis datos». Marca las creencias, envía solo lo que
// difiere y, si no difiere nada, no envía. No decide nada: lo que vale lo decide el servidor.

import { beforeEach, describe, expect, it, vi } from "vitest";
import { crearCorreccion } from "../../frontend/correccion.js";
import { fixture } from "./ayudas.js";

const creencias = () => fixture("estado_sesion").creencias;

function radio(formulario, nombre, valor) {
  return formulario.querySelector(`input[name="${nombre}"][value="${valor}"]`);
}

function enviar(formulario) {
  formulario.requestSubmit();
}

describe("correccion.js", () => {
  let alEnviar;
  let correccion;
  let formulario;

  beforeEach(() => {
    document.body.replaceChildren();
    alEnviar = vi.fn();
    correccion = crearCorreccion(fixture("etiquetas"), alEnviar);
    document.body.append(correccion.elemento);
    formulario = correccion.elemento.querySelector("form");
  });

  it("empieza oculto y al abrirse queda marcado con las creencias", () => {
    expect(correccion.elemento.hidden).toBe(true);
    correccion.abrir(creencias());
    expect(correccion.elemento.hidden).toBe(false);
    expect(radio(formulario, "correccion-interes-informatica", "4").checked).toBe(true);
    expect(radio(formulario, "correccion-interes-arte_diseno", "0").checked).toBe(true);
    expect(radio(formulario, "correccion-habilidad-analisis_logico", "4").checked).toBe(true);
    // «desconocido» se marca como «Nunca lo probé», nunca como 0.
    expect(radio(formulario, "correccion-habilidad-creatividad", "sin_experiencia").checked).toBe(true);
    expect(radio(formulario, "correccion-habilidad-creatividad", "0").checked).toBe(false);
    expect(radio(formulario, "correccion-meta", "innovar_tecnologia").checked).toBe(true);
    expect(radio(formulario, "correccion-meta", "emprender").checked).toBe(false);
    expect(radio(formulario, "correccion-formacion", "universitaria").checked).toBe(true);
    expect(radio(formulario, "correccion-movilidad", "peru").checked).toBe(true);
  });

  it("tres secciones: intereses, habilidades y contexto", () => {
    const leyendas = [...formulario.querySelectorAll(":scope > fieldset > legend")].map((l) => l.textContent);
    expect(leyendas).toEqual(["Tus intereses", "Tus habilidades", "Metas y contexto"]);
  });

  it("envía solo las claves que difieren de las creencias", () => {
    correccion.abrir(creencias());
    radio(formulario, "correccion-interes-arte_diseno", "3").checked = true;
    radio(formulario, "correccion-habilidad-organizacion_liderazgo", "2").checked = true;
    radio(formulario, "correccion-meta", "emprender").checked = true;
    radio(formulario, "correccion-meta", "innovar_tecnologia").checked = false;
    radio(formulario, "correccion-movilidad", "indistinto").checked = true;
    enviar(formulario);
    expect(alEnviar).toHaveBeenCalledTimes(1);
    expect(alEnviar.mock.calls[0][0]).toEqual({
      intereses: { arte_diseno: 3 },
      habilidades: { organizacion_liderazgo: 2 },
      metas: ["emprender"],
      movilidad: "indistinto",
    });
  });

  it("quitar todas las metas envía una lista vacía", () => {
    correccion.abrir(creencias());
    radio(formulario, "correccion-meta", "innovar_tecnologia").checked = false;
    enviar(formulario);
    expect(alEnviar.mock.calls[0][0]).toEqual({ metas: [] });
  });

  it("«Nunca lo probé» se envía como sin_experiencia", () => {
    correccion.abrir(creencias());
    radio(formulario, "correccion-habilidad-analisis_logico", "sin_experiencia").checked = true;
    enviar(formulario);
    expect(alEnviar.mock.calls[0][0]).toEqual({ habilidades: { analisis_logico: "sin_experiencia" } });
  });

  it("sin cambios no envía y lo dice", () => {
    correccion.abrir(creencias());
    enviar(formulario);
    expect(alEnviar).not.toHaveBeenCalled();
    expect(correccion.elemento.querySelector(".correccion-estado").textContent).toBe("No cambiaste ningún dato.");
  });

  it("al abrirse de nuevo vuelve a marcar las creencias y borra el aviso", () => {
    correccion.abrir(creencias());
    radio(formulario, "correccion-interes-gestion", "4").checked = true;
    enviar(formulario);
    correccion.cerrar();
    correccion.abrir(creencias());
    expect(radio(formulario, "correccion-interes-gestion", "0").checked).toBe(true);
    expect(correccion.elemento.querySelector(".correccion-estado").textContent).toBe("");
  });

  it("una habilidad sin dato queda sin marcar y no se envía si no se toca", () => {
    const sinCreatividad = creencias();
    delete sinCreatividad.habilidades.creatividad;
    correccion.abrir(sinCreatividad);
    const marcados = formulario.querySelectorAll('input[name="correccion-habilidad-creatividad"]:checked');
    expect(marcados).toHaveLength(0);
    enviar(formulario);
    expect(alEnviar).not.toHaveBeenCalled();
  });

  it("bloqueado no envía; «Cancelar» lo cierra", () => {
    correccion.abrir(creencias());
    radio(formulario, "correccion-interes-gestion", "4").checked = true;
    correccion.bloquear(true);
    enviar(formulario);
    expect(alEnviar).not.toHaveBeenCalled();
    correccion.bloquear(false);
    correccion.elemento.querySelector(".correccion-cancelar").click();
    expect(correccion.elemento.hidden).toBe(true);
  });

  it("solo usa textContent: un nombre con marcas HTML se muestra como texto", () => {
    const etiquetas = fixture("etiquetas");
    etiquetas.areas.matematica = "<img src=x onerror=alert(1)>";
    const otra = crearCorreccion(etiquetas, alEnviar);
    expect(otra.elemento.querySelector("img")).toBeNull();
    expect(otra.elemento.textContent).toContain("<img src=x onerror=alert(1)>");
  });
});
