"""Pantalla de habilidades (T05b): lista blanca, contrato de la API y turno sin extractor."""

from pathlib import Path
from typing import Any

import pytest

from backend.app import atomos
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias, ResultadoExtraccion
from backend.app.settings import MENSAJE_PETICION_INVALIDA, IaEstado, ModoGemini
from backend.app.validator import validar_formulario_habilidades
from backend.tests.test_api import (
    abrir_app,
    abrir_cliente,
    crear_sesion,
    crear_settings,
    mensaje,
)

SECRETO = "secreto_7c1"
CHIPS_HASTA_HABILIDADES = (
    "interes:informatica",
    "nivel:4",
    "interes:gestion",
    "nivel:3",
    "confirmar",
)
NUNCA = "sin_experiencia"


class ExtractorContador:
    """Doble del extractor: cuenta llamadas y no detecta nada."""

    def __init__(self) -> None:
        self.llamadas = 0

    async def extraer(
        self, fase: str, texto: str, pendiente: dict[str, Any] | None
    ) -> ResultadoExtraccion:
        self.llamadas += 1
        return ResultadoExtraccion({}, IaEstado.MOCK)


async def ir_a_habilidades(cliente: Any) -> str:
    session_id = await crear_sesion(cliente)
    for chip in CHIPS_HASTA_HABILIDADES:
        cuerpo = (await mensaje(cliente, session_id, chip=chip)).json()
    assert cuerpo["progreso"]["fase"] == "HABILIDADES"
    return session_id


async def creencias_de(cliente: Any, session_id: str) -> dict[str, Any]:
    return (await cliente.get(f"/sesion/{session_id}")).json()["creencias"]


def test_validar_descarta_lo_invalido_sin_clamp() -> None:
    crudo = {
        "analisis_logico": 4,
        "programacion_tecnica": 0,
        "comunicacion_oral": NUNCA,
        "trabajo_equipo": 9,
        "creatividad": "mucho",
        "organizacion_liderazgo": -1,
        "telepatia": 3,
    }
    assert validar_formulario_habilidades(crudo) == {
        "analisis_logico": 4,
        "programacion_tecnica": 0,
        "comunicacion_oral": "desconocido",
    }


@pytest.mark.parametrize("crudo", [None, [], "x", {"creatividad": True}])
def test_validar_entrada_rara_no_registra(crudo: Any) -> None:
    assert validar_formulario_habilidades(crudo) == {}


async def test_api_descarta_atomos_y_valores_invalidos(tmp_path: Path) -> None:
    async with abrir_cliente(crear_settings(tmp_path)) as cliente:
        session_id = await ir_a_habilidades(cliente)
        envio = {"analisis_logico": 4, "creatividad": 7, "telepatia": 2}
        assert (await mensaje(cliente, session_id, habilidades=envio)).status_code == 200
        habilidades = (await creencias_de(cliente, session_id))["habilidades"]
    assert habilidades["analisis_logico"] == 4
    assert habilidades["creatividad"] == "desconocido"
    assert set(habilidades) == set(atomos.HABILIDADES)


@pytest.mark.parametrize(
    "envio",
    [
        SECRETO,
        [SECRETO],
        {"creatividad": True},
        {"creatividad": 2.5},
        {"creatividad": None},
        {"creatividad": [SECRETO]},
        {"creatividad": SECRETO * 5},
        {SECRETO * 4: 1},
        {f"{SECRETO}_{n}": 1 for n in range(7)},
    ],
)
async def test_api_tipo_o_tamano_invalido_da_422_sin_eco(tmp_path: Path, envio: Any) -> None:
    async with abrir_cliente(crear_settings(tmp_path)) as cliente:
        session_id = await crear_sesion(cliente)
        respuesta = await mensaje(cliente, session_id, habilidades=envio)
    assert respuesta.status_code == 422
    assert respuesta.json() == {"detalle": MENSAJE_PETICION_INVALIDA}


