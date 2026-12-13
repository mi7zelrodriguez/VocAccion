"""Extractor de respaldo por palabras clave (`GEMINI_MODE=off` y respaldo de Gemini).

Determinista y sin red. Devuelve la forma combinada de CONTRATO §5 (intereses, habilidades
y contexto a la vez, T06) y nunca lanza. Reglas por porción (T04, ronda 2):
- Normaliza a minúsculas sin tildes y compara palabras completas; en cada posición gana la
  frase más larga.
- Cláusulas: se separan por `. , ; : ! ?` y por "pero" y "aunque"; nada cruza una cláusula.
- Segmentos: dentro de una cláusula, se separan por "y", "e" y "ni".
  - Un segmento con marcador propio lo usa: cada mención toma el marcador anterior más
    cercano del segmento y, si no hay, el siguiente. Un intensificador pegado al marcador
    se une a él ("me gusta mucho" = 4).
  - Un segmento sin marcador lo hereda del vecino de la misma cláusula: del anterior si allí
    el marcador iba antes de la mención ("me gusta programar y dibujar"); del siguiente si
    iba después ("programar y dibujar me encantan"). Si no, la mención va sin `nivel`.
- Negación ("no", "ni", "tampoco", "nunca"): niega el siguiente marcador del segmento; si
  no hay, la siguiente mención; si no hay nada a su derecha (pospuesta: "la matemática
  no"), la mención anterior del segmento. Un segmento introducido por "ni" va negado
  (antepuesta, se propaga: "no me gusta ni dibujar ni pintar"). Un segmento con negación
  propia nunca hereda el marcador de un vecino, y la pospuesta no sale de su segmento.
  Nunca da 2 o más: en intereses 0, o 1 si niega "mucho"/"tanto"; en habilidades 1, y sin
  experiencia se mantiene. No niegan "no solo" ni "no me cuesta" (= 3).
- "no sé <actividad>": en intereses no se registra; en habilidades es `sin_experiencia`.
- `actividad_concreta` solo si el área coincidió por una actividad (no por su nombre).
- Omisión explícita solo si es el mensaje entero ("no sé", "paso", "prefiero no decir") y
  no se detectó nada en ninguna porción.
- `nivel_expresado` devuelve solo niveles libres (de ninguna mención) para resolver una
  aclaración sin contagio entre menciones.
"""

import logging
import re
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from backend.app.puertos import ResultadoExtraccion
from backend.app.settings import PATRON_INYECCION, IaEstado

logger = logging.getLogger(__name__)

SIN_EXPERIENCIA = "sin_experiencia"
NO_INDICA = "no_indica"
# Una frase es una tupla de palabras normalizadas.
Frase = tuple[str, ...]


def _frases(*textos: str) -> list[Frase]:
    return [tuple(texto.split()) for texto in textos]


def _tabla(grupos: dict[Any, tuple[str, ...]]) -> dict[Frase, Any]:
    """Invierte {valor: (frases…)} en {frase: valor}."""
    return {frase: valor for valor, textos in grupos.items() for frase in _frases(*textos)}


# --- Marcadores de intensidad ---

# Valor de una mención que no se registra ("no sé programar" en intereses).
DESCARTAR = "descartar"
MARCADORES_INTERES = _tabla(
    {
        4: ("encanta", "encantan", "apasiona", "apasionan", "amo", "mucho", "tanto"),
        3: ("gusta", "gustan", "disfruto", "interesa", "interesan"),
        2: ("mas o menos", "regular"),
        1: ("un poco", "poco"),
        0: ("odio", "detesto", "nada"),
        DESCARTAR: ("no se",),
    }
)
# Se unen al marcador inmediatamente anterior ("me gusta mucho", "no me gusta nada").
INTENSIFICADORES_INTERES = frozenset(
    _frases("mucho", "tanto", "mas o menos", "regular", "un poco", "poco", "nada")
)
# Negados dan 1 y no 0 ("no me gusta mucho").
INTENSIFICADORES_FUERTES = frozenset(_frases("mucho", "tanto"))
MARCADORES_HABILIDAD = _tabla(
    {
        4: ("muy bien", "muy bueno", "muy buena", "excelente"),
        3: ("bien", "bueno", "buena", "facil", "no me cuesta"),
        2: ("mas o menos", "regular"),
        1: ("me cuesta", "poco"),
        SIN_EXPERIENCIA: ("nunca", "sin experiencia", "no he", "no se"),
    }
)
# Palabras que niegan el marcador (o la mención) que acompañan.
NEGADORES = frozenset({"no", "ni", "tampoco", "nunca"})
# "no solo …" no niega.
NO_NIEGA_SI_SIGUE = frozenset({"solo"})
# "no se" es "no sé" salvo como pronombre ("no se me da bien").
CLITICOS = frozenset({"me", "te", "le", "nos", "les"})
FRASE_NO_SE: Frase = ("no", "se")
# Separadores de segmento dentro de una cláusula; "ni" además niega lo que introduce.
SEPARADORES_SEGMENTO = frozenset({"y", "e", "ni"})
SEPARADOR_NEGADOR = "ni"
NIVEL_NEGACION = 0
NIVEL_NEGACION_FUERTE = 1
NIVEL_HABILIDAD_NEGADA = 1


