"""Nodo `entrada`: sanitiza el mensaje del turno, valida el chip y elige el especialista.

- El chip tiene prioridad sobre el texto. Un chip inválido o que no se ofreció en el turno
  anterior (`templates.chips_disponibles`) deja la entrada vacía.
- En BIENVENIDA, una entrada no vacía pasa a INTERESES y la atiende el agente de intereses.
- La entrada vacía va directo al integrador en cualquier fase.
"""

from collections.abc import Mapping
from typing import Any

from backend.app.graph.state import Fase, VocState
from backend.app.templates import chips_disponibles
from backend.app.validator import sanitizar_texto, validar_chip

NODO_INTEGRADOR = "integrador"
# Fase → nodo del especialista que la atiende; el resto de fases van directo al integrador.
AGENTE_POR_FASE: dict[str, str] = {
    Fase.INTERESES.value: "agente_intereses",
    Fase.HABILIDADES.value: "agente_habilidades",
    Fase.CONTEXTO.value: "agente_contexto",
}
ENTRADA_VACIA: dict[str, Any] = {"texto": None, "chip": None}


def _chip_ofrecido(state: VocState, chip: str) -> bool:
    """El chip es válido (lista blanca) y estaba entre los chips ofrecidos."""
    ofrecidos = chips_disponibles(
        state.get("fase", Fase.BIENVENIDA.value),
        state.get("creencias") or {},
        state.get("pendiente"),
        state.get("control") or {},
    )
    return validar_chip(chip) is not None and chip in {c["id"] for c in ofrecidos}


def nodo_entrada(state: VocState) -> dict[str, Any]:
    """Normaliza `entrada` a {"texto": str | None, "chip": str | None}."""
    crudo = state.get("entrada") or {}
    chip = crudo.get("chip") if isinstance(crudo.get("chip"), str) else None
    chip = chip.strip() if chip else None
    if chip:
        entrada = {"texto": None, "chip": chip} if _chip_ofrecido(state, chip) else ENTRADA_VACIA
    else:
        entrada = {"texto": sanitizar_texto(crudo.get("texto")), "chip": None}
    actualizacion: dict[str, Any] = {"entrada": dict(entrada)}
    es_bienvenida = state.get("fase", Fase.BIENVENIDA.value) == Fase.BIENVENIDA.value
    if es_bienvenida and (entrada["texto"] or entrada["chip"]):
        actualizacion["fase"] = Fase.INTERESES.value
    return actualizacion


def hay_entrada(state: Mapping[str, Any]) -> bool:
    """Indica si el turno trae texto o chip."""
    entrada = state.get("entrada") or {}
    return bool(entrada.get("texto") or entrada.get("chip"))


def ruta_por_fase(state: VocState) -> str:
    """Arista condicional: especialista de la fase con entrada; si no, el integrador."""
    if not hay_entrada(state):
        return NODO_INTEGRADOR
    return AGENTE_POR_FASE.get(state.get("fase", Fase.BIENVENIDA.value), NODO_INTEGRADOR)
