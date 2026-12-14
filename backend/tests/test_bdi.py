"""Pruebas BDI de ARQUITECTURA («Pruebas BDI mínimas», salvo la fila tachada) con swipl real.

También A3 (dos aclaraciones), A4 (mensajes sin sentido), A5 (omitir habilidades) y A9
(metas y movilidad sin datos).
"""

import asyncio
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver

from backend.app import atomos
from backend.app.graph.build import build_graph, config_turno
from backend.app.graph.presentacion import presentar
from backend.app.graph.state import Accion, Fase
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias, ResultadoExtraccion
from backend.app.settings import IaEstado
from backend.app.templates import NOTA_INTERES_MAYOR, aviso_sin_datos

RECURSION_LIMIT = 12
MAX_TURNOS_A4 = 8
TEXTOS_INTERESES = ("Me encanta programar y me gusta la matemática", "eso es todo")
TEXTO_HABILIDADES = "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar"
TEXTO_CONTEXTO = "quiero innovar en tecnología, universidad, en Perú"


class ExtractorInventor:
    """Extractor que devuelve átomos inventados y niveles fuera de rango."""

    async def extraer(
        self, fase: str, texto: str, pendiente: dict[str, Any] | None
    ) -> ResultadoExtraccion:
        datos = {
            "intereses": [
                {"area": "astrologia", "nivel": 4},
                {"area": "informatica", "nivel": 9, "actividad_concreta": "hackear"},
                {"area": "gestion", "nivel": -5, "actividad_concreta": "vender"},
            ],
            "habilidades": [],
            "contexto": {"metas": [], "formacion": "no_indica", "movilidad": "no_indica"},
            "ambiguedades": [],
            "omitido_explicitamente": False,
            "carrera_elegida": "ing_sistemas",
        }
        return ResultadoExtraccion(datos, IaEstado.LIVE)


def crear_grafo(deps: Dependencias | None = None) -> Any:
    return build_graph(deps or Dependencias(evaluador=PrologRunner()), InMemorySaver())


async def iniciar(grafo: Any, session_id: str) -> dict[str, Any]:
    inicial = {
        "session_id": session_id,
        "fase": Fase.BIENVENIDA.value,
        "entrada": {"texto": None, "chip": None},
        "ia_estado": "off",
    }
    return await grafo.ainvoke(inicial, config_turno(session_id, RECURSION_LIMIT))


async def turno(grafo: Any, session_id: str, texto: str) -> dict[str, Any]:
    entrada = {"entrada": {"texto": texto, "chip": None}}
    return await grafo.ainvoke(entrada, config_turno(session_id, RECURSION_LIMIT))


# --- Respuesta genérica (A3) ---


async def test_respuesta_generica_dos_veces_hace_dos_aclaraciones_y_avanza() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    acciones = []
    for texto in ("me gusta matemática", "hmm no estoy seguro", "eso pues"):
        estado = await turno(grafo, "s1", texto)
        acciones.append(estado["accion"])
    assert acciones.count(Accion.PREGUNTAR_ACLARACION) == 2
    assert acciones[-1] == Accion.PREGUNTAR_FASE
    assert estado["pendiente"] is None
    assert estado["creencias"]["intereses"] == {"matematica": 3}


async def test_aclaracion_resuelta_con_una_actividad() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    await turno(grafo, "s1", "me encanta la matemática")
    estado = await turno(grafo, "s1", "sobre todo la estadística")
    assert estado["pendiente"] is None
    assert estado["creencias"]["intereses"] == {"matematica": 4}  # provisional de "encanta"


# --- Mensajes sin sentido (A4) ---


async def test_mensajes_sin_sentido_llegan_a_resultados_sin_bucle() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    turnos = 0
    estado: dict[str, Any] = {}
    while estado.get("fase") != Fase.RESULTADOS and turnos < MAX_TURNOS_A4:
        estado = await turno(grafo, "s1", "asdf qwerty zxcv")
        turnos += 1
    assert estado["fase"] == Fase.RESULTADOS
    assert turnos == 7  # 3 en intereses, 3 en habilidades, 1 en contexto (≤ 8)
    assert estado["omitidos"] == ["intereses"]
    assert estado["resultados"]["nucleo"] == []
    assert estado["resultados"]["avisos"]


# --- Omite habilidades (A5) y habilidad desconocida ---


async def recorrido_omitiendo_habilidades(grafo: Any, session_id: str) -> dict[str, Any]:
    await iniciar(grafo, session_id)
    for texto in TEXTOS_INTERESES:
        await turno(grafo, session_id, texto)
    estado = await turno(grafo, session_id, "prefiero no decir")
    assert estado["fase"] == Fase.CONTEXTO
    return await turno(grafo, session_id, "me da igual")


async def test_omitir_habilidades_registra_desconocido_y_avisa_sin_error() -> None:
    grafo = crear_grafo()
    estado = await recorrido_omitiendo_habilidades(grafo, "s1")
    habilidades = estado["creencias"]["habilidades"]
    assert habilidades == dict.fromkeys(atomos.HABILIDADES, "desconocido")
    assert "habilidades" in estado["omitidos"]
    resultados = estado["resultados"]
    assert resultados["nucleo"] == []
    assert all("habilidades" in item["falta"] for item in resultados["insuficientes"])
    assert any("reiniciar" in aviso for aviso in resultados["avisos"])
    assert "Traceback" not in estado["respuesta"]["mensaje"]


