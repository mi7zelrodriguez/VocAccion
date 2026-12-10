"""Nodo `entrada`: normaliza el mensaje del turno y elige el especialista según la fase.

T03: solo normaliza (sin texto ni chip útil = entrada vacía). T04 añade la sanitización.
"""

from typing import Any

from backend.app.graph.state import Fase, VocState

NODO_INTEGRADOR = "integrador"
# Fase → nodo del especialista que la atiende; el resto de fases van directo al integrador.
AGENTE_POR_FASE: dict[str, str] = {
    Fase.INTERESES.value: "agente_intereses",
    Fase.HABILIDADES.value: "agente_habilidades",
    Fase.CONTEXTO.value: "agente_contexto",
}


def _limpiar(valor: Any) -> str | None:
    """Devuelve el texto sin espacios en los extremos, o None si queda vacío."""
    if not isinstance(valor, str):
        return None
    return valor.strip() or None


def nodo_entrada(state: VocState) -> dict[str, Any]:
    """Normaliza `entrada` a {"texto": str | None, "chip": str | None}."""
    entrada = state.get("entrada") or {}
    return {
        "entrada": {"texto": _limpiar(entrada.get("texto")), "chip": _limpiar(entrada.get("chip"))}
    }


def hay_entrada(state: VocState) -> bool:
    """Indica si el turno trae texto o chip."""
    entrada = state.get("entrada") or {}
    return bool(entrada.get("texto") or entrada.get("chip"))


def ruta_por_fase(state: VocState) -> str:
    """Arista condicional: especialista de la fase, o integrador en BIENVENIDA y RESULTADOS."""
    return AGENTE_POR_FASE.get(state.get("fase", Fase.BIENVENIDA.value), NODO_INTEGRADOR)
