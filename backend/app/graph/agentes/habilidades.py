"""Agente de habilidades: percibe habilidades y niveles (o `desconocido`) y resuelve aclaraciones.

Subgrafo extraer → validar → razonar_prolog → proponer (fábrica en `agentes/__init__.py`).
Sin experiencia se registra `desconocido`, nunca 0.
"""

from collections.abc import Mapping
from typing import Any

from langgraph.graph.state import CompiledStateGraph

from backend.app.extractor_respaldo import SIN_EXPERIENCIA, es_frase_de_cierre, nivel_expresado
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
from backend.app.settings import NIVEL_DESCONOCIDO

AGENTE = "habilidades"
DIMENSION = "habilidades"
PENDIENTE_NIVEL = "nivel_habilidad"


def _valor(item: Mapping[str, Any]) -> Any:
    """Valor de una habilidad detectada: `desconocido`, su nivel o mención positiva."""
    if item["sin_experiencia"]:
        return NIVEL_DESCONOCIDO
    return nivel_o_positivo(item["nivel"])


def _tiene_marcador(item: Mapping[str, Any]) -> bool:
    return item["sin_experiencia"] or item["nivel"] is not None


def _por_chip(pendiente: Mapping[str, Any] | None, chip: ChipValidado) -> Percepcion:
    tipo, valor = chip
    if pendiente:
        objetivo = pendiente["objetivo"]
        if tipo == "nivel":
            return Percepcion(registro=((DIMENSION, objetivo, valor),), reconocido=True)
        if tipo == "sin_experiencia":
            registro = ((DIMENSION, objetivo, NIVEL_DESCONOCIDO),)
            return Percepcion(registro=registro, reconocido=True)
        return Percepcion(pendiente=dict(pendiente))
    if tipo == "habilidad":
        return Percepcion(pendiente=abrir_pendiente(PENDIENTE_NIVEL, valor), reconocido=True)
    return Percepcion(reconocido=True, omitio=tipo == "omitir", continuo=tipo == "continuar")


def _resolver(
    pendiente: Mapping[str, Any], item: Mapping[str, Any] | None, texto: str, omitio: bool
) -> tuple[Any, bool]:
    """(valor, resuelto) de la aclaración de nivel según la respuesta en texto."""
    if item and (item["sin_experiencia"] or item["nivel"] is not None):
        return _valor(item), True
    expresado = nivel_expresado(Fase.HABILIDADES.value, texto)
    if expresado == SIN_EXPERIENCIA:
        return NIVEL_DESCONOCIDO, True
    if isinstance(expresado, int):
        return expresado, True
    if omitio:
        return valor_de_cierre(pendiente), True
    return None, False


def percibir(
    state: Mapping[str, Any],
    extraccion: dict[str, Any],
    chip: ChipValidado | None,
    texto: str | None,
) -> Percepcion:
    """Interpreta el turno: la pantalla tiene prioridad sobre el chip y este sobre el texto."""
    formulario = (state.get("entrada") or {}).get("habilidades")
    if formulario is not None:
        # Enviar la pantalla es «continuar» y cierra la aclaración abierta (T05b).
        registro = tuple((DIMENSION, h, valor) for h, valor in formulario.items())
        return Percepcion(registro=registro, reconocido=True, continuo=True)
    pendiente = state.get("pendiente")
    if chip is not None:
        return _por_chip(pendiente, chip)
    if not pendiente and texto and es_frase_de_cierre(texto):
        return Percepcion(reconocido=True, continuo=True)  # R5: como el chip «Continuar»
    detectadas = {item["habilidad"]: item for item in extraccion["habilidades_detectadas"]}
    omitio = extraccion["omitido_explicitamente"]
    registradas = (state.get("creencias") or {}).get(DIMENSION) or {}
    registro: list[tuple[str, str, Any]] = []
    nuevo_pendiente = None
    if pendiente:
        objetivo = pendiente["objetivo"]
        valor, resuelto = _resolver(pendiente, detectadas.pop(objetivo, None), texto or "", omitio)
        registro += [(DIMENSION, objetivo, valor)] if resuelto else []
        nuevo_pendiente = None if resuelto else otro_intento(pendiente)
        omitio = False  # la omisión cerró la aclaración, no la fase
    registro += [
        (DIMENSION, h, _valor(item))
        for h, item in detectadas.items()
        if cambia_lo_registrado(registradas.get(h), _tiene_marcador(item))
    ]
    return Percepcion(
        registro=tuple(registro),
        pendiente=nuevo_pendiente,
        reconocido=bool(registro) or bool(detectadas) or omitio,
        omitio=omitio,
    )


def registrar(state: Mapping[str, Any], extraccion: dict[str, Any]) -> Registro:
    """Como agente secundario: solo habilidades con nivel explícito o sin experiencia (D77)."""
    return tuple(
        (DIMENSION, item["habilidad"], _valor(item))
        for item in extraccion["habilidades_detectadas"]
        if _tiene_marcador(item)
    )


ESPECIALISTA = Especialista(
    agente=AGENTE,
    fase=Fase.HABILIDADES.value,
    percibir=percibir,
    registrar=registrar,
    contar_cobertura=contar_trazas("habilidad"),
)


def construir_subgrafo(deps: Dependencias) -> CompiledStateGraph:
    """Subgrafo compilado del agente, sin checkpointer propio."""
    return crear_subgrafo(ESPECIALISTA, deps)
