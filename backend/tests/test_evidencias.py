"""Evidencias del catálogo UNS (T15, D134): forma, átomos y cobertura de la evidencia.

Sin red ni PDF: la comprobación contra los documentos la hace `scripts/verificar_fuentes.py`.
`backend/app/atomos.py` solo se lee (la integración es T15b).
"""

import json
import re
from decimal import Decimal

import pytest

from backend.app import atomos
from scripts import verificar_fuentes as vf

DATOS = json.loads(vf.RUTA_EVIDENCIAS.read_text(encoding="utf-8"))
CARRERAS = DATOS["carreras"]
IDS = [carrera["id"] for carrera in CARRERAS]
MIN_AREAS, MAX_AREAS = 2, 3
NUM_HABILIDADES = 3
PASO_PESO = Decimal("0.05")
IDS_CONSERVADOS = {"ing_sistemas", "enfermeria", "comunicacion_social"}
PATRON_ID = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")
TODOS_LOS_ATOMOS = (
    set(atomos.AREAS)
    | set(atomos.HABILIDADES)
    | set(atomos.METAS)
    | set(atomos.FORMACIONES)
    | set(atomos.MOVILIDADES)
)
CAMPOS_EVIDENCIA = {"area", "habilidad", "meta", "ruta", "movilidad"}


def por_id(id_carrera: str) -> dict:
    return next(carrera for carrera in CARRERAS if carrera["id"] == id_carrera)


def evidencia_valida(evidencia: dict) -> list[str]:
    """Errores de forma de una evidencia (fuente conocida, página, cita o modo visual)."""
    errores = []
    if evidencia["fuente"] not in DATOS["fuentes"]:
        errores.append(f"fuente desconocida {evidencia['fuente']}")
    if not isinstance(evidencia["pagina"], int) or evidencia["pagina"] < 1:
        errores.append(f"página inválida {evidencia['pagina']}")
    if evidencia["modo"] not in vf.MODOS:
        errores.append(f"modo inválido {evidencia['modo']}")
    palabras = len(evidencia["cita"].split())
    if not vf.MIN_PALABRAS_CITA <= palabras <= vf.MAX_PALABRAS_CITA:
        errores.append(f"cita de {palabras} palabras")
    return errores


# --- A1: lista oficial ---------------------------------------------------------------


def test_la_lista_oficial_tiene_fuente_citada() -> None:
    lista = DATOS["lista_oficial"]
    assert lista["programas"]
    assert evidencia_valida(lista["evidencia"]) == []


def test_cada_programa_oficial_esta_en_carreras_o_en_excluidas_con_motivo() -> None:
    programas = DATOS["lista_oficial"]["programas"]
    assert len(programas) == len(set(programas))
    en_carreras = [carrera["programa"] for carrera in CARRERAS]
    excluidas = {excluida["programa"]: excluida["motivo"] for excluida in DATOS["excluidas"]}
    assert all(motivo.strip() for motivo in excluidas.values())
    asignados = en_carreras + list(excluidas)
    assert sorted(asignados) == sorted(programas), "cada programa exactamente una vez"


# --- A2: forma de cada carrera -------------------------------------------------------


def test_ids_unicos_snake_case_sin_colision_con_atomos() -> None:
    assert len(IDS) == len(set(IDS))
    assert all(PATRON_ID.match(id_carrera) for id_carrera in IDS)
    assert set(IDS).isdisjoint(TODOS_LOS_ATOMOS)


def test_se_conservan_los_ids_de_v1() -> None:
    assert IDS_CONSERVADOS <= set(IDS)


@pytest.mark.parametrize("id_carrera", IDS)
def test_areas_validas_que_suman_uno(id_carrera: str) -> None:
    areas = por_id(id_carrera)["areas"]
    assert MIN_AREAS <= len(areas) <= MAX_AREAS
    assert set(areas) <= set(atomos.AREAS)
    pesos = [Decimal(str(peso)) for peso in areas.values()]
    assert all(peso > 0 and peso % PASO_PESO == 0 for peso in pesos)
    assert sum(pesos) == Decimal("1")


@pytest.mark.parametrize("id_carrera", IDS)
def test_tres_habilidades_validas_y_contexto_permitido(id_carrera: str) -> None:
    carrera = por_id(id_carrera)
    assert len(set(carrera["habilidades"])) == NUM_HABILIDADES
    assert set(carrera["habilidades"]) <= set(atomos.HABILIDADES)
    assert set(carrera["metas"]) <= set(atomos.METAS)
    assert carrera["rutas"] == ["universitaria"]
    assert carrera["movilidad"] == ["peru"]
    assert carrera["nombre"].strip()


# --- A3: evidencia de cada afirmación ------------------------------------------------


def afirmaciones(carrera: dict) -> set[tuple[str, str]]:
    return (
        {("area", area) for area in carrera["areas"]}
        | {("habilidad", hab) for hab in carrera["habilidades"]}
        | {("meta", meta) for meta in carrera["metas"]}
        | {("ruta", ruta) for ruta in carrera["rutas"]}
        | {("movilidad", mov) for mov in carrera["movilidad"]}
    )


