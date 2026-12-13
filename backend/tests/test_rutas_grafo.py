"""T07 A9: toda combinación Fase × Accion tiene destino y un flujo cabe en recursion_limit."""

from itertools import product
from pathlib import Path

import pytest

from backend.app.fases import Accion, Fase
from backend.app.graph.build import build_graph
from backend.app.graph.entrada import ruta_por_fase
from backend.app.graph.integrador import ruta_por_accion
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.settings import RECURSION_LIMIT_POR_DEFECTO
from backend.tests.test_api import TEXTOS_A1, abrir_app, crear_sesion, crear_settings, mensaje

NODOS = set(build_graph(Dependencias(evaluador=PrologRunner())).get_graph().nodes)


@pytest.mark.parametrize(("fase", "accion"), list(product(Fase, Accion)))
def test_a9_rutas_validas(fase: Fase, accion: Accion) -> None:
    for entrada in ({"texto": "x", "chip": None}, {"texto": None, "chip": None}):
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
