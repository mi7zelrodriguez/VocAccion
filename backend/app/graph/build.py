"""Construye el grafo padre con las dependencias inyectadas.

START → entrada ─(con entrada)→ percibir → agente_<fase> ─(siguiente | integrador)→ …
                 │                  └─(RESULTADOS sin porciones)─────→ integrador
                 ├─(RESULTADOS con correccion)→ agente con porción ─(siguiente | integrador)→ …
                 └─(vacía)──────────────────────────────────────────→ integrador
integrador ─(accion)→ redactor → END
           └→ evaluar_prolog → presentacion → redactor
"""

from collections.abc import Callable
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from backend.app.graph.agentes import contexto, habilidades, intereses
from backend.app.graph.entrada import (
    NODO_INTEGRADOR,
    NODO_PERCIBIR,
    crear_nodo_percibir,
    nodo_entrada,
    ruta_por_fase,
    ruta_tras_agente,
)
from backend.app.graph.evaluar import crear_nodo_evaluar
from backend.app.graph.integrador import (
    NODO_EVALUAR,
    NODO_REDACTOR,
    nodo_integrador,
    ruta_por_accion,
)
from backend.app.graph.presentacion import presentar
from backend.app.graph.redactor import crear_nodo_redactor
from backend.app.graph.state import VocState
from backend.app.log_config import medido
from backend.app.puertos import Dependencias

NODO_ENTRADA = "entrada"
NODO_PRESENTACION = "presentacion"
# Registro de especialistas: un agente nuevo es una entrada aquí (ARQUITECTURA, SOLID «O»).
AGENTES: dict[str, Callable[[Dependencias], CompiledStateGraph]] = {
    "agente_intereses": intereses.construir_subgrafo,
    "agente_habilidades": habilidades.construir_subgrafo,
    "agente_contexto": contexto.construir_subgrafo,
}


def ruta_primer_agente(state: VocState) -> str:
    """Arista condicional tras percibir: el primero de la lista del turno (el agente de la fase);
    en RESULTADOS la lista puede quedar vacía y se va al integrador (T13)."""
    agentes = (state.get("entrada") or {}).get("agentes") or []
    return agentes[0] if agentes else NODO_INTEGRADOR


def nodo_presentacion(state: VocState) -> dict[str, Any]:
    """Convierte la salida de Prolog en `resultados` (CONTRATO §6) con `presentacion.py`."""
    return {"resultados": presentar(state.get("resultados"))}


def build_graph(
    deps: Dependencias, checkpointer: BaseCheckpointSaver | None = None
) -> CompiledStateGraph:
    """Compila el grafo de un turno; `thread_id` = `session_id` en cada invocación.

    El extractor y el redactor llegan inyectados en `deps` (el grafo no elige modo).
    """
    grafo = StateGraph(VocState)

    def nodo(nombre: str, funcion: Callable[..., Any]) -> None:
        grafo.add_node(nombre, medido(nombre, funcion))

    nodo(NODO_ENTRADA, nodo_entrada)
    nodo(NODO_PERCIBIR, crear_nodo_percibir(deps.extractor))
    for nombre, construir in AGENTES.items():
        grafo.add_node(nombre, construir(deps))
        grafo.add_conditional_edges(
            nombre,
            ruta_tras_agente(nombre),
            [*(a for a in AGENTES if a != nombre), NODO_INTEGRADOR],
        )
    nodo(NODO_INTEGRADOR, nodo_integrador)
    nodo(NODO_EVALUAR, crear_nodo_evaluar(deps.evaluador))
    nodo(NODO_PRESENTACION, nodo_presentacion)
    nodo(NODO_REDACTOR, crear_nodo_redactor(deps.redactor))

    grafo.add_edge(START, NODO_ENTRADA)
    grafo.add_conditional_edges(
        NODO_ENTRADA, ruta_por_fase, [NODO_PERCIBIR, *AGENTES, NODO_INTEGRADOR]
    )
    grafo.add_conditional_edges(NODO_PERCIBIR, ruta_primer_agente, [*AGENTES, NODO_INTEGRADOR])
    grafo.add_conditional_edges(NODO_INTEGRADOR, ruta_por_accion, [NODO_EVALUAR, NODO_REDACTOR])
    grafo.add_edge(NODO_EVALUAR, NODO_PRESENTACION)
    grafo.add_edge(NODO_PRESENTACION, NODO_REDACTOR)
    grafo.add_edge(NODO_REDACTOR, END)
    return grafo.compile(checkpointer=checkpointer)


def config_turno(session_id: str, recursion_limit: int) -> dict[str, Any]:
    """Config de una invocación: hilo de la sesión y límite de pasos (de settings)."""
    return {"configurable": {"thread_id": session_id}, "recursion_limit": recursion_limit}
