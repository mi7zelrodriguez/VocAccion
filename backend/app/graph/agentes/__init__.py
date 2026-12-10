"""Agentes especialistas: un subgrafo por agente (extraer → validar → razonar_prolog → proponer).

Una sola fábrica, `crear_subgrafo(especialista, deps)`; cada agente aporta su `percibir`
(interpretación pura de la extracción o del chip) y su `contar_cobertura`.

Los subgrafos usan `VocState` y no tienen checkpointer propio: el padre los persiste. Los
pasos se comunican por `propuestas[<agente>]`; como `merge_dict` fusiona diccionarios en
profundidad y reemplaza listas enteras, todo lo que cambia de un turno a otro se guarda en
listas o escalares y cada paso escribe siempre todas sus claves.
"""

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from backend.app.errores import ErrorProlog, ErrorValidacion
from backend.app.extractor_respaldo import ExtractorPalabrasClave
from backend.app.graph.state import VocState, merge_dict
from backend.app.puertos import Dependencias, ResultadoEvaluacion
from backend.app.settings import NIVEL_DESCONOCIDO, NIVEL_MENCION_POSITIVA
from backend.app.validator import validar_chip, validar_extraccion

logger = logging.getLogger(__name__)

PASOS = ("extraer", "validar", "razonar_prolog", "proponer")
# Chip ya validado: (tipo, valor), p. ej. ("nivel", 3) o ("confirmar", None).
ChipValidado = tuple[str, Any]


@dataclass(frozen=True)
class Percepcion:
    """Lo que un especialista entiende del turno (sin efectos)."""

    registro: tuple[tuple[str, str, Any], ...] = ()  # (dimension, atomo, valor)
    pendiente: dict[str, Any] | None = None  # valor final de `pendiente` tras el turno
    reconocido: bool = False
    confirmo: bool = False
    omitio: bool = False
    continuo: bool = False


Percibir = Callable[
    [Mapping[str, Any], dict[str, Any], ChipValidado | None, str | None], Percepcion
]
ContarCobertura = Callable[[ResultadoEvaluacion], dict[str, int]]


@dataclass(frozen=True)
class Especialista:
    """Lo propio de cada agente; el resto del subgrafo es común."""

    agente: str  # clave en `propuestas`: intereses | habilidades | contexto
    fase: str  # valor de Fase
    percibir: Percibir
    contar_cobertura: ContarCobertura


# --- Ayudas comunes de percepción ---


def nivel_o_positivo(nivel: Any) -> Any:
    """Nivel expresado, o mención positiva (3) si no hay marcador (CONTRATO §5)."""
    return NIVEL_MENCION_POSITIVA if nivel is None else nivel


def abrir_pendiente(tipo: str, objetivo: str, provisional: Any = None) -> dict[str, Any]:
    """Nueva intención de aclaración."""
    return {"tipo": tipo, "objetivo": objetivo, "nivel_provisional": provisional, "intentos": 0}


def otro_intento(pendiente: Mapping[str, Any]) -> dict[str, Any]:
    """La respuesta no resolvió la aclaración: un intento más."""
    return {**pendiente, "intentos": pendiente.get("intentos", 0) + 1}


def valor_de_cierre(pendiente: Mapping[str, Any]) -> Any:
    """Cierre por omisión: nivel provisional o mención positiva."""
    return nivel_o_positivo(pendiente.get("nivel_provisional"))


def cambia_lo_registrado(previo: Any, tiene_marcador: bool) -> bool:
    """R6: una mención sin marcador no cambia un nivel ya registrado (salvo `desconocido`)."""
    return tiene_marcador or previo is None or previo == NIVEL_DESCONOCIDO


def aplicar_registro(
    creencias: Mapping[str, Any], registro: tuple[tuple[str, str, Any], ...]
) -> dict[str, Any]:
    """Cambios de creencias del registro; `metas` va completa (merge_dict reemplaza listas)."""
    cambios: dict[str, Any] = {}
    metas = list(creencias.get("metas") or [])
    for dimension, atomo, valor in registro:
        if dimension == "metas":
            if atomo not in metas:
                metas.append(atomo)
            cambios["metas"] = metas
        elif dimension in ("formacion", "movilidad"):
            cambios[dimension] = atomo
        else:
            cambios.setdefault(dimension, {})[atomo] = valor
    return cambios


