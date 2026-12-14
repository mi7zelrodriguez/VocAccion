"""Las fixtures de tests/frontend/ tienen la forma de la API real (T12, D122).

Compara claves y tipos, no valores: los textos pueden cambiar sin romper el frontend, pero
una clave quitada, renombrada o añadida, o un tipo distinto, deja los tests JS contra un
contrato viejo. Si falla: `python scripts/generar_fixtures_frontend.py`.
"""

import json
from typing import Any

import pytest

from scripts.generar_fixtures_frontend import DIR_FIXTURES, generar_respuestas


def tipo(valor: Any) -> str:
    """Tipo JSON del valor; enteros y decimales son el mismo «número»."""
    if isinstance(valor, bool):
        return "booleano"
    if isinstance(valor, int | float):
        return "numero"
    if valor is None:
        return "nulo"
    return type(valor).__name__


def diferencias_de_forma(fixture: Any, real: Any, ruta: str) -> list[str]:
    """Rutas donde la fixture no tiene la forma de la respuesta real."""
    if tipo(fixture) != tipo(real):
        return [f"{ruta}: {tipo(fixture)} en la fixture, {tipo(real)} en la API"]
    if isinstance(fixture, dict):
        fallos = [f"{ruta}.{clave}: falta en la fixture" for clave in real.keys() - fixture.keys()]
        fallos += [f"{ruta}.{clave}: no existe en la API" for clave in fixture.keys() - real.keys()]
        for clave in fixture.keys() & real.keys():
            fallos += diferencias_de_forma(fixture[clave], real[clave], f"{ruta}.{clave}")
        return fallos
    if isinstance(fixture, list):
        if fixture and not real:
            return [f"{ruta}: lista con elementos en la fixture y vacía en la API"]
        fallos = []
        for indice, elemento in enumerate(fixture):
            pareja = real[indice] if indice < len(real) else real[0]
            fallos += diferencias_de_forma(elemento, pareja, f"{ruta}[{indice}]")
        return fallos
    return []


@pytest.fixture(scope="module")
def respuestas_reales() -> dict[str, Any]:
    return generar_respuestas()


def test_hay_una_fixture_por_cada_respuesta_generada(respuestas_reales: dict[str, Any]) -> None:
    en_disco = {ruta.stem for ruta in DIR_FIXTURES.glob("*.json")}
    assert en_disco == set(respuestas_reales)


def test_cada_fixture_tiene_la_forma_de_la_respuesta_real(
    respuestas_reales: dict[str, Any],
) -> None:
    fallos = []
    for nombre, real in sorted(respuestas_reales.items()):
        fixture = json.loads((DIR_FIXTURES / f"{nombre}.json").read_text(encoding="utf-8"))
        fallos += diferencias_de_forma(fixture, real, nombre)
    assert fallos == [], "fixtures desactualizadas (regenera): " + "; ".join(fallos)


def test_las_fixtures_llegan_a_resultados_con_creencias(respuestas_reales: dict[str, Any]) -> None:
    assert respuestas_reales["mensaje_resultados"]["resultados"]["nucleo"]
    assert respuestas_reales["estado_sesion"]["creencias"]["intereses"]
    assert set(respuestas_reales["error_404"]) == {"detalle"}


def test_la_comparacion_detecta_clave_quitada_renombrada_y_tipo_cambiado() -> None:
    real = {"a": 1, "b": [{"c": "x"}], "d": 0.5}
    assert diferencias_de_forma({"a": 2, "b": [{"c": "y"}], "d": 1}, real, "r") == []
    assert diferencias_de_forma({"a": 1, "b": [{"c": "x"}]}, real, "r") == [
        "r.d: falta en la fixture"
    ]
    assert diferencias_de_forma({"a": 1, "b": [{"k": "x"}], "d": 0.5}, real, "r") == [
        "r.b[0].c: falta en la fixture",
        "r.b[0].k: no existe en la API",
    ]
    assert diferencias_de_forma({"a": "1", "b": [], "d": 0.5}, real, "r") == [
        "r.a: str en la fixture, numero en la API"
    ]