@pytest.mark.parametrize("id_carrera", IDS)
def test_cada_afirmacion_tiene_evidencia_valida(id_carrera: str) -> None:
    carrera = por_id(id_carrera)
    cubiertas = {(ev["campo"], ev["atomo"]) for ev in carrera["evidencias"]}
    assert afirmaciones(carrera) <= cubiertas
    assert cubiertas <= afirmaciones(carrera), "evidencia de algo que la carrera no afirma"
    assert {campo for campo, _ in cubiertas} <= CAMPOS_EVIDENCIA
    errores = [error for ev in carrera["evidencias"] for error in evidencia_valida(ev)]
    assert errores == []


def test_cada_fuente_tiene_url_oficial_uns_y_sha256() -> None:
    for fuente in DATOS["fuentes"].values():
        assert fuente["url"].startswith(vf.PREFIJO_URL_OFICIAL)
        assert re.fullmatch(r"[0-9a-f]{64}", fuente["sha256"])
        assert fuente["titulo"].strip()


# --- A5: fichas generadas ------------------------------------------------------------


def test_fichas_uns_coincide_con_lo_generado_desde_el_json() -> None:
    actual = vf.RUTA_FICHAS.read_text(encoding="utf-8")
    assert actual == vf.generar_fichas(DATOS), "regenera con --generar-fichas"


# --- Normalización de citas (sin PDF) ------------------------------------------------


def test_la_normalizacion_ignora_tildes_mayusculas_espacios_y_guiones_de_fin_de_linea() -> None:
    pagina = "El EGRESADO   diseña sis-\ntemas de\ninformación  y comunica\nresultados."
    assert vf.cita_en_texto("el egresado disena sistemas de informacion", pagina)
    assert vf.cita_en_texto("Diseña sistemas de información y comunica resultados.", pagina)
    assert not vf.cita_en_texto("el egresado programa robots industriales", pagina)


def test_la_normalizacion_no_une_palabras_separadas_por_un_guion_con_espacios() -> None:
    assert vf.cita_en_texto("ciencia - tecnología", "Ciencia – tecnología")
    assert not vf.cita_en_texto("cienciatecnologia", "ciencia - tecnología")


def test_pagina_escaneada_distingue_imagen_de_texto():
    assert vf.pagina_escaneada("")
    assert vf.pagina_escaneada("  \n 12  ")
    assert not vf.pagina_escaneada("Perfil de egreso: " + "el egresado diseña sistemas " * 5)


def test_palabras_de_cuenta_palabras_separadas_por_espacios():
    assert vf.palabras_de("Gestor corporativo;  Gestor de\npolíticas del estado") == 7


def test_descarga_fallida_escribe_pendientes_solo_en_fuentes_pdf(tmp_path, monkeypatch, capsys):
    dir_pdf = tmp_path / "fuentes_pdf"
    monkeypatch.setattr(vf, "DIR_PDF", dir_pdf)

    def descarga_rota(url, destino):
        raise vf.ErrorDescarga(f"sin red en el test: {url}")

    monkeypatch.setattr(vf, "descargar", descarga_rota)
    datos = {
        "fuentes": {"src_x": {"url": vf.PREFIJO_URL_OFICIAL + "x.pdf", "sha256": "0" * 64}},
        "lista_oficial": {"evidencia": {}},
        "carreras": [],
        "excluidas": [],
    }
    monkeypatch.setattr(vf, "todas_las_evidencias", lambda _datos: [])

    assert vf.verificar(datos, con_descarga=True) == 1
    escritos = [ruta for ruta in tmp_path.rglob("*") if ruta.is_file()]
    assert escritos == [dir_pdf / vf.NOMBRE_PENDIENTES]
    assert "x.pdf" in escritos[0].read_text(encoding="utf-8")
    assert "RESULTADO: FALLO" in capsys.readouterr().out


@pytest.mark.parametrize(
    "argumentos",
    [
        ["--descargar", "../docs/x", vf.PREFIJO_URL_OFICIAL + "x.pdf"],
        ["--imagen", "../x", "--paginas", "1"],
        ["--imagen", "src_inventada", "--paginas", "1"],
    ],
)
def test_opciones_con_id_rechazan_ids_que_no_estan_en_el_json(argumentos, monkeypatch, capsys):
    def no_llamar(*_args, **_kwargs):
        raise AssertionError("no debe descargar ni leer PDF con un ID inválido")

    monkeypatch.setattr(vf, "descargar", no_llamar)
    monkeypatch.setattr(vf, "volcar_imagenes", no_llamar)
    with pytest.raises(SystemExit) as salida:
        vf.main(argumentos)
    assert salida.value.code == 2
    assert "ID de fuente desconocido" in capsys.readouterr().err
