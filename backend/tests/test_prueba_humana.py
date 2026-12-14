"""T11 (E1): datos que la persona de la prueba humana quiso añadir y no se tuvieron en cuenta.

Diagnóstico completo en `traspasos/T11-diagnostico.md`. Cada escenario corre en `off`
(palabras clave y plantillas) y en `mock` (dorados; un texto sin dorado cae al respaldo).
- C1: un dato registrado por un agente secundario no se nombraba en la respuesta («No logré
  identificar…») y el turno sumaba una repregunta (D89 se extiende a todo el turno, D115).
- C2: el respaldo léxico no conocía gerundios como «hablando en público» u «organizando».
- Diseño (regla e y fase RESULTADOS): desde T13 (D125, sustituye en parte a D117) lo escrito
  tras los resultados pasa por los agentes como secundarios; si cambia algo, Prolog recalcula
  y el mensaje empieza por «Actualicé: …»; si no, plantilla fija que remite a «Cambiar mis
  datos».
"""

import json
from collections.abc import Callable
from typing import Any

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from backend.app.extractor_respaldo import ExtractorPalabrasClave, extraer_todo
from backend.app.gemini_client import ExtractorMock, RedactorMock
from backend.app.graph.build import build_graph, config_turno
from backend.app.graph.state import Accion, Fase
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.templates import RedactorPlantillas

RECURSION_LIMIT = 12
INTERESES = "me gusta programar y la matemática"
PANTALLA = {
    "analisis_logico": 4,
    "programacion_tecnica": 4,
    "comunicacion_oral": 1,
    "trabajo_equipo": 3,
    "creatividad": 2,
    "organizacion_liderazgo": 2,
}

MODOS: dict[str, Callable[[], Dependencias]] = {
    "off": lambda: Dependencias(
        evaluador=PrologRunner(),
        extractor=ExtractorPalabrasClave(),
        redactor=RedactorPlantillas(),
    ),
    "mock": lambda: Dependencias(
        evaluador=PrologRunner(), extractor=ExtractorMock(), redactor=RedactorMock()
    ),
}


class Conversacion:
    """Una sesión sobre el grafo real con checkpointer en memoria."""

    def __init__(self, modo: str) -> None:
        self.grafo = build_graph(MODOS[modo](), InMemorySaver())
        self.config = config_turno("prueba-humana", RECURSION_LIMIT)

    async def iniciar(self) -> dict[str, Any]:
        inicial = {
            "session_id": "prueba-humana",
            "fase": Fase.BIENVENIDA.value,
            "entrada": {"texto": None, "chip": None},
            "ia_estado": "off",
        }
        return await self.grafo.ainvoke(inicial, self.config)

    async def enviar(self, **entrada: Any) -> dict[str, Any]:
        datos = {"texto": None, "chip": None, **entrada}
        return await self.grafo.ainvoke({"entrada": datos}, self.config)

    async def hasta_habilidades(self) -> dict[str, Any]:
        await self.iniciar()
        await self.enviar(texto=INTERESES)
        estado = await self.enviar(chip="confirmar")
        assert estado["fase"] == Fase.HABILIDADES
        return estado

    async def hasta_contexto(self) -> dict[str, Any]:
        await self.hasta_habilidades()
        estado = await self.enviar(habilidades=dict(PANTALLA))
        assert estado["fase"] == Fase.CONTEXTO
        return estado


def repreguntas(estado: dict[str, Any], fase: Fase) -> int:
    return ((estado.get("control") or {}).get("intentos") or {}).get(fase.value, 0)


modos = pytest.mark.parametrize("modo", list(MODOS))


# --- C2: gerundios en el respaldo léxico ---


@modos
async def test_s2_habilidad_en_gerundio_dicha_en_contexto_se_registra(modo: str) -> None:
    conversacion = Conversacion(modo)
    await conversacion.hasta_contexto()
    estado = await conversacion.enviar(texto="ah, también soy muy bueno hablando en público")
    assert estado["creencias"]["habilidades"]["comunicacion_oral"] == 4


@modos
async def test_s1c_habilidad_en_gerundio_en_habilidades_se_registra(modo: str) -> None:
    conversacion = Conversacion(modo)
    await conversacion.hasta_habilidades()
    estado = await conversacion.enviar(texto="soy bueno organizando")
    assert estado["creencias"]["habilidades"]["organizacion_liderazgo"] == 3


@pytest.mark.parametrize(
    ("texto", "dimension", "atomo"),
    [
        ("soy bueno hablando en publico", "habilidades", "comunicacion_oral"),
        ("soy bueno exponiendo", "habilidades", "comunicacion_oral"),
        ("soy bueno explicando", "habilidades", "comunicacion_oral"),
        ("soy bueno organizando", "habilidades", "organizacion_liderazgo"),
        ("soy bueno liderando", "habilidades", "organizacion_liderazgo"),
        ("soy bueno dirigiendo", "habilidades", "organizacion_liderazgo"),
        ("soy bueno analizando", "habilidades", "analisis_logico"),
        ("me gusta la compu", "intereses", "informatica"),
        ("me gustan los numeros", "intereses", "matematica"),
    ],
)
def test_c2_sinonimo_del_respaldo(texto: str, dimension: str, atomo: str) -> None:
    clave = "habilidad" if dimension == "habilidades" else "area"
    extraidos = {item[clave]: item["nivel"] for item in extraer_todo(texto)[dimension]}
    assert extraidos.get(atomo) == 3


# --- C1: lo que registra un agente secundario se dice y no cuenta como repregunta ---


