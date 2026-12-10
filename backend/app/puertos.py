"""Costuras inyectables (ARQUITECTURA, SOLID): Protocols y contenedor de dependencias.

Las firmas de `Extractor` y `Redactor` son provisionales: T04 y T06 las completan.
"""

from dataclasses import dataclass
from typing import Any, Protocol, TypedDict


class ResultadoEvaluacion(TypedDict):
    """Salida de `ejecutar_evaluacion/1` (D33) separada por tipo; solo tipos primitivos."""

    carreras: list[dict[str, Any]]
    vocacional: list[dict[str, Any]]
    trazas: list[dict[str, Any]]
    contexto: list[dict[str, Any]]
    fuentes: list[dict[str, Any]]


class EvaluadorProlog(Protocol):
    """Evalúa las creencias de una sesión con el núcleo Prolog."""

    async def evaluar(self, creencias: dict[str, Any]) -> ResultadoEvaluacion:
        """Devuelve el resultado o lanza ErrorProlog / ErrorValidacion."""
        ...


class Extractor(Protocol):
    """Traduce el texto del estudiante a átomos del catálogo (T04 y T06)."""

    async def extraer(self, fase: str, texto: str) -> dict[str, Any]:
        """Devuelve la extracción de la fase; nunca lanza al llamador."""
        ...


class Redactor(Protocol):
    """Redacta el mensaje de una acción con datos ya calculados (T06)."""

    async def redactar(self, accion: str, datos: dict[str, Any]) -> str:
        """Devuelve el texto para el estudiante; nunca lanza al llamador."""
        ...


@dataclass(frozen=True)
class Dependencias:
    """Servicios que recibe `build_graph`; en T03 el extractor y el redactor son opcionales."""

    evaluador: EvaluadorProlog
    extractor: Extractor | None = None
    redactor: Redactor | None = None
