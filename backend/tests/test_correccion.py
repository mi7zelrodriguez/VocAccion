"""T13: corrección puntual tras los resultados (D124, D125; CONTRATO §6).

- `correccion` en POST /mensaje: solo en RESULTADOS, lista blanca, prioridad sobre todo lo
  demás, reemplaza las claves presentes y Prolog recalcula.
- Texto en RESULTADOS: los tres agentes como secundarios; «Actualicé: …» si cambia algo y
  plantilla fija sin redactor (ni eco) si no.
Cada escenario de grafo corre en `off` y en `mock`.
"""

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from backend.app.graph.build import build_graph
from backend.app.graph.presentacion import presentar
from backend.app.graph.state import Accion, Fase
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import ResultadoExtraccion, ResultadoRedaccion
from backend.app.settings import MENSAJE_PETICION_INVALIDA, IaEstado
from backend.app.templates import (
    TEXTO_CORRECCION_SIN_CAMBIOS,
    TEXTO_TEXTO_SIN_CAMBIOS,
    RedactorPlantillas,
)
from backend.app.validator import validar_correccion
from backend.tests.test_api import abrir_cliente, crear_sesion, crear_settings, mensaje
from backend.tests.test_prueba_humana import MODOS, PANTALLA, Conversacion

CONTEXTO = "quiero emprender, universidad, en Perú"
ARTE_CERO = "ya no me gusta el arte"
SECRETO = "secreto_c0rr3"
modos = pytest.mark.parametrize("modo", list(MODOS))


class RedactorContador:
    """Redactor de plantillas que cuenta sus llamadas."""

    def __init__(self) -> None:
        self.llamadas = 0

    async def redactar(
        self, accion: str, plantilla: str, datos: Mapping[str, Any]
    ) -> ResultadoRedaccion:
        self.llamadas += 1
        return await RedactorPlantillas().redactar(accion, plantilla, datos)


class ExtractorContador:
    """Extractor que cuenta llamadas y no detecta nada."""

    def __init__(self) -> None:
        self.llamadas = 0

    async def extraer(
        self, fase: str, texto: str, pendiente: dict[str, Any] | None
    ) -> ResultadoExtraccion:
        self.llamadas += 1
        return ResultadoExtraccion({}, IaEstado.OFF)


async def en_resultados(modo: str) -> tuple[Conversacion, dict[str, Any]]:
    """Recorrido completo hasta RESULTADOS, con metas, formación y movilidad."""
    conversacion = Conversacion(modo)
    await conversacion.hasta_contexto()
    estado = await conversacion.enviar(texto=CONTEXTO)
    assert estado["fase"] == Fase.RESULTADOS
    assert estado["creencias"]["metas"] == ["emprender"]
    return conversacion, estado


def con_dobles(conversacion: Conversacion, modo: str, **dobles: Any) -> Any:
    """El mismo hilo (checkpointer) con el extractor o el redactor sustituidos."""
    deps = replace(MODOS[modo](), **dobles)
    return build_graph(deps, conversacion.grafo.checkpointer)


async def resultados_directos(creencias: dict[str, Any]) -> dict[str, Any]:
    """Lo que Prolog da evaluando directamente esas creencias (sin el grafo)."""
    return presentar(await PrologRunner().evaluar(creencias))


def sin(diccionario: Mapping[str, Any], *claves: str) -> dict[str, Any]:
    return {clave: valor for clave, valor in diccionario.items() if clave not in claves}


# --- Lista blanca (validator) ---


def test_validar_correccion_descarta_sin_clamp() -> None:
    crudo = {
        "intereses": {"arte_diseno": 0, "gestion": 9, "telepatia": 2, "matematica": -1},
        "habilidades": {"creatividad": "sin_experiencia", "trabajo_equipo": "mucho"},
        "metas": ["investigar", "investigar", "volar", "ayudar_personas"],
        "formacion": "tecnica",
        "movilidad": "marte",
    }
    assert validar_correccion(crudo) == {
        "intereses": {"arte_diseno": 0},
        "habilidades": {"creatividad": "desconocido"},
        "metas": ["investigar", "ayudar_personas"],
        "formacion": "tecnica",
    }


def test_validar_correccion_metas_vacias_valen_y_lo_vacio_desaparece() -> None:
    crudo = {"metas": [], "intereses": {"x": 1}, "habilidades": {}, "formacion": "x"}
    assert validar_correccion(crudo) == {"metas": []}


