"""Lista blanca (CONTRATO §1, §5): todo dato pasa por aquí antes de ser una creencia.

Se aplica a TODA salida de un extractor y a todo chip. Descarta lo desconocido, acota los
niveles a 0..4 y sanitiza el texto libre (que nunca entra a Prolog).
"""

import math
import re
import unicodedata
from typing import Any

from backend.app import atomos
from backend.app.errores import ErrorValidacion
from backend.app.settings import (
    MAX_LARGO_MENSAJE,
    NIVEL_DESCONOCIDO,
    NIVEL_MAXIMO,
    NIVEL_MINIMO,
)

NO_INDICA = "no_indica"
SEPARADOR_CHIP = ":"
# Chips sin valor (CONTRATO §6).
CHIPS_SIMPLES = frozenset({"sin_experiencia", "confirmar", "continuar", "omitir"})
# Tipo de chip con valor → átomos válidos.
VALORES_CHIP: dict[str, frozenset[str]] = {
    "interes": frozenset(atomos.AREAS),
    "habilidad": frozenset(atomos.HABILIDADES),
    "meta": frozenset(atomos.METAS),
    "formacion": frozenset(atomos.FORMACIONES),
    "movilidad": frozenset(atomos.MOVILIDADES),
}
CHIP_NIVEL = "nivel"
SIN_EXPERIENCIA = "sin_experiencia"
# Categorías Unicode de control y formato (incluye caracteres invisibles como U+200B).
CATEGORIAS_CONTROL = frozenset({"Cc", "Cf"})
# Datos personales que nunca salen hacia Gemini (ARQUITECTURA, «Gemini dentro de LangGraph»).
# El orden importa: correo, teléfonos y luego DNI (8 dígitos) y cualquier número largo.
DATOS_PERSONALES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[correo]"),
    (re.compile(r"\+\d[\d\s-]{7,}\d"), "[telefono]"),
    (re.compile(r"(?<!\d)9\d{2}[\s-]?\d{3}[\s-]?\d{3}(?!\d)"), "[telefono]"),
    # Fijo peruano: 01 6195000, (01) 619-5000, 044-123456. Empieza por 0, así que no toma un
    # nivel ni un año.
    (re.compile(r"(?<!\d)\(?0\d{1,2}\)?[\s-]?\d{3}[\s-]?\d{3,4}(?!\d)"), "[telefono]"),
    (re.compile(r"(?<!\d)\d{8}(?!\d)"), "[dni]"),
    (re.compile(r"(?<!\d)\d{9,}(?!\d)"), "[telefono]"),
)


def sanitizar_texto(texto: Any) -> str | None:
    """Quita controles, colapsa espacios y corta en MAX_LARGO_MENSAJE; vacío → None."""
    if not isinstance(texto, str):
        return None
    sin_control = "".join(
        " " if unicodedata.category(caracter) in CATEGORIAS_CONTROL else caracter
        for caracter in texto
    )
    limpio = " ".join(sin_control.split())[:MAX_LARGO_MENSAJE].strip()
    return limpio or None


def validar_nivel(valor: Any) -> int | None:
    """Nivel numérico acotado a 0..4; lo que no es número da None."""
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        return None
    if isinstance(valor, float) and not math.isfinite(valor):
        return None
    return max(NIVEL_MINIMO, min(NIVEL_MAXIMO, round(valor)))


def _lista(valor: Any) -> list[Any]:
    return valor if isinstance(valor, list) else []


def _textos(valor: Any) -> list[str]:
    return [texto for texto in map(sanitizar_texto, _lista(valor)) if texto]


def _comunes(crudo: dict[str, Any]) -> dict[str, Any]:
    return {
        "ambiguedades": _textos(crudo.get("ambiguedades")),
        "omitido_explicitamente": crudo.get("omitido_explicitamente") is True,
    }


def _intereses(crudo: dict[str, Any]) -> dict[str, Any]:
    detectados: dict[str, dict[str, Any]] = {}
    for item in _lista(crudo.get("intereses_detectados")):
        area = item.get("area") if isinstance(item, dict) else None
        if area in atomos.AREAS and area not in detectados:
            detectados[area] = {
                "area": area,
                "nivel": validar_nivel(item.get("nivel")),
                "actividad_concreta": sanitizar_texto(item.get("actividad_concreta")),
            }
    return {"intereses_detectados": list(detectados.values()), **_comunes(crudo)}


