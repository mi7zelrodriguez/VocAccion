"""Configuración de VocAcción: único módulo que lee el entorno y el archivo .env.

T00 deja lo mínimo (Gemini y logging); T03 añade Prolog, el grafo, la API y las sesiones.
"""

from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ_REPO = Path(__file__).resolve().parents[2]
ARCHIVO_ENV = RAIZ_REPO / ".env"

# Tiempo máximo para comandos externos de verificación (swipl, git), en segundos.
TIMEOUT_COMANDO_S = 5
# Tiempo máximo para listar los modelos de Gemini, en segundos.
TIMEOUT_LISTAR_MODELOS_S = 10

# --- Prolog (CONTRATO §4, D34) ---
DIR_PROLOG = RAIZ_REPO / "prolog"
SWIPL_EJECUTABLE = "swipl"
# Módulos en el orden del comando D34; el archivo de hechos de sesión va al final.
MODULOS_PROLOG = ("catalogo.pl", "intereses.pl", "habilidades.pl", "contexto.pl", "integrador.pl")
OPCIONES_SWIPL = ("--on-error=status", "--on-warning=status", "-q", "-f", "none", "-F", "none")
OBJETIVO_EVALUACION = "ejecutar_evaluacion(e1)"
# Tiempo máximo de una evaluación de swipl, en segundos.
TIMEOUT_PROLOG_S = 5.0
# Prefijo de los archivos temporales de hechos (D16).
PREFIJO_TEMPORAL = "vocaccion_"
ESTUDIANTE = "e1"
NIVEL_MINIMO = 0
NIVEL_MAXIMO = 4
NIVEL_DESCONOCIDO = "desconocido"
# Forma de un átomo Prolog seguro: no admite comillas, paréntesis, puntos ni espacios.
PATRON_ATOMO = r"[a-z][a-z0-9_]*"

# --- API y grafo ---
MAX_LARGO_MENSAJE = 500
# Pasos del grafo padre en un turno: entrada, agente, integrador, evaluar, presentacion,
# redactor (6). El margen cubre cambios de T04 sin permitir ciclos sin salida.
RECURSION_LIMIT_POR_DEFECTO = 12
TOTAL_PASOS = 4
RUTA_SESIONES_POR_DEFECTO = RAIZ_REPO / "sesiones.sqlite"
SUFIJO_SESIONES = ".sqlite"

# --- Frontend (T05) ---
DIR_FRONTEND = RAIZ_REPO / "frontend"
ARCHIVO_INDEX = DIR_FRONTEND / "index.html"
PREFIJO_ESTATICOS = "/static"
# Tipos MIME explícitos: en Windows el registro puede asociar .js a text/plain y el
# navegador rechaza los módulos ES servidos con un tipo que no es JavaScript.
TIPOS_MIME_FRONTEND: dict[str, str] = {
    ".js": "text/javascript",
    ".css": "text/css",
    ".woff2": "font/woff2",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webmanifest": "application/manifest+json",
}
MENSAJE_ERROR_INTERNO = "Algo salió mal de nuestro lado. Intenta de nuevo en un momento."
# Textos fijos de error: nunca incluyen contenido de la petición (CONTRATO §6).
MENSAJE_PETICION_INVALIDA = "La petición no es válida. Revisa los datos enviados."
MENSAJE_SIN_SESION = "La sesión no existe o fue borrada."

# --- Agente BDI (T04, ARQUITECTURA «Agente BDI») ---
# Intentos de una aclaración abierta (`pendiente`) antes de cerrarla con lo que haya.
MAX_ACLARACIONES = 2
# Repreguntas de una fase con entrada no vacía antes de avanzar o avisar.
MAX_REPREGUNTAS = 2
# Áreas de interés con las que ya se pide confirmación sin repreguntar.
MIN_INTERESES = 2
# Habilidades con nivel numérico con las que la fase avanza sola.
MIN_HABILIDADES_AVANCE = 3
# Nivel de una mención positiva en texto sin marcador de intensidad (CONTRATO §5).
NIVEL_MENCION_POSITIVA = 3
# Evidencias mínimas por especialista; igual a cobertura_minima/1 de catalogo.pl (test_atomos).
COBERTURA_MINIMA = 2

# --- Presentación (ARQUITECTURA «Presentación») ---
UMBRAL_EMPATE = 0.05
UMBRAL_DESACUERDO = 0.25
# Decimales con que se comparan los puntajes de Prolog (salen con 4 decimales, D33).
DECIMALES_COMPARACION = 4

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
    ruta_sesiones: Path = RUTA_SESIONES_POR_DEFECTO
    recursion_limit: int = Field(default=RECURSION_LIMIT_POR_DEFECTO, gt=0)

    @field_validator("ruta_sesiones")
    @classmethod
    def _ruta_sesiones_sqlite(cls, ruta: Path) -> Path:
        """Exige un archivo *.sqlite (lo ignora .gitignore)."""
        if ruta.suffix != SUFIJO_SESIONES:
            raise ValueError(f"RUTA_SESIONES debe terminar en {SUFIJO_SESIONES}")
        return ruta


def cargar_settings() -> Settings:
    """Lee y valida la configuración desde el entorno y el archivo .env."""
    return Settings()
