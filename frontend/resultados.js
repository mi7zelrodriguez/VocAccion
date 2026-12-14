// Resultados (CONTRATO §6): vista Resumen y vista Detalle. Solo muestra datos del servidor.
// El núcleo vocacional (puntaje) y la lectura de metas y contexto van separados.

import { crear, crearSvg, enfocar, enlace, prefiereSinMovimiento, simbolo } from "./dom.js";

const PORCENTAJE = 100;
const ETIQUETA_EMPATE = "empate";
const TIPO_INTERES = "interes";
const TIPO_HABILIDAD = "habilidad";
const NOMBRE_DIMENSION = { meta: "Meta", formacion: "Formación", movilidad: "Dónde estudiar" };
const GRUPO_DIMENSION = { meta: "metas", formacion: "formacion", movilidad: "movilidad" };
const TEXTO_ESTADO = {
  coincide: "coincide",
  no_registrado: "la fuente no lo registra",
  sin_datos: "sin datos", // solo en consultas guardadas antes de D143
};
// En buen ingreso el estado compara con la mediana del catálogo (D143).
const TEXTO_ESTADO_INGRESO = {
  coincide: "igual o sobre la mediana del catálogo",
  no_registrado: "bajo la mediana del catálogo",
};
const META_INGRESO = "buen_ingreso";
const TEXTO_SIN_INTERES = "No te interesa (0)";
const TEXTO_CAMBIAR_DATOS = "Cambiar mis datos";
// Duración total del dibujo de los hilos del resumen (coincide con styles.css).
const DURACION_UNION_MS = 540;
// T15b (D137): carreras a la vista en el resumen; las demás, tras «Ver las demás».
const MAX_CARRERAS_RESUMEN = 5;

const puntaje = (valor) => Math.round(valor * PORCENTAJE);
const tieneEmpate = (item) => item.etiquetas.includes(ETIQUETA_EMPATE);
const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;

/** Primer lugar: la primera carrera y las que siguen unidas por la etiqueta de empate. */
function grupoInicial(nucleo) {
  const grupo = [nucleo[0]];
  for (let i = 1; i < nucleo.length && tieneEmpate(nucleo[i - 1]) && tieneEmpate(nucleo[i]); i++) {
    grupo.push(nucleo[i]);
  }
  return grupo;
}

function nombresDeTrazas(grupo, tipo, nombres) {
  const atomos = [];
  for (const item of grupo) {
    for (const traza of item.trazas) {
      const aporta = typeof traza.valor === "number" && traza.valor > 0;
      if (traza.tipo === tipo && aporta && !atomos.includes(traza.atomo)) atomos.push(traza.atomo);
    }
  }
  return atomos.map((atomo) => nombres[atomo] ?? atomo);
}

function columna(clase, caracter, titulo, nombres) {
  return crear("div", { clase: `columna columna-${clase}` }, [
    crear("h3", { clase: "columna-titulo" }, [simbolo(caracter, clase), document.createTextNode(` ${titulo}`)]),
    crear("ul", { clase: "columna-lista" }, nombres.map((nombre) => crear("li", { texto: nombre }))),
  ]);
}

function union() {
  // Los hilos salen del centro de cada columna (25 % y 75 % del ancho) y se unen en el rombo.
  const svg = crearSvg("svg", {
    class: "union", viewBox: "0 0 240 84", "aria-hidden": "true", focusable: "false",
  });
  svg.append(
    crearSvg("path", { class: "union-hilo union-gusto", d: "M60 0 C60 40 120 28 120 62", pathLength: 1 }),
    crearSvg("path", { class: "union-hilo union-practica", d: "M180 0 C180 40 120 28 120 62", pathLength: 1 }),
    crearSvg("polygon", { class: "union-rombo", points: "120,60 131,71 120,82 109,71" }),
  );
  return svg;
}

function botonImprimir() {
  const boton = crear("button", {
    clase: "boton boton-secundario",
    texto: "Guardar como PDF",
    atributos: { type: "button" },
  });
  boton.addEventListener("click", () => window.print());
  return boton;
}