def _habilidades(crudo: dict[str, Any]) -> dict[str, Any]:
    detectadas: dict[str, dict[str, Any]] = {}
    for item in _lista(crudo.get("habilidades_detectadas")):
        habilidad = item.get("habilidad") if isinstance(item, dict) else None
        if habilidad in atomos.HABILIDADES and habilidad not in detectadas:
            detectadas[habilidad] = {
                "habilidad": habilidad,
                "nivel": validar_nivel(item.get("nivel")),
                "sin_experiencia": item.get("sin_experiencia") is True,
                "evidencia": sanitizar_texto(item.get("evidencia")),
            }
    return {"habilidades_detectadas": list(detectadas.values()), **_comunes(crudo)}


def _contexto(crudo: dict[str, Any]) -> dict[str, Any]:
    metas: list[str] = []
    for meta in _lista(crudo.get("metas")):
        if meta in atomos.METAS and meta not in metas:
            metas.append(meta)
    formacion = crudo.get("formacion")
    movilidad = crudo.get("movilidad")
    return {
        "metas": metas,
        "formacion": formacion if formacion in atomos.FORMACIONES else NO_INDICA,
        "movilidad": movilidad if movilidad in atomos.MOVILIDADES else NO_INDICA,
        **_comunes(crudo),
    }


VALIDADORES_POR_FASE = {
    "INTERESES": _intereses,
    "HABILIDADES": _habilidades,
    "CONTEXTO": _contexto,
}


def validar_extraccion(fase: str, crudo: Any) -> dict[str, Any]:
    """Devuelve la extracción de la fase (forma de CONTRATO §5) solo con datos válidos."""
    validador = VALIDADORES_POR_FASE.get(fase)
    if validador is None:
        raise ErrorValidacion("fase sin extractor")
    return validador(crudo if isinstance(crudo, dict) else {})


# --- Extracción combinada (CONTRATO §5, T06) ---

FASE_INTERESES = "INTERESES"
FASE_HABILIDADES = "HABILIDADES"
FASE_CONTEXTO = "CONTEXTO"


def validar_combinada(crudo: Any) -> dict[str, Any]:
    """Extracción combinada solo con datos válidos: cada porción pasa por su lista blanca."""
    crudo = crudo if isinstance(crudo, dict) else {}
    contexto = crudo.get("contexto") if isinstance(crudo.get("contexto"), dict) else {}
    intereses = _intereses({"intereses_detectados": crudo.get("intereses")})
    habilidades = _habilidades({"habilidades_detectadas": crudo.get("habilidades")})
    metas_y_contexto = _contexto(contexto)
    return {
        "intereses": intereses["intereses_detectados"],
        "habilidades": habilidades["habilidades_detectadas"],
        "contexto": {
            clave: metas_y_contexto[clave] for clave in ("metas", "formacion", "movilidad")
        },
        **_comunes(crudo),
    }


def _con_marcador(item: dict[str, Any]) -> bool:
    """Mención con intensidad explícita (o sin experiencia): la única que registra un secundario."""
    return item.get("nivel") is not None or item.get("sin_experiencia") is True


def porcion(fase: str, combinada: dict[str, Any], es_de_fase: bool) -> dict[str, Any]:
    """Porción de un especialista (forma de T04). Un secundario no recibe omisión ni
    ambigüedades, y en intereses y habilidades solo menciones con marcador explícito."""
    validada = validar_combinada(combinada)
    comunes = (
        {k: validada[k] for k in ("ambiguedades", "omitido_explicitamente")}
        if es_de_fase
        else {"ambiguedades": [], "omitido_explicitamente": False}
    )
    if fase == FASE_INTERESES:
        items = [i for i in validada["intereses"] if es_de_fase or _con_marcador(i)]
        return {"intereses_detectados": items, **comunes}
    if fase == FASE_HABILIDADES:
        items = [i for i in validada["habilidades"] if es_de_fase or _con_marcador(i)]
        return {"habilidades_detectadas": items, **comunes}
    if fase == FASE_CONTEXTO:
        return {**validada["contexto"], **comunes}
    raise ErrorValidacion("fase sin extractor")


