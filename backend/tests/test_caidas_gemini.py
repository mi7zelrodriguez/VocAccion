"""Pruebas de caída de Gemini por la API (A7): el chat sigue, sin error visible, en respaldo."""

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest
from google.genai import errors as genai_errors

from backend.app import gemini_client
from backend.app.gemini_client import ClienteGemini, ExtractorGemini, Peticion, RedactorGemini
from backend.app.main import crear_app
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.settings import IaEstado, ModoGemini, Settings

TEXTOS_A1 = (
    "Me encanta programar y me gusta la matemática",
    "eso es todo",
    "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar",
    "quiero innovar en tecnología, universidad, en Perú",
)
TIMEOUT_PRUEBA_S = 0.05
LATENCIA_S = 15.0
CLAVE_INVALIDA = genai_errors.ClientError(
    400, {"error": {"code": 400, "message": "API key not valid", "status": "INVALID_ARGUMENT"}}
)
ENUM_INVENTADO = json.dumps(
    {
        "intereses": [{"area": "astrologia", "nivel": 4}],
        "habilidades": [],
        "contexto": {"metas": [], "formacion": "no_indica", "movilidad": "no_indica"},
        "ambiguedades": [],
        "omitido_explicitamente": False,
    }
)
REDACCION_BUENA = "Cuéntame un poco más, por favor."


class TransporteCaido:
    """Falla según el escenario; el redactor puede responder bien (fallo solo del extractor)."""

    def __init__(self, extractor: Any, redactor: Any) -> None:
        self.respuestas = {
            gemini_client.TAREA_EXTRACTOR: extractor,
            gemini_client.TAREA_REDACTOR: redactor,
        }

    async def generar(self, modelo: str, peticion: Peticion) -> str:
        respuesta = self.respuestas[peticion.tarea]
        if isinstance(respuesta, BaseException):
            raise respuesta
        if isinstance(respuesta, float):
            await asyncio.sleep(respuesta)
        return str(respuesta)

    async def listar_modelos(self) -> set[str]:
        return set()


async def _sin_espera(segundos: float) -> None:
    return None


ESCENARIOS = {
    "clave_invalida": (CLAVE_INVALIDA, CLAVE_INVALIDA),
    "red_cortada": (httpx.ConnectError("sin red"), httpx.ConnectError("sin red")),
    "json_roto": ("{esto no es json", REDACCION_BUENA),
    "enum_inventado": (ENUM_INVENTADO, REDACCION_BUENA),
    "latencia_15_s": (LATENCIA_S, LATENCIA_S),
}


@asynccontextmanager
async def abrir_cliente(
    tmp_path: Path, transporte: TransporteCaido
) -> AsyncIterator[httpx.AsyncClient]:
    gemini = ClienteGemini(transporte, "modelo-a", "modelo-b", dormir=_sin_espera)
    deps = Dependencias(
        evaluador=PrologRunner(),
        extractor=ExtractorGemini(gemini),
        redactor=RedactorGemini(gemini),
    )
    settings = Settings(
        _env_file=None, ruta_sesiones=tmp_path / "sesiones.sqlite", gemini_mode=ModoGemini.LIVE
    )
    app = crear_app(settings, deps)
    async with app.router.lifespan_context(app):
        asgi = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=asgi, base_url="http://test") as cliente:
            yield cliente


@pytest.mark.parametrize("escenario", list(ESCENARIOS))
async def test_a7_el_chat_sigue_en_respaldo(
    escenario: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Latencia de 15 s simulada: los plazos se acortan para no esperar de verdad.
    monkeypatch.setattr(gemini_client, "TIMEOUT_EXTRACTOR_S", TIMEOUT_PRUEBA_S)
    monkeypatch.setattr(gemini_client, "TIMEOUT_REDACTOR_S", TIMEOUT_PRUEBA_S)
    async with abrir_cliente(tmp_path, TransporteCaido(*ESCENARIOS[escenario])) as cliente:
        sesion = await cliente.post("/sesion")
        assert sesion.status_code == 200
        session_id = sesion.json()["session_id"]
        for texto in TEXTOS_A1:
            respuesta = await cliente.post(
                "/mensaje", json={"session_id": session_id, "texto": texto}
            )
            assert respuesta.status_code == 200
            cuerpo = respuesta.json()
            assert cuerpo["ia_estado"] == IaEstado.RESPALDO.value
            assert "Traceback" not in cuerpo["mensaje"] and "detalle" not in cuerpo
            assert "astrologia" not in json.dumps(cuerpo)
        assert cuerpo["accion"] == "MOSTRAR_RESULTADOS"
        assert cuerpo["resultados"]["nucleo"][0]["carrera"] == "ing_sistemas"
        creencias = (await cliente.get(f"/sesion/{session_id}")).json()["creencias"]
        assert creencias["intereses"]["informatica"] == 4
        salud = await cliente.get("/salud")
        assert salud.status_code == 200


@pytest.mark.parametrize("escenario", ["clave_invalida", "red_cortada", "latencia_15_s"])
async def test_t11_redactor_caido_en_resultados_usa_la_plantilla_rellenada(
    escenario: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """E4: Gemini redacta la introducción de los resultados; si cae, sale la plantilla con los
    marcadores ya sustituidos por los datos de Prolog (nunca un `{tipo:id}` a la vista)."""
    monkeypatch.setattr(gemini_client, "TIMEOUT_EXTRACTOR_S", TIMEOUT_PRUEBA_S)
    monkeypatch.setattr(gemini_client, "TIMEOUT_REDACTOR_S", TIMEOUT_PRUEBA_S)
    async with abrir_cliente(tmp_path, TransporteCaido(*ESCENARIOS[escenario])) as cliente:
        session_id = (await cliente.post("/sesion")).json()["session_id"]
        for texto in TEXTOS_A1:
            cuerpo = (
                await cliente.post("/mensaje", json={"session_id": session_id, "texto": texto})
            ).json()
    assert cuerpo["accion"] == "MOSTRAR_RESULTADOS"
    nombre = cuerpo["resultados"]["nucleo"][0]["nombre"]
    assert cuerpo["mensaje"].startswith(("Tu carrera más cercana: ", "Tus carreras más cercanas: "))
    assert f"{nombre} (" in cuerpo["mensaje"]
    assert "{" not in cuerpo["mensaje"] and "}" not in cuerpo["mensaje"]