@pytest.mark.parametrize("crudo", [None, [], "x", {}, {"intereses": [1]}, {"metas": "emprender"}])
def test_validar_correccion_rara_queda_vacia(crudo: Any) -> None:
    assert validar_correccion(crudo) == {}


def test_validar_correccion_nunca_acepta_bool_como_nivel() -> None:
    assert validar_correccion({"intereses": {"gestion": True}}) == {}


# --- A2 y A3: cada clave reemplaza su valor y Prolog recalcula ---


@modos
async def test_a2_corregir_una_habilidad_recalcula_como_prolog_directo(modo: str) -> None:
    conversacion, antes = await en_resultados(modo)
    estado = await conversacion.enviar(correccion={"habilidades": {"comunicacion_oral": 4}})
    creencias = estado["creencias"]
    assert creencias["habilidades"]["comunicacion_oral"] == 4
    assert sin(creencias["habilidades"], "comunicacion_oral") == sin(
        antes["creencias"]["habilidades"], "comunicacion_oral"
    )
    assert sin(creencias, "habilidades") == sin(antes["creencias"], "habilidades")
    assert estado["accion"] == Accion.MOSTRAR_RESULTADOS
    assert estado["fase"] == Fase.RESULTADOS
    assert estado["resultados"] == await resultados_directos(creencias)
    assert estado["resultados"] != antes["resultados"]
    trazas = [t for item in estado["resultados"]["nucleo"] for t in item["trazas"]]
    assert {"tipo": "habilidad", "atomo": "comunicacion_oral", "valor": 4, "peso": None} in trazas


@modos
async def test_a3_corregir_intereses(modo: str) -> None:
    conversacion, antes = await en_resultados(modo)
    estado = await conversacion.enviar(correccion={"intereses": {"arte_diseno": 4, "gestion": 1}})
    intereses = estado["creencias"]["intereses"]
    assert intereses["arte_diseno"] == 4 and intereses["gestion"] == 1
    assert sin(intereses, "arte_diseno", "gestion") == sin(
        antes["creencias"]["intereses"], "arte_diseno", "gestion"
    )
    assert estado["creencias"]["intereses_confirmados"] is True
    assert estado["resultados"] == await resultados_directos(estado["creencias"])


@modos
async def test_a3_metas_lista_completa_quita_y_anade(modo: str) -> None:
    conversacion, _ = await en_resultados(modo)
    estado = await conversacion.enviar(correccion={"metas": ["investigar", "ayudar_personas"]})
    assert sorted(estado["creencias"]["metas"]) == ["ayudar_personas", "investigar"]
    assert estado["resultados"] == await resultados_directos(estado["creencias"])
    contexto = {(f["dimension"], f["valor"]) for f in estado["resultados"]["contexto"]}
    assert ("meta", "emprender") not in contexto
    assert "quité" in estado["respuesta"]["mensaje"]


@modos
async def test_a3_metas_vacias_dejan_sin_metas(modo: str) -> None:
    conversacion, _ = await en_resultados(modo)
    estado = await conversacion.enviar(correccion={"metas": []})
    assert estado["creencias"]["metas"] == []
    assert all(f["dimension"] != "meta" for f in estado["resultados"]["contexto"])


@modos
@pytest.mark.parametrize(
    ("clave", "valor"), [("formacion", "tecnica"), ("movilidad", "indistinto")]
)
async def test_a3_formacion_y_movilidad_se_reemplazan(modo: str, clave: str, valor: str) -> None:
    conversacion, antes = await en_resultados(modo)
    estado = await conversacion.enviar(correccion={clave: valor})
    assert estado["creencias"][clave] == valor
    assert sin(estado["creencias"], clave) == sin(antes["creencias"], clave)
    assert estado["resultados"] == await resultados_directos(estado["creencias"])


# --- A4: validación, fase y prioridad ---


@modos
async def test_a4_sin_experiencia_es_desconocido_nunca_cero(modo: str) -> None:
    conversacion, _ = await en_resultados(modo)
    estado = await conversacion.enviar(
        correccion={"habilidades": {"analisis_logico": "sin_experiencia"}}
    )
    assert estado["creencias"]["habilidades"]["analisis_logico"] == "desconocido"
    trazas = [t for item in estado["resultados"]["nucleo"] for t in item["trazas"]]
    assert not any(t["atomo"] == "analisis_logico" for t in trazas)


