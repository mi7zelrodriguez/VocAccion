"""T07 A1: ni el texto del estudiante ni los fragmentos de extracción quedan en el SQLite."""

import asyncio
import json
from pathlib import Path
from typing import Any

import aiosqlite
import pytest

from backend.app.gemini_client import ExtractorMock, RedactorMock
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.sesiones import limpiar_estado
from backend.app.settings import MENSAJE_ERROR_INTERNO, ModoGemini
from backend.tests.test_api import abrir_app, crear_sesion, crear_settings, mensaje

CANARIA = "zqxcanaria7f3a9"
ACTIVIDAD = "zqxactividad5b1c2"
TEXTO = f"me encanta programar {CANARIA}"


def en_disco(carpeta: Path, frase: str) -> list[str]:
    """Archivos de la base (incluido el -wal) que contienen los bytes de la frase."""
    archivos = list(carpeta.glob("sesiones.sqlite*"))
    assert archivos
    return [a.name for a in archivos if frase.encode() in a.read_bytes()]


def deps_mock(tmp_path: Path) -> Dependencias:
    """Extractor mock cuyo dorado trae una actividad_concreta reconocible."""
    dorado = {
        "intereses": [{"area": "informatica", "nivel": 4, "actividad_concreta": ACTIVIDAD}],
        "habilidades": [],
        "contexto": {"metas": [], "formacion": "no_indica", "movilidad": "no_indica"},
        "ambiguedades": [ACTIVIDAD],
        "omitido_explicitamente": False,
    }
    ruta = tmp_path / "dorados.json"
    ruta.write_text(json.dumps({"dorados": {TEXTO: dorado}}), encoding="utf-8")
    return Dependencias(
        evaluador=PrologRunner(), extractor=ExtractorMock(ruta), redactor=RedactorMock()
    )


@pytest.mark.parametrize("modo", [ModoGemini.OFF, ModoGemini.MOCK])
async def test_a1_el_texto_no_llega_al_disco(tmp_path: Path, modo: ModoGemini) -> None:
    deps = deps_mock(tmp_path) if modo is ModoGemini.MOCK else None
    async with abrir_app(crear_settings(tmp_path, gemini_mode=modo), deps) as (_, cliente):
        session_id = await crear_sesion(cliente)
        respuesta = await mensaje(cliente, session_id, texto=TEXTO)
        assert respuesta.status_code == 200
        if modo is ModoGemini.MOCK:
            assert respuesta.json()["ia_estado"] == "mock"
        assert en_disco(tmp_path, CANARIA) == []
        assert en_disco(tmp_path, ACTIVIDAD) == []
    assert en_disco(tmp_path, CANARIA) == []


class EvaluadorRoto:
    """Falla con un error no previsto, con el texto del estudiante en el mensaje."""

    async def evaluar(self, creencias: dict[str, Any]) -> Any:
        raise RuntimeError(f"fallo {CANARIA}")


async def test_un_turno_que_falla_tampoco_deja_el_texto(tmp_path: Path) -> None:
    deps = Dependencias(evaluador=EvaluadorRoto())
    async with abrir_app(crear_settings(tmp_path), deps) as (_, cliente):
        session_id = await crear_sesion(cliente)
        respuesta = await mensaje(cliente, session_id, texto=TEXTO)
        assert respuesta.status_code == 500
        assert respuesta.json() == {"detalle": MENSAJE_ERROR_INTERNO}
        assert en_disco(tmp_path, CANARIA) == []


class EvaluadorColgado:
    """Se queda dentro del turno hasta que cancelan la petición."""

    def __init__(self) -> None:
        self.dentro = asyncio.Event()

    async def evaluar(self, creencias: dict[str, Any]) -> Any:
        self.dentro.set()
        await asyncio.Event().wait()


async def checkpoints(ruta: Path) -> int:
    async with aiosqlite.connect(ruta) as conexion:
        cursor = await conexion.execute("SELECT COUNT(*) FROM checkpoints")
        return (await cursor.fetchone())[0]


PLAZO_ESPERA_S = 5.0
PAUSA_SONDEO_S = 0.01


async def esperar_checkpoint_nuevo(base: Path, antes: int, plazo_s: float) -> None:
    """Sondea hasta que haya un checkpoint más; al vencer el plazo falla en vez de colgarse."""
    try:
        async with asyncio.timeout(plazo_s):
            while await checkpoints(base) == antes:
                await asyncio.sleep(PAUSA_SONDEO_S)
    except TimeoutError:
        pytest.fail(f"no apareció un checkpoint nuevo en {plazo_s} s")


async def test_la_espera_de_checkpoint_falla_con_mensaje_si_no_llega(tmp_path: Path) -> None:
    base = tmp_path / "sesiones.sqlite"
    async with abrir_app(crear_settings(tmp_path)) as (_, cliente):
        await crear_sesion(cliente)
        with pytest.raises(pytest.fail.Exception, match="no apareció un checkpoint nuevo"):
            await esperar_checkpoint_nuevo(base, await checkpoints(base), plazo_s=0.05)


async def test_una_peticion_cancelada_tampoco_deja_el_texto(tmp_path: Path) -> None:
    evaluador = EvaluadorColgado()
    base = tmp_path / "sesiones.sqlite"
    deps = Dependencias(evaluador=evaluador)
    async with abrir_app(crear_settings(tmp_path), deps) as (_, cliente):
        session_id = await crear_sesion(cliente)
        antes = await checkpoints(base)
        turno = asyncio.create_task(mensaje(cliente, session_id, texto=TEXTO))
        await asyncio.wait_for(evaluador.dentro.wait(), PLAZO_ESPERA_S)
        turno.cancel()
        with pytest.raises(asyncio.CancelledError):
            await turno
        # Sin checkpoint nuevo no se probaría nada.
        await esperar_checkpoint_nuevo(base, antes, PLAZO_ESPERA_S)
        assert en_disco(tmp_path, CANARIA) == []
    assert en_disco(tmp_path, CANARIA) == []


def test_limpiar_estado_es_pura_y_quita_texto_y_fragmentos() -> None:
    original = {
        "entrada": {"texto": CANARIA, "chip": None, "extraccion": {"x": CANARIA}},
        "propuestas": {"intereses": {"extraccion": {"a": CANARIA}, "registro": []}},
        "creencias": {"intereses": {"informatica": 4}},
        "__start__": {"entrada": {"texto": CANARIA}},
    }
    copia = json.loads(json.dumps(original))
    limpio = limpiar_estado(original)
    assert original == copia
    assert CANARIA not in json.dumps(limpio)
    assert limpio["creencias"] == original["creencias"]
    assert limpio["propuestas"]["intereses"] == {"registro": []}


async def test_t13_texto_en_resultados_no_llega_al_disco(tmp_path: Path) -> None:
    """A12 (T13): el texto escrito tras los resultados pasa por los agentes y no se guarda."""
    textos = (
        "Me encanta programar y me gusta la matemática",
        "eso es todo",
        "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar",
        "quiero innovar en tecnología, universidad, en Perú",
    )
    async with abrir_app(crear_settings(tmp_path)) as (_, cliente):
        session_id = await crear_sesion(cliente)
        for texto in textos:
            await mensaje(cliente, session_id, texto=texto)
        respuesta = await mensaje(
            cliente, session_id, texto=f"ya no me gusta la matemática {CANARIA}"
        )
        assert respuesta.status_code == 200
        assert respuesta.json()["accion"] == "MOSTRAR_RESULTADOS"
        assert en_disco(tmp_path, CANARIA) == []
    assert en_disco(tmp_path, CANARIA) == []