async def test_sin_experiencia_queda_desconocido_y_no_va_a_prolog(tmp_path: Path) -> None:
    async with abrir_cliente(crear_settings(tmp_path)) as cliente:
        session_id = await ir_a_habilidades(cliente)
        envio = {h: NUNCA for h in atomos.HABILIDADES} | {"analisis_logico": 4}
        await mensaje(cliente, session_id, habilidades=envio)
        creencias = await creencias_de(cliente, session_id)
    assert creencias["habilidades"]["creatividad"] == "desconocido"
    crudo = await PrologRunner().evaluar(creencias)
    trazas = {t["atomo"] for t in crudo["trazas"] if t["tipo"] == "habilidad"}
    assert trazas == {"analisis_logico"}


@pytest.mark.parametrize("fase_previa", [(), CHIPS_HASTA_HABILIDADES[:2]])
async def test_fuera_de_habilidades_es_entrada_vacia(
    tmp_path: Path, fase_previa: tuple[str, ...]
) -> None:
    async with abrir_cliente(crear_settings(tmp_path)) as cliente:
        session_id = await crear_sesion(cliente)
        for chip in fase_previa:
            await mensaje(cliente, session_id, chip=chip)
        antes = await creencias_de(cliente, session_id)
        cuerpo = (
            await mensaje(
                cliente,
                session_id,
                habilidades={"creatividad": 3},
                chip="interes:matematica",
                texto="me gusta el arte",
            )
        ).json()
        assert await creencias_de(cliente, session_id) == antes
    assert cuerpo["accion"] == "PREGUNTAR_FASE"


async def test_un_turno_con_pantalla_no_llama_al_extractor(tmp_path: Path) -> None:
    contador = ExtractorContador()
    deps = Dependencias(evaluador=PrologRunner(), extractor=contador)
    settings = crear_settings(tmp_path, gemini_mode=ModoGemini.MOCK)
    async with abrir_cliente(settings, deps) as cliente:
        session_id = await ir_a_habilidades(cliente)
        cuerpo = (
            await mensaje(
                cliente, session_id, habilidades={"creatividad": 3}, texto="programo bien"
            )
        ).json()
        habilidades = (await creencias_de(cliente, session_id))["habilidades"]
    assert contador.llamadas == 0
    assert cuerpo["progreso"]["fase"] == "CONTEXTO"
    assert habilidades["programacion_tecnica"] == "desconocido"
    pasos = [p["texto"] for p in cuerpo["pasos"]]
    assert "Recibí tus niveles de habilidades y comprobé que eran válidos." in pasos


async def test_la_pantalla_cierra_el_pendiente_y_gana(tmp_path: Path) -> None:
    async with abrir_cliente(crear_settings(tmp_path)) as cliente:
        session_id = await ir_a_habilidades(cliente)
        await mensaje(cliente, session_id, chip="habilidad:creatividad")
        cuerpo = (await mensaje(cliente, session_id, habilidades={"creatividad": 1})).json()
        habilidades = (await creencias_de(cliente, session_id))["habilidades"]
    assert cuerpo["accion"] == "SIGUIENTE_FASE"
    assert habilidades["creatividad"] == 1


@pytest.mark.parametrize("envio", [{}, {"telepatia": 3}, {"creatividad": 9}])
async def test_pantalla_sin_pares_validos_es_entrada_vacia(
    tmp_path: Path, envio: dict[str, int]
) -> None:
    """R1: como un chip inválido (D43): no avanza, no cuenta y no cambia nada."""
    async with abrir_app(crear_settings(tmp_path)) as (app, cliente):
        session_id = await ir_a_habilidades(cliente)
        antes = await app.state.sesiones.estado(session_id)
        cuerpo = (await mensaje(cliente, session_id, habilidades=envio)).json()
        despues = await app.state.sesiones.estado(session_id)
    assert cuerpo["accion"] == "PREGUNTAR_FASE"
    assert cuerpo["progreso"]["fase"] == "HABILIDADES"
    for clave in ("creencias", "omitidos", "control", "pendiente"):
        assert despues.get(clave) == antes.get(clave), clave
