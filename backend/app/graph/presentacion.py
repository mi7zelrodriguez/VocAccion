"""Presentación de resultados (sin Gemini): funciones puras, sin I/O.

Ordena por `base` descendente y nombre, etiqueta empates (consecutivas con diferencia
≤ UMBRAL_EMPATE) y desacuerdos (|interés − habilidad| ≥ UMBRAL_DESACUERDO), informa la
cobertura y las carreras sin evidencia suficiente, y añade los avisos (CONTRATO §6).
"""

from typing import Any

from backend.app import templates
from backend.app.settings import (
    COBERTURA_MINIMA,
    DECIMALES_COMPARACION,
    UMBRAL_DESACUERDO,
    UMBRAL_EMPATE,
)

ETIQUETA_EMPATE = "empate"
ETIQUETA_DESACUERDO = "desacuerdo"
TIPO_INTERES = "interes"
TIPO_HABILIDAD = "habilidad"
FALTA_INTERESES = "intereses"
FALTA_HABILIDADES = "habilidades"
ESTADO_SIN_DATOS = "sin_datos"
# Dimensiones de contexto cuyo "sin datos" se avisa (D26, D27; la formación desde D138).
DIMENSIONES_CON_AVISO = ("meta", "formacion", "movilidad")


def _diferencia(a: float, b: float) -> float:
    return round(abs(a - b), DECIMALES_COMPARACION)


def _trazas(crudo: dict[str, Any], carrera: str) -> list[dict[str, Any]]:
    return [
        {"tipo": t["tipo"], "atomo": t["atomo"], "valor": t["valor"], "peso": t["peso"]}
        for t in crudo["trazas"]
        if t["carrera"] == carrera
    ]


def _cobertura(trazas: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "i": sum(t["tipo"] == TIPO_INTERES for t in trazas),
        "h": sum(t["tipo"] == TIPO_HABILIDAD for t in trazas),
    }


def _item_nucleo(fila: dict[str, Any], nombre: str, crudo: dict[str, Any]) -> dict[str, Any]:
    trazas = _trazas(crudo, fila["carrera"])
    hay_desacuerdo = _diferencia(fila["interes"], fila["habilidad"]) >= UMBRAL_DESACUERDO
    nota = None
    if hay_desacuerdo:
        interes_mayor = fila["interes"] > fila["habilidad"]
        nota = templates.NOTA_INTERES_MAYOR if interes_mayor else templates.NOTA_HABILIDAD_MAYOR
    return {
        "carrera": fila["carrera"],
        "nombre": nombre,
        "interes": fila["interes"],
        "habilidad": fila["habilidad"],
        "base": fila["base"],
        "cobertura": _cobertura(trazas),
        "etiquetas": [ETIQUETA_DESACUERDO] if hay_desacuerdo else [],
        "nota": nota,
        "trazas": trazas,
    }


def _marcar_empates(nucleo: list[dict[str, Any]]) -> None:
    """Etiqueta `empate` (al inicio) en ambas carreras de cada par consecutivo cercano."""
    for anterior, siguiente in zip(nucleo, nucleo[1:], strict=False):
        if _diferencia(anterior["base"], siguiente["base"]) <= UMBRAL_EMPATE:
            for item in (anterior, siguiente):
                if ETIQUETA_EMPATE not in item["etiquetas"]:
                    item["etiquetas"].insert(0, ETIQUETA_EMPATE)


def _nucleo(crudo: dict[str, Any], nombres: dict[str, str]) -> list[dict[str, Any]]:
    nucleo = [_item_nucleo(fila, nombres[fila["carrera"]], crudo) for fila in crudo["vocacional"]]
    nucleo.sort(key=lambda item: (-item["base"], item["nombre"]))
    _marcar_empates(nucleo)
    return nucleo


def _insuficientes(crudo: dict[str, Any], con_nucleo: set[str]) -> list[dict[str, Any]]:
    insuficientes = []
    for carrera in crudo["carreras"]:
        if carrera["carrera"] in con_nucleo:
            continue
        cobertura = _cobertura(_trazas(crudo, carrera["carrera"]))
        falta = [FALTA_INTERESES] if cobertura["i"] < COBERTURA_MINIMA else []
        falta += [FALTA_HABILIDADES] if cobertura["h"] < COBERTURA_MINIMA else []
        insuficientes.append({**carrera, "cobertura": cobertura, "falta": falta})
    return insuficientes


def _avisos_sin_datos(contexto: list[dict[str, Any]]) -> list[str]:
    """Meta, formación o movilidad con estado `sin_datos` en todas las carreras que la evalúan."""
    estados: dict[tuple[str, str], set[str]] = {}
    for fila in contexto:
        if fila["dimension"] in DIMENSIONES_CON_AVISO:
            estados.setdefault((fila["dimension"], fila["valor"]), set()).add(fila["estado"])
    return [
        templates.aviso_sin_datos(dimension, valor)
        for (dimension, valor), vistos in estados.items()
        if vistos == {ESTADO_SIN_DATOS}
    ]


def _faltantes(insuficientes: list[dict[str, Any]]) -> list[str]:
    vistos = {falta for item in insuficientes for falta in item["falta"]}
    return [falta for falta in (FALTA_INTERESES, FALTA_HABILIDADES) if falta in vistos]


def presentar(crudo: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convierte la salida de Prolog en `resultados` (CONTRATO §6); None si Prolog falló."""
    if crudo is None:
        return None
    nombres = {carrera["carrera"]: carrera["nombre"] for carrera in crudo["carreras"]}
    nucleo = _nucleo(crudo, nombres)
    insuficientes = _insuficientes(crudo, {item["carrera"] for item in nucleo})
    avisos = _avisos_sin_datos(crudo["contexto"])
    if not nucleo:
        avisos.append(templates.aviso_sin_nucleo(_faltantes(insuficientes)))
    return {
        "nucleo": nucleo,
        "contexto": [dict(fila) for fila in crudo["contexto"]],
        "fuentes": [dict(fila) for fila in crudo["fuentes"]],
        "insuficientes": insuficientes,
        "avisos": avisos,
    }
