"""Lista blanca: sanitización, átomos inventados, clamp de niveles y chips (A7)."""

from typing import Any

import pytest

from backend.app.errores import ErrorValidacion
from backend.app.settings import MAX_LARGO_MENSAJE
from backend.app.validator import (
    sanitizar_texto,
    validar_chip,
    validar_extraccion,
    validar_nivel,
)

# --- Texto ---


def test_sanitizar_quita_controles_y_colapsa_espacios() -> None:
    assert sanitizar_texto("  hola\x00\x07 \t\n mundo​ ") == "hola mundo"


def test_sanitizar_corta_en_el_maximo() -> None:
    assert len(sanitizar_texto("a" * (MAX_LARGO_MENSAJE + 50)) or "") == MAX_LARGO_MENSAJE


@pytest.mark.parametrize("valor", [None, "", "   ", "\x00\x01", 5])
def test_sanitizar_vacio_o_no_texto_da_none(valor: Any) -> None:
    assert sanitizar_texto(valor) is None


# --- Niveles ---


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (-3, 0),
        (0, 0),
        (2, 2),
        (4, 4),
        (9, 4),
        (3.0, 3),
        (2.6, 3),
        ("4", None),
        (True, None),
        (float("nan"), None),
        (float("inf"), None),
    ],
)
def test_validar_nivel_acota_a_0_4(valor: Any, esperado: int | None) -> None:
    assert validar_nivel(valor) == esperado


# --- Extracciones ---


def test_intereses_descarta_areas_inventadas_y_acota_niveles() -> None:
    crudo = {
        "intereses_detectados": [
            {"area": "informatica", "nivel": 7, "actividad_concreta": "programar"},
            {"area": "astrologia", "nivel": 4},
            {"area": "matematica", "nivel": -1},
            {"area": "gestion"},
            {"nivel": 3},
            "basura",
        ],
        "ambiguedades": ["x", 3],
        "omitido_explicitamente": "si",
    }
    validado = validar_extraccion("INTERESES", crudo)
    assert validado == {
        "intereses_detectados": [
            {"area": "informatica", "nivel": 4, "actividad_concreta": "programar"},
            {"area": "matematica", "nivel": 0, "actividad_concreta": None},
            {"area": "gestion", "nivel": None, "actividad_concreta": None},
        ],
        "ambiguedades": ["x"],
        "omitido_explicitamente": False,
    }


def test_intereses_repetidos_se_quedan_con_el_primero() -> None:
    crudo = {"intereses_detectados": [{"area": "gestion", "nivel": 2}, {"area": "gestion"}]}
    validado = validar_extraccion("INTERESES", crudo)
    assert validado["intereses_detectados"] == [
        {"area": "gestion", "nivel": 2, "actividad_concreta": None}
    ]


def test_habilidades_descarta_inventadas() -> None:
    crudo = {
        "habilidades_detectadas": [
            {"habilidad": "telepatia", "nivel": 4, "sin_experiencia": False},
            {"habilidad": "creatividad", "nivel": 10, "sin_experiencia": False},
            {"habilidad": "trabajo_equipo", "sin_experiencia": True, "evidencia": "nunca"},
        ],
        "ambiguedades": [],
        "omitido_explicitamente": True,
    }
    validado = validar_extraccion("HABILIDADES", crudo)
    assert validado["habilidades_detectadas"] == [
        {"habilidad": "creatividad", "nivel": 4, "sin_experiencia": False, "evidencia": None},
        {
            "habilidad": "trabajo_equipo",
            "nivel": None,
            "sin_experiencia": True,
            "evidencia": "nunca",
        },
    ]
    assert validado["omitido_explicitamente"] is True


def test_contexto_descarta_inventados_y_usa_no_indica() -> None:
    crudo = {
        "metas": ["emprender", "ser_famoso", "emprender", "buen_ingreso"],
        "formacion": "doctorado",
        "movilidad": "marte",
    }
    validado = validar_extraccion("CONTEXTO", crudo)
    assert validado == {
        "metas": ["emprender", "buen_ingreso"],
        "formacion": "no_indica",
        "movilidad": "no_indica",
        "ambiguedades": [],
        "omitido_explicitamente": False,
    }


def test_extraccion_que_no_es_diccionario_queda_vacia() -> None:
    validado = validar_extraccion("HABILIDADES", ["no", "soy", "un", "dict"])
    assert validado == {
        "habilidades_detectadas": [],
        "ambiguedades": [],
        "omitido_explicitamente": False,
    }


def test_fase_sin_extractor_es_error() -> None:
    with pytest.raises(ErrorValidacion):
        validar_extraccion("RESULTADOS", {})


# --- Chips ---


@pytest.mark.parametrize(
    ("chip", "esperado"),
    [
        ("interes:matematica", ("interes", "matematica")),
        ("habilidad:creatividad", ("habilidad", "creatividad")),
        ("nivel:0", ("nivel", 0)),
        ("nivel:4", ("nivel", 4)),
        ("meta:buen_ingreso", ("meta", "buen_ingreso")),
        ("formacion:tecnica", ("formacion", "tecnica")),
        ("movilidad:indistinto", ("movilidad", "indistinto")),
        ("sin_experiencia", ("sin_experiencia", None)),
        ("confirmar", ("confirmar", None)),
        ("continuar", ("continuar", None)),
        ("omitir", ("omitir", None)),
    ],
)
def test_chips_validos(chip: str, esperado: tuple[str, Any]) -> None:
    assert validar_chip(chip) == esperado


@pytest.mark.parametrize(
    "chip",
    [
        None,
        "",
        "interes:astrologia",
        "habilidad:matematica",
        "nivel:5",
        "nivel:-1",
        "nivel:2.5",
        "nivel:",
        "meta:ser_famoso",
        "formacion:peru",
        "movilidad:universitaria",
        "interes:matematica:4",
        "borrar_todo",
        "confirmar:si",
    ],
)
def test_chips_inventados_se_descartan(chip: str | None) -> None:
    assert validar_chip(chip) is None
