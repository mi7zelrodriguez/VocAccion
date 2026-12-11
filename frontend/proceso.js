// "Cómo lo pensé · N pasos": los pasos reales del turno (campo `pasos` de la API).

import { crear } from "./dom.js";

const RETARDO_PASO_MS = 40;

/** Desplegable cerrado con los pasos del turno, o null si no hay pasos. */
export function crearProceso(pasos) {
  if (!Array.isArray(pasos) || pasos.length === 0) return null;
  const lista = crear("ol", { clase: "proceso-hilo" });
  pasos.forEach((paso, indice) => {
    const item = crear("li", { clase: "proceso-paso" }, [
      crear("span", { clase: "proceso-agente", texto: paso.agente }),
      crear("span", { clase: "proceso-texto", texto: paso.texto }),
    ]);
    item.style.animationDelay = `${indice * RETARDO_PASO_MS}ms`;
    lista.append(item);
  });
  const resumen = `Cómo lo pensé · ${pasos.length} ${pasos.length === 1 ? "paso" : "pasos"}`;
  const desplegable = crear("details", { clase: "proceso" }, [crear("summary", { texto: resumen }), lista]);
  // Al abrirlo dentro de la conversación, que se vea lo que se desplegó.
  desplegable.addEventListener("toggle", () => {
    if (desplegable.open) lista.scrollIntoView({ block: "nearest" });
  });
  return desplegable;
}
