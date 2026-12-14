// T18 (D143): ingresos con cifra y fuente, texto de movilidad, institutos técnicos, sin lista de
// información insuficiente y sin botón de estabilidad laboral.

import { beforeEach, describe, expect, it, vi } from "vitest";
import { crearCorreccion } from "../../frontend/correccion.js";
import { mostrarResultados } from "../../frontend/resultados.js";
import { fixture } from "./ayudas.js";

const FUENTE = { titulo: "Fuente", url: "https://ejemplo.gob.pe/a.pdf", fecha: "2026-12-14" };
const NOTA = "referencia nacional de la familia de carrera, no de egresados UNS";

function resultados(extra) {
  const base = structuredClone(fixture("mensaje_resultados").resultados);
  return { ...base, contexto: [], ingresos: [], extranjero: null, tecnica: null, ...extra };
}

describe("resultados con datos de contexto", () => {
  let contenedor;
  const etiquetas = () => fixture("etiquetas");

  beforeEach(() => {
    document.body.replaceChildren();
    contenedor = document.createElement("div");
    document.body.append(contenedor);
    Element.prototype.scrollIntoView = () => {}; // jsdom no lo implementa
  });

  const pintar = (datos) => mostrarResultados(contenedor, datos, etiquetas(), { animar: false });

  it("buen ingreso muestra cifra, periodo, fuente y que es una referencia nacional", () => {
    const fila = { carrera: "ing_civil", dimension: "meta", valor: "buen_ingreso", estado: "coincide" };
    pintar(resultados({
      contexto: [fila],
      ingresos: [{ carrera: "ing_civil", cifra: 3794, periodo: "2022", poblacion: "Jóvenes", familia: "Ingeniería Civil", nota: NOTA, fuente: FUENTE }],
    }));
    const texto = contenedor.querySelector(".vista-detalle").textContent;
    expect(texto).toContain("S/ 3 794");
    expect(texto).toContain("2022");
    expect(texto).toContain(NOTA);
    expect(texto).toContain("2026-12-14");
    expect(contenedor.querySelector(`.vista-detalle a[href="${FUENTE.url}"]`)).not.toBeNull();
  });

  it("extranjero muestra el texto y sus fuentes", () => {
    const texto = "La UNS registra convenios con instituciones de Argentina y México (2023); consulta su vigencia";
    pintar(resultados({ extranjero: { texto, fuentes: [FUENTE] } }));
    expect(contenedor.querySelector(".vista-detalle").textContent).toContain(texto);
  });

  it("técnica lista los institutos en el resumen, con el aviso de licenciamiento", () => {
    pintar(resultados({
      tecnica: { instituciones: [
        { nombre: "IESTP Salazar", gestion: "pública", fecha_dato: "2026-12-14", aviso: "Sin licenciamiento institucional.", carreras: ["Contabilidad"], fuente: FUENTE },
      ] },
    }));
    const texto = contenedor.querySelector(".vista-resumen").textContent;
    expect(texto).toContain("IESTP Salazar");
    expect(texto).toContain("Contabilidad");
    expect(texto).toContain("Sin licenciamiento institucional.");
    expect(texto).toContain("2026-12-14");
  });

  it("no lista las carreras sin información suficiente", () => {
    const datos = resultados({});
    expect(datos.insuficientes.length).toBeGreaterThan(0);
    pintar(datos);
    expect(contenedor.textContent).not.toMatch(/informaci[oó]n suficiente/i);
  });

  it("una consulta guardada sin las claves nuevas se sigue abriendo", () => {
    const antigua = structuredClone(fixture("mensaje_resultados").resultados);
    for (const clave of ["ingresos", "extranjero", "tecnica"]) delete antigua[clave];
    expect(() => pintar(antigua)).not.toThrow();
  });
});

describe("estabilidad laboral no se ofrece", () => {
  it("no hay casilla y, si ya estaba escrita, no se quita al corregir otra meta", () => {
    const alEnviar = vi.fn();
    const correccion = crearCorreccion(fixture("etiquetas"), alEnviar);
    document.body.replaceChildren(correccion.elemento);
    expect(correccion.elemento.querySelector('[value="estabilidad_laboral"]')).toBeNull();
    correccion.abrir({ ...fixture("estado_sesion").creencias, metas: ["estabilidad_laboral"] });
    correccion.elemento.querySelector("form").requestSubmit();
    expect(alEnviar).not.toHaveBeenCalled();
    correccion.elemento.querySelector('[value="emprender"]').checked = true;
    correccion.elemento.querySelector("form").requestSubmit();
    expect(alEnviar.mock.calls[0][0]).toEqual({ metas: ["emprender", "estabilidad_laboral"] });
  });
});
