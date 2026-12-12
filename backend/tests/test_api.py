"""Tests de la API: recorrido real con swipl, concurrencia, persistencia, errores y borrado."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import aiosqlite
import httpx
import pytest
from fastapi import FastAPI
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from backend.app.main import _abrir_checkpointer, crear_app
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.settings import (
    MAX_LARGO_MENSAJE,
    MENSAJE_ERROR_INTERNO,
    MENSAJE_PETICION_INVALIDA,
    MENSAJE_SIN_SESION,
    Settings,
)

FASES = ["INTERESES", "HABILIDADES", "CONTEXTO", "RESULTADOS"]
TIMEOUT_CORTO_S = 1.0
RECURSION_LIMIT_INSUFICIENTE = 3
CODIGO_SIN_SESION = 404
SECRETO = "SECRETO_DEL_ESTUDIANTE_7c1"
IDS_FALSOS = 50
LINEAS_BIENVENIDA = 2
TEXTOS_A1 = (
    "Me encanta programar y me gusta la matemática",
    "eso es todo",
    "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar",
    "quiero innovar en tecnología, universidad, en Perú",
)
# A2: el mismo recorrido solo con chips.
CHIPS_A2 = (
    "interes:informatica",
    "nivel:4",
    "interes:matematica",
    "nivel:3",
    "confirmar",
    "habilidad:analisis_logico",
    "nivel:4",
    "habilidad:programacion_tecnica",
    "nivel:3",
    "habilidad:trabajo_equipo",
    "nivel:3",
    "meta:innovar_tecnologia",
    "formacion:universitaria",
    "movilidad:peru",
    "continuar",
)
BASE_A1 = 0.7229
OTRAS_CARRERAS = {"enfermeria", "administracion", "comunicacion_social", "diseno_grafico"}
CHIPS_INTERESES = [
    "interes:matematica",
    "interes:informatica",
    "interes:comunicacion",
    "interes:ciencias_naturales",
    "interes:gestion",
    "interes:arte_diseno",
    "omitir",
]


def crear_settings(tmp_path: Path, **valores: Any) -> Settings:
    """Settings aislados del .env real, con la base SQLite en tmp_path."""
    return Settings(_env_file=None, ruta_sesiones=tmp_path / "sesiones.sqlite", **valores)


@asynccontextmanager
async def abrir_app(
    settings: Settings, deps: Dependencias | None = None
) -> AsyncIterator[tuple[FastAPI, httpx.AsyncClient]]:
    """Arranca la app con su lifespan y devuelve la app y un cliente HTTP en proceso."""
    app = crear_app(settings, deps)
    async with app.router.lifespan_context(app):
        transporte = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transporte, base_url="http://test") as cliente:
            yield app, cliente


@asynccontextmanager
async def abrir_cliente(
    settings: Settings, deps: Dependencias | None = None
) -> AsyncIterator[httpx.AsyncClient]:
    """Como abrir_app, cuando el test solo necesita el cliente."""
    async with abrir_app(settings, deps) as (_, cliente):
        yield cliente


async def crear_sesion(cliente: httpx.AsyncClient) -> str:
    respuesta = await cliente.post("/sesion")
    assert respuesta.status_code == 200
    return respuesta.json()["session_id"]


async def mensaje(cliente: httpx.AsyncClient, session_id: str, **cuerpo: Any) -> httpx.Response:
    return await cliente.post("/mensaje", json={"session_id": session_id, **cuerpo})


async def fase_de(cliente: httpx.AsyncClient, session_id: str) -> str:
    return (await cliente.get(f"/sesion/{session_id}")).json()["fase"]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return crear_settings(tmp_path)


async def test_crear_sesion_empieza_en_bienvenida(settings: Settings) -> None:
    async with abrir_cliente(settings) as cliente:
        cuerpo = (await cliente.post("/sesion")).json()
        assert set(cuerpo) == {"session_id", "mensaje", "chips", "progreso", "pasos"}
        assert [chip["id"] for chip in cuerpo["chips"]] == CHIPS_INTERESES
        assert all(chip["texto"] for chip in cuerpo["chips"])
        # Bienvenida breve (ronda 2 de T05): el aviso de datos personales va en la interfaz.
        assert len(cuerpo["mensaje"].splitlines()) <= LINEAS_BIENVENIDA
        assert "5 carreras" in cuerpo["mensaje"]
        assert [paso["agente"] for paso in cuerpo["pasos"]] == ["Entrada", "Integrador", "Redactor"]
        assert cuerpo["progreso"] == {"fase": "BIENVENIDA", "paso": 0, "total": 4}
        estado = (await cliente.get(f"/sesion/{cuerpo['session_id']}")).json()
        assert estado == {"session_id": cuerpo["session_id"], "fase": "BIENVENIDA", "creencias": {}}


def comprobar_resultados_a1(cuerpo: dict[str, Any]) -> None:
    """ing_sistemas en el núcleo con base 0.7229 y las otras 4 en insuficientes."""
    assert cuerpo["accion"] == "MOSTRAR_RESULTADOS"
    resultados = cuerpo["resultados"]
    assert set(resultados) == {"nucleo", "contexto", "fuentes", "insuficientes", "avisos"}
    assert [(i["carrera"], i["base"]) for i in resultados["nucleo"]] == [("ing_sistemas", BASE_A1)]
    assert {item["carrera"] for item in resultados["insuficientes"]} == OTRAS_CARRERAS
    assert resultados["nucleo"][0]["nota"] is None  # los null anidados se conservan
    assert "Ingeniería de Sistemas" in cuerpo["mensaje"]
    assert cuerpo["chips"] == []


async def test_recorrido_a1_por_texto_con_swipl_real(settings: Settings) -> None:
    """A1: cuatro POST /mensaje en texto llegan a resultados con swipl real."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        for numero, (fase, texto) in enumerate(zip(FASES, TEXTOS_A1, strict=True), start=1):
            respuesta = await mensaje(cliente, session_id, texto=texto)
            assert respuesta.status_code == 200
            cuerpo = respuesta.json()
            assert cuerpo["progreso"] == {"fase": fase, "paso": numero, "total": 4}
            assert cuerpo["ia_estado"] == "off"
            if numero < len(FASES):
                assert "resultados" not in cuerpo
        comprobar_resultados_a1(cuerpo)
        creencias = (await cliente.get(f"/sesion/{session_id}")).json()["creencias"]
        assert creencias["intereses_confirmados"] is True
        assert "control" not in creencias


