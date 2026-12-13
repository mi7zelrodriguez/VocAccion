"""Configuración de VocAcción: único módulo que lee el entorno y el archivo .env.

T00 deja lo mínimo (Gemini y logging); T03 añade Prolog, el grafo, la API y las sesiones.
"""

from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator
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
# Pantalla de habilidades (T05b): entradas del formulario y largo de cada clave y valor.
MAX_HABILIDADES_FORMULARIO = 6
MAX_LARGO_ATOMO = 40
# Pasos del grafo padre en un turno: entrada, percibir, hasta 3 agentes, integrador, evaluar,
# presentacion y redactor (9 como máximo, T06). El margen no permite ciclos sin salida.
RECURSION_LIMIT_POR_DEFECTO = 12
TOTAL_PASOS = 4
RUTA_SESIONES_POR_DEFECTO = RAIZ_REPO / "sesiones.sqlite"
SUFIJO_SESIONES = ".sqlite"

# --- Robustez y seguridad (T07) ---
CABECERA_TRACE = "X-Trace-Id"
# Cuerpo máximo de una petición: dos textos de 500 caracteres escapados caben de sobra.
MAX_BYTES_CUERPO = 16 * 1024
VENTANA_TASA_S = 60.0
LIMITE_MENSAJES_POR_MINUTO = 30
LIMITE_SESIONES_POR_MINUTO = 10
ORIGENES_CORS_POR_DEFECTO = "http://localhost:8000,http://127.0.0.1:8000"
METODOS_CORS = ("GET", "POST", "DELETE")
CABECERAS_CORS = ("Content-Type",)
TTL_SESION_MIN_POR_DEFECTO = 60
LIMPIEZA_SESIONES_S_POR_DEFECTO = 300.0
PLAZO_IA_TURNO_S_POR_DEFECTO = 15.0
SEGUNDOS_POR_MINUTO = 60
# Si el texto en minúsculas imita instrucciones (una etiqueta como </mensaje>, «sistema:» o
# «system:»), el respaldo no registra contexto. «<3» o «2 < 3» no son etiquetas.
PATRON_INYECCION = r"</?[^\W\d_][^<>]*>|sistema:|system:"
# Variables con las que LangSmith activa el trazado externo, en su mismo orden de prioridad
# (gana la primera definida).
VARIABLES_TRAZADO = (
    "LANGSMITH_TRACING_V2",
    "LANGCHAIN_TRACING_V2",
    "LANGSMITH_TRACING",
    "LANGCHAIN_TRACING",
)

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
MENSAJE_CUERPO_GRANDE = "La petición es demasiado grande."
MENSAJE_DEMASIADAS_PETICIONES = (
    "Demasiadas peticiones seguidas. Espera un momento e inténtalo de nuevo."
)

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

