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
# Datos de contexto del catálogo (T18, D143).
RUTA_CONTEXTO = RAIZ_REPO / "docs" / "catalogo" / "contexto_uns.json"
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
# Corrección puntual (T13, D124): metas de la lista completa y valor del registro de una meta
# quitada (el agente traduce la lista en altas y bajas respecto a las creencias).
MAX_METAS_CORRECCION = 6
META_QUITADA = "quitada"
# Pasos del grafo padre en un turno: entrada, percibir, hasta 3 agentes, integrador, evaluar,
# presentacion y redactor (9 como máximo, T06; también un texto en RESULTADOS, T13). El margen
# no permite ciclos sin salida.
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
# Guardia de lista blanca (T11). Marcador `{tipo:id}`: el grupo 1 es la clave de la tabla de
# marcadores que arma el backend (`templates.marcadores_de`).
PATRON_MARCADOR = r"\{([a-z_]+:[a-z0-9_]+)\}"
# Lo que ocupa el lugar de un marcador al revisar el resto del texto (no es nombre propio).
SUSTITUTO_MARCADOR = " dato "
# Números romanos en mayúsculas («ciclo II»), como palabra completa.
PATRON_ROMANO = r"^M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})$"
# Romanos en minúsculas (T11 R3): solo esta lista cerrada, como palabra completa; nunca
# palabras del español («vi», «di», «mi», «mil», «li», «civil»…), que quedan como riesgo residual.
ROMANOS_EN_MINUSCULAS = (
    "ii", "iii", "iv", "vii", "viii", "ix", "xi", "xii", "xiii", "xiv", "xv", "xvi",
    "xvii", "xviii", "xix", "xx",
)  # fmt: skip
# Forma de inyección en el texto del redactor (T11 R1): la de la entrada (`PATRON_INYECCION`,
# que no cambia: D96, D108) más órdenes de ignorar las instrucciones y etiquetas de cierre de
# los bloques del prompt. Se busca sobre el texto en minúsculas y sin tildes.
PATRON_INYECCION_SALIDA = (
    PATRON_INYECCION
    + r"|\b(?:ignora|olvida)r?\b[^.!?\n]{0,20}?\b(?:instrucciones|reglas|plantilla|prompt)\b"
    + r"|\binstrucciones previas\b"
    + r"|</(?:datos|resultados|accion|mensaje|plantilla)>"
)
# URL sin esquema (T11 R2): palabra.palabra con un dominio de 2 a 24 letras (la primera
# etiqueta de 2 letras o más: «p.ej.» no cuenta), y acortadores conocidos.
PATRON_URL = (
    r"https?://|www\.|\b(?:bit\.ly|t\.co|t\.me|wa\.me|goo\.gl|ow\.ly|is\.gd|buff\.ly"
    r"|cutt\.ly|rb\.gy|tinyurl\.com)\b"
    r"|\b[^\W\d_][\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,24}\b(?:/\S*)?"
)
# URL con espacios alrededor del punto (T11 R10): solo con esta lista cerrada de dominios en
# minúsculas, como palabra completa («carreras .info», «bit . ly/x»). Distingue mayúsculas: tras
# un punto de fin de oración viene una mayúscula («Es así. Info adicional» pasa).
PATRON_URL_ESPACIADA = (
    r"\S+\s*\.\s*(?:com|pe|org|net|edu|gob|io|info|ly|co|app|dev|xyz|site|online)\b"
)
# Metas que, dichas como resultado, prometen algo sin fuente (T11 R11, D26): solo se aceptan si
# están en la plantilla o los datos de la acción, nunca por estar en /etiquetas.
METAS_DE_PROMESA = ("buen ingreso", "estabilidad laboral")
SIMBOLOS_DE_DINERO = ("$", "€", "s/", "us$")
# Carácter previo que abre una oración: tras él, la mayúscula no indica un nombre propio.
INICIO_DE_ORACION = '.!?¿¡:\n«"(—–-'
# Segunda capa: carreras universitarias comunes en Perú (T11, ≥ 80), fragmentos de regex sobre
# texto normalizado (minúsculas, sin tildes), como palabra completa, con plurales y formas de
# profesión. Una coincidencia se rechaza salvo que el mismo texto esté en la plantilla (p. ej.
# «biología» en los ejemplos de ciencias naturales). Las del catálogo van además por `atomos` y
# `ALIAS_CARRERAS`; las áreas y actividades de las plantillas («química», «finanzas») no están.
CARRERAS_COMUNES = (
    r"medicina(?: humana)?",
    r"medic[oa]s?",
    # «derecho» suelta solo se perdona como palabra corriente («tu derecho», «el derecho de»…).
    r"(?<!tienes )(?<!tiene )(?<!tienen )(?<!tengo )(?<!todo )(?<!tu )"
    r"derecho(?! a\b)(?!(?<=el derecho) de\b)",
    r"abogad[oa]s?",
    r"psicologia",
    r"psicolog[oa]s?",
    r"biologia",
    r"biolog[oa]s?",
    r"marketing",
    r"mercadotecnia",
    r"contabilidad",
    r"contador(?:a|es|as)?",
    r"arquitectura",
    r"arquitect[oa]s?",
    r"odontologia",
    r"odontolog[oa]s?",
    r"dentistas?",
    r"estomatologia",
    r"veterinaria",
    r"veterinari[oa]s?",
    r"obstetricia",
    r"obstetras?",
    r"farmacia",
    r"farmaceutic[oa]s?",
    r"nutricion",
    r"nutricionistas?",
    r"periodismo",
    r"periodistas?",
    r"turismo",
    r"hoteleria",
    r"educacion",
    r"docencia",
    r"docentes?",
    r"profesor(?:a|es|as)?",
    r"maestr[oa]s?",
    r"computacion",
    r"informatica empresarial",
    r"economia",
    r"economistas?",
    r"sociologia",
    r"sociolog[oa]s?",
    r"antropologia",
    r"antropolog[oa]s?",
    r"filosofia",
    r"filosof[oa]s?",
    r"historiador(?:a|es|as)?",
    r"literatura",
    r"linguistica",
    r"traduccion",
    r"traductor(?:a|es|as)?",
    r"geografia",
    r"geograf[oa]s?",
    r"geologia",
    r"geolog[oa]s?",
    r"arqueologia",
    r"arqueolog[oa]s?",
    r"agronomia",
    r"agronom[oa]s?",
    r"zootecnia",
    r"zootecnistas?",
    r"acuicultura",
    r"pesqueria",
    r"agroindustria(?:l|s)?",
    r"mecatronica",
    r"electronica",
    r"electricistas?",
    r"mecanica",
    r"industrial",
    r"mineria",
    r"metalurgia",
    r"petroquimica",
    r"actuaria",
    r"negocios internacionales",
    r"comercio (?:exterior|internacional)",
    r"relaciones internacionales",
    r"ciencias? politicas?",
    r"politolog[oa]s?",
    r"trabajo social",
    r"trabajador(?:a|es|as)? social(?:es)?",
    r"gastronomia",
    r"chefs?",
    r"publicidad",
    r"publicistas?",
    r"diseno de (?:modas|interiores)",
    r"diseno industrial",
    r"artes plasticas",
    r"bellas artes",
    r"musica",
    r"musicos?",
    r"teatro",
    r"actuacion",
    r"danza",
    r"cineastas?",
    r"fotografia",
    r"fotograf[oa]s?",
    r"animacion digital",
    r"tecnologia medica",
    r"fisioterapia",
    r"terapia fisica",
    r"terapeutas?",
    r"radiologia",
    r"biotecnologia",
    r"bioquimica",
    r"microbiologia",
    r"genetica",
    r"optometria",
    r"logistica",
    r"recursos humanos",
    r"secretariado",
    r"teologia",
    r"bibliotecologia",
    r"programador(?:a|es|as)?",
    r"desarrollador(?:a|es|as)?",
    r"ciencia de datos",
    r"ciberseguridad",
    r"automotriz",
    r"topografia",
    r"aviacion",
    r"pilotos?",
    r"marina mercante",
    # Salieron del catálogo en T15b (D132).
    r"administracion",
    r"administrador(?:a|es|as)?",
    r"admin",
    r"diseno grafico",
    r"diseno profesional",
    r"disenador(?:a|es|as)?",
)
# Palabras corrientes que además nombran carreras del catálogo («estado civil», «etapa inicial»).
# Solo cuentan como carrera con mayúscula inicial fuera del inicio de oración (T15b).
NOMBRES_AMBIGUOS = ("civil", "comunicacion", "derecho", "inicial", "primaria")
# Universidades e institutos peruanos más conocidos (y algunos extranjeros), con sus siglas, en
# texto normalizado. «unica» no está porque coincide con «única»: la sigla en mayúsculas la
# rechaza el control de siglas.
INSTITUCIONES = (
    r"universidad (?:de|del|nacional|privada|catolica|peruana)\b",
    r"instituto (?:de|del|superior|tecnologico)\b",
    r"universidad nacional del santa",
    r"uns",
    r"pucp",
    r"catolica",
    r"unmsm",
    r"san marcos",
    r"uni",
    r"unalm",
    r"la molina",
    r"upc",
    r"upch",
    r"cayetano heredia",
    r"ulima",
    r"pacifico",
    r"usil",
    r"san ignacio de loyola",
    r"utp",
    r"ucv",
    r"cesar vallejo",
    r"upao",
    r"antenor orrego",
    r"uladech",
    r"los angeles de chimbote",
    r"unt",
    r"unsa",
    r"san agustin",
    r"unsaac",
    r"usmp",
    r"san martin de porres",
    r"upn",
    r"privada del norte",
    r"ucsur",
    r"udep",
    r"upeu",
    r"ucsm",
    r"cientifica del sur",
    r"unfv",
    r"federico villarreal",
    r"unac",
    r"urp",
    r"ricardo palma",
    r"uap",
    r"alas peruanas",
    r"esan",
    r"senati",
    r"tecsup",
    r"sencico",
    r"cibertec",
    r"idat",
    r"toulouse lautrec",
    r"isil",
    r"zegel",
    r"certus",
    r"harvard",
    r"stanford",
    r"oxford",
    r"cambridge",
    r"mit",
)
# Nombres alternativos de las carreras del catálogo (fragmentos de regex sobre texto
# normalizado, al inicio de palabra). Se rechazan si la carrera no está en los datos de la acción,
# salvo que el mismo texto esté en la plantilla. Las formas sueltas ambiguas van aparte
# (`NOMBRES_AMBIGUOS`).
ALIAS_CARRERAS: dict[str, tuple[str, ...]] = {
    "ing_energia": (r"ingenier(?:ia|o|a)s? (?:en|de) energia",),
    "ing_agroindustrial": (r"ingenier(?:ia|o|a)s? agroindustrial\w*",),
    "ing_civil": (r"ingenier(?:ia|o|a)s? civil\w*",),
    "ing_sistemas": (
        r"ingenier(?:ia|o|a)s? (?:de )?sistemas",
        r"ing\.? de sistemas",
        r"sistemas e informatica",
        r"sistemas\b",
    ),
    "ing_agronoma": (r"ingenier(?:ia|o|a)s? agronom[oa]s?", r"agronom\w*"),
    "ing_mecanica": (r"ingenier(?:ia|o|a)s? mecanic[oa]s?",),
    "enfermeria": (r"enfermer\w*",),
    "biologia_acuicultura": (r"biologia en acuicultura", r"acuicultura\b"),
    "biotecnologia": (r"biotecnolog\w*",),
    "medicina_humana": (r"medicina humana",),
    "edu_inicial": (r"educacion inicial",),
    "edu_primaria": (r"educacion primaria",),
    "edu_sec_lengua_literatura": (r"lengua y literatura",),
    "edu_sec_matematica_fisica": (r"matematica, computacion y fisica",),
    "edu_sec_historia_geografia": (r"historia, geografia",),
    "edu_sec_filosofia_psicologia": (r"filosofia, psicologia",),
    "edu_sec_ingles_frances": (r"ingles y frances",),
    "comunicacion_social": (
        r"comunicacion social",
        r"ciencias de la comunicacion",
        r"comunicador\w*",
    ),
    "derecho_ciencias_politicas": (r"derecho y ciencias politicas",),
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
    "dinero",
    "remuneracion",
    "pago",
    "pagos",
    "ganancia",
    "ganancias",
)

NivelLog = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class MotivoRechazo(StrEnum):
    """Por qué la guardia descarta un texto del redactor (es lo único que se registra)."""

    VACIO = "vacio"
    LARGO = "largo"
    URL = "url"
    INYECCION = "inyeccion"
    PROMESA = "promesa"
    MARCADOR_MAL_FORMADO = "marcador_mal_formado"
    MARCADOR_AJENO = "marcador_ajeno"
    NUMERAL = "numeral"
    ROMANO = "romano"
    PORCENTAJE = "porcentaje"
    DINERO = "dinero"
    CARRERA = "carrera"
    INSTITUCION = "institucion"
    SIGLA = "sigla"
    NOMBRE_PROPIO = "nombre_propio"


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
