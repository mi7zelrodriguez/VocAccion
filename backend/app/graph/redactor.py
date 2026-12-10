"""Nodo `redactor`: arma la respuesta del turno (mensaje, chips y progreso).

T03: texto fijo por fase, sin chips. T04 usa `templates.py`; T06, el redactor Gemini.
"""

from typing import Any

from backend.app.graph.state import ORDEN_FASES, Fase, VocState
from backend.app.settings import TOTAL_PASOS

TEXTO_POR_FASE: dict[Fase, str] = {
    Fase.BIENVENIDA: (
        "¡Hola! Soy VocAcción, una herramienta exploratoria de orientación vocacional. "
        "Escribe cualquier mensaje para empezar."
    ),
    Fase.INTERESES: "Cuéntame qué cursos o actividades disfrutas.",
    Fase.HABILIDADES: "Cuéntame qué tareas has resuelto bien, solo o en equipo.",
    Fase.CONTEXTO: "Cuéntame tus metas, si prefieres formación universitaria o técnica y dónde.",
}
TEXTO_RESULTADOS = "Prolog evaluó {cantidad} carreras del catálogo."
TEXTO_FALLO_PROLOG = (
    "No pude calcular tus resultados en este momento. "
    "Tus respuestas están guardadas: intenta de nuevo enviando otro mensaje."
)
IA_ESTADO_OFF = "off"


def _mensaje(state: VocState, fase: Fase) -> str:
    if fase is not Fase.RESULTADOS:
        return TEXTO_POR_FASE[fase]
    resultados = state.get("resultados")
    if resultados is None:
        return TEXTO_FALLO_PROLOG
    return TEXTO_RESULTADOS.format(cantidad=len(resultados.get("carreras", [])))


def progreso(fase: Fase) -> dict[str, Any]:
    """Progreso visible: paso 0 (BIENVENIDA) a 4 (RESULTADOS)."""
    return {"fase": fase.value, "paso": ORDEN_FASES.index(fase), "total": TOTAL_PASOS}


def nodo_redactor(state: VocState) -> dict[str, Any]:
    """Deja en `respuesta` el mensaje de la fase actual."""
    fase = Fase(state.get("fase", Fase.BIENVENIDA.value))
    respuesta = {"mensaje": _mensaje(state, fase), "chips": [], "progreso": progreso(fase)}
    return {"respuesta": respuesta, "ia_estado": IA_ESTADO_OFF}
