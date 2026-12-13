"""Nodo `integrador` (supervisor BDI, sin LLM) y su arista condicional.

`decidir()` es una función pura: lee las creencias, la intención abierta (`pendiente`), los
contadores (`control`) y la propuesta del especialista del turno, y devuelve una `Decision`.
El nodo solo aplica esa decisión al estado (ARQUITECTURA, «Agente BDI»).

No repreguntar (T06, D77): al pasar a una fase cuya condición de avance ya se cumple (por lo
que el estudiante dijo antes), `decidir` la salta en el mismo turno.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from backend.app import atomos
from backend.app.graph.entrada import AGENTE_POR_FASE, hay_entrada
from backend.app.graph.state import Accion, Fase, VocState, merge_dict
from backend.app.settings import (
    MAX_ACLARACIONES,
    MAX_REPREGUNTAS,
    MIN_HABILIDADES_AVANCE,
    MIN_INTERESES,
    NIVEL_DESCONOCIDO,
    NIVEL_MENCION_POSITIVA,
)

NODO_EVALUAR = "evaluar_prolog"
NODO_REDACTOR = "redactor"
# Dimensión de creencias que cierra cada tipo de pendiente.
DIMENSION_PENDIENTE = {
    "nivel_interes": "intereses",
    "actividad_interes": "intereses",
    "nivel_habilidad": "habilidades",
}


@dataclass(frozen=True)
class Decision:
    """Acción decidida, fase siguiente y cambios a aplicar al estado."""

    accion: Accion
    fase: Fase
    creencias: dict[str, Any] = field(default_factory=dict)
    cerrar_pendiente: bool = False
    omitidos: tuple[str, ...] = ()
    control: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class _Turno:
    """Vista de solo lectura de lo que `decidir` necesita del estado."""

    fase: Fase
    creencias: dict[str, Any]
    control: dict[str, Any]
    propuesta: dict[str, Any]
    cambios: dict[str, Any]
    cerrar_pendiente: bool
    registro_secundario: bool = False

    def repreguntas(self) -> int:
        return (self.control.get("intentos") or {}).get(self.fase.value, 0)

    def decision(self, accion: Accion, fase: Fase | None = None, **cambios: Any) -> Decision:
        creencias = merge_dict(self.cambios, cambios.pop("creencias", {}))
        return Decision(
            accion=accion,
            fase=fase or self.fase,
            creencias=creencias,
            cerrar_pendiente=self.cerrar_pendiente,
            **cambios,
        )

    def repreguntar(self) -> Decision:
        """Repite la pregunta de la fase; solo cuenta si el turno no cambió nada (D89, D115)."""
        if self.registro_secundario:
            return self.decision(Accion.PREGUNTAR_FASE)
        intentos = {self.fase.value: self.repreguntas() + 1}
        return self.decision(Accion.PREGUNTAR_FASE, control={"intentos": intentos})


def _vacia(fase: Fase, pendiente: Any, control: Mapping[str, Any]) -> Decision:
    """a) Entrada vacía: repite lo último sin contar ni cambiar nada."""
    if pendiente:
        return Decision(Accion.PREGUNTAR_ACLARACION, fase)
    if fase is Fase.INTERESES and control.get("confirmacion_pedida"):
        return Decision(Accion.PEDIR_CONFIRMACION_INTERESES, fase)
    return Decision(Accion.PREGUNTAR_FASE, fase)


def _cierre_de_pendiente(pendiente: Mapping[str, Any]) -> dict[str, Any]:
    """b) Aclaración agotada: se acepta lo que haya (provisional o mención positiva)."""
    nivel = pendiente.get("nivel_provisional")
    valor = NIVEL_MENCION_POSITIVA if nivel is None else nivel
    return {DIMENSION_PENDIENTE[pendiente["tipo"]]: {pendiente["objetivo"]: valor}}


def _numericas(habilidades: Mapping[str, Any]) -> int:
    return sum(isinstance(nivel, int) for nivel in habilidades.values())


def _faltantes_desconocido(habilidades: Mapping[str, Any]) -> dict[str, str]:
    return {h: NIVEL_DESCONOCIDO for h in atomos.HABILIDADES if h not in habilidades}


def contexto_completo(creencias: Mapping[str, Any]) -> bool:
    """Ya hay al menos una meta, la formación y la movilidad: no queda nada que preguntar."""
    return (
        bool(creencias.get("metas"))
        and bool(creencias.get("formacion"))
        and bool(creencias.get("movilidad"))
    )


def _entrar(
    turno: _Turno,
    destino: Fase,
    accion: Accion,
    creencias: dict[str, Any],
    omitidos: tuple[str, ...] = (),
) -> Decision:
    """Pasa a `destino`, saltando las fases ya completas (D77)."""
    actuales = merge_dict(turno.creencias, creencias)
    habilidades = actuales.get("habilidades") or {}
    if destino is Fase.HABILIDADES and _numericas(habilidades) >= MIN_HABILIDADES_AVANCE:
        creencias = merge_dict(creencias, {"habilidades": _faltantes_desconocido(habilidades)})
        destino = Fase.CONTEXTO
    if destino is Fase.CONTEXTO and contexto_completo(actuales):
        destino, accion = Fase.RESULTADOS, Accion.MOSTRAR_RESULTADOS
    return turno.decision(accion, destino, creencias=creencias, omitidos=omitidos)


def _confirmar_intereses(turno: _Turno, areas: Mapping[str, Any]) -> Decision:
    ceros = {area: 0 for area in atomos.AREAS if area not in areas}
    creencias = {"intereses": ceros, "intereses_confirmados": True}
    return _entrar(turno, Fase.HABILIDADES, Accion.SIGUIENTE_FASE, creencias)


def _intereses(turno: _Turno) -> Decision:
    """c) Intereses: repreguntar, avisar, pedir confirmación o confirmar."""
    areas = turno.creencias.get("intereses") or {}
    propuesta, control = turno.propuesta, turno.control
    if not areas:
        if propuesta.get("omitio") or turno.repreguntas() >= MAX_REPREGUNTAS:
            return _entrar(
                turno,
                Fase.HABILIDADES,
                Accion.AVISAR_EVIDENCIA_INSUFICIENTE,
                {},
                omitidos=("intereses",),
            )
        return turno.repreguntar()
    if propuesta.get("confirmo") or propuesta.get("continuo") or propuesta.get("omitio"):
        return _confirmar_intereses(turno, areas)
    if len(areas) < MIN_INTERESES and turno.repreguntas() < MAX_REPREGUNTAS:
        return turno.repreguntar()
    if not control.get("confirmacion_pedida"):
        return turno.decision(
            Accion.PEDIR_CONFIRMACION_INTERESES, control={"confirmacion_pedida": True}
        )
    if propuesta.get("nuevos") and len(areas) < len(atomos.AREAS):
        return turno.decision(Accion.PEDIR_CONFIRMACION_INTERESES)
    if not propuesta.get("reconocido") and not control.get("confirmacion_repetida"):
        return turno.decision(
            Accion.PEDIR_CONFIRMACION_INTERESES, control={"confirmacion_repetida": True}
        )
    return _confirmar_intereses(turno, areas)


def _habilidades(turno: _Turno) -> Decision:
    """d) Habilidades: avanza con suficientes niveles, omisión, continuar o repreguntas.

    Un turno que registra algo nuevo no suma repregunta (T05b)."""
    habilidades = turno.creencias.get("habilidades") or {}
    propuesta = turno.propuesta
    avanza = (
        _numericas(habilidades) >= MIN_HABILIDADES_AVANCE
        or propuesta.get("omitio")
        or propuesta.get("continuo")
        or turno.repreguntas() >= MAX_REPREGUNTAS
    )
    if not avanza:
        if propuesta.get("nuevos"):
            return turno.decision(Accion.PREGUNTAR_FASE)
        return turno.repreguntar()
    return _entrar(
        turno,
        Fase.CONTEXTO,
        Accion.SIGUIENTE_FASE,
        {"habilidades": _faltantes_desconocido(habilidades)},
        omitidos=("habilidades",) if propuesta.get("omitio") else (),
    )


def _contexto(turno: _Turno) -> Decision:
    """e) Contexto: un chip de dato sigue preguntando; lo demás muestra resultados."""
    propuesta = turno.propuesta
    cierra = propuesta.get("continuo") or propuesta.get("omitio")
    if propuesta.get("por_chip") and propuesta.get("reconocido") and not cierra:
        return turno.decision(Accion.PREGUNTAR_FASE)
    return turno.decision(
        Accion.MOSTRAR_RESULTADOS,
        Fase.RESULTADOS,
        omitidos=("contexto",) if propuesta.get("omitio") else (),
    )


def registro_secundario(state: Mapping[str, Any]) -> bool:
    """Algún agente secundario de ESTE turno cambió las creencias (T11, D115).

    Solo cuentan los agentes de `entrada.agentes` detrás del de la fase: las propuestas de los
    que no corrieron son de turnos anteriores."""
    agentes = ((state.get("entrada") or {}).get("agentes") or [])[1:]
    propuestas = state.get("propuestas") or {}
    return any(
        (propuestas.get(agente.removeprefix("agente_")) or {}).get("cambia") for agente in agentes
    )


DELIBERACION_POR_FASE = {
    Fase.INTERESES: _intereses,
    Fase.HABILIDADES: _habilidades,
    Fase.CONTEXTO: _contexto,
}


def decidir(state: Mapping[str, Any]) -> Decision:
    """Deliberación BDI pura: misma entrada, misma decisión; no muta el estado."""
    fase = Fase(state.get("fase", Fase.BIENVENIDA.value))
    if fase is Fase.RESULTADOS:
        return Decision(Accion.MOSTRAR_RESULTADOS, fase)  # f)
    pendiente = state.get("pendiente")
    control = state.get("control") or {}
    if not hay_entrada(state) or fase is Fase.BIENVENIDA:
        return _vacia(fase, pendiente, control)
    if pendiente and pendiente.get("intentos", 0) < MAX_ACLARACIONES:
        return Decision(Accion.PREGUNTAR_ACLARACION, fase)  # b)
    cambios = _cierre_de_pendiente(pendiente) if pendiente else {}
    agente = AGENTE_POR_FASE[fase.value].removeprefix("agente_")
    turno = _Turno(
        fase=fase,
        creencias=merge_dict(state.get("creencias"), cambios),
        control=control,
        propuesta=(state.get("propuestas") or {}).get(agente) or {},
        cambios=cambios,
        cerrar_pendiente=bool(pendiente),
        registro_secundario=registro_secundario(state),
    )
    return DELIBERACION_POR_FASE[fase](turno)


def nodo_integrador(state: VocState) -> dict[str, Any]:
    """Aplica la decisión de `decidir()` al estado."""
    decision = decidir(state)
    actualizacion: dict[str, Any] = {"fase": decision.fase.value, "accion": decision.accion.value}
    if decision.creencias:
        actualizacion["creencias"] = decision.creencias
    if decision.cerrar_pendiente:
        actualizacion["pendiente"] = None
    if decision.omitidos:
        actualizacion["omitidos"] = list(decision.omitidos)
    if decision.control:
        actualizacion["control"] = decision.control
    return actualizacion


def ruta_por_accion(state: VocState) -> str:
    """Arista condicional: evaluar con Prolog solo al mostrar resultados."""
    if state.get("accion") == Accion.MOSTRAR_RESULTADOS.value:
        return NODO_EVALUAR
    return NODO_REDACTOR
