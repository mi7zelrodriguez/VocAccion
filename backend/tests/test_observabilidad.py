"""T07: trace_id, líneas de log sin texto del estudiante, plazo de IA y swipl solo si hace falta."""

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

import pytest

from backend.app.gemini_client import ClienteGemini, ExtractorGemini, Peticion, RedactorGemini
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.settings import CABECERA_TRACE, VARIABLES_TRAZADO, Settings
from backend.tests.test_api import abrir_app, crear_sesion, crear_settings, mensaje
from scripts.verificar_entorno import Estado, evaluar_trazado

CANARIA = "zqxcanaria7f3a9"
NODOS = (
    "entrada",
    "percibir",
    "agente_intereses.extraer",
    "agente_intereses.validar",
    "agente_intereses.razonar_prolog",
    "agente_intereses.proponer",
    "integrador",
    "redactor",
)
PLAZO_CORTO_S = 0.3
MARGEN_S = 2.0
LENTITUD_S = 30.0


async def test_a2_logs_del_turno_sin_texto_y_con_datos(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("DEBUG")
    async with abrir_app(crear_settings(tmp_path)) as (_, cliente):
        session_id = await crear_sesion(cliente)
        caplog.clear()
        respuesta = await mensaje(cliente, session_id, texto=f"me encanta programar {CANARIA}")
    lineas = [r.getMessage() for r in caplog.records]
    assert CANARIA not in caplog.text
    for nodo in NODOS:
        assert any(x.startswith(f"nodo={nodo} ms=") for x in lineas), nodo
    turno = next(x for x in lineas if x.startswith("turno "))
    for campo in ("fase=", "accion=", "ms_total=", "ia_estado=off", "modelo=", "respaldo=no"):
        assert campo in turno
    assert f"session_id={session_id}" in turno
    assert any(x.startswith("prolog_llamada ms=") for x in lineas)
    traza = respuesta.headers[CABECERA_TRACE]
    propias = [r for r in caplog.records if r.name.startswith("backend.")]
    assert {r.trace_id for r in propias} == {traza}


async def test_a3_toda_respuesta_lleva_un_trace_id_distinto(tmp_path: Path) -> None:
    async with abrir_app(crear_settings(tmp_path)) as (_, cliente):
        respuestas = [
            await cliente.post("/sesion"),
            await cliente.get("/no-existe"),
            await cliente.post("/mensaje", json={"raro": 1}),
            await cliente.get("/etiquetas"),
        ]
    trazas = [r.headers[CABECERA_TRACE] for r in respuestas]
    assert len(set(trazas)) == len(trazas)


class TransporteLento:
    """Nunca contesta a tiempo."""

    async def generar(self, modelo: str, peticion: Peticion) -> str:
        await asyncio.sleep(LENTITUD_S)
        return "{}"

    async def listar_modelos(self) -> set[str]:
        return set()


async def test_a11_plazo_de_ia_por_turno(tmp_path: Path) -> None:
    cliente_ia = ClienteGemini(TransporteLento(), "principal", "respaldo")
    deps = Dependencias(
        evaluador=PrologRunner(),
        extractor=ExtractorGemini(cliente_ia),
        redactor=RedactorGemini(cliente_ia),
    )
    settings = crear_settings(tmp_path, plazo_ia_turno_s=PLAZO_CORTO_S)
    async with abrir_app(settings, deps) as (_, cliente):
        respuesta = await cliente.post("/sesion")
        session_id = respuesta.json()["session_id"]
        inicio = time.monotonic()
        respuesta = await mensaje(cliente, session_id, texto="me encanta programar")
        duracion = time.monotonic() - inicio
    assert respuesta.status_code == 200
    assert respuesta.json()["ia_estado"] == "respaldo"
    assert duracion < PLAZO_CORTO_S + MARGEN_S


async def test_la_cache_del_extractor_no_guarda_el_texto() -> None:
    class Transporte(TransporteLento):
        async def generar(self, modelo: str, peticion: Peticion) -> str:
            return (
                '{"intereses": [], "habilidades": [], "contexto": {"metas": [],'
                ' "formacion": "no_indica", "movilidad": "no_indica"},'
                ' "ambiguedades": [], "omitido_explicitamente": false}'
            )

    extractor = ExtractorGemini(ClienteGemini(Transporte(), "principal"))
    await extractor.extraer("INTERESES", CANARIA, None)
    assert extractor._cache
    assert CANARIA not in repr(list(extractor._cache))


class EvaluadorEspia:
    def __init__(self) -> None:
        self.llamadas: list[dict[str, Any]] = []
        self._real = PrologRunner()

    async def evaluar(self, creencias: dict[str, Any]) -> Any:
        self.llamadas.append(creencias)
        return await self._real.evaluar(creencias)


async def test_a12_sin_registro_no_se_lanza_swipl(tmp_path: Path) -> None:
    espia = EvaluadorEspia()
    async with abrir_app(crear_settings(tmp_path), Dependencias(evaluador=espia)) as (_, cliente):
        session_id = await crear_sesion(cliente)
        sin_registro = (await mensaje(cliente, session_id, texto="hola")).json()
        assert espia.llamadas == []
        assert all("Consulté a Prolog" not in p["texto"] for p in sin_registro["pasos"])
        con_registro = (await mensaje(cliente, session_id, texto="me encanta programar")).json()
        assert len(espia.llamadas) == 1
        assert any("Consulté a Prolog" in p["texto"] for p in con_registro["pasos"])
        despues = (await mensaje(cliente, session_id, texto="hola")).json()
        assert len(espia.llamadas) == 1  # la cobertura del turno anterior no reaparece
        assert all("Consulté a Prolog" not in p["texto"] for p in despues["pasos"])


@pytest.mark.parametrize(
    ("entorno", "activo"),
    [
        ({}, False),
        ({"LANGSMITH_TRACING": "false"}, False),
        ({"LANGSMITH_TRACING": "true"}, True),
        ({"LANGCHAIN_TRACING_V2": "1"}, True),
        ({"LANGSMITH_TRACING": "false", "LANGCHAIN_TRACING_V2": "true"}, True),
    ],
)
def test_trazado_externo_desde_settings(
    monkeypatch: pytest.MonkeyPatch, entorno: dict[str, str], activo: bool
) -> None:
    for variable in VARIABLES_TRAZADO:
        monkeypatch.delenv(variable, raising=False)
    for variable, valor in entorno.items():
        monkeypatch.setenv(variable, valor)
    assert Settings(_env_file=None).trazado_externo is activo
    esperado = Estado.AVISO if activo else Estado.OK
    assert evaluar_trazado(activo).estado is esperado


def test_configurar_logging_incluye_trace_id() -> None:
    from backend.app.log_config import FORMATO_LOG, configurar_logging

    configurar_logging("INFO")
    registro = logging.getLogger("x").makeRecord("x", 20, __file__, 1, "m", (), None)
    assert "trace_id=-" in logging.Formatter(FORMATO_LOG).format(registro)
