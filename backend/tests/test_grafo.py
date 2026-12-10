"""Tests del estado, los reductores y el grafo stub (sin HTTP)."""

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


class EvaluadorFalso:
    """Evaluador inyectable: falla las primeras `fallos` veces y luego responde."""

    def __init__(self, fallos: int = 0) -> None:
        self.fallos = fallos
        self.llamadas = 0

    async def evaluar(self, creencias: dict[str, Any]) -> ResultadoEvaluacion:
        self.llamadas += 1
        if self.llamadas <= self.fallos:
            raise ErrorProlog("fallo simulado")
        return copy.deepcopy(RESULTADO_VACIO)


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


async def test_recorrido_completo_pasa_por_los_tres_subgrafos() -> None:
    evaluador = EvaluadorFalso()
    grafo = crear_grafo(evaluador)
    estado = await iniciar(grafo, "s1")
    assert estado["fase"] == Fase.BIENVENIDA
    assert estado["respuesta"]["progreso"] == {"fase": "BIENVENIDA", "paso": 0, "total": 4}
    fases = []
    for _ in range(4):
        estado = await turno(grafo, "s1")
        fases.append(estado["fase"])
    assert fases == ["INTERESES", "HABILIDADES", "CONTEXTO", "RESULTADOS"]
    assert set(estado["propuestas"]) == set(AGENTES)
    assert estado["accion"] == Accion.MOSTRAR_RESULTADOS
    assert estado["resultados"]["carreras"]
    assert "2 carreras" in estado["respuesta"]["mensaje"]
    assert estado["respuesta"]["chips"] == []
    assert evaluador.llamadas == 1


async def test_entrada_vacia_no_avanza_la_fase() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    for texto in (None, "", "   "):
        estado = await turno(grafo, "s1", texto=texto)
        assert estado["fase"] == Fase.BIENVENIDA
        assert estado["accion"] == Accion.PREGUNTAR_FASE


async def test_resultados_se_queda_en_resultados() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    for _ in range(6):
        estado = await turno(grafo, "s1")
    assert estado["fase"] == Fase.RESULTADOS
    assert estado["accion"] == Accion.MOSTRAR_RESULTADOS


async def test_subgrafo_no_duplica_estado_al_reducir_en_el_padre() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "s1")
    await turno(grafo, "s1")  # a INTERESES
    estado = await turno(grafo, "s1")  # agente_intereses
    assert estado["propuestas"] == {"intereses": {"ejecutado": True}}
    assert estado.get("omitidos", []) == []
    assert estado.get("creencias", {}) == {}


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
    evaluador = EvaluadorFalso(fallos=1)
    grafo = crear_grafo(evaluador)
    await iniciar(grafo, "s1")
    for _ in range(4):
        estado = await turno(grafo, "s1")
    assert estado["fase"] == Fase.RESULTADOS
    assert estado["resultados"] is None
    assert "Traceback" not in estado["respuesta"]["mensaje"]
    assert "intenta" in estado["respuesta"]["mensaje"].lower()
    estado = await turno(grafo, "s1")
    assert estado["resultados"]["carreras"]
    assert evaluador.llamadas == 2


async def test_sesiones_no_comparten_estado() -> None:
    grafo = crear_grafo()
    await iniciar(grafo, "a")
    await iniciar(grafo, "b")
    for _ in range(2):
        await turno(grafo, "a")
    estado_b = await turno(grafo, "b")
    assert estado_b["fase"] == Fase.INTERESES
    assert estado_b.get("propuestas", {}) == {}


# --- Diagrama ---


def test_grafo_md_coincide_con_el_grafo_compilado() -> None:
    contenido = Path(RUTA_GRAFO_MD).read_text(encoding="utf-8")
    assert contenido == generar_markdown(), "Regenera con: python scripts/exportar_grafo.py"


def test_grafo_md_incluye_los_subgrafos() -> None:
    markdown = generar_markdown()
    for agente in AGENTES:
        for nodo in ("extraer", "validar", "razonar_prolog", "proponer"):
            assert f"agente_{agente}" in markdown and nodo in markdown
