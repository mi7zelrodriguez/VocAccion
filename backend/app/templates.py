"""Textos de respaldo (sin Gemini): un texto por acción y fase, nombres visibles y chips.

Funciones puras. El mensaje de resultados solo usa datos de `resultados` (calculados por
Prolog y `presentacion`); nada se inventa aquí.
"""

from typing import Any

from backend.app import atomos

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

# --- Presentación ---

NOTA_INTERES_MAYOR = "Te interesa más de lo que hoy muestras en práctica."
NOTA_HABILIDAD_MAYOR = "Muestras en práctica más de lo que hoy te interesa."
AVISO_EXPLORATORIO = (
    "Recuerda: esta es una herramienta exploratoria y no reemplaza la orientación de un "
    "profesional."
)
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
    chips = _chips_de("meta", NOMBRE_META, creencias.get("metas") or [])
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
    if fase in ("BIENVENIDA", "INTERESES"):
        return _chips_intereses(creencias, pendiente, control)
    if fase == "HABILIDADES":
        return _chips_habilidades(creencias, pendiente)
    if fase == "CONTEXTO":
        return _chips_contexto(creencias)
    return []


# --- Mensajes por acción y fase ---

PREGUNTA_INTERESES = (
    "¿Qué cursos o actividades disfrutas? Por ejemplo: programar, dibujar, resolver "
    "ejercicios de álgebra u organizar eventos. También puedes elegir un área abajo."
)
PREGUNTA_HABILIDADES = (
    "Ahora cuéntame tus habilidades: ¿qué tareas resuelves bien, solo o en equipo? Por "
    "ejemplo: resolver problemas de lógica, exponer, programar o liderar un grupo. Si no "
    "tienes experiencia en algo, dímelo y no lo contaré como cero."
)
PREGUNTA_CONTEXTO = (
    "Por último, tus metas y contexto: ¿qué te gustaría lograr (por ejemplo emprender, "
    "ayudar a personas o investigar)? ¿Prefieres formación universitaria o técnica? "
    "¿Estudiarías en el Perú o en el extranjero? Esto no cambia el puntaje: se muestra aparte."
)
TEXTO_FALLO_PROLOG = (
    "No pude calcular tus resultados en este momento. "
    "Tus respuestas están guardadas: intenta de nuevo enviando otro mensaje."
)
MAX_CARRERAS_MENSAJE = 3
PORCENTAJE = 100


def _bienvenida() -> str:
    carreras = ", ".join(atomos.CARRERAS.values())
    return (
        "¡Hola! Soy VocAcción, una herramienta exploratoria de orientación vocacional: te "
        "ayuda a pensar tus opciones, pero no reemplaza a un orientador. Comparo tus "
        f"intereses y habilidades con {len(atomos.CARRERAS)} carreras: {carreras}. "
        "Por favor, no escribas datos personales (nombre, DNI, teléfono ni correo). "
        f"Para empezar: {PREGUNTA_INTERESES}"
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
    return f"Anoté: {anotados}. ¿Qué otra cosa disfrutas? {PREGUNTA_INTERESES}"


def _preguntar_habilidades(creencias: dict[str, Any]) -> str:
    habilidades = creencias.get("habilidades") or {}
    if not habilidades:
        return f"No logré identificar tus habilidades. {PREGUNTA_HABILIDADES}"
    anotadas = _lista_niveles(habilidades, NOMBRE_HABILIDAD)
    return f"Anoté: {anotadas}. ¿Qué más se te da bien? Cuando quieras, toca «{TEXTO_CONTINUAR}»."


def _preguntar_contexto(creencias: dict[str, Any]) -> str:
    anotado = [NOMBRE_META[meta] for meta in creencias.get("metas") or []]
    if creencias.get("formacion"):
        anotado.append(f"formación {NOMBRE_FORMACION[creencias['formacion']].lower()}")
    if creencias.get("movilidad"):
        anotado.append(NOMBRE_MOVILIDAD[creencias["movilidad"]].lower())
    inicio = f"Anoté: {', '.join(anotado)}. " if anotado else ""
    return f"{inicio}¿Algo más? Cuando quieras, toca «{TEXTO_VER_RESULTADOS}»."


def _aclaracion(pendiente: dict[str, Any]) -> str:
    objetivo = pendiente.get("objetivo", "")
    if pendiente.get("tipo") == "actividad_interes":
        return (
            f"Mencionaste {NOMBRE_AREA[objetivo]}. ¿Qué te gusta de esa área en concreto? "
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
        f"Hasta ahora anoté: {anotados}. ¿Hay algo más que te guste? Si no, toca "
        f"«{TEXTO_CONFIRMAR}» y lo que no mencionaste contará como que no te interesa."
    )


def _resultados(resultados: dict[str, Any] | None) -> str:
    if resultados is None:
        return TEXTO_FALLO_PROLOG
    nucleo = resultados.get("nucleo") or []
    if not nucleo:
        texto = "No pude calcular tu núcleo vocacional; revisa los avisos para ver por qué."
    else:
        primeras = nucleo[:MAX_CARRERAS_MENSAJE]
        lista = "; ".join(
            f"{item['nombre']} ({round(item['base'] * PORCENTAJE)} %)" for item in primeras
        )
        texto = f"Según el núcleo vocacional, las carreras más cercanas a tu perfil son: {lista}."
        empatadas = [item["nombre"] for item in primeras if "empate" in item["etiquetas"]]
        if empatadas:
            texto += f" Hay un empate técnico entre {' y '.join(empatadas)}."
    if resultados.get("avisos"):
        texto += f" Revisa también los avisos ({len(resultados['avisos'])})."
    texto += " La lectura de metas y contexto va aparte y no cambia el puntaje."
    return f"{texto} {AVISO_EXPLORATORIO}"


def _siguiente_fase(fase: str) -> str:
    if fase == "HABILIDADES":
        return f"¡Gracias! Ya tengo tus intereses. {PREGUNTA_HABILIDADES}"
    if fase == "CONTEXTO":
        return f"¡Bien! Ya tengo tus habilidades. {PREGUNTA_CONTEXTO}"
    return PREGUNTA_INTERESES


def _preguntar_fase(fase: str, creencias: dict[str, Any]) -> str:
    if fase == "BIENVENIDA":
        return _bienvenida()
    if fase == "INTERESES":
        return _preguntar_intereses(creencias)
    if fase == "HABILIDADES":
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
    if accion == "MOSTRAR_RESULTADOS":
        return _resultados(resultados)
    if accion == "PREGUNTAR_ACLARACION" and pendiente:
        return _aclaracion(pendiente)
    if accion == "PEDIR_CONFIRMACION_INTERESES":
        return _confirmacion(creencias)
    if accion == "SIGUIENTE_FASE":
        return _siguiente_fase(fase)
    if accion == "AVISAR_EVIDENCIA_INSUFICIENTE":
        return (
            "No tengo suficiente información sobre tus intereses, así que quizá no pueda "
            f"calcular el núcleo vocacional. Sigamos. {PREGUNTA_HABILIDADES}"
        )
    return _preguntar_fase(fase, creencias)