async def test_recorrido_a2_solo_con_chips(settings: Settings) -> None:
    """A2: el mismo recorrido solo con chips llega a RESULTADOS."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        for chip in CHIPS_A2:
            respuesta = await mensaje(cliente, session_id, chip=chip)
            assert respuesta.status_code == 200
            ofrecidos = [c["id"] for c in respuesta.json()["chips"]]
            assert len(ofrecidos) == len(set(ofrecidos))
        comprobar_resultados_a1(respuesta.json())


async def test_chip_tambien_avanza(settings: Settings) -> None:
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        cuerpo = (await mensaje(cliente, session_id, chip="interes:gestion")).json()
        assert await fase_de(cliente, session_id) == "INTERESES"
        assert cuerpo["accion"] == "PREGUNTAR_ACLARACION"
        assert [chip["id"] for chip in cuerpo["chips"]] == [f"nivel:{n}" for n in range(5)]


async def test_chip_fuera_de_contexto_no_avanza(settings: Settings) -> None:
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        for chip in ("continuar", "nivel:2", "interes:astrologia"):
            cuerpo = (await mensaje(cliente, session_id, chip=chip)).json()
            assert cuerpo["accion"] == "PREGUNTAR_FASE"
        assert await fase_de(cliente, session_id) == "BIENVENIDA"


async def test_sin_texto_ni_chip_responde_200_sin_avanzar(settings: Settings) -> None:
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        for cuerpo in ({}, {"texto": "   "}, {"texto": None, "chip": None}):
            respuesta = await mensaje(cliente, session_id, **cuerpo)
            assert respuesta.status_code == 200
            assert respuesta.json()["accion"] == "PREGUNTAR_FASE"
        assert await fase_de(cliente, session_id) == "BIENVENIDA"


async def test_sesiones_concurrentes_intercaladas_no_se_mezclan(settings: Settings) -> None:
    """A2: dos sesiones con turnos simultáneos e intercalados."""
    async with abrir_cliente(settings) as cliente:
        sesion_a, sesion_b = await crear_sesion(cliente), await crear_sesion(cliente)
        await mensaje(cliente, sesion_a, texto=TEXTOS_A1[0])
        for numero in (1, 2):
            await asyncio.gather(
                mensaje(cliente, sesion_a, texto=TEXTOS_A1[numero]),
                mensaje(cliente, sesion_b, texto=TEXTOS_A1[numero - 1]),
            )
        assert await fase_de(cliente, sesion_a) == "CONTEXTO"
        assert await fase_de(cliente, sesion_b) == "HABILIDADES"


async def test_turnos_simultaneos_de_la_misma_sesion_no_se_pisan(settings: Settings) -> None:
    """A2: el candado por sesión ejecuta los turnos uno tras otro."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        respuestas = await asyncio.gather(
            *(mensaje(cliente, session_id, texto="x") for _ in range(3))
        )
        assert all(respuesta.status_code == 200 for respuesta in respuestas)
        # Tres mensajes sin sentido en serie: 2 repreguntas y el aviso que pasa de fase.
        assert await fase_de(cliente, session_id) == "HABILIDADES"


