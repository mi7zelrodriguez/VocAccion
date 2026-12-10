"""Tests del estado, los reductores y el grafo (sin HTTP, con evaluador falso)."""

import copy
from pathlib import Path
from typing import Any

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError

from backend.app.errores import ErrorProlog
from backend.app.graph.build import build_graph, config_turno
from backend.app.graph.state import Accion, Fase, merge_dict, union
from backend.app.puertos import Dependencias, ResultadoEvaluacion
from scripts.exportar_grafo import RUTA_GRAFO_MD, generar_markdown

RECURSION_LIMIT_PRUEBA = 12
RECURSION_LIMIT_INSUFICIENTE = 3
AGENTES = ("intereses", "habilidades", "contexto")
RESULTADO_VACIO: ResultadoEvaluacion = {
    "carreras": [{"carrera": "c1", "nombre": "C1"}, {"carrera": "c2", "nombre": "C2"}],
    "vocacional": [],
    "trazas": [],
    "contexto": [],
    "fuentes": [],
}
TRAZAS_PRUEBA = [
    {"carrera": "c1", "tipo": "interes", "atomo": "informatica", "valor": 4, "peso": 0.5},
    {"carrera": "c1", "tipo": "interes", "atomo": "gestion", "valor": 0, "peso": 0.5},
    {"carrera": "c1", "tipo": "habilidad", "atomo": "creatividad", "valor": 2, "peso": None},
]
TEXTOS_A1 = (
    "Me encanta programar y me gusta la matemática",
    "eso es todo",
    "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar",
    "quiero innovar en tecnología, universidad, en Perú",
)


class EvaluadorFalso:
    """Evaluador inyectable: falla en las llamadas cuyo número está en `fallos`."""

    def __init__(
        self, fallos: set[int] | None = None, trazas: list[dict[str, Any]] | None = None
    ) -> None:
        self.fallos = fallos or set()
        self.trazas = trazas or []
        self.llamadas = 0

    async def evaluar(self, creencias: dict[str, Any]) -> ResultadoEvaluacion:
        self.llamadas += 1
        if self.llamadas in self.fallos:
            raise ErrorProlog("fallo simulado")
        resultado = copy.deepcopy(RESULTADO_VACIO)
        resultado["trazas"] = copy.deepcopy(self.trazas)
        return resultado


def crear_grafo(evaluador: EvaluadorFalso | None = None) -> Any:
    """Grafo con checkpointer en memoria y evaluador falso."""
    return build_graph(Dependencias(evaluador=evaluador or EvaluadorFalso()), InMemorySaver())


async def turno(
    grafo: Any,
    session_id: str,
    texto: str | None = "hola",
    limite: int = RECURSION_LIMIT_PRUEBA,
) -> dict[str, Any]:
    """Ejecuta un turno con texto (o vacío) y devuelve el estado final."""
    entrada = {"entrada": {"texto": texto, "chip": None}}
    return await grafo.ainvoke(entrada, config_turno(session_id, limite))


async def turno_chip(
    grafo: Any, session_id: str, chip: str, texto: str | None = None
) -> dict[str, Any]:
    """Ejecuta un turno con chip (y texto opcional)."""
    entrada = {"entrada": {"texto": texto, "chip": chip}}
    return await grafo.ainvoke(entrada, config_turno(session_id, RECURSION_LIMIT_PRUEBA))


async def iniciar(grafo: Any, session_id: str) -> dict[str, Any]:
    """Crea la sesión en BIENVENIDA, como POST /sesion."""
    inicial = {
        "session_id": session_id,
        "fase": Fase.BIENVENIDA.value,
        "entrada": {"texto": None, "chip": None},
        "ia_estado": "off",
    }
    return await grafo.ainvoke(inicial, config_turno(session_id, RECURSION_LIMIT_PRUEBA))


# --- Reductores ---


def test_merge_dict_combina_anidados_sin_reemplazar_el_subdiccionario() -> None:
    actual = {"intereses": {"matematica": 3}, "metas": ["emprender"]}
    nuevo = {"intereses": {"informatica": 4}}
    assert merge_dict(actual, nuevo) == {
        "intereses": {"matematica": 3, "informatica": 4},
        "metas": ["emprender"],
    }


def test_merge_dict_es_puro_e_idempotente() -> None:
    actual = {"a": {"b": 1}}
    nuevo = {"a": {"c": 2}}
    copia_actual, copia_nuevo = copy.deepcopy(actual), copy.deepcopy(nuevo)
    una_vez = merge_dict(actual, nuevo)
    assert merge_dict(una_vez, nuevo) == una_vez
    assert merge_dict(una_vez, una_vez) == una_vez
    assert actual == copia_actual and nuevo == copia_nuevo