function acciones(...botones) {
  return crear("div", { clase: "acciones-resultados" }, botones);
}

function botonDetalle(alPulsar, etiquetaAccesible) {
  const boton = crear("button", {
    clase: "boton boton-secundario",
    texto: "Ver el detalle",
    atributos: { type: "button" },
  });
  if (etiquetaAccesible) boton.setAttribute("aria-label", etiquetaAccesible);
  boton.addEventListener("click", alPulsar);
  return boton;
}

function ganadoras(grupo) {
  const lista = crear("div", { clase: grupo.length > 1 ? "ganadoras ganadoras-empate" : "ganadoras" });
  for (const item of grupo) {
    const partes = [
      crear("span", { clase: "carrera-nombre", texto: item.nombre }),
      crear("span", { clase: "carrera-puntaje", texto: `puntaje ${puntaje(item.base)} de 100` }),
    ];
    if (grupo.length > 1) partes.push(crear("span", { clase: "marca-empate", texto: "empate" }));
    lista.append(crear("p", { clase: "ganadora" }, partes));
  }
  return lista;
}

/** Filas bajo las ganadoras; desde `aLaVista` quedan ocultas hasta pulsar «Ver las demás». */
function filasRestantes(restantes, verDetalle, aLaVista) {
  if (restantes.length === 0) return null;
  const lista = crear("ul", { clase: "otras-carreras", atributos: { "aria-label": "Otras carreras del núcleo" } });
  for (const [posicion, item] of restantes.entries()) {
    const partes = [
      crear("span", { clase: "fila-nombre", texto: item.nombre }),
      crear("span", { clase: "fila-puntaje", texto: `puntaje ${puntaje(item.base)} de 100` }),
    ];
    if (tieneEmpate(item)) partes.push(crear("span", { clase: "marca-empate", texto: "empate" }));
    partes.push(botonDetalle(() => verDetalle(item.carrera), `Ver el detalle de ${item.nombre}`));
    const fila = crear("li", { clase: "fila-carrera" }, partes);
    if (posicion >= aLaVista) {
      fila.classList.add("fila-plegada");
      fila.hidden = true;
    }
    lista.append(fila);
  }
  return lista;
}

/** Muestra las filas ocultas y desaparece; el foco pasa a la primera carrera mostrada. */
function botonDemas(lista) {
  const ocultas = lista ? [...lista.querySelectorAll(".fila-plegada")] : [];
  if (ocultas.length === 0) return null;
  const boton = crear("button", {
    clase: "boton boton-secundario ver-demas",
    texto: `Ver las demás (${ocultas.length})`,
    atributos: { type: "button" },
  });
  boton.addEventListener("click", () => {
    for (const fila of ocultas) {
      fila.classList.remove("fila-plegada");
      fila.hidden = false;
    }
    boton.remove();
    enfocar(ocultas[0].querySelector("button"));
  });
  return boton;
}

const soles = (cifra) => `S/ ${String(cifra).replace(/\B(?=(\d{3})+(?!\d))/g, " ")}`;

const conFuente = (fuente) => [
  enlace(fuente.titulo, fuente.url),
  document.createTextNode(` · consultada el ${fuente.fecha}`),
];

/** D143: institutos técnicos, solo informativo (no entran en el ranking). */
function tecnica(datos) {
  if (!datos) return null;
  const institutos = datos.instituciones.map((instituto) => crear("section", { clase: "grupo-carrera" }, [
    crear("h4", { texto: instituto.nombre }),
    crear("p", { texto: `Gestión ${instituto.gestion}. Dato de ${instituto.fecha_dato}.` }),
    instituto.aviso ? crear("p", { clase: "nota", texto: instituto.aviso }) : null,
    crear("ul", {}, instituto.carreras.map((carrera) => crear("li", { texto: carrera }))),
    crear("p", {}, conFuente(instituto.fuente)),
  ].filter(Boolean)));
  return plegable("Institutos técnicos de Nuevo Chimbote (no entran en el puntaje)", institutos);
}

