"""Tests de `pasos.py`: el proceso coincide con lo que corrió y nunca trae texto del estudiante."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx

from backend.app.errores import ErrorProlog
from backend.app.graph import build, entrada, integrador
from backend.app.main import crear_app
from backend.app.pasos import (
    NODO_ENTRADA,
    NODO_EVALUAR,
    NODO_INTEGRADOR,
    NODO_PRESENTACION,
    NODO_REDACTOR,
    PEDIDO_CORRECCION,
    PEDIDO_HABILIDADES,
    PEDIDO_TEXTO,
    NodoEjecutado,
    construir_pasos,
)
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.settings import Settings

SECRETO = "SECRETO_DEL_ESTUDIANTE_9f2"
TEXTOS_A1 = (
    "Me encanta programar y me gusta la matemática",
    "eso es todo",
    "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar",
    "quiero innovar en tecnología, universidad, en Perú",
)


class EvaluadorQueFalla:
    """Prolog caído: toda evaluación lanza ErrorProlog."""

    async def evaluar(self, creencias: dict[str, Any]) -> Any:
        raise ErrorProlog("swipl_caido")


@asynccontextmanager
async def abrir_cliente(
    tmp_path: Path, deps: Dependencias | None = None
) -> AsyncIterator[httpx.AsyncClient]:
    settings = Settings(_env_file=None, ruta_sesiones=tmp_path / "sesiones.sqlite")
    app = crear_app(settings, deps)
    async with app.router.lifespan_context(app):
        transporte = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transporte, base_url="http://test") as cliente:
            yield cliente


async def turno(cliente: httpx.AsyncClient, session_id: str, **cuerpo: Any) -> dict[str, Any]:
    respuesta = await cliente.post("/mensaje", json={"session_id": session_id, **cuerpo})
    assert respuesta.status_code == 200
    return respuesta.json()


async def nueva_sesion(cliente: httpx.AsyncClient) -> str:
    return (await cliente.post("/sesion")).json()["session_id"]


def agentes(cuerpo: dict[str, Any]) -> list[str]:
    return [paso["agente"] for paso in cuerpo["pasos"]]


def textos(cuerpo: dict[str, Any]) -> str:
    return " ".join(paso["texto"] for paso in cuerpo["pasos"])


async def test_pasos_de_un_chip(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        session_id = await nueva_sesion(cliente)
        cuerpo = await turno(cliente, session_id, chip="interes:informatica")
    assert agentes(cuerpo) == [
        "Entrada",
        "Agente de intereses",
        "Integrador",
        "Redactor",
    ]
    assert "opción de la lista" in cuerpo["pasos"][0]["texto"]
    assert "Leí la opción elegida" in cuerpo["pasos"][1]["texto"]
    assert "aclaración sobre Informática" in cuerpo["pasos"][1]["texto"]
    assert "Consulté a Prolog" not in textos(cuerpo)  # el chip de área aún no registra nada
    assert "aclaración" in cuerpo["pasos"][2]["texto"]


async def test_pasos_de_un_texto_sin_texto_del_estudiante(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        session_id = await nueva_sesion(cliente)
        cuerpo = await turno(cliente, session_id, texto=f"me encanta programar {SECRETO}")
    assert agentes(cuerpo)[:2] == ["Entrada", "Agente de intereses"]
    assert "Recibí tu mensaje" in cuerpo["pasos"][0]["texto"]
    assert "Entendí: Informática (nivel 4)" in textos(cuerpo)
    assert SECRETO not in str(cuerpo["pasos"])
    assert "programar" not in textos(cuerpo)


async def test_pasos_de_entrada_vacia_sin_especialista_ni_prolog(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        session_id = await nueva_sesion(cliente)
        cuerpo = await turno(cliente, session_id)
    assert agentes(cuerpo) == ["Entrada", "Integrador", "Redactor"]
    assert cuerpo["pasos"][0]["texto"] == "No llegó una respuesta nueva."
    assert "Prolog" not in textos(cuerpo)


async def test_pasos_de_chip_no_ofrecido(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        session_id = await nueva_sesion(cliente)
        cuerpo = await turno(cliente, session_id, chip="meta:emprender")
    assert agentes(cuerpo) == ["Entrada", "Integrador", "Redactor"]
    assert "no estaba entre las ofrecidas" in cuerpo["pasos"][0]["texto"]


async def test_pasos_de_resultados(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        session_id = await nueva_sesion(cliente)
        for texto in TEXTOS_A1:
            cuerpo = await turno(cliente, session_id, texto=texto)
    assert cuerpo["accion"] == "MOSTRAR_RESULTADOS"
    assert agentes(cuerpo)[-4:] == ["Integrador", "Prolog", "Presentación", "Redactor"]
    assert "evaluación final" in cuerpo["pasos"][-4]["texto"]
    assert "Evaluó las 19 carreras" in cuerpo["pasos"][-3]["texto"]
    assert "4 con núcleo vocacional y 15 sin información" in cuerpo["pasos"][-2]["texto"]


async def test_pasos_con_prolog_caido_no_afirman_lo_que_no_paso(tmp_path: Path) -> None:
    deps = Dependencias(evaluador=EvaluadorQueFalla())
    async with abrir_cliente(tmp_path, deps) as cliente:
        session_id = await nueva_sesion(cliente)
        primero = await turno(cliente, session_id, texto=TEXTOS_A1[0])
        for texto in TEXTOS_A1[1:]:
            cuerpo = await turno(cliente, session_id, texto=texto)
    assert "Consulté a Prolog" not in textos(primero)  # sin cobertura no se afirma
    assert "resultados" not in cuerpo
    assert agentes(cuerpo)[-3:] == ["Integrador", "Prolog", "Redactor"]
    assert "No respondió" in cuerpo["pasos"][-2]["texto"]
    assert "Presentación" not in agentes(cuerpo)


async def test_pasos_con_swipl_real_que_vence_el_tiempo(tmp_path: Path) -> None:
    """Fallo real de Prolog (timeout) en la evaluación final."""
    modulo = tmp_path / "bucle.pl"
    modulo.write_text("ejecutar_evaluacion(_) :- repeat, fail.\n", encoding="utf-8")
    runner = PrologRunner(modulos=[modulo], timeout_s=0.5)
    async with abrir_cliente(tmp_path, Dependencias(evaluador=runner)) as cliente:
        session_id = await nueva_sesion(cliente)
        cuerpo = await turno(cliente, session_id, chip="omitir")
    assert "Consulté a Prolog" not in textos(cuerpo)


def test_construir_pasos_ignora_el_nodo_padre_del_subgrafo() -> None:
    recorrido = [
        NodoEjecutado(None, NODO_ENTRADA, {"entrada": {"texto": "x", "chip": None}}),
        NodoEjecutado("agente_intereses", "razonar_prolog", {"propuestas": {"intereses": {}}}),
        NodoEjecutado(None, "agente_intereses", {"creencias": {"intereses": {"gestion": 3}}}),
        NodoEjecutado(None, NODO_INTEGRADOR, {"accion": "PREGUNTAR_FASE", "fase": "INTERESES"}),
        NodoEjecutado(None, NODO_REDACTOR, {"ia_estado": "off"}),
    ]
    pasos = construir_pasos(recorrido, PEDIDO_TEXTO)
    assert [paso["agente"] for paso in pasos] == ["Entrada", "Integrador", "Redactor"]


def test_construir_pasos_no_inventa_presentacion_sin_resultados() -> None:
    recorrido = [
        NodoEjecutado(None, NODO_EVALUAR, {"resultados": None}),
        NodoEjecutado(None, NODO_PRESENTACION, {"resultados": None}),
    ]
    assert [p["agente"] for p in construir_pasos(recorrido, PEDIDO_TEXTO)] == ["Prolog"]


def test_nombres_de_nodo_coinciden_con_el_grafo() -> None:
    assert NODO_ENTRADA == build.NODO_ENTRADA
    assert NODO_PRESENTACION == build.NODO_PRESENTACION
    assert NODO_INTEGRADOR == entrada.NODO_INTEGRADOR
    assert NODO_EVALUAR == integrador.NODO_EVALUAR
    assert NODO_REDACTOR == integrador.NODO_REDACTOR


# --- T05b: pantalla de habilidades ---


def _turno_de_pantalla(entrada_nodo: dict[str, Any]) -> list[NodoEjecutado]:
    return [NodoEjecutado(None, NODO_ENTRADA, {"entrada": entrada_nodo})]


def test_paso_de_pantalla_valida() -> None:
    recorrido = _turno_de_pantalla({"habilidades": {"creatividad": 3}})
    pasos = construir_pasos(recorrido, PEDIDO_HABILIDADES)
    assert pasos[0]["texto"] == "Recibí tus niveles de habilidades y comprobé que eran válidos."


def test_paso_de_pantalla_no_tomada_en_cuenta() -> None:
    recorrido = _turno_de_pantalla({"texto": None, "chip": None})
    pasos = construir_pasos(recorrido, PEDIDO_HABILIDADES)
    assert "llegaron en otro momento" in pasos[0]["texto"]
    assert "ninguno era válido" in pasos[0]["texto"]


def test_paso_del_especialista_con_pantalla() -> None:
    propuesta = {
        "por_formulario": True,
        "continuo": True,
        "registro": [["habilidades", "creatividad", 3]],
    }
    recorrido = [
        NodoEjecutado("agente_habilidades", "validar", {"propuestas": {"habilidades": propuesta}})
    ]
    texto = construir_pasos(recorrido, PEDIDO_HABILIDADES)[0]["texto"]
    assert texto.startswith("Leí los niveles que marcaste.")
    assert "Creatividad (nivel 3)" in texto
    assert texto.endswith("Enviaste tus niveles.")
    assert "Pediste continuar" not in texto


# --- T13: turno de corrección (D124) ---


def test_paso_de_entrada_con_correccion() -> None:
    recorrido = _turno_de_pantalla({"correccion": {"metas": []}, "tras_resultados": True})
    pasos = construir_pasos(recorrido, PEDIDO_CORRECCION)
    assert pasos[0]["texto"] == "Recibí tus cambios y comprobé que eran válidos."


def test_paso_de_correccion_no_tomada_en_cuenta() -> None:
    recorrido = _turno_de_pantalla({"texto": None, "chip": None})
    pasos = construir_pasos(recorrido, PEDIDO_CORRECCION)
    assert "No tomé en cuenta tus cambios" in pasos[0]["texto"]


def test_paso_del_especialista_con_correccion_solo_lista_lo_validado() -> None:
    propuesta = {
        "por_correccion": True,
        "registro": [["metas", "investigar", None], ["metas", "emprender", "quitada"]],
    }
    recorrido = [
        NodoEjecutado("agente_contexto", "validar", {"propuestas": {"contexto": propuesta}})
    ]
    texto = construir_pasos(recorrido, PEDIDO_CORRECCION)[0]["texto"]
    assert texto.startswith("Leí los cambios que enviaste.")
    assert "Investigar" in texto
    assert "Emprender (quitada)" in texto
    assert texto.endswith("Enviaste tus cambios.")


async def test_pasos_de_una_correccion_por_la_api_sin_texto(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        session_id = await nueva_sesion(cliente)
        for texto in TEXTOS_A1:
            await turno(cliente, session_id, texto=texto)
        cuerpo = await turno(
            cliente, session_id, correccion={"intereses": {"arte_diseno": 4}, "metas": []}
        )
    assert agentes(cuerpo)[:3] == ["Entrada", "Agente de intereses", "Agente de intereses"]
    assert "Agente de metas y contexto" in agentes(cuerpo)
    assert "Enviaste tus cambios." in textos(cuerpo)
    assert "Arte y diseño (nivel 4)" in textos(cuerpo)