async def test_sesion_sobrevive_al_reinicio_de_la_app(settings: Settings) -> None:
    """A3: otra app sobre la misma base SQLite continúa la sesión."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        await mensaje(cliente, session_id, texto=TEXTOS_A1[0])
        await mensaje(cliente, session_id, texto=TEXTOS_A1[1])
    async with abrir_cliente(settings) as cliente:
        assert await fase_de(cliente, session_id) == "HABILIDADES"
        respuesta = await mensaje(cliente, session_id, texto=TEXTOS_A1[2])
        assert respuesta.json()["progreso"]["fase"] == "CONTEXTO"


async def test_timeout_de_swipl_no_rompe_la_sesion(settings: Settings, tmp_path: Path) -> None:
    """A4: swipl excede el tiempo; respuesta amable, sin temporales y otro turno posible."""
    modulo = tmp_path / "bucle.pl"
    modulo.write_text("ejecutar_evaluacion(_) :- repeat, fail.\n", encoding="utf-8")
    dir_hechos = tmp_path / "hechos"
    dir_hechos.mkdir()
    runner = PrologRunner(modulos=[modulo], timeout_s=TIMEOUT_CORTO_S, dir_temporal=dir_hechos)
    async with abrir_cliente(settings, Dependencias(evaluador=runner)) as cliente:
        session_id = await crear_sesion(cliente)
        for texto in TEXTOS_A1:
            respuesta = await mensaje(cliente, session_id, texto=texto)
        assert respuesta.status_code == 200
        assert "intenta" in respuesta.json()["mensaje"].lower()
        assert "resultados" not in respuesta.json()
        otra = await mensaje(cliente, session_id, texto="otra vez")
        assert otra.status_code == 200
        assert otra.json()["progreso"]["fase"] == "RESULTADOS"
    assert list(dir_hechos.iterdir()) == []


async def test_recursion_limit_de_settings_se_aplica(tmp_path: Path) -> None:
    """A5: un límite insuficiente en settings corta el turno con un 500 genérico."""
    settings = crear_settings(tmp_path, recursion_limit=RECURSION_LIMIT_INSUFICIENTE)
    async with abrir_cliente(settings) as cliente:
        respuesta = await cliente.post("/sesion")
        assert respuesta.status_code == 500
        assert respuesta.json() == {"detalle": MENSAJE_ERROR_INTERNO}
        assert "Traceback" not in respuesta.text


async def test_delete_borra_la_sesion(settings: Settings) -> None:
    """A7: tras DELETE, GET y POST /mensaje dan 404."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        await mensaje(cliente, session_id, texto="hola")
        assert (await cliente.delete(f"/sesion/{session_id}")).status_code == 204
        assert (await cliente.get(f"/sesion/{session_id}")).status_code == CODIGO_SIN_SESION
        respuesta = await mensaje(cliente, session_id, texto="hola")
        assert respuesta.status_code == CODIGO_SIN_SESION
        assert (await cliente.delete(f"/sesion/{session_id}")).status_code == CODIGO_SIN_SESION