def _negar_interes(valor: Any, fuerte: bool) -> Any:
    """Una negación nunca da 2 o más: 1 si niega un intensificador fuerte, si no 0."""
    if valor == DESCARTAR:
        return DESCARTAR
    return NIVEL_NEGACION_FUERTE if fuerte else NIVEL_NEGACION


def _negar_habilidad(valor: Any, fuerte: bool) -> Any:
    """Negar una habilidad da 1 ("no soy muy bueno"); sin experiencia se mantiene."""
    return SIN_EXPERIENCIA if valor == SIN_EXPERIENCIA else NIVEL_HABILIDAD_NEGADA


# --- Palabras clave: frase → (átomo, es_actividad) ---


def _menciones(nombres: dict[str, tuple[str, ...]], actividades: dict[str, tuple[str, ...]]):
    tabla = {frase: (atomo, False) for frase, atomo in _tabla(nombres).items()}
    tabla.update({frase: (atomo, True) for frase, atomo in _tabla(actividades).items()})
    return tabla


CLAVES_INTERES: dict[Frase, tuple[str, bool]] = _menciones(
    {
        "matematica": ("matematica", "matematicas"),
        "informatica": ("informatica", "computacion", "ciencias de la computacion"),
        "comunicacion": ("comunicacion", "ciencias de la comunicacion"),
        "ciencias_naturales": ("ciencias naturales", "ciencias"),
        "gestion": ("gestion", "administracion"),
        "arte_diseno": ("arte", "diseno"),
    },
    {
        # T11: «numeros» y «compu» (coloquiales), con su test en test_prueba_humana.
        "matematica": ("algebra", "calculo", "geometria", "estadistica", "ejercicios", "numeros"),
        "informatica": (
            "programar",
            "programacion",
            "tecnologia",
            "tecnologias",
            "tecnologica",
            "tecnologico",
            "codigo",
            "videojuegos",
            "apps",
            "paginas web",
            "computadora",
            "computadoras",
            "compu",
        ),
        "comunicacion": (
            "escribir",
            "redactar",
            "exponer",
            "debatir",
            "periodismo",
            "redes sociales",
        ),
        "ciencias_naturales": (
            "biologia",
            "anatomia",
            "quimica",
            "laboratorio",
            "salud",
            "animales",
            "plantas",
        ),
        "gestion": ("negocios", "organizar eventos", "vender", "finanzas"),
        "arte_diseno": (
            "dibujar",
            "dibujo",
            "pintar",
            "ilustrar",
            "disenar",
            "editar fotos",
            "editar videos",
        ),
    },
)
CLAVES_HABILIDAD: dict[Frase, str] = _tabla(
    {
        # T11: gerundios («soy bueno organizando»), uno por test en test_prueba_humana.
        "analisis_logico": ("logica", "analizar", "analizando", "resolver problemas"),
        "programacion_tecnica": ("programar", "programo", "programando", "programacion", "codigo"),
        "comunicacion_oral": (
            "exponer",
            "exponiendo",
            "exposiciones",
            "hablar en publico",
            "hablando en publico",
            "explicar",
            "explicando",
        ),
        "trabajo_equipo": ("equipo", "en grupo", "colaborar"),
        "creatividad": ("creativo", "creativa", "creatividad", "ideas", "crear"),
        "organizacion_liderazgo": (
            "liderar",
            "lidero",
            "liderazgo",
            "liderando",
            "organizar",
            "organizo",
            "organizando",
            "dirigir",
            "dirigiendo",
        ),
    }
)
CLAVES_META: dict[Frase, str] = _tabla(
    {
        "estabilidad_laboral": ("trabajo estable", "estabilidad"),
        "emprender": (
            "emprender",
            "negocio propio",
            "mi propio negocio",
            "mi empresa",
            "independiente",
            "por mi cuenta",
            "mi propio jefe",
        ),
        "ayudar_personas": ("ayudar",),
        "investigar": ("investigar", "investigacion"),
        "innovar_tecnologia": ("innovar", "crear tecnologia"),
        "buen_ingreso": ("ganar bien", "buen sueldo", "dinero"),
    }
)
CLAVES_FORMACION: dict[Frase, str] = _tabla(
    {"universitaria": ("universidad", "universitaria"), "tecnica": ("tecnica", "instituto")}
)
CLAVES_MOVILIDAD: dict[Frase, str] = _tabla(
    {
        "peru": ("peru", "aqui", "chimbote"),
        "extranjero": ("extranjero", "otro pais", "fuera del pais"),
        "indistinto": ("indistinto", "me da igual", "cualquiera"),
    }
)
# Omisión explícita: solo si es el mensaje entero (R4).
OMISIONES = frozenset(_frases("no se", "prefiero no", "prefiero no decir", "paso", "ni idea"))
FRASES_DE_CIERRE = frozenset(_frases("no", "eso es todo", "nada mas", "listo"))

