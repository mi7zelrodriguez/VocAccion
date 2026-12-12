"""Aislamiento de la suite (T06, R2): los tests nunca dependen del entorno ni llaman a la red.

- `GEMINI_MODE=off` y sin `GEMINI_API_KEY` en cada test, aunque el proceso traiga otros valores.
  Los tests de `mock` o `live` fijan el modo de forma explícita en sus `Settings`.
- Crear el cliente real de `google-genai` falla: un test que lo intentara rompería en voz alta.
- `settings.cargar_settings()` no tiene caché (cada llamada crea `Settings()`), así que no hay
  nada que limpiar; si se añadiera `lru_cache`, se limpia aquí.
"""

from collections.abc import Iterator
from typing import Any

import pytest
from google import genai

from backend.app import settings


class ClienteRealProhibido:
    """Sustituye a `genai.Client` durante los tests."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise AssertionError("Un test intentó crear el cliente real de google-genai (red)")


@pytest.fixture(autouse=True)
def entorno_sin_gemini(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("GEMINI_MODE", "off")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(genai, "Client", ClienteRealProhibido)
    limpiar = getattr(settings.cargar_settings, "cache_clear", None)
    if limpiar is not None:
        limpiar()
    yield
    if limpiar is not None:
        limpiar()
