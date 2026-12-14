"""`presentacion.presentar`: orden, empates, desacuerdos, cobertura, insuficientes y avisos."""

import copy
from typing import Any

import pytest

from backend.app.graph.presentacion import presentar
from backend.app.prolog_runner import PrologRunner
from backend.app.templates import (
    NOTA_HABILIDAD_MAYOR,
    NOTA_INTERES_MAYOR,
    aviso_sin_datos,
)


def vocacional(carrera: str, interes: float, habilidad: float, base: float) -> dict[str, Any]:
    return {
        "carrera": carrera,
        "interes": interes,
        "habilidad": habilidad,
        "base": base,
        "ni": 2,
        "nh": 2,
    }


def traza(carrera: str, tipo: str, atomo: str, valor: int, peso: float | None) -> dict[str, Any]:
    return {"carrera": carrera, "tipo": tipo, "atomo": atomo, "valor": valor, "peso": peso}


def crudo(vocacionales: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    nombres = {"a": "Alfa", "b": "Beta", "c": "Gama", "d": "Delta"}
    return {
        "carreras": [{"carrera": c, "nombre": n} for c, n in nombres.items()],
        "vocacional": vocacionales,
        "trazas": extra.get("trazas", []),
        "contexto": extra.get("contexto", []),
        "fuentes": extra.get("fuentes", []),
    }


def por_carrera(resultado: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["carrera"]: item for item in resultado["nucleo"]}


def test_none_sigue_siendo_none() -> None:
    assert presentar(None) is None


def test_es_pura_no_muta_la_entrada() -> None:
    entrada = crudo([vocacional("a", 0.5, 0.5, 0.5)])
    copia = copy.deepcopy(entrada)
    assert presentar(entrada) == presentar(entrada)
    assert entrada == copia


def test_orden_por_base_descendente_y_luego_nombre() -> None:
    resultado = presentar(
        crudo(
            [
                vocacional("b", 0.5, 0.5, 0.5),
                vocacional("a", 0.5, 0.5, 0.5),
                vocacional("c", 0.9, 0.9, 0.9),
            ]
        )
    )
    assert [item["carrera"] for item in resultado["nucleo"]] == ["c", "a", "b"]
    assert resultado["nucleo"][1]["nombre"] == "Alfa"


def test_empate_en_el_borde_exacto_005() -> None:
    resultado = presentar(
        crudo([vocacional("a", 0.7229, 0.7229, 0.7229), vocacional("b", 0.6729, 0.6729, 0.6729)])
    )
    assert all("empate" in item["etiquetas"] for item in resultado["nucleo"])


def test_sin_empate_justo_sobre_el_borde() -> None:
    resultado = presentar(
        crudo([vocacional("a", 0.7229, 0.7229, 0.7229), vocacional("b", 0.6728, 0.6728, 0.6728)])
    )
    assert all("empate" not in item["etiquetas"] for item in resultado["nucleo"])


def test_empate_solo_entre_consecutivas() -> None:
    resultado = por_carrera(
        presentar(
            crudo(
                [
                    vocacional("a", 0.9, 0.9, 0.9),
                    vocacional("b", 0.86, 0.86, 0.86),
                    vocacional("c", 0.5, 0.5, 0.5),
                ]
            )
        )
    )
    assert "empate" in resultado["a"]["etiquetas"]
    assert "empate" in resultado["b"]["etiquetas"]
    assert "empate" not in resultado["c"]["etiquetas"]


def test_desacuerdo_en_el_borde_exacto_025_interes_mayor() -> None:
    item = presentar(crudo([vocacional("a", 0.875, 0.625, 0.75)]))["nucleo"][0]
    assert item["etiquetas"] == ["desacuerdo"]
    assert item["nota"] == NOTA_INTERES_MAYOR


def test_desacuerdo_habilidad_mayor() -> None:
    item = presentar(crudo([vocacional("a", 0.25, 1.0, 0.625)]))["nucleo"][0]
    assert item["nota"] == NOTA_HABILIDAD_MAYOR


def test_sin_desacuerdo_bajo_el_borde() -> None:
    item = presentar(crudo([vocacional("a", 0.8749, 0.625, 0.75)]))["nucleo"][0]
    assert item["etiquetas"] == []
    assert item["nota"] is None


def test_cobertura_y_trazas_por_carrera() -> None:
    trazas = [
        traza("a", "interes", "informatica", 4, 0.5),
        traza("a", "interes", "gestion", 0, 0.35),
        traza("a", "habilidad", "analisis_logico", 4, None),
        traza("b", "habilidad", "creatividad", 2, None),
    ]
    resultado = presentar(crudo([vocacional("a", 0.6, 0.8, 0.7)], trazas=trazas))
    item = resultado["nucleo"][0]
    assert item["cobertura"] == {"i": 2, "h": 1}
    assert item["trazas"] == [
        {"tipo": "interes", "atomo": "informatica", "valor": 4, "peso": 0.5},
        {"tipo": "interes", "atomo": "gestion", "valor": 0, "peso": 0.35},
        {"tipo": "habilidad", "atomo": "analisis_logico", "valor": 4, "peso": None},
    ]
    assert set(item) == {
        "carrera",
        "nombre",
        "interes",
        "habilidad",
        "base",
        "cobertura",
        "etiquetas",
        "nota",
        "trazas",
    }


def test_carreras_sin_vocacional_van_a_insuficientes() -> None:
    trazas = [traza("b", "interes", "gestion", 3, 0.7), traza("b", "interes", "x", 1, 0.3)]
    resultado = presentar(crudo([vocacional("a", 0.6, 0.8, 0.7)], trazas=trazas))
    insuficientes = {item["carrera"]: item for item in resultado["insuficientes"]}
    assert set(insuficientes) == {"b", "c", "d"}
    assert insuficientes["b"] == {
        "carrera": "b",
        "nombre": "Beta",
        "cobertura": {"i": 2, "h": 0},
        "falta": ["habilidades"],
    }
    assert insuficientes["c"]["falta"] == ["intereses", "habilidades"]


def test_contexto_y_fuentes_pasan_igual() -> None:
    contexto = [{"carrera": "a", "dimension": "meta", "valor": "emprender", "estado": "coincide"}]
    fuentes = [{"carrera": "a", "id": "s", "titulo": "T", "url": "u", "fecha": "2026-12-09"}]
    resultado = presentar(crudo([], contexto=contexto, fuentes=fuentes))
    assert resultado["contexto"] == contexto
    assert resultado["fuentes"] == fuentes


def _contexto_todas(dimension: str, valor: str, estado: str) -> list[dict[str, Any]]:
    return [
        {"carrera": c, "dimension": dimension, "valor": valor, "estado": estado}
        for c in ("a", "b", "c", "d")
    ]


@pytest.mark.parametrize(
    ("dimension", "valor"),
    [("meta", "buen_ingreso"), ("meta", "estabilidad_laboral"), ("movilidad", "extranjero")],
)
def test_aviso_sin_datos_para_metas_y_movilidad(dimension: str, valor: str) -> None:
    contexto = _contexto_todas(dimension, valor, "sin_datos")
    resultado = presentar(crudo([vocacional("a", 0.5, 0.5, 0.5)], contexto=contexto))
    assert aviso_sin_datos(dimension, valor) in resultado["avisos"]
    assert "así que no la uso para comparar" in aviso_sin_datos(dimension, valor)


def test_sin_aviso_si_alguna_carrera_tiene_datos() -> None:
    contexto = _contexto_todas("meta", "emprender", "no_registrado")
    contexto[0]["estado"] = "coincide"
    resultado = presentar(crudo([vocacional("a", 0.5, 0.5, 0.5)], contexto=contexto))
    assert resultado["avisos"] == []


def test_formacion_que_ninguna_carrera_cubre_genera_aviso() -> None:
    """D138 (T15b): el catálogo UNS solo registra la formación universitaria."""
    contexto = _contexto_todas("formacion", "tecnica", "sin_datos")
    resultado = presentar(crudo([vocacional("a", 0.5, 0.5, 0.5)], contexto=contexto))
    assert resultado["avisos"] == [aviso_sin_datos("formacion", "tecnica")]
    assert "«técnica»" in resultado["avisos"][0]


@pytest.mark.parametrize(("formacion", "con_aviso"), [("tecnica", True), ("universitaria", False)])
async def test_aviso_de_formacion_con_el_catalogo_real(formacion: str, con_aviso: bool) -> None:
    creencias = {"intereses": {"informatica": 4}, "formacion": formacion}
    resultado = presentar(await PrologRunner().evaluar(creencias))
    assert (aviso_sin_datos("formacion", formacion) in resultado["avisos"]) is con_aviso


def test_sin_nucleo_avisa_por_que_y_que_puede_reiniciar() -> None:
    trazas = [traza("a", "interes", "gestion", 3, 0.7), traza("a", "interes", "x", 1, 0.3)]
    resultado = presentar(crudo([], trazas=trazas))
    assert resultado["nucleo"] == []
    aviso = resultado["avisos"][-1]
    assert "habilidades" in aviso
    assert "reiniciar" in aviso.lower()