SEPARADORES_CLAUSULA = re.compile(r"[.,;:!?¡¿\n]|\bpero\b|\baunque\b")
PALABRA = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class Coincidencia:
    """Frase encontrada en un segmento: posición en palabras, frase y valor asociado."""

    inicio: int
    fin: int
    frase: Frase
    valor: Any


@dataclass
class _Grupo:
    """Marcador de intensidad, unido a su intensificador inmediato si lo hay."""

    inicio: int
    fin: int
    valor: Any
    fuerte: bool
    es_intensificador: bool
    negado: bool = False
    usado: bool = False


@dataclass
class _Mencion:
    coincidencia: Coincidencia
    negada: bool = False
    nivel: Any = None


@dataclass(frozen=True)
class Reglas:
    """Tablas y negación de una fase."""

    claves: dict[Frase, Any]
    marcadores: dict[Frase, Any]
    intensificadores: frozenset[Frase]
    negar: Callable[[Any, bool], Any]
    negacion_sola: Any  # valor libre de una negación sin marcador ni mención


@dataclass
class Analisis:
    """Menciones con su nivel (None = sin marcador) y niveles libres (de ninguna mención)."""

    menciones: list[tuple[Coincidencia, Any]] = field(default_factory=list)
    libres: list[Any] = field(default_factory=list)


# --- Normalización y búsqueda ---


def normalizar(texto: str) -> str:
    """Minúsculas y sin tildes (la ñ queda como n)."""
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def _palabras(texto: str) -> list[str]:
    return PALABRA.findall(normalizar(texto))


def _clausulas(texto: str) -> list[list[str]]:
    partes = SEPARADORES_CLAUSULA.split(normalizar(texto))
    return [palabras for parte in partes if (palabras := PALABRA.findall(parte))]


def _segmentos(clausula: list[str]) -> list[tuple[list[str], bool]]:
    """Parte por "y", "e", "ni"; el booleano indica si el segmento lo introduce "ni"."""
    segmentos: list[tuple[list[str], bool]] = []
    actual: list[str] = []
    por_ni = False
    for palabra in clausula:
        if palabra in SEPARADORES_SEGMENTO:
            if actual or por_ni:
                segmentos.append((actual, por_ni))
            actual, por_ni = [], palabra == SEPARADOR_NEGADOR
        else:
            actual.append(palabra)
    segmentos.append((actual, por_ni))
    return [segmento for segmento in segmentos if segmento[0]]


