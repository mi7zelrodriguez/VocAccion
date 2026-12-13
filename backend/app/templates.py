"""Textos de respaldo (sin Gemini): un texto por acción y fase, nombres visibles y chips.

Funciones puras. El mensaje de resultados solo usa datos de `resultados` (calculados por
Prolog y `presentacion`); nada se inventa aquí. Las preguntas piden solo lo que falta (D77).
`RedactorPlantillas` es el redactor de `GEMINI_MODE=off` y el respaldo del de Gemini.
"""

from collections.abc import Mapping
from typing import Any

from backend.app import atomos
from backend.app.fases import Accion, Fase
from backend.app.puertos import ResultadoRedaccion
from backend.app.settings import IaEstado

# --- Nombres visibles ---

NOMBRE_AREA: dict[str, str] = {
    "matematica": "Matemática",
    "informatica": "Informática",
    "comunicacion": "Comunicación",
    "ciencias_naturales": "Ciencias naturales",
    "gestion": "Gestión y negocios",
    "arte_diseno": "Arte y diseño",
}
NOMBRE_HABILIDAD: dict[str, str] = {
    "analisis_logico": "Análisis lógico",
    "programacion_tecnica": "Programación",
    "comunicacion_oral": "Hablar en público",
    "trabajo_equipo": "Trabajo en equipo",
    "creatividad": "Creatividad",
    "organizacion_liderazgo": "Organizar y liderar",
}
NOMBRE_META: dict[str, str] = {
    "estabilidad_laboral": "Estabilidad laboral",
    "emprender": "Emprender",
    "ayudar_personas": "Ayudar a personas",
    "investigar": "Investigar",
    "innovar_tecnologia": "Innovar en tecnología",
    "buen_ingreso": "Buen ingreso",
}
NOMBRE_FORMACION: dict[str, str] = {"universitaria": "Universitaria", "tecnica": "Técnica"}
NOMBRE_MOVILIDAD: dict[str, str] = {
    "peru": "En el Perú",
    "extranjero": "En el extranjero",
    "indistinto": "Me da igual",
}
NOMBRE_NIVEL: dict[int, str] = {0: "Nada", 1: "Un poco", 2: "Regular", 3: "Bastante", 4: "Mucho"}
NOMBRE_DESCONOCIDO = "sin experiencia"
# Tres ejemplos de actividad por área para pedir una actividad concreta.
EJEMPLOS_AREA: dict[str, str] = {
    "matematica": "álgebra, estadística o resolver ejercicios",
    "informatica": "programar, crear apps o videojuegos",
    "comunicacion": "escribir, exponer o debatir",
    "ciencias_naturales": "biología, química o trabajar en un laboratorio",
    "gestion": "negocios, organizar eventos o finanzas",
    "arte_diseno": "dibujar, diseñar o editar videos",
}
NOMBRE_POR_DIMENSION: dict[str, dict[str, str]] = {
    "meta": NOMBRE_META,
    "formacion": NOMBRE_FORMACION,
    "movilidad": NOMBRE_MOVILIDAD,
}


def etiquetas() -> dict[str, dict[str, str]]:
    """Nombres visibles por átomo, en el orden de `atomos.py` (GET /etiquetas, T05)."""
    grupos = (
        ("areas", atomos.AREAS, NOMBRE_AREA),
        ("habilidades", atomos.HABILIDADES, NOMBRE_HABILIDAD),
        ("metas", atomos.METAS, NOMBRE_META),
        ("formacion", atomos.FORMACIONES, NOMBRE_FORMACION),
        ("movilidad", atomos.MOVILIDADES, NOMBRE_MOVILIDAD),
    )
    etiquetas = {clave: {a: nombres[a] for a in validos} for clave, validos, nombres in grupos}
    return {**etiquetas, "carreras": dict(atomos.CARRERAS)}


# --- Presentación ---

NOTA_INTERES_MAYOR = "Te interesa más de lo que hoy muestras en práctica."
NOTA_HABILIDAD_MAYOR = "Muestras en práctica más de lo que hoy te interesa."
FALTA_TEXTO = {"intereses": "tus intereses", "habilidades": "tus habilidades"}


def aviso_sin_datos(dimension: str, valor: str) -> str:
    """Aviso de una meta o movilidad que ninguna carrera respalda con fuentes (D26, D27)."""
    nombre = NOMBRE_POR_DIMENSION.get(dimension, {}).get(valor, valor).lower()
    return f"No tengo información respaldada sobre «{nombre}», así que no la uso para comparar."


