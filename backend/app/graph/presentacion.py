"""Presentación de resultados (sin Gemini): funciones puras, sin I/O.

Ordena por `base` descendente y nombre, etiqueta empates (consecutivas con diferencia
≤ UMBRAL_EMPATE) y desacuerdos (|interés − habilidad| ≥ UMBRAL_DESACUERDO), informa la
cobertura y las carreras sin evidencia suficiente; solo avisa si no hay núcleo, y añade los
datos de contexto que el estudiante pidió (CONTRATO §6, D143).
"""

from typing import Any

from backend.app import contexto_uns, templates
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
FILA_BUEN_INGRESO = ("meta", "buen_ingreso")
FILA_EXTRANJERO = ("movilidad", "extranjero")
FILA_TECNICA = ("formacion", "tecnica")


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


def _contexto_visible(filas: list[dict[str, Any]], datos: dict[str, Any]) -> list[dict[str, Any]]:
    """Sin filas `sin_datos` ni de buen ingreso para una carrera sin cifra (D143)."""
    con_cifra = datos["ingresos"]["carreras"]
    return [
        dict(fila)
        for fila in filas
        if fila["estado"] != ESTADO_SIN_DATOS
        and (
            (fila["dimension"], fila["valor"]) != FILA_BUEN_INGRESO or fila["carrera"] in con_cifra
        )
    ]


def _fuente(datos: dict[str, Any], fid: str) -> dict[str, str]:
    return dict(datos["fuentes"][fid])


def _ingresos(carreras: list[str], datos: dict[str, Any]) -> list[dict[str, Any]]:
    ingresos = datos["ingresos"]
    return [
        {
            "carrera": carrera,
            "cifra": ingresos["carreras"][carrera]["cifra"],
            "familia": ingresos["carreras"][carrera]["familia"],
            "periodo": ingresos["periodo"],
            "poblacion": ingresos["poblacion"],
            "nota": ingresos["nota"],
            "fuente": _fuente(datos, ingresos["fuente"]),
        }
        for carrera in carreras
    ]


def _extranjero(datos: dict[str, Any]) -> dict[str, Any]:
    fids = dict.fromkeys(e["fuente"] for e in datos["extranjero"]["evidencias"])
    return {"texto": datos["extranjero"]["texto"], "fuentes": [_fuente(datos, f) for f in fids]}


def _tecnica(datos: dict[str, Any]) -> dict[str, Any]:
    return {
        "instituciones": [
            {
                "nombre": i["nombre"],
                "gestion": i["gestion"],
                "fecha_dato": i["fecha_dato"],
                "aviso": i["aviso"],
                "carreras": list(i["carreras"]),
                "fuente": _fuente(datos, i["fuente"]),
            }
            for i in datos["tecnica"]["instituciones"]
        ]
    }


def _bloques(filas: list[dict[str, Any]], datos: dict[str, Any]) -> dict[str, Any]:
    """Lo que se muestra según lo que el estudiante eligió (las líneas `CONTEXTO` lo dicen)."""
    elegido = {(fila["dimension"], fila["valor"]) for fila in filas}
    con_cifra = [
        f["carrera"]
        for f in filas
        if (f["dimension"], f["valor"]) == FILA_BUEN_INGRESO
        and f["carrera"] in datos["ingresos"]["carreras"]
    ]
    return {
        "ingresos": _ingresos(con_cifra, datos),
        "extranjero": _extranjero(datos) if FILA_EXTRANJERO in elegido else None,
        "tecnica": _tecnica(datos) if FILA_TECNICA in elegido else None,
    }


def _faltantes(insuficientes: list[dict[str, Any]]) -> list[str]:
    vistos = {falta for item in insuficientes for falta in item["falta"]}
    return [falta for falta in (FALTA_INTERESES, FALTA_HABILIDADES) if falta in vistos]


def presentar(
    crudo: dict[str, Any] | None, datos: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Convierte la salida de Prolog en `resultados` (CONTRATO §6); None si Prolog falló.

    `datos` es `contexto_uns.cargar()` salvo que se inyecte otro.
    """
    if crudo is None:
        return None
    datos = datos or contexto_uns.cargar()
    nombres = {carrera["carrera"]: carrera["nombre"] for carrera in crudo["carreras"]}
    nucleo = _nucleo(crudo, nombres)
    insuficientes = _insuficientes(crudo, {item["carrera"] for item in nucleo})
    avisos = [] if nucleo else [templates.aviso_sin_nucleo(_faltantes(insuficientes))]
    contexto = _contexto_visible(crudo["contexto"], datos)
    return {
        "nucleo": nucleo,
        "contexto": contexto,
        "fuentes": [dict(fila) for fila in crudo["fuentes"]],
        "insuficientes": insuficientes,
        "avisos": avisos,
        **_bloques(crudo["contexto"], datos),
    }