def _buscar(palabras: list[str], tabla: dict[Frase, Any]) -> list[Coincidencia]:
    """Recorre de izquierda a derecha; en cada posición toma la frase más larga."""
    largos = sorted({len(frase) for frase in tabla}, reverse=True)
    encontradas: list[Coincidencia] = []
    posicion = 0
    while posicion < len(palabras):
        for largo in largos:
            frase = tuple(palabras[posicion : posicion + largo])
            siguiente = palabras[posicion + largo] if posicion + largo < len(palabras) else ""
            pronombre = frase == FRASE_NO_SE and siguiente in CLITICOS
            if len(frase) == largo and frase in tabla and not pronombre:
                encontradas.append(Coincidencia(posicion, posicion + largo, frase, tabla[frase]))
                posicion += largo
                break
        else:
            posicion += 1
    return encontradas


# --- Análisis de un segmento ---


def _grupos(marcas: list[Coincidencia], reglas: Reglas) -> list[_Grupo]:
    grupos: list[_Grupo] = []
    for marca in marcas:
        es_intensificador = marca.frase in reglas.intensificadores
        previo = grupos[-1] if grupos else None
        fuerte = marca.frase in INTENSIFICADORES_FUERTES
        if previo and es_intensificador and not previo.es_intensificador:
            if previo.fin == marca.inicio:
                previo.fin, previo.valor, previo.fuerte = marca.fin, marca.valor, fuerte
                continue
        grupos.append(_Grupo(marca.inicio, marca.fin, marca.valor, fuerte, es_intensificador))
    return grupos


def _negadores(palabras: list[str], marcas: list[Coincidencia], por_ni: bool) -> list[int]:
    cubiertas = {i for marca in marcas for i in range(marca.inicio, marca.fin)}
    posiciones = [-1] if por_ni else []
    for i, palabra in enumerate(palabras):
        siguiente = palabras[i + 1] if i + 1 < len(palabras) else ""
        if palabra in NEGADORES and i not in cubiertas and siguiente not in NO_NIEGA_SI_SIGUE:
            posiciones.append(i)
    return posiciones


def _aplicar_negaciones(
    posiciones: list[int], grupos: list[_Grupo], menciones: list[_Mencion]
) -> int:
    """Cada negación niega el siguiente marcador libre; si no hay, la siguiente mención; y si
    no hay nada a su derecha (negación pospuesta, "la matemática no"), la mención anterior.

    Devuelve cuántas negaciones quedaron sin marcador ni mención.
    """
    sueltas = 0
    for posicion in posiciones:
        grupo = next((g for g in grupos if g.inicio > posicion and not g.negado), None)
        if grupo:
            grupo.negado = True
            continue
        mencion = next(
            (m for m in menciones if m.coincidencia.inicio > posicion and not m.negada), None
        )
        if mencion is None:
            anteriores = [m for m in menciones if m.coincidencia.inicio < posicion and not m.negada]
            mencion = anteriores[-1] if anteriores else None
        if mencion:
            mencion.negada = True
        else:
            sueltas += 1
    return sueltas


def _efectivo(grupo: _Grupo, reglas: Reglas) -> Any:
    return reglas.negar(grupo.valor, grupo.fuerte) if grupo.negado else grupo.valor


def _mas_cercano(mencion: _Mencion, grupos: list[_Grupo]) -> _Grupo | None:
    """Marcador anterior más cercano del segmento; si no hay, el siguiente."""
    anteriores = [g for g in grupos if g.fin <= mencion.coincidencia.inicio]
    if anteriores:
        return anteriores[-1]
    siguientes = [g for g in grupos if g.inicio >= mencion.coincidencia.fin]
    return siguientes[0] if siguientes else None


def _asignar(mencion: _Mencion, grupo: _Grupo | None, reglas: Reglas) -> None:
    nivel = None
    fuerte = False
    if grupo is not None:
        grupo.usado = True
        nivel, fuerte = _efectivo(grupo, reglas), grupo.fuerte
    mencion.nivel = reglas.negar(nivel, fuerte) if mencion.negada else nivel


