"""Estado compartido del grafo (`VocState`) y reductores; reexporta `Fase` y `Accion`.

Todo el estado es serializable a JSON: los Enum se guardan como su valor `str`.
"""

from typing import Annotated, Any, TypedDict

from backend.app.fases import ORDEN_FASES, Accion, Fase

__all__ = ["ORDEN_FASES", "Accion", "Fase", "VocState", "merge_dict", "union"]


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
    # "habilidades": {atomo: nivel | str}; T13: "correccion" (validada, solo átomos y niveles)
    # y "tras_resultados": bool en los turnos que empiezan en RESULTADOS con dato o texto
    entrada: dict[str, Any]
    creencias: Annotated[dict[str, Any], merge_dict]
    pendiente: dict[str, Any] | None
    omitidos: Annotated[list[str], union]
    propuestas: Annotated[dict[str, Any], merge_dict]
    accion: str  # valor de Accion
    resultados: dict[str, Any] | None
    respuesta: dict[str, Any]  # {"mensaje", "chips", "progreso"}
    ia_estado: str  # valor de IaEstado: off | live | mock | respaldo
    # Contadores del integrador (T04): {"intentos": {fase: n}, "confirmacion_pedida": bool,
    # "confirmacion_repetida": bool}. No se expone en la API.
    control: Annotated[dict[str, Any], merge_dict]