def hay_registro(fase: str, porcion_fase: dict[str, Any]) -> bool:
    """La porción trae algo que registrar (decide si corre un agente secundario)."""
    if fase == FASE_CONTEXTO:
        return bool(porcion_fase["metas"]) or NO_INDICA not in (
            porcion_fase["formacion"],
            porcion_fase["movilidad"],
        )
    clave = "intereses_detectados" if fase == FASE_INTERESES else "habilidades_detectadas"
    return bool(porcion_fase[clave])


def filtrar_datos_personales(texto: str) -> str:
    """Sustituye correos, teléfonos y DNI antes de enviar el texto fuera del servidor."""
    for patron, reemplazo in DATOS_PERSONALES:
        texto = patron.sub(reemplazo, texto)
    return texto


def validar_formulario_habilidades(crudo: Any) -> dict[str, int | str]:
    """Pantalla de habilidades: solo átomos válidos con entero 0..4 o `sin_experiencia` (que es
    `desconocido`, nunca 0). Lo demás se descarta, sin acotar niveles."""
    return _niveles_validos(crudo, atomos.HABILIDADES, True)


def _niveles_validos(
    crudo: Any, validos: tuple[str, ...], con_sin_experiencia: bool
) -> dict[str, int | str]:
    """{atomo: nivel} con átomos de la lista y enteros 0..4 (sin clamp); `sin_experiencia` →
    `desconocido` solo si se admite. Lo demás se descarta."""
    if not isinstance(crudo, dict):
        return {}
    niveles: dict[str, int | str] = {}
    for atomo, valor in crudo.items():
        if atomo not in validos:
            continue
        if con_sin_experiencia and valor == SIN_EXPERIENCIA:
            niveles[atomo] = NIVEL_DESCONOCIDO
        elif type(valor) is int and NIVEL_MINIMO <= valor <= NIVEL_MAXIMO:
            niveles[atomo] = valor
    return niveles


def validar_correccion(crudo: Any) -> dict[str, Any]:
    """Corrección puntual (T13, CONTRATO §6): solo átomos de la lista blanca y niveles 0..4.

    Una clave sin nada válido desaparece; `metas: []` vale (deja las metas vacías) y una meta
    repetida cuenta una vez. Los tipos y tamaños ya los comprobó la API (422)."""
    if not isinstance(crudo, dict):
        return {}
    correccion: dict[str, Any] = {}
    intereses = _niveles_validos(crudo.get("intereses"), atomos.AREAS, False)
    habilidades = _niveles_validos(crudo.get("habilidades"), atomos.HABILIDADES, True)
    if intereses:
        correccion["intereses"] = intereses
    if habilidades:
        correccion["habilidades"] = habilidades
    if isinstance(crudo.get("metas"), list):
        metas = [m for m in crudo["metas"] if isinstance(m, str) and m in atomos.METAS]
        correccion["metas"] = list(dict.fromkeys(metas))
        if crudo["metas"] and not metas:  # solo había metas inválidas: no borra las vigentes
            del correccion["metas"]
    unicos = (("formacion", atomos.FORMACIONES), ("movilidad", atomos.MOVILIDADES))
    for dimension, validos in unicos:
        if crudo.get(dimension) in validos:
            correccion[dimension] = crudo[dimension]
    return correccion


def validar_chip(chip: Any) -> tuple[str, str | int | None] | None:
    """Convierte el id de un chip en (tipo, valor); un chip desconocido da None."""
    if not isinstance(chip, str):
        return None
    if chip in CHIPS_SIMPLES:
        return chip, None
    tipo, separador, valor = chip.partition(SEPARADOR_CHIP)
    if not separador:
        return None
    if tipo == CHIP_NIVEL:
        es_nivel = valor.isdigit() and valor.isascii()
        return (tipo, int(valor)) if es_nivel and int(valor) <= NIVEL_MAXIMO else None
    if valor in VALORES_CHIP.get(tipo, frozenset()):
        return tipo, valor
    return None
