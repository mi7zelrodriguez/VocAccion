"""Agente de metas y contexto: percibe metas, formación y movilidad. No altera el núcleo.

Subgrafo extraer → validar → razonar_prolog → proponer (fábrica en `agentes/__init__.py`).
"""

from collections.abc import Mapping
from typing import Any

from langgraph.graph.state import CompiledStateGraph

from backend.app.graph.agentes import (
    ChipValidado,
    Especialista,
    Percepcion,
    Registro,
    crear_subgrafo,
)
from backend.app.graph.state import Fase
from backend.app.puertos import Dependencias, ResultadoEvaluacion
from backend.app.validator import NO_INDICA

AGENTE = "contexto"
# Tipo de chip → dimensión de creencias.
DIMENSION_POR_CHIP = {"meta": "metas", "formacion": "formacion", "movilidad": "movilidad"}


def percibir(
    state: Mapping[str, Any],
    extraccion: dict[str, Any],
    chip: ChipValidado | None,
    texto: str | None,
) -> Percepcion:
    """Interpreta el turno: el chip tiene prioridad sobre el texto."""
    if chip is not None:
        tipo, valor = chip
        if tipo in DIMENSION_POR_CHIP:
            registro = ((DIMENSION_POR_CHIP[tipo], valor, None),)
            return Percepcion(registro=registro, reconocido=True)
        return Percepcion(reconocido=True, omitio=tipo == "omitir", continuo=tipo == "continuar")
    registro = registrar(state, extraccion)
    omitio = extraccion["omitido_explicitamente"]
    return Percepcion(registro=registro, reconocido=bool(registro) or omitio, omitio=omitio)


def registrar(state: Mapping[str, Any], extraccion: dict[str, Any]) -> Registro:
    """Metas, formación y movilidad dichas en el texto (igual como agente secundario)."""
    registro = [("metas", meta, None) for meta in extraccion["metas"]]
    for dimension in ("formacion", "movilidad"):
        if extraccion[dimension] != NO_INDICA:
            registro.append((dimension, extraccion[dimension], None))
    return tuple(registro)


def contar_contexto(resultado: ResultadoEvaluacion) -> dict[str, int]:
    """Cobertura del contexto: líneas CONTEXTO por carrera."""
    conteo = {fila["carrera"]: 0 for fila in resultado["carreras"]}
    for fila in resultado["contexto"]:
        conteo[fila["carrera"]] = conteo.get(fila["carrera"], 0) + 1
    return conteo


ESPECIALISTA = Especialista(
    agente=AGENTE,
    fase=Fase.CONTEXTO.value,
    percibir=percibir,
    registrar=registrar,
    contar_cobertura=contar_contexto,
)


def construir_subgrafo(deps: Dependencias) -> CompiledStateGraph:
    """Subgrafo compilado del agente, sin checkpointer propio."""
    return crear_subgrafo(ESPECIALISTA, deps)