@modos
async def test_a4_fuera_de_resultados_es_entrada_vacia(modo: str) -> None:
    conversacion = Conversacion(modo)
    antes = await conversacion.hasta_contexto()
    estado = await conversacion.enviar(
        correccion={"intereses": {"arte_diseno": 4}}, texto="quiero investigar"
    )
    assert estado["creencias"] == antes["creencias"]
    assert estado["fase"] == Fase.CONTEXTO
    assert estado["accion"] == Accion.PREGUNTAR_FASE


@modos
async def test_a4_correccion_sin_pares_validos_no_cambia_y_recalcula(modo: str) -> None:
    conversacion, antes = await en_resultados(modo)
    estado = await conversacion.enviar(correccion={"intereses": {"telepatia": 4}, "formacion": "x"})
    assert estado["creencias"] == antes["creencias"]
    assert estado["accion"] == Accion.MOSTRAR_RESULTADOS
    assert estado["resultados"] == antes["resultados"]


@modos
async def test_a4_prioridad_de_la_correccion_sobre_habilidades_chip_y_texto(modo: str) -> None:
    conversacion, antes = await en_resultados(modo)
    estado = await conversacion.enviar(
        correccion={"formacion": "tecnica"},
        habilidades={"creatividad": 4},
        chip="continuar",
        texto="me encanta el arte",
    )
    assert estado["creencias"]["formacion"] == "tecnica"
    assert estado["creencias"]["habilidades"] == antes["creencias"]["habilidades"]
    assert estado["creencias"]["intereses"] == antes["creencias"]["intereses"]


@modos
async def test_a4_la_correccion_no_llama_al_extractor(modo: str) -> None:
    extractor = ExtractorContador()
    conversacion, _ = await en_resultados(modo)
    conversacion.grafo = con_dobles(conversacion, modo, extractor=extractor)
    await conversacion.enviar(correccion={"metas": ["investigar"]})
    assert extractor.llamadas == 0


# --- Mensajes: «Actualicé», sin cambios (A5, A6) ---


@modos
async def test_correccion_con_cambios_empieza_por_actualice(modo: str) -> None:
    conversacion, _ = await en_resultados(modo)
    estado = await conversacion.enviar(correccion={"intereses": {"arte_diseno": 4}})
    assert estado["respuesta"]["mensaje"].startswith("Actualicé: ")
    assert "{" not in estado["respuesta"]["mensaje"]


@modos
async def test_a6_correccion_identica_no_cambia_nada(modo: str) -> None:
    conversacion, antes = await en_resultados(modo)
    creencias = antes["creencias"]
    estado = await conversacion.enviar(
        correccion={
            "habilidades": {"creatividad": PANTALLA["creatividad"]},
            "metas": list(creencias["metas"]),
            "formacion": creencias["formacion"],
        }
    )
    assert estado["creencias"] == creencias
    assert estado["resultados"] == antes["resultados"]
    assert estado["respuesta"]["mensaje"].startswith(TEXTO_CORRECCION_SIN_CAMBIOS)


@modos
async def test_a5_texto_con_marcador_cambia_y_recalcula(modo: str) -> None:
    conversacion, _ = await en_resultados(modo)
    antes = await conversacion.enviar(correccion={"intereses": {"arte_diseno": 3}})
    estado = await conversacion.enviar(texto=ARTE_CERO)
    assert estado["creencias"]["intereses"]["arte_diseno"] == 0
    assert estado["resultados"] != antes["resultados"]
    assert estado["accion"] == Accion.MOSTRAR_RESULTADOS
    assert estado["resultados"] == await resultados_directos(estado["creencias"])
    assert estado["respuesta"]["mensaje"].startswith("Actualicé: ")


@modos
async def test_a5_texto_que_sube_el_arte_cambia_el_ranking(modo: str) -> None:
    conversacion, antes = await en_resultados(modo)
    estado = await conversacion.enviar(texto="me encanta el arte")
    assert estado["creencias"]["intereses"]["arte_diseno"] == 4
    assert estado["resultados"] != antes["resultados"]
    assert estado["respuesta"]["mensaje"].startswith("Actualicé: ")


@modos
async def test_a5_texto_sin_dato_da_plantilla_fija_sin_redactor_ni_eco(modo: str) -> None:
    redactor = RedactorContador()
    conversacion, antes = await en_resultados(modo)
    conversacion.grafo = con_dobles(conversacion, modo, redactor=redactor)
    estado = await conversacion.enviar(texto=f"hola, gracias {SECRETO}")
    assert redactor.llamadas == 0
    assert estado["respuesta"]["mensaje"] == TEXTO_TEXTO_SIN_CAMBIOS
    assert SECRETO not in estado["respuesta"]["mensaje"]
    assert estado["creencias"] == antes["creencias"]
    assert estado["resultados"] == antes["resultados"]


