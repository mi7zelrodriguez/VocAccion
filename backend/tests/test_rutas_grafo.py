"""T07 A9: toda combinación Fase × Accion tiene destino y un flujo cabe en recursion_limit."""

from itertools import product
from pathlib import Path

import pytest
from langgraph.errors import GraphRecursionError

from backend.app.fases import Accion, Fase
from backend.app.graph.build import build_graph, config_turno, ruta_primer_agente
from backend.app.graph.entrada import agentes_del_turno, ruta_por_fase
from backend.app.graph.integrador import ruta_por_accion
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.settings import RECURSION_LIMIT_POR_DEFECTO
from backend.tests.test_api import TEXTOS_A1, abrir_app, crear_sesion, crear_settings, mensaje
from backend.tests.test_prueba_humana import Conversacion

# Pasos del grafo padre del peor caso: entrada, percibir, 3 agentes, integrador, evaluar_prolog,
# presentacion y redactor. Con recursion_limit igual a los pasos, LangGraph corta el turno.
PASOS_PEOR_CASO = 9
NODOS = set(build_graph(Dependencias(evaluador=PrologRunner())).get_graph().nodes)


@pytest.mark.parametrize(("fase", "accion"), list(product(Fase, Accion)))
def test_a9_rutas_validas(fase: Fase, accion: Accion) -> None:
    for entrada in (
        {"texto": "x", "chip": None},
        {"texto": None, "chip": None},
        {"texto": None, "chip": None, "correccion": {"metas": []}, "agentes": ["agente_contexto"]},
    ):
        estado = {"fase": fase.value, "accion": accion.value, "entrada": entrada}
        assert ruta_por_fase(estado) in NODOS
        assert ruta_por_accion(estado) in NODOS


async def test_a9_flujo_completo_dentro_del_limite(tmp_path: Path) -> None:
    settings = crear_settings(tmp_path)
    assert settings.recursion_limit == RECURSION_LIMIT_POR_DEFECTO
    todo_a_la_vez = (
        "Me encanta programar, soy muy bueno en lógica y quiero emprender en Perú, universidad"
    )
    async with abrir_app(settings) as (_, cliente):
        for textos in (TEXTOS_A1, (todo_a_la_vez,) * 6):
            sid = await crear_sesion(cliente)
            for texto in textos:
                assert (await mensaje(cliente, sid, texto=texto)).status_code == 200


# --- T13: rutas en RESULTADOS (correccion y texto) y límite del peor caso ---

TODO_EN_RESULTADOS = (
    "ya no me gusta el arte, soy muy bueno en lógica y quiero investigar, técnica, en el extranjero"
)


def test_t13_resultados_con_correccion_va_al_primer_agente_con_porcion() -> None:
    entrada = {"texto": None, "chip": None, "correccion": {"metas": []}}
    entrada["agentes"] = ["agente_contexto"]
    estado = {"fase": Fase.RESULTADOS.value, "entrada": entrada}
    assert ruta_por_fase(estado) == "agente_contexto"


def test_t13_resultados_con_texto_va_a_percibir_y_sin_nada_al_integrador() -> None:
    con_texto = {"fase": Fase.RESULTADOS.value, "entrada": {"texto": "x", "chip": None}}
    vacia = {"fase": Fase.RESULTADOS.value, "entrada": {"texto": None, "chip": None}}
    assert ruta_por_fase(con_texto) == "percibir"
    assert ruta_por_fase(vacia) == "integrador"


def test_t13_percibir_sin_porciones_en_resultados_va_al_integrador() -> None:
    estado = {"fase": Fase.RESULTADOS.value, "entrada": {"texto": "x", "agentes": []}}
    assert ruta_primer_agente(estado) == "integrador"


def test_t13_agentes_del_turno_en_resultados_no_tiene_agente_de_fase() -> None:
    from backend.app.extractor_respaldo import extraer_todo
    from backend.app.validator import validar_combinada

    extraccion = validar_combinada(extraer_todo(TODO_EN_RESULTADOS))
    assert agentes_del_turno(Fase.RESULTADOS.value, extraccion) == [
        "agente_intereses",
        "agente_habilidades",
        "agente_contexto",
    ]
    vacia = validar_combinada(extraer_todo("hola"))
    assert agentes_del_turno(Fase.RESULTADOS.value, vacia) == []


def test_t13_sin_aristas_hacia_atras() -> None:
    """Desde integrador, evaluar_prolog, presentacion y redactor no se vuelve a un agente."""
    grafo = build_graph(Dependencias(evaluador=PrologRunner())).get_graph()
    finales = {"integrador", "evaluar_prolog", "presentacion", "redactor"}
    for arista in grafo.edges:
        if arista.source in finales:
            assert arista.target in finales | {"__end__"}


async def _peor_caso(limite: int) -> dict:
    conversacion = Conversacion("off")
    await conversacion.hasta_contexto()
    await conversacion.enviar(chip="continuar")
    conversacion.config = config_turno("prueba-humana", limite)
    return await conversacion.enviar(texto=TODO_EN_RESULTADOS)


async def test_t13_peor_caso_cabe_en_recursion_limit_por_defecto() -> None:
    estado = await _peor_caso(RECURSION_LIMIT_POR_DEFECTO)
    assert estado["accion"] == "MOSTRAR_RESULTADOS"
    assert estado["creencias"]["habilidades"]["analisis_logico"] == 4


async def test_t13_limite_insuficiente_en_el_peor_caso_lanza_recursion_error() -> None:
    with pytest.raises(GraphRecursionError):
        await _peor_caso(PASOS_PEOR_CASO)
