"""Datos de contexto (T18, D143): `contexto_uns.json`, catálogo generado y presentación."""

import re
import statistics

import pytest

from backend.app import atomos, templates
from backend.app.contexto_uns import cargar
from backend.app.fases import Fase
from backend.app.graph.presentacion import presentar
from backend.app.prolog_runner import PrologRunner

DATOS = cargar()
CON_BUEN_INGRESO = {
    "ing_energia",
    "ing_civil",
    "ing_sistemas",
    "ing_mecanica",
    "enfermeria",
    "biologia_acuicultura",
    "biotecnologia",
    "medicina_humana",
    "comunicacion_social",
    "derecho_ciencias_politicas",
}
PERFIL = {
    "intereses": {"informatica": 4, "matematica": 3, "gestion": 2},
    "habilidades": {"analisis_logico": 3, "programacion_tecnica": 3, "organizacion_liderazgo": 2},
}
NO_HAY = re.compile(r"no tengo información", re.IGNORECASE)


def test_cada_cifra_y_afirmacion_tiene_url_fecha_y_cita() -> None:
    fuentes = DATOS["fuentes"]
    for fuente in fuentes.values():
        assert fuente["url"].startswith("https://") and fuente["titulo"]
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", fuente["fecha"])
    ingresos = DATOS["ingresos"]
    assert ingresos["fuente"] in fuentes and ingresos["clasificador"] in fuentes
    for dato in ingresos["carreras"].values():
        assert f"{dato['cifra']:,}" in dato["cita"] and dato["familia"] in dato["cita"]
        assert dato["cita_clasificador"][:3] == dato["cita"][:3]  # misma familia INEI
    for evidencia in DATOS["extranjero"]["evidencias"]:
        assert evidencia["fuente"] in fuentes and evidencia["cita"]
    for instituto in DATOS["tecnica"]["instituciones"]:
        assert instituto["fuente"] in fuentes and instituto["carreras"] and instituto["fecha_dato"]


def test_la_lista_tecnica_es_senati_y_salazar_sin_la_eesp() -> None:
    institutos = DATOS["tecnica"]["instituciones"]
    nombres = " ".join(i["nombre"] for i in institutos)
    assert "SENATI" in nombres and "Salazar Romero" in nombres and "EESP" not in nombres
    salazar = next(i for i in institutos if "Salazar" in i["nombre"])
    assert "licenciamiento" in salazar["aviso"]
    assert salazar["cita_aviso"]["fuente"] in DATOS["fuentes"]


def test_buen_ingreso_sale_de_la_mediana() -> None:
    cifras = {c: d["cifra"] for c, d in DATOS["ingresos"]["carreras"].items()}
    assert set(cifras) <= set(atomos.CARRERAS)
    mediana = statistics.median(cifras.values())
    assert {c for c, v in cifras.items() if v >= mediana} == CON_BUEN_INGRESO


async def _resultados(**contexto):
    crudo = await PrologRunner().evaluar({**PERFIL, **contexto})
    return presentar(crudo, DATOS)


@pytest.mark.parametrize(
    "contexto",
    [
        {"metas": ["buen_ingreso"]},
        {"movilidad": "extranjero"},
        {"formacion": "tecnica"},
        {"metas": ["buen_ingreso", "estabilidad_laboral"], "movilidad": "extranjero",
         "formacion": "tecnica"},
    ],
)  # fmt: skip
async def test_a3_ningun_aviso_ni_fila_sin_datos(contexto: dict) -> None:
    resultados = await _resultados(**contexto)
    assert resultados["avisos"] == []
    assert not [f for f in resultados["contexto"] if f["estado"] == "sin_datos"]
    assert not NO_HAY.search(str(resultados))


async def test_buen_ingreso_lleva_cifra_periodo_fuente_y_nota() -> None:
    resultados = await _resultados(metas=["buen_ingreso"])
    estados = {f["carrera"]: f["estado"] for f in resultados["contexto"]}
    assert {c for c, e in estados.items() if e == "coincide"} == CON_BUEN_INGRESO
    ingresos = {i["carrera"]: i for i in resultados["ingresos"]}
    civil = ingresos["ing_civil"]
    assert civil["cifra"] == 3794 and civil["periodo"] == "2022"
    assert civil["nota"] == "referencia nacional de la familia de carrera, no de egresados UNS"
    assert civil["fuente"]["url"].endswith("universidades-carreras-mejor-pagadas.pdf")
    assert civil["fuente"]["fecha"] == "2026-12-14"


def test_una_carrera_sin_cifra_no_tiene_fila_de_buen_ingreso() -> None:
    fila = {"carrera": "x", "dimension": "meta", "valor": "buen_ingreso", "estado": "no_registrado"}
    crudo = {
        "carreras": [{"carrera": "x", "nombre": "Equis"}],
        "vocacional": [],
        "trazas": [],
        "contexto": [fila],
        "fuentes": [],
    }
    resultados = presentar(crudo, DATOS)
    assert resultados["contexto"] == [] and resultados["ingresos"] == []


async def test_extranjero_en_todas_con_el_texto_y_las_fuentes() -> None:
    resultados = await _resultados(movilidad="extranjero")
    filas = resultados["contexto"]
    assert len(filas) == len(atomos.CARRERAS)
    assert {f["estado"] for f in filas} == {"coincide"}
    assert resultados["extranjero"]["texto"] == (
        "La UNS registra convenios con instituciones de Argentina y México (2023); "
        "consulta su vigencia"
    )
    assert len(resultados["extranjero"]["fuentes"]) == 3


async def test_tecnica_lista_informativa_fuera_del_ranking() -> None:
    con = await _resultados(formacion="tecnica")
    sin = await _resultados()
    assert con["nucleo"] == sin["nucleo"]
    assert len(con["tecnica"]["instituciones"]) == 2
    assert con["tecnica"]["instituciones"][0]["fuente"]["url"].startswith("https://")


async def test_sin_elegir_no_hay_bloques() -> None:
    resultados = await _resultados(formacion="universitaria", movilidad="peru")
    assert resultados["ingresos"] == []
    assert resultados["extranjero"] is None and resultados["tecnica"] is None


async def test_a5_el_contexto_no_mueve_el_ranking() -> None:
    con = await _resultados(metas=["buen_ingreso"], movilidad="extranjero", formacion="tecnica")
    assert con["nucleo"] == (await _resultados())["nucleo"]


def test_a4_estabilidad_no_es_boton_ni_opcion_del_formulario() -> None:
    chips = templates.chips_disponibles(Fase.CONTEXTO, {}, None, {})
    ids = {c["id"] for c in chips}
    assert "meta:buen_ingreso" in ids and "meta:estabilidad_laboral" not in ids
    etiquetas = templates.etiquetas()
    assert "estabilidad_laboral" not in etiquetas["metas_ofrecidas"]
    assert "buen_ingreso" in etiquetas["metas_ofrecidas"]
    assert "estabilidad_laboral" in etiquetas["metas"]  # nombre visible de lo ya escrito
