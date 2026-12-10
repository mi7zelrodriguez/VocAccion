"""Agentes especialistas: un subgrafo por agente (extraer → validar → razonar_prolog → proponer).

Los subgrafos usan `VocState` y no tienen checkpointer propio: el padre los persiste.
"""

from collections.abc import Callable
from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from backend.app.graph.state import VocState

Nodo = Callable[[VocState], dict[str, Any]]
PASOS = ("extraer", "validar", "razonar_prolog", "proponer")


def ensamblar_subgrafo(nombre: str, nodos: dict[str, Nodo]) -> CompiledStateGraph:
    """Encadena los cuatro pasos de un especialista en un subgrafo compilado."""
    grafo = StateGraph(VocState)
    anterior = START
    for paso in PASOS:
        grafo.add_node(paso, nodos[paso])
        grafo.add_edge(anterior, paso)
        anterior = paso
    grafo.add_edge(anterior, END)
    return grafo.compile(name=nombre)
