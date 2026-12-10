"""Regenera docs/grafo.md con el diagrama Mermaid del grafo compilado (con subgrafos).

Uso: python scripts/exportar_grafo.py
Un test falla si docs/grafo.md no coincide con el grafo implementado.
"""

import sys
from pathlib import Path
from typing import Any

RAIZ_REPO = Path(__file__).resolve().parents[1]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from backend.app.graph.build import build_graph  # noqa: E402
from backend.app.puertos import Dependencias, ResultadoEvaluacion  # noqa: E402

RUTA_GRAFO_MD = RAIZ_REPO / "docs" / "grafo.md"
ENCABEZADO = """# Grafo de VocAcción

Generado con `python scripts/exportar_grafo.py` desde el grafo compilado
(`build_graph`, `get_graph(xray=True)`, incluidos los subgrafos de los especialistas).
No editar a mano: `backend/tests/test_grafo.py` falla si no coincide.

"""


class _EvaluadorNulo:
    """Evaluador que nunca se invoca: solo hace falta para compilar el grafo."""

    async def evaluar(self, creencias: dict[str, Any]) -> ResultadoEvaluacion:
        raise NotImplementedError


def generar_markdown() -> str:
    """Devuelve el contenido de docs/grafo.md para el grafo actual."""
    grafo = build_graph(Dependencias(evaluador=_EvaluadorNulo()))
    mermaid = grafo.get_graph(xray=True).draw_mermaid().strip()
    return f"{ENCABEZADO}```mermaid\n{mermaid}\n```\n"


def main() -> None:
    """Escribe docs/grafo.md en UTF-8 con finales de línea LF."""
    RUTA_GRAFO_MD.write_text(generar_markdown(), encoding="utf-8", newline="\n")
    print(f"Escrito {RUTA_GRAFO_MD.relative_to(RAIZ_REPO)}")


if __name__ == "__main__":
    main()