function avisosYNotas(resultados, grupo) {
  const textos = [...resultados.avisos];
  for (const item of grupo) if (item.nota) textos.push(`${item.nombre}: ${item.nota}`);
  if (textos.length === 0) return null;
  return crear("ul", { clase: "avisos" }, textos.map((texto) => crear("li", { texto })));
}

/** T13 (D125): «Cambiar mis datos» sustituye a la línea fija de D117; no se imprime. */
function botonCambiar(alCambiar) {
  if (!alCambiar) return null; // una consulta guardada es solo lectura
  const boton = crear("button", {
    clase: "boton boton-principal resumen-cambiar",
    texto: TEXTO_CAMBIAR_DATOS,
    atributos: { type: "button" },
  });
  boton.addEventListener("click", alCambiar);
  return boton;
}

function vistaResumen(resultados, etiquetas, verDetalle, alCambiar) {
  const nucleo = resultados.nucleo;
  const titulo = crear("h2", { clase: "vista-titulo", atributos: { tabindex: "-1" } });
  const partes = [];
  // Las 5 primeras tal como llegan: un empate grande no las amplía (D137).
  const grupo = nucleo.length ? grupoInicial(nucleo) : [];
  const destacadas = grupo.slice(0, MAX_CARRERAS_RESUMEN);
  if (nucleo.length === 0) {
    titulo.textContent = "Todavía no hay un núcleo vocacional";
    partes.push(titulo);
  } else {
    partes.push(
      crear("div", { clase: "columnas" }, [
        columna("gusto", "●", "Te gusta", nombresDeTrazas(grupo, TIPO_INTERES, etiquetas.areas)),
        columna("practica", "■", "Ya haces", nombresDeTrazas(grupo, TIPO_HABILIDAD, etiquetas.habilidades)),
      ]),
      union(),
    );
    titulo.textContent = "Tus dos hilos se juntan en";
    const filas = filasRestantes(
      nucleo.slice(destacadas.length), verDetalle, MAX_CARRERAS_RESUMEN - destacadas.length,
    );
    partes.push(titulo, ganadoras(destacadas), filas, botonDemas(filas));
  }
  partes.push(
    avisosYNotas(resultados, destacadas),
    tecnica(resultados.tecnica),
    crear("p", { clase: "resumen-guia", texto: "Esto es una guía para explorar, no una respuesta definitiva." }),
    acciones(...[botonCambiar(alCambiar), botonDetalle(() => verDetalle(null)), botonImprimir()].filter(Boolean)),
  );
  return { vista: crear("div", { clase: "vista vista-resumen" }, partes.filter(Boolean)), titulo };
}

function barra(clase, caracter, texto, valor) {
  const relleno = crear("span", { clase: "barra-relleno" });
  relleno.style.width = `${puntaje(valor)}%`;
  return crear("div", { clase: `barra-puntaje barra-${clase}` }, [
    crear("span", { clase: "barra-etiqueta" }, [simbolo(caracter, clase), document.createTextNode(` ${texto}`)]),
    crear("span", { clase: "barra-pista", atributos: { "aria-hidden": "true" } }, [relleno]),
    crear("span", { clase: "barra-numero", texto: `${puntaje(valor)} de 100` }),
  ]);
}

function articuloCarrera(item, prefijo) {
  const id = `${prefijo}-detalle-${item.carrera}`;
  const titulo = crear("h3", { texto: item.nombre, atributos: { tabindex: "-1", id } });
  const areas = `${plural(item.cobertura.i, "área", "áreas")} que respondiste`;
  const cobertura = `basado en ${areas} y ${plural(item.cobertura.h, "habilidad", "habilidades")}`;
  const partes = [
    titulo,
    barra("gusto", "●", "Te gusta", item.interes),
    barra("practica", "■", "Ya haces", item.habilidad),
    barra("cruce", "◆", "Combinado", item.base),
    crear("p", { clase: "cobertura", texto: cobertura }),
  ];
  if (tieneEmpate(item)) partes.push(crear("p", { clase: "marca-empate", texto: "empate" }));
  if (item.nota) partes.push(crear("p", { clase: "nota", texto: item.nota }));
  return crear("article", { clase: "carrera-detalle" }, partes);
}