async def test_habilidad_desconocida_nunca_aparece_como_cero_en_las_trazas() -> None:
    creencias = {
        "intereses": {"informatica": 4, "matematica": 3},
        "habilidades": dict.fromkeys(atomos.HABILIDADES, "desconocido")
        | {"analisis_logico": 4, "trabajo_equipo": 3},
    }
    crudo = await PrologRunner().evaluar(creencias)
    habilidades = [t for t in crudo["trazas"] if t["tipo"] == "habilidad"]
    assert {t["atomo"] for t in habilidades} <= {"analisis_logico", "trabajo_equipo"}
    assert all(t["valor"] != 0 for t in habilidades)


# --- Empate y desacuerdo ---


def test_empate_base_005_etiqueta_ambas() -> None:
    crudo = {
        "carreras": [{"carrera": "a", "nombre": "A"}, {"carrera": "b", "nombre": "B"}],
        "vocacional": [
            {"carrera": "a", "interes": 0.7, "habilidad": 0.7, "base": 0.7, "ni": 2, "nh": 2},
            {"carrera": "b", "interes": 0.65, "habilidad": 0.65, "base": 0.65, "ni": 2, "nh": 2},
        ],
        "trazas": [],
        "contexto": [],
        "fuentes": [],
    }
    assert all("empate" in item["etiquetas"] for item in presentar(crudo)["nucleo"])


async def test_interes_4_habilidad_1_da_desacuerdo() -> None:
    creencias = {
        "intereses": {"informatica": 4, "gestion": 4, "matematica": 4},
        "habilidades": {"analisis_logico": 1, "programacion_tecnica": 1, "trabajo_equipo": 1},
    }
    resultados = presentar(await PrologRunner().evaluar(creencias))
    sistemas = next(i for i in resultados["nucleo"] if i["carrera"] == "ing_sistemas")
    assert "desacuerdo" in sistemas["etiquetas"]
    assert sistemas["nota"] == NOTA_INTERES_MAYOR


# --- Dos sesiones concurrentes ---


async def recorrido_completo(grafo: Any, session_id: str) -> dict[str, Any]:
    await iniciar(grafo, session_id)
    for texto in (*TEXTOS_INTERESES, TEXTO_HABILIDADES, TEXTO_CONTEXTO):
        estado = await turno(grafo, session_id, texto)
    return estado


async def test_dos_sesiones_concurrentes_no_mezclan_hechos() -> None:
    grafo = crear_grafo()
    completo, omitido = await asyncio.gather(
        recorrido_completo(grafo, "a"), recorrido_omitiendo_habilidades(grafo, "b")
    )
    assert [i["carrera"] for i in completo["resultados"]["nucleo"]] == [
        "ing_sistemas",
        "edu_sec_matematica_fisica",
        "ing_mecanica",
        "ing_agronoma",
    ]
    assert omitido["resultados"]["nucleo"] == []
    assert completo["creencias"]["metas"] == ["innovar_tecnologia"]
    assert omitido["creencias"].get("metas") is None


# --- Átomo inventado por el extractor (A7) ---


async def test_atomo_inventado_por_el_extractor_se_descarta() -> None:
    grafo = crear_grafo(Dependencias(evaluador=PrologRunner(), extractor=ExtractorInventor()))
    await iniciar(grafo, "s1")
    estado = await turno(grafo, "s1", "lo que sea")
    assert estado["creencias"]["intereses"] == {"informatica": 4, "gestion": 0}
    extraccion = estado["propuestas"]["intereses"]["extraccion"]
    assert "carrera_elegida" not in extraccion


# --- Metas y movilidad sin datos (A9) ---


async def test_metas_y_movilidad_sin_datos_generan_aviso() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    for texto in (*TEXTOS_INTERESES, TEXTO_HABILIDADES):
        await turno(grafo, "s1", texto)
    estado = await turno(grafo, "s1", "quiero ganar bien y un trabajo estable, en el extranjero")
    avisos = estado["resultados"]["avisos"]
    assert aviso_sin_datos("meta", "buen_ingreso") in avisos
    assert aviso_sin_datos("meta", "estabilidad_laboral") in avisos
    assert aviso_sin_datos("movilidad", "extranjero") in avisos
    assert estado["resultados"]["nucleo"]


# --- Ronda 2 (R1, R4, R5) ---


async def test_r1_la_negacion_no_invierte_el_ranking() -> None:
    """«programar me encanta y dibujar no me gusta»: Sistemas por delante de la única carrera
    con arte (Comunicación Social)."""
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    for texto in (
        "programar me encanta y dibujar no me gusta",
        "eso es todo",
        "soy muy bueno en lógica, creativo, organizo bien y trabajo bien en equipo",
        "me da igual",
    ):
        estado = await turno(grafo, "s1", texto)
    assert estado["creencias"]["intereses"]["arte_diseno"] == 0
    orden = [item["carrera"] for item in estado["resultados"]["nucleo"]]
    assert orden.index("ing_sistemas") < orden.index("comunicacion_social")


async def test_r4_paso_dentro_de_una_frase_no_omite_intereses() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    estado = await turno(grafo, "s1", "paso tiempo pintando")
    assert estado["accion"] == Accion.PREGUNTAR_FASE
    assert estado["fase"] == Fase.INTERESES
    assert estado.get("omitidos", []) == []


async def test_r5_frase_de_cierre_en_habilidades_avanza() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    for texto in TEXTOS_INTERESES:
        await turno(grafo, "s1", texto)
    await turno(grafo, "s1", "soy bueno en lógica")
    estado = await turno(grafo, "s1", "eso es todo")
    assert estado["accion"] == Accion.SIGUIENTE_FASE
    assert estado["fase"] == Fase.CONTEXTO
    assert estado["creencias"]["habilidades"]["analisis_logico"] == 3