async def test_sesion_inexistente_da_404(settings: Settings) -> None:
    async with abrir_cliente(settings) as cliente:
        assert (await mensaje(cliente, "no-existe", texto="hola")).status_code == 404
        assert (await cliente.get("/sesion/no-existe")).status_code == 404


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"texto": SECRETO + "a" * MAX_LARGO_MENSAJE},
        {"chip": SECRETO + "a" * MAX_LARGO_MENSAJE},
        {"texto": [SECRETO]},
        {"texto": {"valor": SECRETO}},
        {"texto": "hola", SECRETO: 1},
    ],
)
async def test_cuerpo_invalido_da_422_sin_eco(settings: Settings, cuerpo: dict[str, Any]) -> None:
    """R1: el 422 tiene un texto fijo y no devuelve nada de lo enviado."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        respuesta = await mensaje(cliente, session_id, **cuerpo)
        assert respuesta.status_code == 422
        assert respuesta.json() == {"detalle": MENSAJE_PETICION_INVALIDA}
        assert SECRETO not in respuesta.text


@pytest.mark.parametrize(
    "contenido",
    [
        '{"session_id": "x", "texto": "' + SECRETO,
        "texto=" + SECRETO,
        '["' + SECRETO + '"]',
    ],
)
async def test_json_mal_formado_da_422_sin_eco(settings: Settings, contenido: str) -> None:
    async with abrir_cliente(settings) as cliente:
        respuesta = await cliente.post(
            "/mensaje", content=contenido, headers={"content-type": "application/json"}
        )
        assert respuesta.status_code == 422
        assert respuesta.json() == {"detalle": MENSAJE_PETICION_INVALIDA}
        assert SECRETO not in respuesta.text


@pytest.mark.parametrize("session_id", [12345, [SECRETO], {"id": SECRETO}, None])
async def test_session_id_de_tipo_invalido_da_422_sin_eco(
    settings: Settings, session_id: Any
) -> None:
    async with abrir_cliente(settings) as cliente:
        respuesta = await cliente.post("/mensaje", json={"session_id": session_id, "texto": "a"})
        assert respuesta.status_code == 422
        assert respuesta.json() == {"detalle": MENSAJE_PETICION_INVALIDA}
        assert SECRETO not in respuesta.text


async def test_session_id_inexistente_da_404_sin_eco(settings: Settings) -> None:
    """El 404 tiene la misma forma {"detalle": texto fijo} y no repite el id enviado."""
    async with abrir_cliente(settings) as cliente:
        respuestas = [
            await mensaje(cliente, SECRETO, texto=SECRETO),
            await cliente.get(f"/sesion/{SECRETO}"),
            await cliente.delete(f"/sesion/{SECRETO}"),
        ]
        for respuesta in respuestas:
            assert respuesta.status_code == 404
            assert respuesta.json() == {"detalle": MENSAJE_SIN_SESION}
            assert SECRETO not in respuesta.text


async def test_ruta_desconocida_usa_la_forma_detalle(settings: Settings) -> None:
    async with abrir_cliente(settings) as cliente:
        respuesta = await cliente.get(f"/{SECRETO}")
        assert respuesta.status_code == 404
        assert set(respuesta.json()) == {"detalle"}
        assert SECRETO not in respuesta.text


# --- R2: candados ---


async def test_ids_falsos_no_dejan_candados(settings: Settings) -> None:
    async with abrir_app(settings) as (app, cliente):
        session_id = await crear_sesion(cliente)
        for numero in range(IDS_FALSOS):
            falso = f"falso-{numero}"
            await mensaje(cliente, falso, texto="hola")
            await cliente.get(f"/sesion/{falso}")
            await cliente.delete(f"/sesion/{falso}")
        assert list(app.state.sesiones.candados) == [session_id]


async def test_delete_libera_el_candado(settings: Settings) -> None:
    async with abrir_app(settings) as (app, cliente):
        session_id = await crear_sesion(cliente)
        await mensaje(cliente, session_id, texto="hola")
        await cliente.delete(f"/sesion/{session_id}")
        assert app.state.sesiones.candados == {}


async def test_delete_concurrente_con_turnos_no_deja_candado(settings: Settings) -> None:
    """Turnos en espera durante un DELETE terminan en 200 (antes) o 404 (después)."""
    async with abrir_app(settings) as (app, cliente):
        session_id = await crear_sesion(cliente)
        respuestas = await asyncio.gather(
            mensaje(cliente, session_id, texto="a"),
            cliente.delete(f"/sesion/{session_id}"),
            mensaje(cliente, session_id, texto="b"),
            mensaje(cliente, session_id, texto="c"),
        )
        assert {respuesta.status_code for respuesta in respuestas} <= {200, 204, 404}
        assert respuestas[1].status_code == 204
        assert app.state.sesiones.candados == {}
        assert (await cliente.get(f"/sesion/{session_id}")).status_code == 404


async def test_tras_reiniciar_turnos_simultaneos_siguen_en_serie(settings: Settings) -> None:
    """Sin candados en memoria (app nueva), dos turnos de una sesión no corren a la vez."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
    async with abrir_app(settings) as (app, cliente):
        assert app.state.sesiones.candados == {}
        await asyncio.gather(*(mensaje(cliente, session_id, texto="x") for _ in range(3)))
        assert await fase_de(cliente, session_id) == "HABILIDADES"