def aviso_sin_nucleo(faltantes: list[str]) -> str:
    """Explica por qué no hay núcleo vocacional y que se puede reiniciar."""
    motivo = " y ".join(FALTA_TEXTO[falta] for falta in faltantes) or "tus respuestas"
    return (
        f"No pude calcular el núcleo vocacional porque no tengo suficiente evidencia sobre "
        f"{motivo}. Puedes reiniciar la conversación para intentarlo de nuevo."
    )


# --- Chips (CONTRATO §6) ---

TEXTO_OMITIR = "Prefiero no decir"
TEXTO_CONFIRMAR = "Eso es todo"
TEXTO_CONTINUAR = "Continuar"
TEXTO_VER_RESULTADOS = "Ver resultados"
TEXTO_SIN_EXPERIENCIA = "Sin experiencia"

Chip = dict[str, str]


def _chip(id_chip: str, texto: str) -> Chip:
    return {"id": id_chip, "texto": texto}


def _chips_de(tipo: str, nombres: dict[str, str], excluir: Any = ()) -> list[Chip]:
    return [_chip(f"{tipo}:{a}", texto) for a, texto in nombres.items() if a not in excluir]


def _chips_nivel() -> list[Chip]:
    return [_chip(f"nivel:{nivel}", texto) for nivel, texto in NOMBRE_NIVEL.items()]


def _chips_intereses(creencias: dict[str, Any], pendiente: Any, control: dict[str, Any]):
    if pendiente and pendiente.get("tipo") == "nivel_interes":
        return _chips_nivel()
    if pendiente:
        return [_chip("omitir", TEXTO_OMITIR)]
    restantes = _chips_de("interes", NOMBRE_AREA, creencias.get("intereses") or {})
    if control.get("confirmacion_pedida"):
        return [_chip("confirmar", TEXTO_CONFIRMAR), *restantes]
    return [*restantes, _chip("omitir", TEXTO_OMITIR)]


def _chips_habilidades(creencias: dict[str, Any], pendiente: Any) -> list[Chip]:
    if pendiente:
        return [*_chips_nivel(), _chip("sin_experiencia", TEXTO_SIN_EXPERIENCIA)]
    dadas = creencias.get("habilidades") or {}
    chips = [*_chips_de("habilidad", NOMBRE_HABILIDAD, dadas), _chip("omitir", TEXTO_OMITIR)]
    if dadas:
        chips.append(_chip("continuar", TEXTO_CONTINUAR))
    return chips


def _chips_contexto(creencias: dict[str, Any]) -> list[Chip]:
    # Con una meta ya registrada la dimensión está cubierta: no se vuelve a ofrecer (D77).
    chips = [] if creencias.get("metas") else _chips_de("meta", NOMBRE_META)
    if creencias.get("formacion") is None:
        chips += _chips_de("formacion", NOMBRE_FORMACION)
    if creencias.get("movilidad") is None:
        chips += _chips_de("movilidad", NOMBRE_MOVILIDAD)
    return [*chips, _chip("continuar", TEXTO_VER_RESULTADOS)]


def chips_disponibles(
    fase: str,
    creencias: dict[str, Any],
    pendiente: dict[str, Any] | None,
    control: dict[str, Any],
) -> list[Chip]:
    """Chips que se ofrecen en este punto; un chip fuera de esta lista no es válido."""
    if fase in (Fase.BIENVENIDA, Fase.INTERESES):
        return _chips_intereses(creencias, pendiente, control)
    if fase == Fase.HABILIDADES:
        return _chips_habilidades(creencias, pendiente)
    if fase == Fase.CONTEXTO:
        return _chips_contexto(creencias)
    return []


# --- Mensajes por acción y fase ---

PREGUNTA_INTERESES = (
    "¿Qué cursos o actividades disfrutas? Por ejemplo: programar, dibujar o resolver ejercicios."
)
INVITACION_HABILIDADES = "Marca tu nivel en cada una: «Nunca lo probé» no cuenta como cero."
PREGUNTA_HABILIDADES = f"¿Qué tareas resuelves bien, solo o en equipo? {INVITACION_HABILIDADES}"
PREGUNTA_META = "¿qué te gustaría lograr?"
PREGUNTA_FORMACION = "¿Formación universitaria o técnica?"
PREGUNTA_MOVILIDAD = "¿Estudiarías en el Perú o fuera?"
AVISO_CONTEXTO = "Esto no cambia el puntaje."
PREGUNTA_CONTEXTO = (
    f"Por último: {PREGUNTA_META} {PREGUNTA_FORMACION} {PREGUNTA_MOVILIDAD} {AVISO_CONTEXTO}"
)
TEXTO_FALLO_PROLOG = (
    "No pude calcular tus resultados ahora. Tus respuestas están guardadas: intenta de nuevo."
)
MAX_CARRERAS_MENSAJE = 3
PORCENTAJE = 100


