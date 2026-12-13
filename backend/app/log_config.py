"""Logging `clave=valor`, nunca el texto del estudiante, y contexto de cada petición (T07).

El contexto (trace_id, plazo de IA y modelos usados) viaja en un `ContextVar`: las tareas del
grafo heredan una copia de la referencia y comparten el mismo objeto.
"""

import functools
import inspect
import logging
import time
from collections.abc import Callable
from contextvars import ContextVar, Token
from dataclasses import dataclass, field
from typing import Any

from backend.app.settings import NivelLog

SIN_TRAZA = "-"
FORMATO_LOG = "%(asctime)s nivel=%(levelname)s modulo=%(name)s trace_id=%(trace_id)s %(message)s"

logger = logging.getLogger(__name__)


@dataclass
class ContextoPeticion:
    """Lo que comparten las capas durante una petición."""

    trace_id: str
    plazo_fin: float | None = None  # reloj monotónico; None = sin plazo de IA
    modelos: list[str] = field(default_factory=list)


_CONTEXTO: ContextVar[ContextoPeticion | None] = ContextVar("contexto_peticion", default=None)


def contexto_actual() -> ContextoPeticion | None:
    return _CONTEXTO.get()


def abrir_contexto(trace_id: str) -> Token:
    return _CONTEXTO.set(ContextoPeticion(trace_id))


def cerrar_contexto(token: Token) -> None:
    _CONTEXTO.reset(token)


def _instalar_fabrica() -> None:
    """Añade `trace_id` a todos los registros (una sola vez)."""
    anterior = logging.getLogRecordFactory()
    if getattr(anterior, "con_traza", False):
        return

    def fabrica(*args: Any, **kwargs: Any) -> logging.LogRecord:
        registro = anterior(*args, **kwargs)
        contexto = _CONTEXTO.get()
        registro.trace_id = contexto.trace_id if contexto else SIN_TRAZA
        return registro

    fabrica.con_traza = True
    logging.setLogRecordFactory(fabrica)


def configurar_logging(nivel: NivelLog) -> None:
    """Fija el nivel y el formato del logger raíz."""
    _instalar_fabrica()
    logging.basicConfig(level=nivel, format=FORMATO_LOG)
    logging.getLogger().setLevel(nivel)


def _registrar_nodo(nombre: str, inicio: float) -> None:
    logger.info("nodo=%s ms=%.1f", nombre, (time.perf_counter() - inicio) * 1000)


def medido(nombre: str, nodo: Callable[..., Any]) -> Callable[..., Any]:
    """Envuelve un nodo del grafo (síncrono o asíncrono) y registra cuánto tardó."""
    if inspect.iscoroutinefunction(nodo):

        @functools.wraps(nodo)
        async def asincrono(state: Any) -> Any:
            inicio = time.perf_counter()
            try:
                return await nodo(state)
            finally:
                _registrar_nodo(nombre, inicio)

        return asincrono

    @functools.wraps(nodo)
    def sincrono(state: Any) -> Any:
        inicio = time.perf_counter()
        try:
            return nodo(state)
        finally:
            _registrar_nodo(nombre, inicio)

    return sincrono