# --- R4: serializador estricto ---


@dataclass
class TipoAjeno:
    """Tipo fuera de la lista segura de LangGraph."""

    valor: int = 1


async def test_checkpointer_usa_msgpack_estricto() -> None:
    """Un tipo ajeno guardado no se reconstruye como objeto (modo permisivo sí lo haría)."""
    async with aiosqlite.connect(":memory:") as conexion:
        serde = _abrir_checkpointer(conexion).serde
        permisivo = JsonPlusSerializer(allowed_msgpack_modules=True)
        datos = permisivo.dumps_typed(TipoAjeno())
        assert isinstance(permisivo.loads_typed(datos), TipoAjeno)
        assert not isinstance(serde.loads_typed(datos), TipoAjeno)


async def test_sin_session_id_da_422(settings: Settings) -> None:
    async with abrir_cliente(settings) as cliente:
        assert (await cliente.post("/mensaje", json={"texto": "hola"})).status_code == 422


async def test_texto_de_500_caracteres_se_acepta(settings: Settings) -> None:
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        texto = "a" * MAX_LARGO_MENSAJE
        assert (await mensaje(cliente, session_id, texto=texto)).status_code == 200


async def test_salud_informa_swipl_y_gemini(settings: Settings, tmp_path: Path) -> None:
    async with abrir_cliente(settings) as cliente:
        assert (await cliente.get("/salud")).json() == {"swipl": "ok", "gemini": "off"}
    roto = PrologRunner(ejecutable="swipl_que_no_existe", dir_temporal=tmp_path)
    async with abrir_cliente(settings, Dependencias(evaluador=roto)) as cliente:
        assert (await cliente.get("/salud")).json() == {"swipl": "error", "gemini": "off"}


