"""Extracción cruzada y no repreguntar (T06, D77): una percepción por turno, tres porciones."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import httpx
import pytest
from langgraph.checkpoint.memory import InMemorySaver

from backend.app.extractor_respaldo import ExtractorPalabrasClave
from backend.app.gemini_client import ExtractorMock, RedactorMock
from backend.app.graph.build import build_graph, config_turno
from backend.app.graph.state import Accion, Fase
from backend.app.main import crear_app
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias, ResultadoExtraccion
from backend.app.settings import Settings
from backend.app.templates import PREGUNTA_FORMACION, PREGUNTA_META, PREGUNTA_MOVILIDAD

RECURSION_LIMIT = 12
FRASE_D77 = "me gusta la tecnología y quiero trabajar de forma independiente"
TEXTO_HABILIDADES = "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar"


class ExtractorContador:
    """Cuenta las llamadas al extractor (el de respaldo hace el trabajo)."""

    def __init__(self) -> None:
        self.llamadas = 0
        self._real = ExtractorPalabrasClave()

    async def extraer(
        self, fase: str, texto: str, pendiente: Mapping[str, Any] | None
    ) -> ResultadoExtraccion:
        self.llamadas += 1
        return await self._real.extraer(fase, texto, pendiente)


def crear_grafo(**deps: Any) -> Any:
    return build_graph(Dependencias(evaluador=PrologRunner(), **deps), InMemorySaver())


async def iniciar(grafo: Any, session_id: str = "s1") -> dict[str, Any]:
    inicial = {
        "session_id": session_id,
        "fase": Fase.BIENVENIDA.value,
        "entrada": {"texto": None, "chip": None},
        "ia_estado": "off",
    }
    return await grafo.ainvoke(inicial, config_turno(session_id, RECURSION_LIMIT))


async def turno(
    grafo: Any, texto: str | None = None, chip: str | None = None, session_id: str = "s1"
) -> dict[str, Any]:
    entrada = {"entrada": {"texto": texto, "chip": chip}}
    return await grafo.ainvoke(entrada, config_turno(session_id, RECURSION_LIMIT))


async def recorrer(grafo: Any, *textos: str) -> dict[str, Any]:
    await iniciar(grafo)
    estado: dict[str, Any] = {}
    for texto in textos:
        estado = await turno(grafo, texto)
    return estado


def ids_chips(estado: Mapping[str, Any]) -> list[str]:
    return [chip["id"] for chip in estado["respuesta"]["chips"]]


# --- A2: la frase de D77 registra interés y meta en el mismo turno ---


async def test_a2_frase_d77_en_intereses_registra_interes_y_meta_en_off() -> None:
    estado = await recorrer(crear_grafo(), FRASE_D77)
    assert estado["fase"] == Fase.INTERESES
    assert estado["creencias"]["intereses"] == {"informatica": 3}
    assert estado["creencias"]["metas"] == ["emprender"]
    assert estado["pendiente"] is None
    assert estado["entrada"]["agentes"] == ["agente_intereses", "agente_contexto"]
    assert estado["ia_estado"] == "off"


async def test_a2_frase_d77_en_mock_con_dorado(tmp_path: Path) -> None:
    dorado = {
        "intereses": [{"area": "informatica", "nivel": 3, "actividad_concreta": "tecnología"}],
        "habilidades": [],
        "contexto": {"metas": ["emprender"], "formacion": "no_indica", "movilidad": "no_indica"},
        "ambiguedades": [],
        "omitido_explicitamente": False,
    }
    ruta = tmp_path / "mock.json"
    ruta.write_text(json.dumps({"dorados": {FRASE_D77.upper(): dorado}}), encoding="utf-8")
    grafo = crear_grafo(extractor=ExtractorMock(ruta), redactor=RedactorMock())
    estado = await recorrer(grafo, FRASE_D77)
    assert estado["creencias"]["intereses"] == {"informatica": 3}
    assert estado["creencias"]["metas"] == ["emprender"]
    assert estado["ia_estado"] == "mock"


async def test_a2_frase_d77_con_los_dorados_del_repo() -> None:
    """Con los dorados reales (o, si no estuviera, el respaldo) se registra igual."""
    estado = await recorrer(crear_grafo(extractor=ExtractorMock()), FRASE_D77)
    assert estado["creencias"]["intereses"]["informatica"] >= 3
    assert "emprender" in estado["creencias"]["metas"]


# --- Secundarios: solo registran ---


async def test_me_gusta_programar_no_es_una_habilidad() -> None:
    estado = await recorrer(crear_grafo(), "me gusta programar")
    assert "habilidades" not in estado["creencias"]
    assert estado["entrada"]["agentes"] == ["agente_intereses"]


async def test_secundario_registra_sin_tocar_la_aclaracion_de_la_fase() -> None:
    grafo = crear_grafo()
    await iniciar(grafo)
    abierto = await turno(grafo, chip="interes:matematica")
    assert abierto["pendiente"]["tipo"] == "nivel_interes"
    estado = await turno(grafo, "programo muy bien")
    assert estado["creencias"]["habilidades"] == {"programacion_tecnica": 4}
    assert estado["pendiente"] == {**abierto["pendiente"], "intentos": 1}
    assert estado["accion"] == Accion.PREGUNTAR_ACLARACION
    assert estado["propuestas"]["habilidades"]["omitio"] is False


# --- A3: no repreguntar ---


async def test_a3_al_entrar_en_contexto_con_meta_pregunta_solo_lo_que_falta() -> None:
    estado = await recorrer(
        crear_grafo(), FRASE_D77, "me encanta dibujar", "eso es todo", TEXTO_HABILIDADES
    )
    assert estado["fase"] == Fase.CONTEXTO
    assert estado["accion"] == Accion.SIGUIENTE_FASE
    mensaje = estado["respuesta"]["mensaje"]
    assert PREGUNTA_META not in mensaje
    assert PREGUNTA_FORMACION in mensaje and PREGUNTA_MOVILIDAD in mensaje
    assert "Emprender" in mensaje
    chips = ids_chips(estado)
    assert not [chip for chip in chips if chip.startswith("meta:")]
    assert "formacion:universitaria" in chips and "movilidad:peru" in chips
    assert chips[-1] == "continuar"


async def test_a3_habilidades_ya_completas_se_saltan() -> None:
    estado = await recorrer(
        crear_grafo(),
        "me encanta programar y soy muy bueno en lógica, trabajo bien en equipo y programo bien",
        "me gusta dibujar",
        "eso es todo",
    )
    assert estado["fase"] == Fase.CONTEXTO
    assert estado["accion"] == Accion.SIGUIENTE_FASE
    habilidades = estado["creencias"]["habilidades"]
    assert {h: n for h, n in habilidades.items() if n != "desconocido"} == {
        "analisis_logico": 4,
        "trabajo_equipo": 3,
        "programacion_tecnica": 3,
    }
    assert len(habilidades) == 6


async def test_a3_todo_completo_salta_a_resultados() -> None:
    estado = await recorrer(
        crear_grafo(),
        "me encanta programar y soy muy bueno en lógica, trabajo bien en equipo y programo bien",
        "me gusta dibujar. Quiero emprender, en la universidad, en Perú",
        "eso es todo",
    )
    assert estado["fase"] == Fase.RESULTADOS
    assert estado["accion"] == Accion.MOSTRAR_RESULTADOS
    assert estado["resultados"]["nucleo"]


async def test_a3_mensaje_de_habilidades_menciona_lo_ya_dicho() -> None:
    estado = await recorrer(
        crear_grafo(), "me encanta dibujar y programo bien", "me gusta la química", "eso es todo"
    )
    assert estado["fase"] == Fase.HABILIDADES
    assert "Programación (bastante)" in estado["respuesta"]["mensaje"]
    assert "habilidad:programacion_tecnica" not in ids_chips(estado)


# --- A4: exactamente una llamada al extractor por mensaje con texto ---


async def test_a4_una_llamada_por_texto_y_cero_con_vacio_o_chip() -> None:
    contador = ExtractorContador()
    grafo = crear_grafo(extractor=contador)
    await iniciar(grafo)
    assert contador.llamadas == 0
    await turno(grafo, FRASE_D77)  # tres porciones, dos agentes: una llamada
    assert contador.llamadas == 1
    await turno(grafo, "   ")
    await turno(grafo, None)
    await turno(grafo, chip="interes:gestion")
    await turno(grafo, chip="nivel:3")
    assert contador.llamadas == 1
    await turno(grafo, "me encanta dibujar")
    assert contador.llamadas == 2


@pytest.mark.parametrize("texto", ["hola", "otra vez"])
async def test_a4_en_resultados_un_texto_llama_una_vez_al_extractor(texto: str) -> None:
    """T13 (D125) sustituye a la regla de T06: en RESULTADOS el texto también se percibe (una
    llamada, como en cualquier fase); la corrección no llama nunca (test_correccion)."""
    contador = ExtractorContador()
    grafo = crear_grafo(extractor=contador)
    await iniciar(grafo)
    for paso in (
        "me encanta programar y me gusta la matemática",
        "eso es todo",
        TEXTO_HABILIDADES,
        "listo",
    ):
        await turno(grafo, paso)
    llamadas = contador.llamadas
    estado = await turno(grafo, texto)
    assert estado["fase"] == Fase.RESULTADOS
    assert contador.llamadas == llamadas + 1


# --- Flujo completo por la API con los servicios del modo (main.py) ---


@pytest.mark.parametrize(("modo", "ia_estado"), [("off", "off"), ("mock", "mock")])
async def test_flujo_completo_por_api_en_off_y_mock(
    tmp_path: Path, modo: str, ia_estado: str
) -> None:
    settings = Settings(_env_file=None, ruta_sesiones=tmp_path / "s.sqlite", gemini_mode=modo)
    app = crear_app(settings)
    async with app.router.lifespan_context(app):
        asgi = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=asgi, base_url="http://test") as cliente:
            assert (await cliente.get("/salud")).json()["gemini"] == ia_estado
            session_id = (await cliente.post("/sesion")).json()["session_id"]
            textos = (FRASE_D77, "me encanta dibujar", "eso es todo", TEXTO_HABILIDADES, "listo")
            for texto in textos:
                respuesta = await cliente.post(
                    "/mensaje", json={"session_id": session_id, "texto": texto}
                )
                assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["accion"] == "MOSTRAR_RESULTADOS"
    assert cuerpo["resultados"]["nucleo"]
    assert cuerpo["ia_estado"] in (ia_estado, "respaldo")  # "listo" no tiene dorado en mock