def test_merge_dict_con_none_conserva_lo_anterior() -> None:
    assert merge_dict({"a": 1}, None) == {"a": 1}
    assert merge_dict(None, None) == {}


def test_union_sin_duplicados_e_idempotente() -> None:
    una_vez = union(["intereses"], ["contexto", "intereses"])
    assert una_vez == ["intereses", "contexto"]
    assert union(una_vez, una_vez) == una_vez
    assert union(None, None) == []


# --- Grafo ---


async def recorrer(grafo: Any, session_id: str, textos: tuple[str, ...]) -> list[dict[str, Any]]:
    """Ejecuta un turno por texto y devuelve los estados finales."""
    return [await turno(grafo, session_id, texto) for texto in textos]


async def test_recorrido_completo_pasa_por_los_tres_subgrafos() -> None:
    evaluador = EvaluadorFalso()
    grafo = crear_grafo(evaluador)
    estado = await iniciar(grafo, "s1")
    assert estado["fase"] == Fase.BIENVENIDA
    assert estado["respuesta"]["progreso"] == {"fase": "BIENVENIDA", "paso": 0, "total": 4}
    estados = await recorrer(grafo, "s1", TEXTOS_A1)
    assert [e["fase"] for e in estados] == ["INTERESES", "HABILIDADES", "CONTEXTO", "RESULTADOS"]
    assert [e["accion"] for e in estados] == [
        Accion.PEDIR_CONFIRMACION_INTERESES,
        Accion.SIGUIENTE_FASE,
        Accion.SIGUIENTE_FASE,
        Accion.MOSTRAR_RESULTADOS,
    ]
    final = estados[-1]
    assert set(final["propuestas"]) == set(AGENTES)
    assert {item["carrera"] for item in final["resultados"]["insuficientes"]} == {"c1", "c2"}
    assert final["respuesta"]["chips"] == []
    # Una evaluación por turno de especialista (cobertura) y una final.
    assert evaluador.llamadas == len(TEXTOS_A1) + 1


async def test_entrada_vacia_no_avanza_la_fase() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    for texto in (None, "", "   ", "\x00\x01"):
        estado = await turno(grafo, "s1", texto=texto)
        assert estado["fase"] == Fase.BIENVENIDA
        assert estado["accion"] == Accion.PREGUNTAR_FASE


async def test_entrada_vacia_no_cambia_creencias_fase_ni_contadores() -> None:
    """A11: con pendiente y contadores en curso, la entrada vacía no toca nada."""
    evaluador = EvaluadorFalso()
    grafo = crear_grafo(evaluador)
    await iniciar(grafo, "s1")
    await turno(grafo, "s1", "programar")  # informatica sin nivel → 3, repregunta 1
    antes = await turno(grafo, "s1", "me gusta la matematica")  # pendiente de actividad
    assert antes["pendiente"]["tipo"] == "actividad_interes"
    llamadas = evaluador.llamadas
    for vacia in (None, "  "):
        despues = await turno(grafo, "s1", vacia)
        assert despues["accion"] == Accion.PREGUNTAR_ACLARACION
        for clave in ("fase", "creencias", "pendiente", "control", "omitidos"):
            assert despues.get(clave) == antes.get(clave)
    assert evaluador.llamadas == llamadas


async def test_chip_invalido_o_fuera_de_contexto_es_entrada_vacia() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    for chip in ("nivel:3", "interes:astrologia", "meta:emprender", "borrar"):
        estado = await turno_chip(grafo, "s1", chip, texto="me encanta programar")
        assert estado["fase"] == Fase.BIENVENIDA
        assert estado.get("creencias", {}) == {}


async def test_chip_tiene_prioridad_sobre_el_texto() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    estado = await turno_chip(grafo, "s1", "interes:gestion", texto="me encanta programar")
    assert estado["fase"] == Fase.INTERESES
    assert estado["accion"] == Accion.PREGUNTAR_ACLARACION
    assert estado["pendiente"]["tipo"] == "nivel_interes"
    assert estado.get("creencias", {}) == {}
    assert [c["id"] for c in estado["respuesta"]["chips"]] == [f"nivel:{n}" for n in range(5)]


