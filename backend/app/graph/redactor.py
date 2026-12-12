"""Nodo `redactor`: arma la respuesta del turno (mensaje, chips y progreso).

La plantilla de la acción (`templates.py`) es siempre la base. El redactor inyectado (Gemini,
mock o plantillas) solo puede reescribir su texto a partir de datos ya calculados (la acción y
la plantilla) y solo en las acciones de conversación: resultados y aviso de evidencia
insuficiente usan siempre la plantilla, sin llamar al redactor (recorte 4 parcial, T06 R1).
Chips, progreso, ranking y números nunca salen del redactor.
"""

from collections.abc import Callable, Mapping
from typing import Any

from backend.app.graph.state import ORDEN_FASES, Accion, Fase, VocState
from backend.app.puertos import Redactor
from backend.app.settings import TOTAL_PASOS, IaEstado
from backend.app.templates import chips_disponibles, mensaje

# La guardia del redactor es una lista negra (conjunto abierto): lo que muestra carreras o cifras
# nunca lo redacta Gemini.
ACCIONES_SOLO_PLANTILLA = frozenset(
    {Accion.MOSTRAR_RESULTADOS.value, Accion.AVISAR_EVIDENCIA_INSUFICIENTE.value}
)


def progreso(fase: Fase) -> dict[str, Any]:
    """Progreso visible: paso 0 (BIENVENIDA) a 4 (RESULTADOS)."""
    return {"fase": fase.value, "paso": ORDEN_FASES.index(fase), "total": TOTAL_PASOS}


def datos_para_redactar(accion: str, resultados: Mapping[str, Any] | None) -> dict[str, Any]:
    """Lo único que ve el redactor además de la plantilla: datos calculados por Prolog."""
    if accion != Accion.MOSTRAR_RESULTADOS.value or not resultados:
        return {}
    return {
        "carreras": [item["nombre"] for item in resultados.get("nucleo") or []],
        "avisos": list(resultados.get("avisos") or []),
    }


def combinar_ia_estado(extractor: str | None, redactor: IaEstado) -> IaEstado:
    """Estado del turno: si el extractor o el redactor usaron respaldo, es `respaldo`."""
    if extractor == IaEstado.RESPALDO.value:
        return IaEstado.RESPALDO
    return redactor


def crear_nodo_redactor(redactor: Redactor) -> Callable[[VocState], Any]:
    """Nodo redactor con el redactor inyectado (nunca decide la acción ni los chips)."""

    async def nodo_redactor(state: VocState) -> dict[str, Any]:
        """Deja en `respuesta` el mensaje de la acción decidida y los chips del turno."""
        fase = Fase(state.get("fase", Fase.BIENVENIDA.value))
        accion = state.get("accion", Accion.PREGUNTAR_FASE.value)
        creencias = state.get("creencias") or {}
        pendiente = state.get("pendiente")
        resultados = state.get("resultados")
        plantilla = mensaje(accion, fase.value, creencias, pendiente, resultados)
        ia_extractor = (state.get("entrada") or {}).get("ia_extractor")
        if accion in ACCIONES_SOLO_PLANTILLA:
            # Sin redactor en el turno: vale el extractor de este turno o el estado anterior.
            texto = plantilla
            estado_redactor = IaEstado(ia_extractor or state.get("ia_estado") or IaEstado.OFF)
        else:
            redaccion = await redactor.redactar(
                accion, plantilla, datos_para_redactar(accion, resultados)
            )
            texto, estado_redactor = redaccion.texto, redaccion.ia_estado
        chips = chips_disponibles(fase.value, creencias, pendiente, state.get("control") or {})
        respuesta = {"mensaje": texto, "chips": chips, "progreso": progreso(fase)}
        ia_estado = combinar_ia_estado(ia_extractor, estado_redactor)
        return {"respuesta": respuesta, "ia_estado": ia_estado.value}

    return nodo_redactor
