"""Nodo `redactor`: arma la respuesta del turno (mensaje, chips y progreso).

La plantilla de la acción (`templates.py`) es siempre la base y lleva marcadores `{tipo:id}`
en lugar de cifras y nombres de carrera. El redactor inyectado (Gemini, mock o plantillas)
solo puede reescribirla a partir de datos ya calculados (la acción, la plantilla y la tabla de
marcadores); después, este nodo sustituye los marcadores por los datos de Prolog (T11). Desde
T11 Gemini redacta también la introducción de los resultados y el aviso de evidencia
insuficiente (se levanta el recorte 4, D83): el JSON de `resultados` no cambia.
Solo usan la plantilla, sin llamar al redactor, el fallo de Prolog y un texto escrito ya en
RESULTADOS que no cambió nada (T13). Tras los resultados, si algún agente del turno cambió una
creencia, la plantilla empieza por «Actualicé: …» (D125). Chips, progreso, ranking y números
nunca salen del redactor.
"""

from collections.abc import Callable, Mapping
from typing import Any

from backend.app.graph.state import ORDEN_FASES, Accion, Fase, VocState
from backend.app.puertos import Redactor
from backend.app.settings import TOTAL_PASOS, IaEstado
from backend.app.templates import (
    ID_CANTIDAD_CARRERAS,
    TEXTO_TEXTO_SIN_CAMBIOS,
    TIPO_CANTIDAD,
    chips_disponibles,
    marcadores_de,
    plantilla,
    plantilla_tras_resultados,
    rellenar,
)


def progreso(fase: Fase) -> dict[str, Any]:
    """Progreso visible: paso 0 (BIENVENIDA) a 4 (RESULTADOS)."""
    return {"fase": fase.value, "paso": ORDEN_FASES.index(fase), "total": TOTAL_PASOS}


def datos_para_redactar(resultados: Mapping[str, Any] | None, base: str) -> dict[str, Any]:
    """Lo único que ve el redactor además de la plantilla: los marcadores que la plantilla usa
    (datos calculados) y los avisos de Prolog, si los hay. Las demás carreras no llegan, así que
    el mensaje no puede nombrar más que las de la plantilla (D137)."""
    cantidad = f"{TIPO_CANTIDAD}:{ID_CANTIDAD_CARRERAS}"
    marcadores = {
        clave: valor
        for clave, valor in marcadores_de(resultados).items()
        if clave == cantidad or "{" + clave + "}" in base
    }
    datos: dict[str, Any] = {"marcadores": marcadores}
    if resultados and resultados.get("avisos"):
        datos["avisos"] = list(resultados["avisos"])
    return datos


def combinar_ia_estado(extractor: str | None, redactor: IaEstado) -> IaEstado:
    """Estado del turno: si el extractor o el redactor usaron respaldo, es `respaldo`."""
    if extractor == IaEstado.RESPALDO.value:
        return IaEstado.RESPALDO
    return redactor


def tras_resultados(state: Mapping[str, Any]) -> bool:
    """Turno que empezó en RESULTADOS con una corrección o un texto (T13)."""
    entrada = state.get("entrada") or {}
    return state.get("accion") == Accion.MOSTRAR_RESULTADOS.value and bool(
        entrada.get("tras_resultados")
    )


def registro_de_otras_fases(state: Mapping[str, Any]) -> list[list[Any]]:
    """Lo que los agentes secundarios de ESTE turno registraron como nuevo o cambiado
    (dimension, atomo, valor; C1). Un dato repetido no se nombra (T11 R4). Tras los resultados
    no hay agente de fase: cuentan todos los del turno (T13)."""
    agentes = (state.get("entrada") or {}).get("agentes") or []
    if not (state.get("entrada") or {}).get("tras_resultados"):
        agentes = agentes[1:]
    propuestas = state.get("propuestas") or {}
    return [
        list(item)
        for agente in agentes
        for item in (propuestas.get(agente.removeprefix("agente_")) or {}).get("cambios") or []
    ]


def crear_nodo_redactor(redactor: Redactor) -> Callable[[VocState], Any]:
    """Nodo redactor con el redactor inyectado (nunca decide la acción ni los chips)."""

    async def nodo_redactor(state: VocState) -> dict[str, Any]:
        """Deja en `respuesta` el mensaje de la acción decidida y los chips del turno."""
        fase = Fase(state.get("fase", Fase.BIENVENIDA.value))
        accion = state.get("accion", Accion.PREGUNTAR_FASE.value)
        creencias = state.get("creencias") or {}
        pendiente = state.get("pendiente")
        resultados = state.get("resultados")
        entrada = state.get("entrada") or {}
        ia_extractor = entrada.get("ia_extractor")
        cambios = registro_de_otras_fases(state)
        tras = tras_resultados(state) and resultados is not None
        texto_sin_cambios = tras and bool(entrada.get("texto")) and not cambios
        solo_plantilla = texto_sin_cambios or (
            accion == Accion.MOSTRAR_RESULTADOS.value and resultados is None
        )
        if solo_plantilla:
            # Sin redactor en el turno: vale el extractor de este turno o el estado anterior.
            texto = (
                TEXTO_TEXTO_SIN_CAMBIOS
                if texto_sin_cambios
                else plantilla(accion, fase.value, creencias, pendiente, resultados)
            )
            estado_redactor = IaEstado(ia_extractor or state.get("ia_estado") or IaEstado.OFF)
        else:
            base = (
                plantilla_tras_resultados(resultados, cambios)
                if tras
                else plantilla(accion, fase.value, creencias, pendiente, resultados, cambios)
            )
            redaccion = await redactor.redactar(accion, base, datos_para_redactar(resultados, base))
            texto, estado_redactor = redaccion.texto, redaccion.ia_estado
        chips = chips_disponibles(fase.value, creencias, pendiente, state.get("control") or {})
        respuesta = {
            "mensaje": rellenar(texto, marcadores_de(resultados)),
            "chips": chips,
            "progreso": progreso(fase),
        }
        ia_estado = combinar_ia_estado(ia_extractor, estado_redactor)
        return {"respuesta": respuesta, "ia_estado": ia_estado.value}

    return nodo_redactor
