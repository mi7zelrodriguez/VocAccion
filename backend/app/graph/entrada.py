"""Nodo `entrada`: sanitiza el mensaje del turno, valida el chip y elige el especialista.

- El chip tiene prioridad sobre el texto. Un chip inválido o que no se ofreció en el turno
  anterior (`templates.chips_disponibles`) deja la entrada vacía.
- En BIENVENIDA, una entrada no vacía pasa a INTERESES y la atiende el agente de intereses.
- La entrada vacía va directo al integrador en cualquier fase.
- La pantalla de habilidades (T05b) tiene prioridad sobre chip y texto; solo vale en
  HABILIDADES con algún par válido (si no, la entrada queda vacía) y no pasa por el extractor.
- La corrección puntual (T13, D124) tiene prioridad sobre todo lo demás; solo vale en
  RESULTADOS con alguna clave válida y va directa a los agentes con porción, sin extractor.
  Un texto en RESULTADOS (D125) pasa por `percibir` y por los agentes como secundarios
  (no hay agente de fase). Ambos turnos llevan `tras_resultados` (sin texto) para el redactor.

Nodo `percibir` (T06, D77): UNA llamada al extractor por mensaje con texto (cero con chip) que
extrae las tres porciones a la vez. Deja en `entrada` la extracción validada, la lista de
agentes del turno (el de la fase primero y luego los que tienen algo que registrar) y quién
extrajo (`ia_extractor`). Los agentes corren en secuencia (`ruta_tras_agente`): en paralelo,
los subgrafos escribirían a la vez canales sin reductor (`pendiente`, `fase`, `entrada`).
"""

from collections.abc import Callable, Mapping
from typing import Any

from backend.app.graph.state import Fase, VocState
from backend.app.puertos import Extractor
from backend.app.templates import chips_disponibles
from backend.app.validator import (
    hay_registro,
    porcion,
    sanitizar_texto,
    validar_chip,
    validar_combinada,
    validar_correccion,
    validar_formulario_habilidades,
)

