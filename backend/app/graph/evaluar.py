"""Nodo `evaluar_prolog`: una evaluación de swipl con todas las creencias de la sesión.

Si Prolog falla no propaga la excepción: deja `resultados=None`, el redactor responde con
un mensaje amable y el siguiente turno en RESULTADOS vuelve a intentarlo.
"""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from backend.app.errores import ErrorProlog, ErrorValidacion
from backend.app.graph.state import VocState
from backend.app.puertos import EvaluadorProlog

logger = logging.getLogger(__name__)

NodoAsincrono = Callable[[VocState], Awaitable[dict[str, Any]]]


def crear_nodo_evaluar(evaluador: EvaluadorProlog) -> NodoAsincrono:
    """Devuelve el nodo con el evaluador inyectado."""

    async def evaluar_prolog(state: VocState) -> dict[str, Any]:
        """Guarda el resultado de Prolog, o None si la evaluación falló."""
        try:
            resultados = await evaluador.evaluar(state.get("creencias") or {})
        except (ErrorProlog, ErrorValidacion) as error:
            logger.warning(
                "evaluacion_fallida session_id=%s error=%s",
                state.get("session_id"),
                type(error).__name__,
            )
            return {"resultados": None}
        return {"resultados": dict(resultados)}

    return evaluar_prolog