@modos
async def test_texto_repetido_no_cambia_y_da_la_plantilla_fija(modo: str) -> None:
    conversacion, _ = await en_resultados(modo)
    estado = await conversacion.enviar(texto="quiero emprender")
    assert estado["respuesta"]["mensaje"] == TEXTO_TEXTO_SIN_CAMBIOS


@modos
async def test_texto_en_resultados_solo_anade_metas_y_reemplaza_formacion(modo: str) -> None:
    conversacion, _ = await en_resultados(modo)
    estado = await conversacion.enviar(texto="quiero investigar, técnica")
    assert estado["creencias"]["metas"] == ["emprender", "investigar"]
    assert estado["creencias"]["formacion"] == "tecnica"
    assert estado["pendiente"] is None


@modos
async def test_texto_en_resultados_sin_marcador_no_registra_habilidad(modo: str) -> None:
    conversacion, antes = await en_resultados(modo)
    estado = await conversacion.enviar(texto="programar")
    assert estado["creencias"]["habilidades"] == antes["creencias"]["habilidades"]


# --- API: 422 sin eco, recorrido y reinicio (A4, A8) ---


async def api_en_resultados(cliente: Any) -> str:
    session_id = await crear_sesion(cliente)
    for texto in (
        "Me encanta programar y me gusta la matemática",
        "eso es todo",
        "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar",
        CONTEXTO,
    ):
        cuerpo = (await mensaje(cliente, session_id, texto=texto)).json()
    assert cuerpo["progreso"]["fase"] == "RESULTADOS"
    return session_id


@pytest.mark.parametrize(
    "correccion",
    [
        [SECRETO],
        SECRETO,
        {"intereses": {"gestion": "4"}},
        {"intereses": {"gestion": 2.5}},
        {"intereses": {"gestion": None}},
        {"intereses": {f"a{i}": 1 for i in range(7)}},
        {"habilidades": {SECRETO * 6: 1}},
        {"habilidades": {"creatividad": True}},
        {"habilidades": {"creatividad": SECRETO * 6}},
        {"metas": [f"m{i}" for i in range(7)]},
        {"metas": [1]},
        {"metas": [SECRETO * 6]},
        {"formacion": 1},
        {"movilidad": SECRETO * 6},
        {SECRETO: 1},
    ],
)
async def test_a4_cuerpo_invalido_da_422_sin_eco(tmp_path: Path, correccion: Any) -> None:
    async with abrir_cliente(crear_settings(tmp_path)) as cliente:
        session_id = await crear_sesion(cliente)
        respuesta = await mensaje(cliente, session_id, correccion=correccion)
        assert respuesta.status_code == 422
        assert respuesta.json() == {"detalle": MENSAJE_PETICION_INVALIDA}
        assert SECRETO not in respuesta.text


async def test_api_correccion_devuelve_resultados_recalculados(tmp_path: Path) -> None:
    async with abrir_cliente(crear_settings(tmp_path)) as cliente:
        session_id = await api_en_resultados(cliente)
        respuesta = await mensaje(cliente, session_id, correccion={"intereses": {"arte_diseno": 4}})
        cuerpo = respuesta.json()
        assert respuesta.status_code == 200
        assert cuerpo["accion"] == "MOSTRAR_RESULTADOS"
        assert cuerpo["chips"] == []
        assert "resultados" in cuerpo
        assert cuerpo["mensaje"].startswith("Actualicé: ")
        creencias = (await cliente.get(f"/sesion/{session_id}")).json()["creencias"]
        assert creencias["intereses"]["arte_diseno"] == 4


async def test_a8_reiniciar_tras_corregir_empieza_sin_datos(tmp_path: Path) -> None:
    async with abrir_cliente(crear_settings(tmp_path)) as cliente:
        session_id = await api_en_resultados(cliente)
        await mensaje(cliente, session_id, correccion={"metas": []})
        assert (await cliente.delete(f"/sesion/{session_id}")).status_code == 204
        assert (await cliente.get(f"/sesion/{session_id}")).status_code == 404
        nueva = await crear_sesion(cliente)
        estado = (await cliente.get(f"/sesion/{nueva}")).json()
        assert estado["fase"] == "BIENVENIDA"
        creencias = estado["creencias"]
        assert not any(creencias.get(clave) for clave in ("intereses", "habilidades", "metas"))
