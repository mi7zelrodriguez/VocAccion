"""Nodo `integrador` (supervisor BDI, sin LLM) y su arista condicional.

T03: stub que avanza una fase por turno con entrada. T04 lo reemplaza por `decidir()`.
"""

from typing import Any

from backend.app.graph.entrada import hay_entrada
from backend.app.graph.state import ORDEN_FASES, Accion, Fase, VocState

NODO_EVALUAR = "evaluar_prolog"
NODO_REDACTOR = "redactor"


def _siguiente_fase(fase: Fase) -> Fase:
    """Fase posterior en el orden fijo; RESULTADOS es la última."""
    indice = ORDEN_FASES.index(fase)
    return ORDEN_FASES[min(indice + 1, len(ORDEN_FASES) - 1)]


def nodo_integrador(state: VocState) -> dict[str, Any]:
    """Sin entrada repite la pregunta; con texto o chip avanza; en RESULTADOS los muestra."""
    fase = Fase(state.get("fase", Fase.BIENVENIDA.value))
    if hay_entrada(state):
        fase = _siguiente_fase(fase)
        accion = Accion.SIGUIENTE_FASE
    else:
        accion = Accion.PREGUNTAR_FASE
    if fase is Fase.RESULTADOS:
        accion = Accion.MOSTRAR_RESULTADOS
    return {"fase": fase.value, "accion": accion.value}


def ruta_por_accion(state: VocState) -> str:
    """Arista condicional: evaluar con Prolog solo al mostrar resultados."""
    if state.get("accion") == Accion.MOSTRAR_RESULTADOS.value:
        return NODO_EVALUAR
    return NODO_REDACTOR
