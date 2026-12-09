"""Tests de humo: el paquete importa y la estructura del repo existe."""

from pathlib import Path

import pytest

RAIZ_REPO = Path(__file__).resolve().parents[2]

CARPETAS_ESPERADAS = [
    "backend/app",
    "backend/app/graph",
    "backend/app/graph/agentes",
    "backend/tests",
    "prolog",
    "prolog/tests",
    "frontend",
    "scripts",
    "docs",
    "docs/catalogo",
    "docs/referencia",
    ".github/workflows",
]


def test_settings_importa_desde_backend_app() -> None:
    from backend.app import settings

    assert hasattr(settings, "Settings")


@pytest.mark.parametrize("carpeta", CARPETAS_ESPERADAS)
def test_estructura_carpeta_existe(carpeta: str) -> None:
    assert (RAIZ_REPO / carpeta).is_dir()


def test_env_example_existe_sin_clave() -> None:
    contenido = (RAIZ_REPO / ".env.example").read_text(encoding="utf-8")
    lineas = dict(
        linea.split("=", 1)
        for linea in contenido.splitlines()
        if linea and not linea.startswith("#")
    )
    assert lineas["GEMINI_API_KEY"] == ""
    assert lineas["GEMINI_MODE"] == "off"
    assert lineas["GEMINI_MODEL"] == ""
    assert lineas["GEMINI_MODEL_FALLBACK"] == ""


def test_requirements_tienen_version_exacta() -> None:
    for nombre in ("requirements.txt", "requirements-dev.txt"):
        texto = (RAIZ_REPO / nombre).read_text(encoding="utf-8")
        for linea in texto.splitlines():
            linea = linea.strip()
            if not linea or linea.startswith(("#", "-r")):
                continue
            assert "==" in linea, f"{nombre}: {linea} sin versión exacta"
