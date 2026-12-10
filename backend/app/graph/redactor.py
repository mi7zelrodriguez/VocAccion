"""Nodo `redactor`: arma la respuesta del turno (mensaje, chips y progreso).

T04: solo plantillas (`templates.py`); el mensaje de resultados usa solo `resultados`.
T06 añade el redactor Gemini con estas plantillas como respaldo.
"""

from typing import Any

from backend.app.graph.state import ORDEN_FASES, Accion, Fase, VocState
from backend.app.settings import TOTAL_PASOS
from backend.app.templates import chips_disponibles, mensaje

IA_ESTADO_OFF = "off"


def progreso(fase: Fase) -> dict[str, Any]:
    """Progreso visible: paso 0 (BIENVENIDA) a 4 (RESULTADOS)."""
    return {"fase": fase.value, "paso": ORDEN_FASES.index(fase), "total": TOTAL_PASOS}


def nodo_redactor(state: VocState) -> dict[str, Any]:
    """Deja en `respuesta` el mensaje de la acción decidida y los chips del siguiente turno."""
    fase = Fase(state.get("fase", Fase.BIENVENIDA.value))
    accion = state.get("accion", Accion.PREGUNTAR_FASE.value)
    creencias = state.get("creencias") or {}
    pendiente = state.get("pendiente")
    texto = mensaje(accion, fase.value, creencias, pendiente, state.get("resultados"))
    chips = chips_disponibles(fase.value, creencias, pendiente, state.get("control") or {})
    respuesta = {"mensaje": texto, "chips": chips, "progreso": progreso(fase)}
    return {"respuesta": respuesta, "ia_estado": IA_ESTADO_OFF}
