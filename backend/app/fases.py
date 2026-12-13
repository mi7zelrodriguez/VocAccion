"""Fases y acciones: módulo neutral que comparten el grafo y los servicios (templates)."""

from enum import StrEnum


class Fase(StrEnum):
    """Fases de la conversación (ARQUITECTURA, «Fases»)."""

    BIENVENIDA = "BIENVENIDA"
    INTERESES = "INTERESES"
    HABILIDADES = "HABILIDADES"
    CONTEXTO = "CONTEXTO"
    RESULTADOS = "RESULTADOS"


ORDEN_FASES: tuple[Fase, ...] = tuple(Fase)


class Accion(StrEnum):
    """Acciones del integrador (ARQUITECTURA, «Acciones posibles»)."""

    PREGUNTAR_FASE = "PREGUNTAR_FASE"
    PREGUNTAR_ACLARACION = "PREGUNTAR_ACLARACION"
    PEDIR_CONFIRMACION_INTERESES = "PEDIR_CONFIRMACION_INTERESES"
    SIGUIENTE_FASE = "SIGUIENTE_FASE"
    AVISAR_EVIDENCIA_INSUFICIENTE = "AVISAR_EVIDENCIA_INSUFICIENTE"
    MOSTRAR_RESULTADOS = "MOSTRAR_RESULTADOS"