def _bienvenida() -> str:
    """Dos líneas: qué hace y la primera pregunta (el aviso de datos va en la interfaz)."""
    return (
        f"¡Hola! Te ayudo a explorar {len(atomos.CARRERAS)} carreras según lo que te gusta y lo "
        "que ya haces.\n¿Qué cursos o actividades disfrutas? Escríbelo o elige un área."
    )


def _lista_niveles(valores: dict[str, Any], nombres: dict[str, str]) -> str:
    partes = []
    for atomo, nivel in valores.items():
        texto_nivel = NOMBRE_NIVEL.get(nivel, NOMBRE_DESCONOCIDO).lower()
        partes.append(f"{nombres[atomo]} ({texto_nivel})")
    return ", ".join(partes)


def _preguntar_intereses(creencias: dict[str, Any]) -> str:
    intereses = creencias.get("intereses") or {}
    if not intereses:
        return f"No logré identificar qué te gusta. {PREGUNTA_INTERESES}"
    anotados = _lista_niveles(intereses, NOMBRE_AREA)
    return f"Anoté: {anotados}. ¿Qué más disfrutas?"


def _preguntar_habilidades(creencias: dict[str, Any]) -> str:
    habilidades = creencias.get("habilidades") or {}
    if not habilidades:
        return f"No logré identificar tus habilidades. {PREGUNTA_HABILIDADES}"
    anotadas = _lista_niveles(habilidades, NOMBRE_HABILIDAD)
    return f"Anoté: {anotadas}. {INVITACION_HABILIDADES}"


def _contexto_anotado(creencias: dict[str, Any]) -> list[str]:
    anotado = [NOMBRE_META[meta] for meta in creencias.get("metas") or []]
    if creencias.get("formacion"):
        anotado.append(f"formación {NOMBRE_FORMACION[creencias['formacion']].lower()}")
    if creencias.get("movilidad"):
        anotado.append(NOMBRE_MOVILIDAD[creencias["movilidad"]].lower())
    return anotado


def preguntas_contexto(creencias: dict[str, Any]) -> list[str]:
    """Solo lo que falta del contexto: meta, formación y movilidad (D77)."""
    preguntas = [] if creencias.get("metas") else [PREGUNTA_META]
    if not creencias.get("formacion"):
        preguntas.append(PREGUNTA_FORMACION)
    if not creencias.get("movilidad"):
        preguntas.append(PREGUNTA_MOVILIDAD)
    return preguntas


def _preguntar_contexto(creencias: dict[str, Any]) -> str:
    anotado = _contexto_anotado(creencias)
    inicio = f"Anoté: {', '.join(anotado)}. " if anotado else ""
    faltan = preguntas_contexto(creencias)
    pregunta = " ".join(p[0].upper() + p[1:] for p in faltan) if faltan else "¿Algo más?"
    return f"{inicio}{pregunta} Cuando quieras, toca «{TEXTO_VER_RESULTADOS}»."


def _entrar_contexto(creencias: dict[str, Any]) -> str:
    """Primera pregunta de CONTEXTO: lo ya anotado y solo lo que falta."""
    anotado = _contexto_anotado(creencias)
    if not anotado:
        return PREGUNTA_CONTEXTO
    faltan = " ".join(p[0].upper() + p[1:] for p in preguntas_contexto(creencias))
    return f"Por último, ya anoté: {', '.join(anotado)}. {faltan} {AVISO_CONTEXTO}"


def _entrar_habilidades(creencias: dict[str, Any]) -> str:
    """Primera pregunta de HABILIDADES: si ya dijo alguna, no se vuelve a pedir."""
    habilidades = creencias.get("habilidades") or {}
    if not habilidades:
        return PREGUNTA_HABILIDADES
    anotadas = _lista_niveles(habilidades, NOMBRE_HABILIDAD)
    return f"Ya anoté: {anotadas}. {INVITACION_HABILIDADES}"


