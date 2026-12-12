"""Agente de intereses: percibe áreas y niveles, abre o resuelve aclaraciones y la confirmación.

Subgrafo extraer → validar → razonar_prolog → proponer (fábrica en `agentes/__init__.py`).
"""

from collections.abc import Mapping
from typing import Any

from langgraph.graph.state import CompiledStateGraph

from backend.app.extractor_respaldo import es_frase_de_cierre, nivel_expresado
from backend.app.graph.agentes import (
    ChipValidado,
    Especialista,
    Percepcion,
    Registro,
    abrir_pendiente,
    cambia_lo_registrado,
    contar_trazas,
    crear_subgrafo,
    nivel_o_positivo,
    otro_intento,
    valor_de_cierre,
)
from backend.app.graph.state import Fase
from backend.app.puertos import Dependencias

AGENTE = "intereses"
DIMENSION = "intereses"
PENDIENTE_NIVEL = "nivel_interes"
PENDIENTE_ACTIVIDAD = "actividad_interes"
NIVEL_NEGACION = 0


def _por_chip(pendiente: Mapping[str, Any] | None, chip: ChipValidado) -> Percepcion:
    tipo, valor = chip
    if pendiente:
        objetivo = pendiente["objetivo"]
        if tipo == "nivel":
            return Percepcion(registro=((DIMENSION, objetivo, valor),), reconocido=True)
        if tipo == "omitir":
            cierre = valor_de_cierre(pendiente)
            return Percepcion(registro=((DIMENSION, objetivo, cierre),), reconocido=True)
        return Percepcion(pendiente=dict(pendiente))
    if tipo == "interes":
        return Percepcion(pendiente=abrir_pendiente(PENDIENTE_NIVEL, valor), reconocido=True)
    return Percepcion(reconocido=True, confirmo=tipo == "confirmar", omitio=tipo == "omitir")


def _resolver(
    pendiente: Mapping[str, Any], item: Mapping[str, Any] | None, texto: str, omitio: bool
) -> tuple[Any, bool]:
    """(valor, resuelto) de la aclaración abierta según la respuesta en texto."""
    expresado = nivel_expresado(Fase.INTERESES.value, texto)
    if pendiente["tipo"] == PENDIENTE_ACTIVIDAD:
        if item and item["actividad_concreta"]:
            nivel = item["nivel"] if item["nivel"] is not None else pendiente["nivel_provisional"]
            return nivel_o_positivo(nivel), True
        if expresado == NIVEL_NEGACION:
            return NIVEL_NEGACION, True
    else:
        if item and item["nivel"] is not None:
            return item["nivel"], True
        if isinstance(expresado, int):
            return expresado, True
    if omitio:
        return valor_de_cierre(pendiente), True
    return None, False


def _registro(
    detectados: Mapping[str, Mapping[str, Any]], registrados: Mapping[str, Any]
) -> list[tuple[str, str, Any]]:
    """Menciones a registrar: sin marcador valen 3, pero no pisan un nivel ya registrado."""
    return [
        (DIMENSION, area, nivel_o_positivo(item["nivel"]))
        for area, item in detectados.items()
        if cambia_lo_registrado(registrados.get(area), item["nivel"] is not None)
    ]


def _abre_aclaracion(item: Mapping[str, Any], registrados: Mapping[str, Any]) -> bool:
    """Un área genérica nueva, sin negación, pide una actividad concreta."""
    nueva = item["area"] not in registrados
    return nueva and item["actividad_concreta"] is None and item["nivel"] != NIVEL_NEGACION


def _por_texto(
    state: Mapping[str, Any], extraccion: dict[str, Any], texto: str | None
) -> Percepcion:
    pendiente = state.get("pendiente")
    detectados = {item["area"]: item for item in extraccion["intereses_detectados"]}
    omitio = extraccion["omitido_explicitamente"]
    registrados = (state.get("creencias") or {}).get(DIMENSION) or {}
    if pendiente:
        objetivo = pendiente["objetivo"]
        valor, resuelto = _resolver(pendiente, detectados.pop(objetivo, None), texto or "", omitio)
        registro = [(DIMENSION, objetivo, valor)] if resuelto else []
        registro += _registro(detectados, registrados)
        return Percepcion(
            registro=tuple(registro),
            pendiente=None if resuelto else otro_intento(pendiente),
            reconocido=bool(registro),
        )
    unico = list(detectados.values())
    if len(unico) == 1 and _abre_aclaracion(unico[0], registrados):
        nuevo = abrir_pendiente(PENDIENTE_ACTIVIDAD, unico[0]["area"], unico[0]["nivel"])
        return Percepcion(pendiente=nuevo, reconocido=True)
    registro = tuple(_registro(detectados, registrados))
    pedida = (state.get("control") or {}).get("confirmacion_pedida", False)
    confirmo = bool(pedida and texto and es_frase_de_cierre(texto))
    return Percepcion(
        registro=registro,
        reconocido=bool(detectados) or omitio or confirmo,
        confirmo=confirmo,
        omitio=omitio,
    )


def percibir(
    state: Mapping[str, Any],
    extraccion: dict[str, Any],
    chip: ChipValidado | None,
    texto: str | None,
) -> Percepcion:
    """Interpreta el turno: el chip tiene prioridad sobre el texto."""
    if chip is not None:
        return _por_chip(state.get("pendiente"), chip)
    return _por_texto(state, extraccion, texto)


def registrar(state: Mapping[str, Any], extraccion: dict[str, Any]) -> Registro:
    """Como agente secundario: solo áreas con intensidad explícita (D77)."""
    return tuple(
        (DIMENSION, item["area"], item["nivel"])
        for item in extraccion["intereses_detectados"]
        if item["nivel"] is not None
    )


ESPECIALISTA = Especialista(
    agente=AGENTE,
    fase=Fase.INTERESES.value,
    percibir=percibir,
    registrar=registrar,
    contar_cobertura=contar_trazas("interes"),
)


def construir_subgrafo(deps: Dependencias) -> CompiledStateGraph:
    """Subgrafo compilado del agente, sin checkpointer propio."""
    return crear_subgrafo(ESPECIALISTA, deps)