function plegable(titulo, contenido) {
  return crear("details", { clase: "plegable" }, [crear("summary", { texto: titulo }), ...contenido]);
}

function porQue(nucleo, etiquetas) {
  return nucleo.map((item) => {
    const filas = item.trazas.map((traza) => {
      const esInteres = traza.tipo === TIPO_INTERES;
      const nombre = (esInteres ? etiquetas.areas : etiquetas.habilidades)[traza.atomo] ?? traza.atomo;
      const peso = traza.peso === null || traza.peso === undefined ? "" : `, peso ${traza.peso}`;
      return crear("li", {}, [
        simbolo(esInteres ? "●" : "■", esInteres ? "gusto" : "practica"),
        document.createTextNode(` ${nombre}: ${esInteres && traza.valor === 0 ? TEXTO_SIN_INTERES : `nivel ${traza.valor}`}${peso}`),
      ]);
    });
    return crear("section", { clase: "grupo-carrera" }, [
      crear("h4", { texto: item.nombre }),
      crear("ul", { clase: "lista-trazas" }, filas),
    ]);
  });
}

function agruparPorCarrera(filas) {
  const grupos = new Map();
  for (const fila of filas) {
    if (!grupos.has(fila.carrera)) grupos.set(fila.carrera, []);
    grupos.get(fila.carrera).push(fila);
  }
  return grupos;
}

/** Cifra de ingreso de una carrera: monto, periodo, fuente y que es una referencia nacional. */
function detalleIngreso(ingreso) {
  if (!ingreso) return [];
  const texto = `. ${soles(ingreso.cifra)} al mes en promedio (${ingreso.periodo}), familia «${ingreso.familia}»: ${ingreso.nota}. `;
  return [document.createTextNode(texto), ...conFuente(ingreso.fuente)];
}

function movilidadExtranjero(extranjero) {
  if (!extranjero) return [];
  return [
    crear("p", { texto: extranjero.texto }),
    crear("ul", {}, extranjero.fuentes.map((fuente) => crear("li", {}, conFuente(fuente)))),
  ];
}

function metasYContexto(resultados, nombresCarrera, etiquetas) {
  const grupos = agruparPorCarrera(resultados.contexto);
  if (grupos.size === 0 && !resultados.extranjero) {
    return [crear("p", { texto: "No hay metas ni contexto que comparar." })];
  }
  const ingresos = new Map((resultados.ingresos ?? []).map((ingreso) => [ingreso.carrera, ingreso]));
  const secciones = [...grupos].map(([carrera, filas]) => {
    const items = filas.map((fila) => {
      const valor = etiquetas[GRUPO_DIMENSION[fila.dimension]]?.[fila.valor] ?? fila.valor;
      const dimension = NOMBRE_DIMENSION[fila.dimension] ?? fila.dimension;
      const ingreso = fila.valor === META_INGRESO ? ingresos.get(carrera) : undefined;
      const estado = (ingreso ? TEXTO_ESTADO_INGRESO : TEXTO_ESTADO)[fila.estado] ?? fila.estado;
      return crear("li", {}, [
        document.createTextNode(`${dimension}: ${valor}: ${estado}`), ...detalleIngreso(ingreso),
      ]);
    });
    return crear("section", { clase: "grupo-carrera" }, [
      crear("h4", { texto: nombresCarrera.get(carrera) ?? carrera }),
      crear("ul", {}, items),
    ]);
  });
  return [...movilidadExtranjero(resultados.extranjero), ...secciones];
}

function fuentes(lista, nombresCarrera) {
  return [...agruparPorCarrera(lista)].map(([carrera, filas]) => crear("section", { clase: "grupo-carrera" }, [
    crear("h4", { texto: nombresCarrera.get(carrera) ?? carrera }),
    crear("ul", {}, filas.map((fuente) => crear("li", {}, [
      enlace(fuente.titulo, fuente.url),
      document.createTextNode(` · consultada el ${fuente.fecha}`),
    ]))),
  ]));
}