def contar_trazas(tipo: str) -> ContarCobertura:
    """Cobertura de un especialista vocacional: trazas de su tipo por carrera."""

    def contar(resultado: ResultadoEvaluacion) -> dict[str, int]:
        conteo = {fila["carrera"]: 0 for fila in resultado["carreras"]}
        for traza in resultado["trazas"]:
            if traza["tipo"] == tipo:
                conteo[traza["carrera"]] = conteo.get(traza["carrera"], 0) + 1
        return conteo

    return contar


# --- Fábrica ---


def _nuevos(creencias: Mapping[str, Any], registro: tuple[tuple[str, str, Any], ...]):
    nuevos = []
    for dimension, atomo, valor in registro:
        previos = creencias.get(dimension)
        if previos is None or (isinstance(previos, dict | list) and atomo not in previos):
            nuevos.append({"atomo": atomo, "nivel": valor})
    return nuevos


def crear_subgrafo(especialista: Especialista, deps: Dependencias) -> CompiledStateGraph:
    """Encadena los cuatro pasos del especialista en un subgrafo compilado."""
    agente, fase = especialista.agente, especialista.fase
    extractor = deps.extractor or ExtractorPalabrasClave()

    def propia(state: VocState) -> dict[str, Any]:
        return (state.get("propuestas") or {}).get(agente) or {}

    async def extraer(state: VocState) -> dict[str, Any]:
        """Chip (sin extractor) o texto con el extractor inyectado."""
        entrada = state.get("entrada") or {}
        crudo: Any = {}
        if not entrada.get("chip") and entrada.get("texto"):
            crudo = await extractor.extraer(fase, entrada["texto"])
        # Lista de un elemento: merge_dict la reemplaza entera (no deja claves viejas).
        return {"propuestas": {agente: {"extraccion_cruda": [crudo]}}}

    def validar(state: VocState) -> dict[str, Any]:
        """Lista blanca de la extracción y del chip; luego la percepción del agente."""
        entrada = state.get("entrada") or {}
        cruda = (propia(state).get("extraccion_cruda") or [{}])[0]
        extraccion = validar_extraccion(fase, cruda)
        chip = validar_chip(entrada.get("chip"))
        percepcion = especialista.percibir(state, extraccion, chip, entrada.get("texto"))
        return {
            "propuestas": {
                agente: {
                    "extraccion_cruda": [],
                    "extraccion": extraccion,
                    "por_chip": chip is not None,
                    "registro": [list(item) for item in percepcion.registro],
                    "pendiente_resultante": [percepcion.pendiente] if percepcion.pendiente else [],
                    "reconocido": percepcion.reconocido,
                    "confirmo": percepcion.confirmo,
                    "omitio": percepcion.omitio,
                    "continuo": percepcion.continuo,
                }
            }
        }

    async def razonar_prolog(state: VocState) -> dict[str, Any]:
        """Evalúa las creencias del momento y guarda solo la cobertura de su dimensión."""
        registro = tuple(tuple(item) for item in propia(state).get("registro") or [])
        creencias = state.get("creencias") or {}
        actuales = merge_dict(creencias, aplicar_registro(creencias, registro))
        try:
            conteo = especialista.contar_cobertura(await deps.evaluador.evaluar(actuales))
        except (ErrorProlog, ErrorValidacion) as error:
            logger.warning("cobertura_fallida agente=%s error=%s", agente, type(error).__name__)
            conteo = {}
        cobertura = [{"carrera": c, "evidencias": n} for c, n in conteo.items()]
        return {"propuestas": {agente: {"cobertura": cobertura}}}

    def proponer(state: VocState) -> dict[str, Any]:
        """Registra las creencias, fija `pendiente` y deja la propuesta para el integrador."""
        propuesta = propia(state)
        registro = tuple(tuple(item) for item in propuesta.get("registro") or [])
        creencias = state.get("creencias") or {}
        pendiente = (propuesta.get("pendiente_resultante") or [None])[0]
        actualizacion: dict[str, Any] = {
            "pendiente": pendiente,
            "propuestas": {agente: {"nuevos": _nuevos(creencias, registro)}},
        }
        if cambios := aplicar_registro(creencias, registro):
            actualizacion["creencias"] = cambios
        return actualizacion

    nodos = {
        "extraer": extraer,
        "validar": validar,
        "razonar_prolog": razonar_prolog,
        "proponer": proponer,
    }
    grafo = StateGraph(VocState)
    anterior = START
    for paso in PASOS:
        grafo.add_node(paso, nodos[paso])
        grafo.add_edge(anterior, paso)
        anterior = paso
    grafo.add_edge(anterior, END)
    return grafo.compile(name=f"agente_{agente}")