@dataclass
class _Segmento:
    grupos: list[_Grupo]
    menciones: list[_Mencion]
    # Negación escrita en el propio segmento (no la que introduce "ni"): no hereda marcadores.
    negacion_propia: bool = False

    def orientacion_hacia_atras(self) -> bool:
        """El marcador va después de la primera mención ("programar me encanta")."""
        return bool(self.grupos and self.menciones) and (
            self.grupos[0].inicio > self.menciones[0].coincidencia.inicio
        )

    def hereda_hacia_adelante(self) -> _Grupo | None:
        """Último marcador, si va antes de sus menciones (o no hay menciones)."""
        if not self.grupos:
            return None
        if not self.menciones or self.grupos[-1].inicio < self.menciones[-1].coincidencia.inicio:
            return self.grupos[-1]
        return None


def _analizar_clausula(clausula: list[str], reglas: Reglas, analisis: Analisis) -> None:
    segmentos: list[_Segmento] = []
    for palabras, por_ni in _segmentos(clausula):
        marcas = _buscar(palabras, reglas.marcadores)
        grupos = _grupos(marcas, reglas)
        menciones = [_Mencion(c) for c in _buscar(palabras, reglas.claves)]
        negadores = _negadores(palabras, marcas, por_ni)
        sueltas = _aplicar_negaciones(negadores, grupos, menciones)
        # Una negación suelta solo es respuesta si el segmento no dice nada más ("no").
        solo_negacion = all(palabra in NEGADORES for palabra in palabras)
        if reglas.negacion_sola is not None and solo_negacion and not grupos and not menciones:
            analisis.libres += [reglas.negacion_sola] * sueltas
        propia = any(posicion >= 0 for posicion in negadores)
        segmentos.append(_Segmento(grupos, menciones, propia))
    herencia: _Grupo | None = None
    for indice, segmento in enumerate(segmentos):
        if segmento.grupos:
            for mencion in segmento.menciones:
                _asignar(mencion, _mas_cercano(mencion, segmento.grupos), reglas)
            herencia = segmento.hereda_hacia_adelante()
            continue
        fuente = None
        if not segmento.negacion_propia:
            fuente = herencia or _siguiente_hacia_atras(segmentos[indice + 1 :])
        for mencion in segmento.menciones:
            _asignar(mencion, fuente, reglas)
    for segmento in segmentos:
        analisis.menciones += [(m.coincidencia, m.nivel) for m in segmento.menciones]
        analisis.libres += [
            _efectivo(g, reglas) for g in segmento.grupos if not g.usado and g.valor != DESCARTAR
        ]


def _siguiente_hacia_atras(siguientes: list["_Segmento"]) -> _Grupo | None:
    """Primer segmento posterior con marcador, si su marcador mira hacia atrás."""
    for segmento in siguientes:
        if segmento.grupos:
            return segmento.grupos[0] if segmento.orientacion_hacia_atras() else None
    return None


def analizar(texto: str, reglas: Reglas) -> Analisis:
    """Menciones con nivel y niveles libres, cláusula por cláusula y segmento por segmento."""
    analisis = Analisis()
    for clausula in _clausulas(texto):
        _analizar_clausula(clausula, reglas, analisis)
    return analisis


REGLAS_INTERES = Reglas(
    claves=CLAVES_INTERES,
    marcadores=MARCADORES_INTERES,
    intensificadores=INTENSIFICADORES_INTERES,
    negar=_negar_interes,
    negacion_sola=NIVEL_NEGACION,
)
REGLAS_HABILIDAD = Reglas(
    claves=CLAVES_HABILIDAD,
    marcadores=MARCADORES_HABILIDAD,
    intensificadores=frozenset(),
    negar=_negar_habilidad,
    negacion_sola=None,
)


def _hay_omision(texto: str) -> bool:
    """La omisión explícita es el mensaje entero ("no sé", "paso", "prefiero no decir")."""
    return tuple(_palabras(texto)) in OMISIONES


# --- Extracción por fase ---


def _extraer_intereses(texto: str) -> list[dict[str, Any]]:
    detectados: dict[str, dict[str, Any]] = {}
    for mencion, nivel in analizar(texto, REGLAS_INTERES).menciones:
        if nivel == DESCARTAR:
            continue
        area, es_actividad = mencion.valor
        item = detectados.setdefault(
            area, {"area": area, "nivel": None, "actividad_concreta": None}
        )
        if nivel is not None:
            item["nivel"] = nivel
        if es_actividad and item["actividad_concreta"] is None:
            item["actividad_concreta"] = " ".join(mencion.frase)
    return list(detectados.values())


