"""Agentes especialistas: un subgrafo por agente (extraer → validar → razonar_prolog → proponer).

Una sola fábrica, `crear_subgrafo(especialista, deps)`; cada agente aporta su `percibir`
(interpretación pura de la extracción o del chip), su `registrar` (lo que registra como
agente secundario) y su `contar_cobertura`.

T06 (D77): `extraer` ya no llama al extractor; toma su porción de la extracción combinada que
dejó el nodo `percibir` en `entrada.extraccion`. El agente de la fase percibe con todas sus
reglas; un agente secundario solo registra (no toca `pendiente`, ni confirma, omite o sigue).

T13 (D124): con `entrada.correccion` (solo en RESULTADOS) el agente registra su porción ya
validada sin exigir marcador; las metas llegan como lista completa y se traducen en altas y
bajas (`META_QUITADA`) para que `cambia` y `cambios` salgan de `registro_que_cambia`.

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
from backend.app.graph.entrada import DIMENSIONES_POR_AGENTE
from backend.app.graph.state import Fase, VocState, merge_dict
from backend.app.log_config import medido
from backend.app.puertos import Dependencias, ResultadoEvaluacion
from backend.app.settings import META_QUITADA, NIVEL_DESCONOCIDO, NIVEL_MENCION_POSITIVA
from backend.app.validator import porcion, validar_chip, validar_extraccion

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
Registro = tuple[tuple[str, str, Any], ...]
# Registro de un agente secundario: (state, porción validada) → (dimension, atomo, valor).
Registrar = Callable[[Mapping[str, Any], dict[str, Any]], Registro]


@dataclass(frozen=True)
class Especialista:
    """Lo propio de cada agente; el resto del subgrafo es común."""

    agente: str  # clave en `propuestas`: intereses | habilidades | contexto
    fase: str  # valor de Fase
    percibir: Percibir
    registrar: Registrar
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
            if valor == META_QUITADA:
                metas = [meta for meta in metas if meta != atomo]
            elif atomo not in metas:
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
        if valor == META_QUITADA:  # quitar una meta nunca es un dato nuevo
            continue
        if previos is None or (isinstance(previos, dict | list) and atomo not in previos):
            nuevos.append({"atomo": atomo, "nivel": valor})
    return nuevos


def registro_que_cambia(
    creencias: Mapping[str, Any], registro: tuple[tuple[str, str, Any], ...]
) -> list[list[Any]]:
    """Lo del registro que cambia lo que ya se creía (T11, D115): un átomo nuevo o un nivel
    distinto. Repetir lo mismo no cambia nada (T11 R4: tampoco se nombra)."""
    cambios: list[list[Any]] = []
    for dimension, atomo, valor in registro:
        previos = creencias.get(dimension)
        if dimension == "metas":
            cambia = (atomo in (previos or [])) == (valor == META_QUITADA)
        elif dimension in ("formacion", "movilidad"):
            cambia = previos != atomo
        else:
            cambia = (previos or {}).get(atomo) != valor
        if cambia:
            cambios.append([dimension, atomo, valor])
    return cambios


def registro_de_correccion(
    creencias: Mapping[str, Any], correccion: Mapping[str, Any], dimensiones: tuple[str, ...]
) -> Registro:
    """Registro de la porción de una corrección ya validada (T13): reemplaza cada clave; la
    lista de metas es completa, así que las vigentes que no vienen se quitan."""
    registro: list[tuple[str, str, Any]] = []
    for dimension in dimensiones:
        if dimension not in correccion:
            continue
        valor = correccion[dimension]
        if dimension in ("intereses", "habilidades"):
            registro.extend((dimension, atomo, nivel) for atomo, nivel in valor.items())
        elif dimension == "metas":
            registro.extend(("metas", meta, None) for meta in valor)
            quitadas = [m for m in creencias.get("metas") or [] if m not in valor]
            registro.extend(("metas", meta, META_QUITADA) for meta in quitadas)
        else:
            registro.append((dimension, valor, None))
    return tuple(registro)


def crear_subgrafo(especialista: Especialista, deps: Dependencias) -> CompiledStateGraph:
    """Encadena los cuatro pasos del especialista en un subgrafo compilado."""
    agente, fase = especialista.agente, especialista.fase

    def propia(state: VocState) -> dict[str, Any]:
        return (state.get("propuestas") or {}).get(agente) or {}

    def es_de_fase(state: VocState) -> bool:
        return state.get("fase", Fase.BIENVENIDA.value) == fase

    def extraer(state: VocState) -> dict[str, Any]:
        """Toma su porción de la extracción combinada del turno (si la hay)."""
        extraccion = (state.get("entrada") or {}).get("extraccion")
        crudo = porcion(fase, extraccion, es_de_fase(state)) if extraccion else {}
        # Lista de un elemento: merge_dict la reemplaza entera (no deja claves viejas).
        return {"propuestas": {agente: {"extraccion_cruda": [crudo]}}}

    def percibir(state: VocState, extraccion: dict[str, Any], chip: Any) -> Percepcion:
        correccion = (state.get("entrada") or {}).get("correccion")
        if correccion:  # respuesta explícita: sin marcador ni reglas de fase
            dimensiones = DIMENSIONES_POR_AGENTE[f"agente_{agente}"]
            creencias = state.get("creencias") or {}
            return Percepcion(registro=registro_de_correccion(creencias, correccion, dimensiones))
        if es_de_fase(state):
            return especialista.percibir(state, extraccion, chip, state["entrada"].get("texto"))
        return Percepcion(registro=especialista.registrar(state, extraccion))

    def validar(state: VocState) -> dict[str, Any]:
        """Lista blanca de la porción y del chip; luego la percepción del agente."""
        entrada = state.get("entrada") or {}
        cruda = (propia(state).get("extraccion_cruda") or [{}])[0]
        extraccion = validar_extraccion(fase, cruda)
        chip = validar_chip(entrada.get("chip")) if es_de_fase(state) else None
        percepcion = percibir(state, extraccion, chip)
        return {
            "propuestas": {
                agente: {
                    "extraccion_cruda": [],
                    "extraccion": extraccion,
                    "por_chip": chip is not None,
                    "por_formulario": entrada.get("habilidades") is not None,
                    "por_correccion": bool(entrada.get("correccion")),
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
        if not registro:  # nada nuevo que evaluar: sin swipl y sin cobertura en el turno
            return {"propuestas": {agente: {"cobertura": []}}}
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
        cambios_turno = registro_que_cambia(creencias, registro)
        actualizacion: dict[str, Any] = {
            "propuestas": {
                agente: {
                    "nuevos": _nuevos(creencias, registro),
                    "cambios": cambios_turno,
                    "cambia": bool(cambios_turno),
                }
            },
        }
        if es_de_fase(state):  # un secundario nunca abre ni cierra la aclaración de la fase
            actualizacion["pendiente"] = (propuesta.get("pendiente_resultante") or [None])[0]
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
        grafo.add_node(paso, medido(f"agente_{agente}.{paso}", nodos[paso]))
        grafo.add_edge(anterior, paso)
        anterior = paso
    grafo.add_edge(anterior, END)
    return grafo.compile(name=f"agente_{agente}")