@modos
async def test_s1_interes_dicho_en_habilidades_se_nombra_en_la_respuesta(modo: str) -> None:
    conversacion = Conversacion(modo)
    await conversacion.hasta_habilidades()
    estado = await conversacion.enviar(texto="también me encanta la biología")
    assert estado["creencias"]["intereses"]["ciencias_naturales"] == 4
    mensaje = estado["respuesta"]["mensaje"]
    assert "También anoté: Ciencias naturales (mucho)." in mensaje
    assert "No logré identificar" not in mensaje


@modos
async def test_s1_registro_secundario_no_suma_repregunta(modo: str) -> None:
    conversacion = Conversacion(modo)
    await conversacion.hasta_habilidades()
    estado = await conversacion.enviar(texto="también me encanta la biología")
    assert estado["accion"] == Accion.PREGUNTAR_FASE
    assert repreguntas(estado, Fase.HABILIDADES) == 0
    estado = await conversacion.enviar(texto="y me encanta dibujar")
    estado = await conversacion.enviar(texto="también me gusta escribir")
    # Tres turnos con datos nuevos no agotan la fase: sigue preguntando por las habilidades.
    assert estado["fase"] == Fase.HABILIDADES
    assert repreguntas(estado, Fase.HABILIDADES) == 0


@modos
async def test_meta_dicha_en_intereses_se_nombra_y_no_suma_repregunta(modo: str) -> None:
    conversacion = Conversacion(modo)
    await conversacion.iniciar()
    estado = await conversacion.enviar(texto="quiero ayudar a las personas")
    assert estado["creencias"]["metas"] == ["ayudar_personas"]
    assert "También anoté: Ayudar a personas." in estado["respuesta"]["mensaje"]
    assert repreguntas(estado, Fase.INTERESES) == 0


@modos
async def test_r4_dato_repetido_no_se_nombra_y_cuenta_repregunta(modo: str) -> None:
    """T11 R4: «También anoté» nombra solo lo nuevo o cambiado; repetir un dato ya registrado
    no se nombra y cuenta repregunta (D89, D115)."""
    conversacion = Conversacion(modo)
    await conversacion.hasta_habilidades()
    estado = await conversacion.enviar(texto="también me encanta la biología")
    assert "También anoté: Ciencias naturales (mucho)." in estado["respuesta"]["mensaje"]
    estado = await conversacion.enviar(texto="también me encanta la biología")
    assert "También anoté" not in estado["respuesta"]["mensaje"]
    assert repreguntas(estado, Fase.HABILIDADES) == 1
    # Un dato repetido junto a uno nuevo: solo se nombra el nuevo.
    estado = await conversacion.enviar(texto="también me encanta la biología y dibujar")
    mensaje = estado["respuesta"]["mensaje"]
    assert "También anoté: Arte y diseño (mucho)." in mensaje
    assert "Ciencias naturales" not in mensaje


@modos
async def test_sin_nada_registrado_sigue_contando_la_repregunta(modo: str) -> None:
    conversacion = Conversacion(modo)
    await conversacion.hasta_habilidades()
    estado = await conversacion.enviar(texto="ah, y también dibujar")  # sin marcador (D79)
    assert repreguntas(estado, Fase.HABILIDADES) == 1
    assert "También anoté" not in estado["respuesta"]["mensaje"]


def _estado_habilidades(agentes: list[str], cambia: bool) -> dict[str, Any]:
    return {
        "fase": Fase.HABILIDADES.value,
        "creencias": {"intereses": {"informatica": 3}},
        "control": {},
        "entrada": {"texto": "algo", "chip": None, "agentes": agentes},
        "propuestas": {"habilidades": {"nuevos": []}, "intereses": {"cambia": cambia}},
    }


@pytest.mark.parametrize(
    ("agentes", "cambia", "repregunta"),
    [
        (["agente_habilidades", "agente_intereses"], True, False),
        (["agente_habilidades", "agente_intereses"], False, True),
        # Propuesta de un turno anterior: el agente no corrió en este turno.
        (["agente_habilidades"], True, True),
    ],
)
def test_d115_decidir_puro_solo_mira_los_secundarios_del_turno(
    agentes: list[str], cambia: bool, repregunta: bool
) -> None:
    from backend.app.graph.integrador import decidir

    estado = _estado_habilidades(agentes, cambia)
    copia = json.loads(json.dumps(estado))
    decision = decidir(estado)
    assert estado == copia  # no muta el estado
    assert decision.accion is Accion.PREGUNTAR_FASE
    assert bool(decision.control) is repregunta


# --- Diseño: después de los resultados lo escrito se registra (T13, D125) ---


@modos
async def test_s4_texto_en_resultados_con_marcador_cambia_y_se_nombra(modo: str) -> None:
    conversacion = Conversacion(modo)
    await conversacion.hasta_contexto()
    estado = await conversacion.enviar(chip="continuar")
    assert estado["fase"] == Fase.RESULTADOS
    estado = await conversacion.enviar(texto="me gusta mucho el arte también")
    assert estado["creencias"]["intereses"]["arte_diseno"] == 4
    mensaje = estado["respuesta"]["mensaje"]
    assert mensaje.startswith("Actualicé: ")
    assert "también" not in mensaje  # nunca se refleja el texto del estudiante


@modos
async def test_s4_texto_en_resultados_sin_dato_remite_a_cambiar_mis_datos(modo: str) -> None:
    conversacion = Conversacion(modo)
    await conversacion.hasta_contexto()
    estado = await conversacion.enviar(chip="continuar")
    creencias = estado["creencias"]
    estado = await conversacion.enviar(texto="muchas gracias por todo")
    assert estado["creencias"] == creencias
    mensaje = estado["respuesta"]["mensaje"]
    assert "«Cambiar mis datos»" in mensaje
    assert "gracias" not in mensaje
