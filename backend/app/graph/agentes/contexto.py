"""Agente de metas y contexto: subgrafo extraer → validar → razonar_prolog → proponer.

T03: nodos stub; `proponer` deja una marca de ejecución. T04 añade la lógica real.
"""

from typing import Any

from langgraph.graph.state import CompiledStateGraph

from backend.app.graph.agentes import ensamblar_subgrafo
from backend.app.graph.state import VocState

AGENTE = "contexto"


def extraer(state: VocState) -> dict[str, Any]:
    """Stub: T04 extrae átomos del texto o del chip."""
    return {}


def validar(state: VocState) -> dict[str, Any]:
    """Stub: T04 pasa la extracción por la lista blanca."""
    return {}


def razonar_prolog(state: VocState) -> dict[str, Any]:
    """Stub: T04 consulta el módulo Prolog del agente."""
    return {}


def proponer(state: VocState) -> dict[str, Any]:
    """Deja la propuesta del agente para el integrador (en T03, solo la marca)."""
    return {"propuestas": {AGENTE: {"ejecutado": True}}}


def construir_subgrafo() -> CompiledStateGraph:
    """Subgrafo compilado del agente, sin checkpointer propio."""
    nodos = {
        "extraer": extraer,
        "validar": validar,
        "razonar_prolog": razonar_prolog,
        "proponer": proponer,
    }
    return ensamblar_subgrafo(f"agente_{AGENTE}", nodos)
