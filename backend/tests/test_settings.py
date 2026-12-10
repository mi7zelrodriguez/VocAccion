"""Tests de la configuración leída del entorno."""

import tempfile
from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from backend.app.settings import (
    RECURSION_LIMIT_POR_DEFECTO,
    RUTA_SESIONES_POR_DEFECTO,
    ModoGemini,
    Settings,
)

VARIABLES = (
    "GEMINI_API_KEY",
    "GEMINI_MODE",
    "GEMINI_MODEL",
    "GEMINI_MODEL_FALLBACK",
    "LOG_LEVEL",
    "RUTA_SESIONES",
    "RECURSION_LIMIT",
)


@pytest.fixture
def entorno_limpio(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """Quita las variables del proyecto para que el test no dependa del entorno real."""
    for variable in VARIABLES:
        monkeypatch.delenv(variable, raising=False)
    return monkeypatch


def test_settings_por_defecto_modo_off_sin_clave(entorno_limpio: pytest.MonkeyPatch) -> None:
    settings = Settings(_env_file=None)
    assert settings.gemini_mode is ModoGemini.OFF
    assert settings.gemini_api_key is None
    assert settings.gemini_model == ""
    assert settings.gemini_model_fallback == ""
    assert settings.log_level == "INFO"


def test_settings_modo_invalido_lanza_validacion(entorno_limpio: pytest.MonkeyPatch) -> None:
    entorno_limpio.setenv("GEMINI_MODE", "turbo")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_log_level_invalido_lanza_validacion(entorno_limpio: pytest.MonkeyPatch) -> None:
    entorno_limpio.setenv("LOG_LEVEL", "RUIDOSO")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_lee_variables_del_entorno(entorno_limpio: pytest.MonkeyPatch) -> None:
    entorno_limpio.setenv("GEMINI_MODE", "live")
    entorno_limpio.setenv("GEMINI_API_KEY", "clave-de-prueba-123")
    entorno_limpio.setenv("GEMINI_MODEL", "modelo-a")
    entorno_limpio.setenv("GEMINI_MODEL_FALLBACK", "modelo-b")
    settings = Settings(_env_file=None)
    assert settings.gemini_mode is ModoGemini.LIVE
    assert isinstance(settings.gemini_api_key, SecretStr)
    assert settings.gemini_api_key.get_secret_value() == "clave-de-prueba-123"
    assert settings.gemini_model == "modelo-a"
    assert settings.gemini_model_fallback == "modelo-b"


def test_settings_clave_no_aparece_en_repr(entorno_limpio: pytest.MonkeyPatch) -> None:
    entorno_limpio.setenv("GEMINI_API_KEY", "clave-secreta-xyz")
    settings = Settings(_env_file=None)
    assert "clave-secreta-xyz" not in repr(settings)


def test_settings_clave_vacia_equivale_a_sin_clave(entorno_limpio: pytest.MonkeyPatch) -> None:
    entorno_limpio.setenv("GEMINI_API_KEY", "")
    settings = Settings(_env_file=None)
    assert settings.gemini_api_key is None


def test_settings_lee_archivo_env_en_ruta_con_espacios(
    entorno_limpio: pytest.MonkeyPatch,
) -> None:
    with tempfile.TemporaryDirectory(prefix="vocaccion con espacios ") as carpeta:
        archivo = Path(carpeta) / "archivo de prueba.env"
        archivo.write_text("GEMINI_MODE=mock\n", encoding="utf-8")
        settings = Settings(_env_file=archivo)
    assert settings.gemini_mode is ModoGemini.MOCK


def test_settings_t03_por_defecto(entorno_limpio: pytest.MonkeyPatch) -> None:
    settings = Settings(_env_file=None)
    assert settings.ruta_sesiones == RUTA_SESIONES_POR_DEFECTO
    assert settings.recursion_limit == RECURSION_LIMIT_POR_DEFECTO


def test_settings_lee_ruta_y_limite_del_entorno(entorno_limpio: pytest.MonkeyPatch) -> None:
    ruta = Path(tempfile.gettempdir()) / "otra carpeta" / "sesiones.sqlite"
    entorno_limpio.setenv("RUTA_SESIONES", str(ruta))
    entorno_limpio.setenv("RECURSION_LIMIT", "7")
    settings = Settings(_env_file=None)
    assert settings.ruta_sesiones == ruta
    assert settings.recursion_limit == 7


@pytest.mark.parametrize(
    ("variable", "valor"),
    [("RUTA_SESIONES", "sesiones.db"), ("RECURSION_LIMIT", "0"), ("RECURSION_LIMIT", "x")],
)
def test_settings_t03_invalidos(
    entorno_limpio: pytest.MonkeyPatch, variable: str, valor: str
) -> None:
    entorno_limpio.setenv(variable, valor)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
