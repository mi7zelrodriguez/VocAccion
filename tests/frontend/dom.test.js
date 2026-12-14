// dom.js (T12): el texto nunca se interpreta como HTML y los enlaces solo son http(s).

import { describe, expect, it } from "vitest";
import { crear, enlace, urlSegura } from "../../frontend/dom.js";

const PELIGROSOS = [
  "<script>alert(1)</script>",
  '<img src=x onerror="alert(1)">',
];

describe("dom.js · crear", () => {
  it.each(PELIGROSOS)("«%s» queda como texto", (texto) => {
    const elemento = crear("p", { texto });
    expect(elemento.textContent).toBe(texto);
    expect(elemento.children).toHaveLength(0);
    expect(elemento.querySelector("script, img")).toBeNull();
  });

  it("los atributos se fijan como texto, no como marcado", () => {
    const elemento = crear("span", { atributos: { title: PELIGROSOS[1] } });
    expect(elemento.getAttribute("title")).toBe(PELIGROSOS[1]);
    expect(elemento.children).toHaveLength(0);
  });
});

describe("dom.js · enlaces", () => {
  it.each(["https://www.uns.edu.pe/carreras", "http://example.org/a?b=1"])("%s → enlace seguro", (url) => {
    const a = enlace("Fuente", url);
    expect(a.tagName).toBe("A");
    expect(a.getAttribute("href")).toBe(new URL(url).href);
    expect(a.getAttribute("rel")).toBe("noopener noreferrer");
    expect(a.getAttribute("target")).toBe("_blank");
  });

  it.each([
    "javascript:alert(1)",
    "JavaScript:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "/static/app.js",
    "carreras.html",
    "//example.org/sin-protocolo",
  ])("%s → solo texto, sin href", (url) => {
    expect(urlSegura(url)).toBeNull();
    const elemento = enlace("Fuente", url);
    expect(elemento.tagName).toBe("SPAN");
    expect(elemento.hasAttribute("href")).toBe(false);
    expect(elemento.textContent).toBe("Fuente");
  });
});
