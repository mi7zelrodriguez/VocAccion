"""Lista blanca (CONTRATO §1, §5): todo dato pasa por aquí antes de ser una creencia.

Se aplica a TODA salida de un extractor y a todo chip. Descarta lo desconocido, acota los
niveles a 0..4 y sanitiza el texto libre (que nunca entra a Prolog).
"""

import math
import unicodedata
from typing import Any

from backend.app import atomos
from backend.app.errores import ErrorValidacion
from backend.app.settings import MAX_LARGO_MENSAJE, NIVEL_MAXIMO, NIVEL_MINIMO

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
# Categorías Unicode de control y formato (incluye caracteres invisibles como U+200B).
CATEGORIAS_CONTROL = frozenset({"Cc", "Cf"})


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
