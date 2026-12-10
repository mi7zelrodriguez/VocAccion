"""Costuras inyectables (ARQUITECTURA, SOLID): Protocols y contenedor de dependencias.

`Extractor` lo implementa `ExtractorPalabrasClave` (T04); la firma de `Redactor` es
provisional hasta T06.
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
        """Devuelve la extracción de la fase (forma de CONTRATO §5); nunca lanza al llamador.

        La salida no es de confianza: siempre pasa por `validator.validar_extraccion`.
        """
        ...


class Redactor(Protocol):
    """Redacta el mensaje de una acción con datos ya calculados (T06)."""

    async def redactar(self, accion: str, datos: dict[str, Any]) -> str:
        """Devuelve el texto para el estudiante; nunca lanza al llamador."""
        ...


@dataclass(frozen=True)
class Dependencias:
    """Servicios que recibe `build_graph`.

    Sin `extractor`, el grafo usa `ExtractorPalabrasClave`; el `redactor` no se usa hasta T06
    (en T04 el nodo redactor solo usa `templates.py`).
    """

    evaluador: EvaluadorProlog
    extractor: Extractor | None = None
    redactor: Redactor | None = None