NODO_INTEGRADOR = "integrador"
NODO_PERCIBIR = "percibir"
# Fase → nodo del especialista que la atiende; el resto de fases van directo al integrador.
AGENTE_POR_FASE: dict[str, str] = {
    Fase.INTERESES.value: "agente_intereses",
    Fase.HABILIDADES.value: "agente_habilidades",
    Fase.CONTEXTO.value: "agente_contexto",
}
# Claves de creencias que registra cada agente (porción de una corrección, T13).
DIMENSIONES_POR_AGENTE: dict[str, tuple[str, ...]] = {
    "agente_intereses": ("intereses",),
    "agente_habilidades": ("habilidades",),
    "agente_contexto": ("metas", "formacion", "movilidad"),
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


def agentes_de_correccion(correccion: Mapping[str, Any]) -> list[str]:
    """Agentes con alguna clave en la corrección, en el orden fijo del registro."""
    return [
        agente
        for agente, dimensiones in DIMENSIONES_POR_AGENTE.items()
        if any(dimension in correccion for dimension in dimensiones)
    ]


def _entrada_de_correccion(state: VocState, crudo: Any) -> dict[str, Any]:
    """Corrección puntual (T13): fuera de RESULTADOS o sin nada válido es entrada vacía."""
    correccion = validar_correccion(crudo)
    if state.get("fase") != Fase.RESULTADOS.value or not correccion:
        return {"entrada": dict(ENTRADA_VACIA)}
    entrada = {
        **ENTRADA_VACIA,
        "correccion": correccion,
        "agentes": agentes_de_correccion(correccion),
        "tras_resultados": True,
    }
    return {"entrada": entrada}


def nodo_entrada(state: VocState) -> dict[str, Any]:
    """Normaliza `entrada`: {"texto", "chip"}, la pantalla de habilidades o la corrección."""
    crudo = state.get("entrada") or {}
    if crudo.get("correccion") is not None:
        return _entrada_de_correccion(state, crudo["correccion"])
    if crudo.get("habilidades") is not None:
        if state.get("fase") != Fase.HABILIDADES.value:
            return {"entrada": dict(ENTRADA_VACIA)}
        habilidades = validar_formulario_habilidades(crudo["habilidades"])
        if not habilidades:  # sin ningún par válido, como un chip inválido (D43)
            return {"entrada": dict(ENTRADA_VACIA)}
        return {"entrada": {**ENTRADA_VACIA, "habilidades": habilidades}}
    chip = crudo.get("chip") if isinstance(crudo.get("chip"), str) else None
    chip = chip.strip() if chip else None
    if chip:
        entrada = {"texto": None, "chip": chip} if _chip_ofrecido(state, chip) else ENTRADA_VACIA
    else:
        entrada = {"texto": sanitizar_texto(crudo.get("texto")), "chip": None}
    fase = state.get("fase", Fase.BIENVENIDA.value)
    if fase == Fase.RESULTADOS.value and entrada["texto"]:
        entrada = {**entrada, "tras_resultados": True}
    actualizacion: dict[str, Any] = {"entrada": dict(entrada)}
    es_bienvenida = state.get("fase", Fase.BIENVENIDA.value) == Fase.BIENVENIDA.value
    if es_bienvenida and (entrada["texto"] or entrada["chip"]):
        actualizacion["fase"] = Fase.INTERESES.value
    return actualizacion


def hay_entrada(state: Mapping[str, Any]) -> bool:
    """Indica si el turno trae texto, chip o la pantalla de habilidades."""
    entrada = state.get("entrada") or {}
    return bool(
        entrada.get("texto") or entrada.get("chip") or entrada.get("habilidades") is not None
    )


def ruta_por_fase(state: VocState) -> str:
    """Arista condicional: con entrada en una fase con especialista (o texto en RESULTADOS), a
    percibir; con una corrección en RESULTADOS, al primer agente con porción; si no, al
    integrador."""
    fase = state.get("fase", Fase.BIENVENIDA.value)
    entrada = state.get("entrada") or {}
    if fase == Fase.RESULTADOS.value:
        if entrada.get("correccion") and entrada.get("agentes"):
            return entrada["agentes"][0]
        return NODO_PERCIBIR if entrada.get("texto") else NODO_INTEGRADOR
    if not hay_entrada(state) or fase not in AGENTE_POR_FASE:
        return NODO_INTEGRADOR
    return NODO_PERCIBIR


def agentes_del_turno(fase: str, extraccion: Mapping[str, Any] | None) -> list[str]:
    """El agente de la fase y, detrás, los demás con algo que registrar (orden fijo). En
    RESULTADOS no hay agente de fase: solo los que tienen algo que registrar (T13)."""
    agentes = [AGENTE_POR_FASE[fase]] if fase in AGENTE_POR_FASE else []
    if extraccion is None:
        return agentes
    for otra, agente in AGENTE_POR_FASE.items():
        if otra != fase and hay_registro(otra, porcion(otra, dict(extraccion), es_de_fase=False)):
            agentes.append(agente)
    return agentes


def crear_nodo_percibir(extractor: Extractor) -> Callable[[VocState], Any]:
    """Nodo de percepción con el extractor inyectado (una llamada por mensaje con texto)."""

    async def percibir(state: VocState) -> dict[str, Any]:
        entrada = dict(state.get("entrada") or {})
        fase = state.get("fase", Fase.BIENVENIDA.value)
        extraccion = None
        ia_extractor = None
        if entrada.get("texto") and not entrada.get("chip"):
            resultado = await extractor.extraer(fase, entrada["texto"], state.get("pendiente"))
            extraccion = validar_combinada(resultado.datos)
            ia_extractor = resultado.ia_estado.value
        entrada.update(
            extraccion=extraccion,
            agentes=agentes_del_turno(fase, extraccion),
            ia_extractor=ia_extractor,
        )
        return {"entrada": entrada}

    return percibir


def ruta_tras_agente(agente: str) -> Callable[[VocState], str]:
    """Arista condicional tras un agente: el siguiente de la lista del turno o el integrador."""

    def ruta(state: VocState) -> str:
        agentes = (state.get("entrada") or {}).get("agentes") or []
        if agente in agentes and agentes.index(agente) + 1 < len(agentes):
            return agentes[agentes.index(agente) + 1]
        return NODO_INTEGRADOR

    return ruta
