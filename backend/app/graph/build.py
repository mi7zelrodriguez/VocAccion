"""Construye el grafo padre con las dependencias inyectadas.

START → entrada ─(fase)→ agente_* ─→ integrador ─(accion)→ redactor → END
                 └────────────────────↗        └→ evaluar_prolog → presentacion → redactor
"""

from collections.abc import Callable
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from backend.app.graph.agentes import contexto, habilidades, intereses
from backend.app.graph.entrada import NODO_INTEGRADOR, nodo_entrada, ruta_por_fase
from backend.app.graph.evaluar import crear_nodo_evaluar
from backend.app.graph.integrador import (
    NODO_EVALUAR,
    NODO_REDACTOR,
    nodo_integrador,
    ruta_por_accion,
)
from backend.app.graph.presentacion import presentar
from backend.app.graph.redactor import nodo_redactor
from backend.app.graph.state import VocState
from backend.app.puertos import Dependencias

NODO_ENTRADA = "entrada"
NODO_PRESENTACION = "presentacion"
# Registro de especialistas: un agente nuevo es una entrada aquí (ARQUITECTURA, SOLID «O»).
AGENTES: dict[str, Callable[[Dependencias], CompiledStateGraph]] = {
    "agente_intereses": intereses.construir_subgrafo,
    "agente_habilidades": habilidades.construir_subgrafo,
    "agente_contexto": contexto.construir_subgrafo,
}


def nodo_presentacion(state: VocState) -> dict[str, Any]:
    """Convierte la salida de Prolog en `resultados` (CONTRATO §6) con `presentacion.py`."""
    return {"resultados": presentar(state.get("resultados"))}


def build_graph(
    deps: Dependencias, checkpointer: BaseCheckpointSaver | None = None
) -> CompiledStateGraph:
    """Compila el grafo de un turno; `thread_id` = `session_id` en cada invocación.

    Sin extractor inyectado, los especialistas usan `ExtractorPalabrasClave` (GEMINI_MODE=off).
    """
    grafo = StateGraph(VocState)
    grafo.add_node(NODO_ENTRADA, nodo_entrada)
    for nombre, construir in AGENTES.items():
        grafo.add_node(nombre, construir(deps))
        grafo.add_edge(nombre, NODO_INTEGRADOR)
    grafo.add_node(NODO_INTEGRADOR, nodo_integrador)
    grafo.add_node(NODO_EVALUAR, crear_nodo_evaluar(deps.evaluador))
    grafo.add_node(NODO_PRESENTACION, nodo_presentacion)
    grafo.add_node(NODO_REDACTOR, nodo_redactor)

    grafo.add_edge(START, NODO_ENTRADA)
    grafo.add_conditional_edges(NODO_ENTRADA, ruta_por_fase, [*AGENTES, NODO_INTEGRADOR])
    grafo.add_conditional_edges(NODO_INTEGRADOR, ruta_por_accion, [NODO_EVALUAR, NODO_REDACTOR])
    grafo.add_edge(NODO_EVALUAR, NODO_PRESENTACION)
    grafo.add_edge(NODO_PRESENTACION, NODO_REDACTOR)
    grafo.add_edge(NODO_REDACTOR, END)
    return grafo.compile(checkpointer=checkpointer)


def config_turno(session_id: str, recursion_limit: int) -> dict[str, Any]:
    """Config de una invocación: hilo de la sesión y límite de pasos (de settings)."""
    return {"configurable": {"thread_id": session_id}, "recursion_limit": recursion_limit}
