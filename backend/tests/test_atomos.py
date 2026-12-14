"""`atomos.py` coincide con `prolog/catalogo.pl`, leído con swipl (no con expresiones regulares)."""

import subprocess
from collections import defaultdict

import pytest

from backend.app import atomos
from backend.app.settings import (
    COBERTURA_MINIMA,
    DIR_PROLOG,
    NIVEL_MAXIMO,
    OPCIONES_SWIPL,
    SWIPL_EJECUTABLE,
    TIMEOUT_PROLOG_S,
)

# Imprime una línea `tipo|valor` por dato del catálogo, en UTF-8.
OBJETIVO_VOLCADO = (
    "set_stream(user_output, encoding(utf8)),"
    "forall(nombre_carrera(C, N), format('carrera|~w|~w~n', [C, N])),"
    "forall((perfil_interes(_, L), member(A-_, L)), format('area|~w~n', [A])),"
    "forall((perfil_habilidad(_, L), member(H, L)), format('habilidad|~w~n', [H])),"
    "forall(relacion_meta(_, M), format('meta|~w~n', [M])),"
    "forall(ruta(_, R), format('formacion|~w~n', [R])),"
    "forall(soporta_movilidad(_, V), format('movilidad|~w~n', [V])),"
    "cobertura_minima(K), format('cobertura_minima|~w~n', [K]),"
    "nivel_maximo(X), format('nivel_maximo|~w~n', [X])"
)


@pytest.fixture(scope="module")
def catalogo() -> dict[str, list[list[str]]]:
    """Datos de catalogo.pl agrupados por tipo."""
    argumentos = [
        SWIPL_EJECUTABLE,
        *OPCIONES_SWIPL,
        "-s",
        str(DIR_PROLOG / "catalogo.pl"),
        "-g",
        OBJETIVO_VOLCADO,
        "-t",
        "halt",
    ]
    proceso = subprocess.run(argumentos, capture_output=True, timeout=TIMEOUT_PROLOG_S, check=False)
    assert proceso.returncode == 0, proceso.stderr
    datos: dict[str, list[list[str]]] = defaultdict(list)
    for linea in proceso.stdout.decode("utf-8").splitlines():
        tipo, *valores = linea.split("|")
        datos[tipo].append(valores)
    return datos


def _conjunto(catalogo: dict[str, list[list[str]]], tipo: str) -> set[str]:
    return {valores[0] for valores in catalogo[tipo]}


def test_areas_coinciden_con_el_catalogo(catalogo: dict[str, list[list[str]]]) -> None:
    assert _conjunto(catalogo, "area") == set(atomos.AREAS)


def test_habilidades_coinciden_con_el_catalogo(catalogo: dict[str, list[list[str]]]) -> None:
    assert _conjunto(catalogo, "habilidad") == set(atomos.HABILIDADES)


def test_formaciones_coinciden_con_el_catalogo(catalogo: dict[str, list[list[str]]]) -> None:
    assert _conjunto(catalogo, "formacion") == set(atomos.FORMACIONES_CATALOGO)
    assert set(atomos.FORMACIONES_CATALOGO) <= set(atomos.FORMACIONES)


def test_metas_del_catalogo_son_las_metas_con_datos(catalogo: dict[str, list[list[str]]]) -> None:
    assert _conjunto(catalogo, "meta") == set(atomos.METAS) - atomos.METAS_NO_OFRECIDAS
    assert atomos.METAS_NO_OFRECIDAS <= set(atomos.METAS)


def test_movilidad_del_catalogo(catalogo: dict[str, list[list[str]]]) -> None:
    respaldadas = set(atomos.MOVILIDADES_CATALOGO)
    assert _conjunto(catalogo, "movilidad") == respaldadas == {"peru", "extranjero"}
    assert atomos.MOVILIDADES_CATALOGO <= set(atomos.MOVILIDADES)


def test_ids_y_nombres_de_carrera_coinciden(catalogo: dict[str, list[list[str]]]) -> None:
    assert {carrera: nombre for carrera, nombre in catalogo["carrera"]} == atomos.CARRERAS
    assert [carrera for carrera, _ in catalogo["carrera"]] == list(atomos.CARRERAS)


def test_ids_de_carrera_no_coinciden_con_atomos() -> None:
    todos = {
        *atomos.AREAS,
        *atomos.HABILIDADES,
        *atomos.METAS,
        *atomos.FORMACIONES,
        *atomos.MOVILIDADES,
    }
    assert not set(atomos.CARRERAS) & todos


def test_constantes_numericas_coinciden_con_settings(
    catalogo: dict[str, list[list[str]]],
) -> None:
    assert int(catalogo["cobertura_minima"][0][0]) == COBERTURA_MINIMA
    assert int(catalogo["nivel_maximo"][0][0]) == NIVEL_MAXIMO
