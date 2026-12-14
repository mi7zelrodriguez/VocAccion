"""Datos de contexto (T18, D143): lectura de `docs/catalogo/contexto_uns.json`.

Los consume la presentación; `scripts/generar_catalogo.py` genera de ellos los hechos Prolog.
"""

import json
from functools import lru_cache
from typing import Any

from backend.app.settings import RUTA_CONTEXTO


@lru_cache(maxsize=1)
def cargar() -> dict[str, Any]:
    """El JSON de contexto; se lee una vez y nadie lo modifica."""
    return json.loads(RUTA_CONTEXTO.read_text(encoding="utf-8"))
