"""Configuración de VocAcción: único módulo que lee el entorno y el archivo .env.

T00 deja lo mínimo (Gemini y logging); T03 añade las constantes del grafo.
"""

from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ_REPO = Path(__file__).resolve().parents[2]
ARCHIVO_ENV = RAIZ_REPO / ".env"

# Tiempo máximo para comandos externos de verificación (swipl, git), en segundos.
TIMEOUT_COMANDO_S = 5
# Tiempo máximo para listar los modelos de Gemini, en segundos.
TIMEOUT_LISTAR_MODELOS_S = 10

NivelLog = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class ModoGemini(StrEnum):
    """Modo de operación de Gemini."""

    LIVE = "live"
    MOCK = "mock"
    OFF = "off"


class Settings(BaseSettings):
    """Variables de entorno del proyecto, validadas con Pydantic."""

    model_config = SettingsConfigDict(
        env_file=ARCHIVO_ENV,
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    gemini_api_key: SecretStr | None = None
    gemini_mode: ModoGemini = ModoGemini.OFF
    gemini_model: str = ""
    gemini_model_fallback: str = ""
    log_level: NivelLog = "INFO"


def cargar_settings() -> Settings:
    """Lee y valida la configuración desde el entorno y el archivo .env."""
    return Settings()