function vistaDetalle(resultados, etiquetas, volver, prefijo) {
  const nombresCarrera = new Map(
    [...resultados.nucleo, ...resultados.insuficientes].map((item) => [item.carrera, item.nombre]),
  );
  const botonVolver = crear("button", {
    clase: "boton boton-secundario", texto: "← Volver al resumen", atributos: { type: "button" },
  });
  botonVolver.addEventListener("click", volver);
  const titulo = crear("h2", { clase: "vista-titulo", texto: "Detalle", atributos: { tabindex: "-1" } });
  const nucleo = resultados.nucleo.length
    ? resultados.nucleo.map((item) => articuloCarrera(item, prefijo))
    : [crear("p", { texto: "No hay carreras con información suficiente para calcular un puntaje." })];
  const vista = crear("div", { clase: "vista vista-detalle", atributos: { hidden: "" } }, [
    acciones(botonVolver, botonImprimir()),
    titulo,
    ...nucleo,
    plegable("Por qué salió así", porQue(resultados.nucleo, etiquetas)),
    plegable("Tus metas y contexto (no cambian el puntaje)", metasYContexto(resultados, nombresCarrera, etiquetas)),
    plegable("Fuentes y fecha de consulta", fuentes(resultados.fuentes, nombresCarrera)),
  ]);
  return { vista, titulo };
}

// Al imprimir (botón o Ctrl+P) salen resumen y detalle con los desplegables abiertos y todas
// las carreras del resumen.
let abiertosParaImprimir = [];
let plegadasParaImprimir = [];
window.addEventListener("beforeprint", () => {
  document.body.classList.add("imprimiendo");
  abiertosParaImprimir = [...document.querySelectorAll(".vista-detalle details:not([open])")];
  for (const desplegable of abiertosParaImprimir) desplegable.open = true;
  plegadasParaImprimir = [...document.querySelectorAll(".fila-plegada")];
  for (const fila of plegadasParaImprimir) fila.hidden = false;
});
window.addEventListener("afterprint", () => {
  document.body.classList.remove("imprimiendo");
  for (const desplegable of abiertosParaImprimir) desplegable.open = false;
  abiertosParaImprimir = [];
  // Las que se mostraron con «Ver las demás» ya no llevan la clase y no vuelven a ocultarse.
  for (const fila of plegadasParaImprimir) fila.hidden = fila.classList.contains("fila-plegada");
  plegadasParaImprimir = [];
});

/** Pinta los resultados en `contenedor`: el resumen primero; el dibujo de los hilos, una sola
 *  vez y solo si `animar` (una consulta guardada se muestra sin movimiento). Con `alCambiar`
 *  (T13) el resumen lleva el botón «Cambiar mis datos». */
export function mostrarResultados(
  contenedor, resultados, etiquetas, { animar = true, enfocarTitulo = true, alCambiar = null } = {},
) {
  const prefijo = contenedor.id || "resultados";
  let resumen;
  let detalle;

  function verDetalle(carrera) {
    contenedor.classList.remove("animar-union");
    resumen.vista.hidden = true;
    detalle.vista.hidden = false;
    const destino = carrera ? detalle.vista.querySelector(`#${CSS.escape(`${prefijo}-detalle-${carrera}`)}`) : null;
    enfocar(destino ?? detalle.titulo);
  }

  function volver() {
    detalle.vista.hidden = true;
    resumen.vista.hidden = false;
    enfocar(resumen.titulo);
  }

  resumen = vistaResumen(resultados, etiquetas, verDetalle, alCambiar);
  detalle = vistaDetalle(resultados, etiquetas, volver, prefijo);
  contenedor.replaceChildren(resumen.vista, detalle.vista);
  if (animar && resultados.nucleo.length && !prefiereSinMovimiento()) {
    contenedor.classList.add("animar-union");
    setTimeout(() => contenedor.classList.remove("animar-union"), DURACION_UNION_MS);
  }
  if (enfocarTitulo) enfocar(resumen.titulo);
}