async def test_logs_no_incluyen_el_texto_del_mensaje(
    settings: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    secreto = "texto_privado_del_estudiante_9f3"
    caplog.set_level("DEBUG")
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        for _ in FASES:
            await mensaje(cliente, session_id, texto=secreto)
    assert caplog.records
    assert secreto not in caplog.text


# --- T05b: pantalla de habilidades ---

AREAS_A3 = ("informatica", "matematica", "gestion", "comunicacion", "ciencias_naturales")
CHIPS_SEIS_AREAS = tuple(
    chip for area in (*AREAS_A3, "arte_diseno") for chip in (f"interes:{area}", "nivel:3")
)
PANTALLA_A3 = {
    "analisis_logico": 4,
    "programacion_tecnica": 0,
    "comunicacion_oral": 2,
    "trabajo_equipo": 3,
    "creatividad": 0,
    "organizacion_liderazgo": 1,
}
# A6: secuencia de la deuda T05b.
CHIPS_DEUDA = (
    "habilidad:creatividad",
    "sin_experiencia",
    "habilidad:analisis_logico",
    "nivel:4",
    "habilidad:programacion_tecnica",
    "nivel:3",
)


async def enviar_chips(
    cliente: httpx.AsyncClient, session_id: str, chips: tuple[str, ...]
) -> dict[str, Any]:
    cuerpo: dict[str, Any] = {}
    for chip in chips:
        cuerpo = (await mensaje(cliente, session_id, chip=chip)).json()
    return cuerpo


async def test_pantalla_completa_evalua_las_cinco_carreras(settings: Settings) -> None:
    """A3 y A7: flujo por HTTP solo con chips y la pantalla."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        await enviar_chips(cliente, session_id, CHIPS_SEIS_AREAS)
        assert await fase_de(cliente, session_id) == "HABILIDADES"
        cuerpo = (await mensaje(cliente, session_id, habilidades=PANTALLA_A3)).json()
        assert cuerpo["progreso"]["fase"] == "CONTEXTO"
        cuerpo = await enviar_chips(cliente, session_id, ("continuar",))
    assert cuerpo["accion"] == "MOSTRAR_RESULTADOS"
    assert cuerpo["resultados"]["insuficientes"] == []
    assert len(cuerpo["resultados"]["nucleo"]) == 5
    assert cuerpo["ia_estado"] == "off"


async def test_pantalla_con_cuatro_nunca_avanza_sin_omitidos(settings: Settings) -> None:
    """A4: avanza en ese turno aunque solo haya 2 niveles numéricos."""
    envio = dict.fromkeys(PANTALLA_A3, "sin_experiencia") | {
        "analisis_logico": 2,
        "creatividad": 3,
    }
    async with abrir_app(settings) as (app, cliente):
        session_id = await crear_sesion(cliente)
        await enviar_chips(cliente, session_id, CHIPS_SEIS_AREAS)
        cuerpo = (await mensaje(cliente, session_id, habilidades=envio)).json()
        guardado = await app.state.sesiones.estado(session_id)
    assert cuerpo["progreso"]["fase"] == "CONTEXTO"
    assert guardado.get("omitidos", []) == []


async def test_pantalla_con_contexto_completo_muestra_resultados(settings: Settings) -> None:
    """A4: con el contexto ya dicho, la pantalla llega a resultados."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        await mensaje(
            cliente,
            session_id,
            texto="me gusta programar y la matemática; quiero emprender, universidad, en Perú",
        )
        cuerpo = (await mensaje(cliente, session_id, texto="eso es todo")).json()
        assert cuerpo["progreso"]["fase"] == "HABILIDADES"
        cuerpo = (await mensaje(cliente, session_id, habilidades=PANTALLA_A3)).json()
    assert cuerpo["accion"] == "MOSTRAR_RESULTADOS"
    assert "resultados" in cuerpo


async def test_la_secuencia_de_la_deuda_sigue_en_habilidades(settings: Settings) -> None:
    """A6: con 2 niveles numéricos tras «Sin experiencia» vuelve a preguntar."""
    async with abrir_cliente(settings) as cliente:
        session_id = await crear_sesion(cliente)
        await enviar_chips(cliente, session_id, CHIPS_SEIS_AREAS)
        cuerpo = await enviar_chips(cliente, session_id, CHIPS_DEUDA)
    assert cuerpo["progreso"]["fase"] == "HABILIDADES"
    assert cuerpo["accion"] == "PREGUNTAR_FASE"
