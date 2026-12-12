"""Estado compartido del grafo (`VocState`), fases, acciones y reductores.

Todo el estado es serializable a JSON: los Enum se guardan como su valor `str`.
"""

from enum import StrEnum
from typing import Annotated, Any, TypedDict


class Fase(StrEnum):
    """Fases de la conversación (ARQUITECTURA, «Fases»)."""

    BIENVENIDA = "BIENVENIDA"
    INTERESES = "INTERESES"
    HABILIDADES = "HABILIDADES"
    CONTEXTO = "CONTEXTO"
    RESULTADOS = "RESULTADOS"


ORDEN_FASES: tuple[Fase, ...] = tuple(Fase)


class Accion(StrEnum):
    """Acciones del integrador (ARQUITECTURA, «Acciones posibles»)."""

    PREGUNTAR_FASE = "PREGUNTAR_FASE"
    PREGUNTAR_ACLARACION = "PREGUNTAR_ACLARACION"
    PEDIR_CONFIRMACION_INTERESES = "PEDIR_CONFIRMACION_INTERESES"
    SIGUIENTE_FASE = "SIGUIENTE_FASE"
    AVISAR_EVIDENCIA_INSUFICIENTE = "AVISAR_EVIDENCIA_INSUFICIENTE"
    MOSTRAR_RESULTADOS = "MOSTRAR_RESULTADOS"


def merge_dict(actual: dict[str, Any] | None, nuevo: dict[str, Any] | None) -> dict[str, Any]:
    """Combina `nuevo` sobre `actual` en profundidad, sin mutar ninguno; idempotente."""
    resultado = dict(actual or {})
    for clave, valor in (nuevo or {}).items():
        previo = resultado.get(clave)
        if isinstance(previo, dict) and isinstance(valor, dict):
            resultado[clave] = merge_dict(previo, valor)
        else:
            resultado[clave] = valor
    return resultado


def union(actual: list[Any] | None, nuevo: list[Any] | None) -> list[Any]:
    """Une dos listas sin duplicados, en orden de aparición; idempotente."""
    resultado: list[Any] = []
    for elemento in [*(actual or []), *(nuevo or [])]:
        if elemento not in resultado:
            resultado.append(elemento)
    return resultado


class VocState(TypedDict, total=False):
    """Estado de una sesión; `thread_id` del checkpointer = `session_id`."""

    session_id: str
    fase: str  # valor de Fase
    # {"texto": str | None, "chip": str | None} y, solo con la pantalla de T05b,
    # "habilidades": {atomo: nivel | str}
    entrada: dict[str, Any]
    creencias: Annotated[dict[str, Any], merge_dict]
    pendiente: dict[str, Any] | None
    omitidos: Annotated[list[str], union]
    propuestas: Annotated[dict[str, Any], merge_dict]
    accion: str  # valor de Accion
    resultados: dict[str, Any] | None
    respuesta: dict[str, Any]  # {"mensaje", "chips", "progreso"}
    ia_estado: str  # ok | degradado | off
    # Contadores del integrador (T04): {"intentos": {fase: n}, "confirmacion_pedida": bool,
    # "confirmacion_repetida": bool}. No se expone en la API.
    control: Annotated[dict[str, Any], merge_dict]