async def test_resultados_se_queda_en_resultados() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    await recorrer(grafo, "s1", TEXTOS_A1)
    for texto in ("otra vez", None):
        estado = await turno(grafo, "s1", texto)
        assert estado["fase"] == Fase.RESULTADOS
        assert estado["accion"] == Accion.MOSTRAR_RESULTADOS


async def test_subgrafo_no_duplica_estado_al_reducir_en_el_padre() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    estado = await turno(grafo, "s1", "me encanta programar y me gusta dibujar")
    assert estado["creencias"] == {"intereses": {"informatica": 4, "arte_diseno": 3}}
    assert estado.get("omitidos", []) == []
    assert set(estado["propuestas"]) == {"intereses"}
    assert estado["propuestas"]["intereses"]["nuevos"] == [
        {"atomo": "informatica", "nivel": 4},
        {"atomo": "arte_diseno", "nivel": 3},
    ]


async def test_la_propuesta_no_arrastra_valores_del_turno_anterior() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    await turno(grafo, "s1", "me encanta programar")
    estado = await turno(grafo, "s1", "asdf qwerty")
    propuesta = estado["propuestas"]["intereses"]
    assert propuesta["nuevos"] == []
    assert propuesta["registro"] == []
    assert propuesta["reconocido"] is False
    assert propuesta["extraccion"]["intereses_detectados"] == []
    assert propuesta["extraccion_cruda"] == []


async def test_razonar_prolog_guarda_la_cobertura_de_su_dimension() -> None:
    grafo = crear_grafo(EvaluadorFalso(trazas=TRAZAS_PRUEBA))
    await iniciar(grafo, "s1")
    estado = await turno(grafo, "s1", "me encanta programar")
    assert estado["propuestas"]["intereses"]["cobertura"] == [
        {"carrera": "c1", "evidencias": 2},
        {"carrera": "c2", "evidencias": 0},
    ]


async def test_fallo_de_prolog_en_un_especialista_no_corta_el_turno() -> None:
    grafo = crear_grafo(EvaluadorFalso(fallos={1}))
    await iniciar(grafo, "s1")
    estado = await turno(grafo, "s1", "me encanta programar")
    assert estado["propuestas"]["intereses"]["cobertura"] == []
    assert estado["creencias"]["intereses"] == {"informatica": 4}


def test_config_turno_lleva_thread_id_y_recursion_limit() -> None:
    config = config_turno("s1", RECURSION_LIMIT_PRUEBA)
    assert config["configurable"]["thread_id"] == "s1"
    assert config["recursion_limit"] == RECURSION_LIMIT_PRUEBA


async def test_recursion_limit_se_aplica() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    with pytest.raises(GraphRecursionError):
        await turno(grafo, "s1", limite=RECURSION_LIMIT_INSUFICIENTE)


async def test_fallo_de_prolog_da_mensaje_amable_y_se_reintenta() -> None:
    final = len(TEXTOS_A1) + 1  # la evaluación final es la llamada posterior a los especialistas
    evaluador = EvaluadorFalso(fallos={final})
    grafo = crear_grafo(evaluador)
    await iniciar(grafo, "s1")
    estado = (await recorrer(grafo, "s1", TEXTOS_A1))[-1]
    assert estado["fase"] == Fase.RESULTADOS
    assert estado["resultados"] is None
    assert "Traceback" not in estado["respuesta"]["mensaje"]
    assert "intenta" in estado["respuesta"]["mensaje"].lower()
    estado = await turno(grafo, "s1", "otra vez")
    assert estado["resultados"]["insuficientes"]
    assert evaluador.llamadas == final + 1


async def test_sesiones_no_comparten_estado() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "a")
    await iniciar(grafo, "b")
    await recorrer(grafo, "a", TEXTOS_A1[:2])
    estado_b = await turno(grafo, "b", "me gusta dibujar")
    assert estado_b["fase"] == Fase.INTERESES
    assert estado_b["creencias"] == {"intereses": {"arte_diseno": 3}}
    assert set(estado_b["propuestas"]) == {"intereses"}


# --- Diagrama ---


def test_grafo_md_coincide_con_el_grafo_compilado() -> None:
    contenido = Path(RUTA_GRAFO_MD).read_text(encoding="utf-8")
    assert contenido == generar_markdown(), "Regenera con: python scripts/exportar_grafo.py"


def test_grafo_md_incluye_los_subgrafos() -> None:
    markdown = generar_markdown()
    for agente in AGENTES:
        for nodo in ("extraer", "validar", "razonar_prolog", "proponer"):
            assert f"agente_{agente}" in markdown and nodo in markdown
