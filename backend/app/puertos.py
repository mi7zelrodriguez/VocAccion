"""Costuras inyectables (ARQUITECTURA, SOLID): Protocols y contenedor de dependencias.

`Extractor`: `ExtractorPalabrasClave` (off y respaldo), `ExtractorGemini` y `ExtractorMock`.
`Redactor`: `RedactorPlantillas` (off), `RedactorGemini` y `RedactorMock` (T06).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol, TypedDict

from backend.app.settings import IaEstado


class ResultadoEvaluacion(TypedDict):
    """Salida de `ejecutar_evaluacion/1` (D33) separada por tipo; solo tipos primitivos."""

    carreras: list[dict[str, Any]]
    vocacional: list[dict[str, Any]]
    trazas: list[dict[str, Any]]
    contexto: list[dict[str, Any]]
    fuentes: list[dict[str, Any]]


@dataclass(frozen=True)
class ResultadoExtraccion:
    """Extracción combinada (CONTRATO §5, sin validar) y quién la produjo."""

    datos: dict[str, Any]
    ia_estado: IaEstado


@dataclass(frozen=True)
class ResultadoRedaccion:
    """Texto final para el estudiante y quién lo produjo."""

    texto: str
    ia_estado: IaEstado


class EvaluadorProlog(Protocol):
    """Evalúa las creencias de una sesión con el núcleo Prolog."""

    async def evaluar(self, creencias: dict[str, Any]) -> ResultadoEvaluacion:
        """Devuelve el resultado o lanza ErrorProlog / ErrorValidacion."""
        ...


class Extractor(Protocol):
    """Traduce el texto del estudiante a átomos del catálogo: las tres porciones a la vez."""

    async def extraer(
        self, fase: str, texto: str, pendiente: Mapping[str, Any] | None
    ) -> ResultadoExtraccion:
        """Devuelve la extracción combinada (CONTRATO §5); nunca lanza al llamador.

        La salida no es de confianza: siempre pasa por `validator.validar_combinada`.
        """
        ...


class Redactor(Protocol):
    """Reescribe la plantilla de una acción con datos ya calculados (nunca decide nada)."""

    async def redactar(
        self, accion: str, plantilla: str, datos: Mapping[str, Any]
    ) -> ResultadoRedaccion:
        """Devuelve el texto para el estudiante; ante cualquier fallo, la plantilla."""
        ...


def _extractor_sin_red() -> Extractor:
    # Import diferido: las implementaciones importan este módulo (evita el ciclo).
    from backend.app.extractor_respaldo import ExtractorPalabrasClave

    return ExtractorPalabrasClave()


def _redactor_sin_red() -> Redactor:
    from backend.app.templates import RedactorPlantillas

    return RedactorPlantillas()


@dataclass(frozen=True)
class Dependencias:
    """Servicios que recibe `build_graph`; el grafo nunca elige implementaciones.

    `main.py` inyecta siempre los de `gemini_client.crear_servicios_ia`; sin ellos (tests y
    `exportar_grafo.py`) se usan los de `GEMINI_MODE=off`.
    """

    evaluador: EvaluadorProlog
    extractor: Extractor = field(default_factory=_extractor_sin_red)
    redactor: Redactor = field(default_factory=_redactor_sin_red)