def _extraer_habilidades(texto: str) -> list[dict[str, Any]]:
    detectadas: dict[str, dict[str, Any]] = {}
    for mencion, nivel in analizar(texto, REGLAS_HABILIDAD).menciones:
        habilidad = mencion.valor
        item = detectadas.setdefault(
            habilidad,
            {
                "habilidad": habilidad,
                "nivel": None,
                "sin_experiencia": False,
                "evidencia": " ".join(mencion.frase),
            },
        )
        if nivel == SIN_EXPERIENCIA:
            item["nivel"], item["sin_experiencia"] = None, True
        elif nivel is not None:
            item["nivel"], item["sin_experiencia"] = nivel, False
    return list(detectadas.values())


def _primero(texto: str, tabla: dict[Frase, str]) -> str:
    for palabras in _clausulas(texto):
        if encontradas := _buscar(palabras, tabla):
            return encontradas[0].valor
    return NO_INDICA


def _extraer_contexto(texto: str) -> dict[str, Any]:
    metas: list[str] = []
    for palabras in _clausulas(texto):
        for coincidencia in _buscar(palabras, CLAVES_META):
            if coincidencia.valor not in metas:
                metas.append(coincidencia.valor)
    return {
        "metas": metas,
        "formacion": _primero(texto, CLAVES_FORMACION),
        "movilidad": _primero(texto, CLAVES_MOVILIDAD),
    }


def _hay_contexto(contexto: dict[str, Any]) -> bool:
    return bool(contexto["metas"]) or NO_INDICA not in (
        contexto["formacion"],
        contexto["movilidad"],
    )


def extraer_todo(texto: str) -> dict[str, Any]:
    """Extracción combinada (CONTRATO §5): las tres porciones del mismo mensaje."""
    intereses = _extraer_intereses(texto)
    habilidades = _extraer_habilidades(texto)
    contexto = _extraer_contexto(texto)
    if re.search(PATRON_INYECCION, texto.lower()):
        # T06 R6: un mensaje que imita instrucciones no registra metas, formación ni movilidad.
        contexto = {"metas": [], "formacion": NO_INDICA, "movilidad": NO_INDICA}
    hay_dato = bool(intereses) or bool(habilidades) or _hay_contexto(contexto)
    return {
        "intereses": intereses,
        "habilidades": habilidades,
        "contexto": contexto,
        "ambiguedades": [],
        "omitido_explicitamente": not hay_dato and _hay_omision(texto),
    }


class ExtractorPalabrasClave:
    """Implementa `Extractor` (puertos.py) sin red; nunca lanza al llamador."""

    async def extraer(
        self, fase: str, texto: str, pendiente: Mapping[str, Any] | None = None
    ) -> ResultadoExtraccion:
        """Extracción combinada de las tres porciones; ante cualquier fallo, la vacía.

        `fase` y `pendiente` no cambian el resultado: los usan los especialistas al percibir.
        """
        return ResultadoExtraccion(extraer_respaldo(texto, fase), IaEstado.OFF)


def extraer_respaldo(texto: str, fase: str = "") -> dict[str, Any]:
    """`extraer_todo` que nunca lanza (también lo usa el respaldo de Gemini)."""
    try:
        return extraer_todo(texto)
    except Exception as error:  # noqa: BLE001 — el respaldo nunca debe romper el turno
        logger.warning("extractor_respaldo_fallo fase=%s error=%s", fase, type(error).__name__)
        return extraer_todo("")


# --- Ayudas para aclaraciones y confirmación ---


def es_frase_de_cierre(texto: str) -> bool:
    """El mensaje entero es una frase de cierre ("no", "eso es todo", "nada más", "listo")."""
    return tuple(_palabras(texto)) in FRASES_DE_CIERRE


def nivel_expresado(fase: str, texto: str) -> int | str | None:
    """Primer nivel libre del texto: un marcador que no acompaña a ninguna mención (R2).

    En intereses, una negación sola ("no") vale 0. "odio la biología" no da nivel libre.
    """
    reglas = REGLAS_INTERES if fase == "INTERESES" else REGLAS_HABILIDAD
    libres = analizar(texto, reglas).libres
    return libres[0] if libres else None