# --- Gemini (T06, ARQUITECTURA «Gemini: resiliencia y modos») ---
TIMEOUT_EXTRACTOR_S = 6.0
TIMEOUT_REDACTOR_S = 8.0
TEMPERATURA_EXTRACTOR = 0.0
TEMPERATURA_REDACTOR = 0.4
# Tokens de salida: holgura para el JSON del extractor y ~120 palabras del redactor.
MAX_TOKENS_EXTRACTOR = 1024
MAX_TOKENS_REDACTOR = 400
MAX_PALABRAS_REDACTOR = 120
MAX_LLAMADAS_SIMULTANEAS = 2
# Reintento único: espera fija más un azar de hasta AZAR_REINTENTO_S.
ESPERA_REINTENTO_S = 0.5
AZAR_REINTENTO_S = 0.25
# Fallos seguidos del modelo principal antes de probar el de respaldo en la misma petición.
FALLOS_PARA_MODELO_RESPALDO = 2
# Circuit breaker: llamadas fallidas seguidas para abrirlo y segundos que queda abierto.
FALLOS_BREAKER = 3
PAUSA_BREAKER_S = 60.0
CODIGO_LIMITE_CUOTA = 429
CODIGO_ERROR_SERVIDOR = 500
MAX_CACHE_EXTRACTOR = 256
MIME_JSON = "application/json"
PREFIJO_MODELO = "models/"
# Dorados del modo mock (salen de scripts/evaluar_frases.py --guardar-dorados).
RUTA_MOCK_GEMINI = RAIZ_REPO / "backend" / "tests" / "mock_gemini.json"
RUTA_FRASES_EXTRACTOR = RAIZ_REPO / "backend" / "tests" / "frases_extractor.json"
# Guardia del redactor (T06, R1). Criterio: ante la duda, plantilla. Todo se compara con el texto
# normalizado (minúsculas, sin tildes) después de quitar los nombres exactos de las carreras de
# los resultados. Indicadores de carrera, como fragmentos de regex al inicio de palabra.
INDICADORES_DE_CARRERA = (
    r"ingenier",
    r"licenciatur",
    r"carrera (?:de|en)\b",
    r"tecnico en\b",
    r"estudiar\b",
)
# Carreras comunes fuera del catálogo (las del catálogo se comprueban por su nombre en atomos).
CARRERAS_FUERA_DEL_CATALOGO = (
    "medicina",
    "derecho",
    "psicologia",
    "biologia",
    "marketing",
    "contabilidad",
    "arquitectura",
    "civil",
    "industrial",
    "mecanica",
    "electronica",
    "economia",
    "odontologia",
    "veterinaria",
    "obstetricia",
    "farmacia",
    "nutricion",
    "periodismo",
    "turismo",
    "educacion",
    "computacion",
    "informatica empresarial",
    "negocios internacionales",
    "publicidad",
    "gastronomia",
)
# Nombres alternativos de las 5 carreras del catálogo (fragmentos de regex sobre texto
# normalizado, al inicio de palabra). Se rechazan si la carrera no está en los datos de la acción,
# salvo que el mismo texto esté en la plantilla (p. ej. el área «Comunicación»).
ALIAS_CARRERAS: dict[str, tuple[str, ...]] = {
    "ing_sistemas": (
        r"ingenier[oa]s? de sistemas",
        r"ing\.? de sistemas",
        r"sistemas e informatica",
        r"sistemas\b",
    ),
    "enfermeria": (r"enfermer\w*",),
    "administracion": (r"administracion\b", r"administrador\w*", r"admin\b"),
    "comunicacion_social": (
        r"comunicacion social",
        r"ciencias de la comunicacion",
        r"comunicador\w*",
        r"comunicacion\b",
    ),
    "diseno_grafico": (r"diseno grafico", r"diseno profesional", r"disenador\w*"),
}
# Numerales en palabras, también compuestos (veinti…, dieci…, …cientos, mil, millón).
NUMERALES_EN_PALABRAS = (
    r"\b(?:dieci\w+|veinti\w+|trece|catorce|quinient[oa]s|\w*cient[oa]s|mil(?:es)?"
    r"|millon(?:es)?|billon(?:es)?)\b"
)
# Cifras en palabras, moneda y porcentaje: rechazadas salvo que estén en la plantilla o los datos.
CIFRAS_EN_PALABRAS = (
    "cero",
    "uno",
    "dos",
    "tres",
    "cuatro",
    "cinco",
    "seis",
    "siete",
    "ocho",
    "nueve",
    "diez",
    "once",
    "doce",
    "quince",
    "veinte",
    "treinta",
    "cuarenta",
    "cincuenta",
    "sesenta",
    "setenta",
    "ochenta",
    "noventa",
    "cien",
    "ciento",
    "cientos",
    "mil",
    "miles",
    "millon",
    "millones",
    "billon",
    "billones",
    "doble",
    "triple",
    "mitad",
    "docena",
    "docenas",
)
PALABRAS_DE_DINERO = (
    "sol",
    "soles",
    "dolar",
    "dolares",
    "euro",
    "euros",
    "por ciento",
    "porcentaje",
    "sueldo",
    "sueldos",
    "salario",
    "salarios",
    "ingreso",
    "ingresos",
    "ganar",
    "ganaras",
    "luca",
    "lucas",
    "luka",
    "lukas",
    "plata",
    "dineral",
    "billete",
    "billetes",
)

NivelLog = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class MotivoRechazo(StrEnum):
    """Por qué la guardia descarta un texto del redactor (es lo único que se registra)."""

    VACIO = "vacio"
    LARGO = "largo"
    URL = "url"
    NUMERAL = "numeral"
    PORCENTAJE = "porcentaje"
    CARRERA = "carrera"
    DINERO = "dinero"


class ModoGemini(StrEnum):
    """Modo de operación de Gemini."""

    LIVE = "live"
    MOCK = "mock"
    OFF = "off"


class IaEstado(StrEnum):
    """Estado de la capa de lenguaje en un turno (`ia_estado`) y en `/salud` (`gemini`)."""

    OFF = "off"
    LIVE = "live"
    MOCK = "mock"
    RESPALDO = "respaldo"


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
    # LangSmith: enviaría las conversaciones a un tercero; `verificar_entorno` avisa.
    trazado_externo: bool = Field(default=False, validation_alias=AliasChoices(*VARIABLES_TRAZADO))
    ruta_sesiones: Path = RUTA_SESIONES_POR_DEFECTO
    recursion_limit: int = Field(default=RECURSION_LIMIT_POR_DEFECTO, gt=0)
    origenes_cors: str = ORIGENES_CORS_POR_DEFECTO
    limite_mensajes_min: int = Field(default=LIMITE_MENSAJES_POR_MINUTO, gt=0)
    limite_sesiones_min: int = Field(default=LIMITE_SESIONES_POR_MINUTO, gt=0)
    ttl_sesion_min: int = Field(default=TTL_SESION_MIN_POR_DEFECTO, gt=0)
    limpieza_sesiones_s: float = Field(default=LIMPIEZA_SESIONES_S_POR_DEFECTO, gt=0)
    plazo_ia_turno_s: float = Field(default=PLAZO_IA_TURNO_S_POR_DEFECTO, gt=0)

    @property
    def lista_origenes_cors(self) -> list[str]:
        """Orígenes de `ORIGENES_CORS`, separados por comas."""
        return [origen.strip() for origen in self.origenes_cors.split(",") if origen.strip()]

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
