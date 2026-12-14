// "Mis consultas": se guardan solo en este navegador (localStorage), como mucho 20,
// solo al llegar a resultados. Cada una lleva fecha, resultados y creencias: nunca texto
// del estudiante. Si lo guardado está dañado, se ignora sin romper la página.

const CLAVE = "vocaccion.consultas.v1";
const MAXIMO = 20;
const CLAVES_CREENCIAS = ["intereses", "habilidades", "metas", "formacion", "movilidad"];
const LISTAS_RESULTADOS = ["nucleo", "contexto", "fuentes", "insuficientes", "avisos"];

const esObjeto = (valor) => typeof valor === "object" && valor !== null && !Array.isArray(valor);

function esConsultaValida(consulta) {
  return esObjeto(consulta)
    && typeof consulta.id === "string"
    && typeof consulta.fecha === "string"
    && !Number.isNaN(Date.parse(consulta.fecha))
    && esObjeto(consulta.resultados)
    && LISTAS_RESULTADOS.every((clave) => Array.isArray(consulta.resultados[clave]))
    && esObjeto(consulta.creencias);
}

/** Consultas guardadas, la más reciente primero; [] si no hay o están dañadas. */
export function leerConsultas() {
  try {
    const crudo = JSON.parse(window.localStorage.getItem(CLAVE) ?? "[]");
    return Array.isArray(crudo) ? crudo.filter(esConsultaValida).slice(0, MAXIMO) : [];
  } catch {
    return [];
  }
}

function escribir(consultas) {
  try {
    window.localStorage.setItem(CLAVE, JSON.stringify(consultas.slice(0, MAXIMO)));
    return true;
  } catch {
    return false;
  }
}

function soloCreencias(creencias) {
  const copia = {};
  for (const clave of CLAVES_CREENCIAS) if (clave in (creencias ?? {})) copia[clave] = creencias[clave];
  return copia;
}

function nuevoId() {
  return window.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

/** Guarda una consulta terminada (resultados del servidor y creencias por átomo). Con `id`
 *  (T13, D128) reemplaza la consulta guardada con ese id en lugar de añadir otra. */
export function guardarConsulta(resultados, creencias, id = nuevoId()) {
  const consulta = {
    id,
    fecha: new Date().toISOString(),
    resultados: Object.fromEntries(LISTAS_RESULTADOS.map((clave) => [clave, resultados[clave]])),
    creencias: soloCreencias(creencias),
  };
  escribir([consulta, ...leerConsultas().filter((otra) => otra.id !== id)]);
  return consulta;
}

/** Identificador local de una consulta (lo genera el cliente; nunca lleva texto). */
export { nuevoId as nuevoIdConsulta };

export function borrarConsulta(id) {
  return escribir(leerConsultas().filter((consulta) => consulta.id !== id));
}

export function borrarTodas() {
  try {
    window.localStorage.removeItem(CLAVE);
    return true;
  } catch {
    return false;
  }
}

const formato = new Intl.DateTimeFormat("es-PE", { dateStyle: "medium", timeStyle: "short" });

export function fechaLegible(fecha) {
  return formato.format(new Date(fecha));
}

export function carreraPrincipal(consulta) {
  return consulta.resultados.nucleo[0]?.nombre ?? "Sin resultado";
}