def _aclaracion(pendiente: dict[str, Any]) -> str:
    objetivo = pendiente.get("objetivo", "")
    if pendiente.get("tipo") == "actividad_interes":
        return (
            f"Mencionaste {NOMBRE_AREA[objetivo]}. ¿Qué te gusta de esa área? "
            f"Por ejemplo: {EJEMPLOS_AREA[objetivo]}."
        )
    if pendiente.get("tipo") == "nivel_interes":
        return f"¿Cuánto te gusta {NOMBRE_AREA[objetivo]}? Elige un nivel."
    return (
        f"¿Qué tan bien te va en {NOMBRE_HABILIDAD[objetivo].lower()}? Elige un nivel o "
        "indica que no tienes experiencia."
    )


def _confirmacion(creencias: dict[str, Any]) -> str:
    anotados = _lista_niveles(creencias.get("intereses") or {}, NOMBRE_AREA)
    return (
        f"Anoté: {anotados}. ¿Algo más? Si no, toca «{TEXTO_CONFIRMAR}»: lo no mencionado "
        "contará como que no te interesa."
    )


def _resultados(resultados: dict[str, Any] | None) -> str:
    if resultados is None:
        return TEXTO_FALLO_PROLOG
    nucleo = resultados.get("nucleo") or []
    if not nucleo:
        texto = "No pude calcular tu núcleo vocacional; los avisos explican por qué."
    else:
        primeras = nucleo[:MAX_CARRERAS_MENSAJE]
        lista = "; ".join(
            f"{item['nombre']} ({round(item['base'] * PORCENTAJE)} de {PORCENTAJE})"
            for item in primeras
        )
        inicio = "Tu carrera más cercana" if len(primeras) == 1 else "Tus carreras más cercanas"
        texto = f"{inicio}: {lista}."
        empatadas = [item["nombre"] for item in primeras if "empate" in item["etiquetas"]]
        if empatadas:
            texto += f" Hay un empate entre {' y '.join(empatadas)}."
    return f"{texto} El contexto va aparte y no cambia el puntaje."


def _siguiente_fase(fase: str, creencias: dict[str, Any]) -> str:
    if fase == Fase.HABILIDADES:
        return f"Listo, ya tengo tus intereses. {_entrar_habilidades(creencias)}"
    if fase == Fase.CONTEXTO:
        return f"Bien, ya tengo tus habilidades. {_entrar_contexto(creencias)}"
    return PREGUNTA_INTERESES


def _evidencia_insuficiente(fase: str, creencias: dict[str, Any]) -> str:
    """Avisa de la falta de intereses y pregunta por la fase a la que se llegó."""
    pregunta = (
        _entrar_contexto(creencias) if fase == Fase.CONTEXTO else _entrar_habilidades(creencias)
    )
    return (
        "Me falta información de tus intereses y quizá no pueda calcular el núcleo. "
        f"Sigamos. {pregunta}"
    )


def _preguntar_fase(fase: str, creencias: dict[str, Any]) -> str:
    if fase == Fase.BIENVENIDA:
        return _bienvenida()
    if fase == Fase.INTERESES:
        return _preguntar_intereses(creencias)
    if fase == Fase.HABILIDADES:
        return _preguntar_habilidades(creencias)
    return _preguntar_contexto(creencias)


def mensaje(
    accion: str,
    fase: str,
    creencias: dict[str, Any],
    pendiente: dict[str, Any] | None,
    resultados: dict[str, Any] | None,
) -> str:
    """Texto de respaldo de la acción decidida en la fase actual."""
    if accion == Accion.MOSTRAR_RESULTADOS:
        return _resultados(resultados)
    if accion == Accion.PREGUNTAR_ACLARACION and pendiente:
        return _aclaracion(pendiente)
    if accion == Accion.PEDIR_CONFIRMACION_INTERESES:
        return _confirmacion(creencias)
    if accion == Accion.SIGUIENTE_FASE:
        return _siguiente_fase(fase, creencias)
    if accion == Accion.AVISAR_EVIDENCIA_INSUFICIENTE:
        return _evidencia_insuficiente(fase, creencias)
    return _preguntar_fase(fase, creencias)


class RedactorPlantillas:
    """Implementa `Redactor` sin red (`GEMINI_MODE=off`): devuelve la plantilla tal cual."""

    async def redactar(
        self, accion: str, plantilla: str, datos: Mapping[str, Any]
    ) -> ResultadoRedaccion:
        """La plantilla de la acción, sin cambios."""
        return ResultadoRedaccion(plantilla, IaEstado.OFF)
