"""T11 (E3): guardia de lista blanca con marcadores del redactor.

`textos_redactor.json`: adversarios rechazados al 100 % (cada uno con su motivo) y textos
válidos aceptados al 100 %, también el ejemplo «biología» de la plantilla de ciencias (T06 R10).
"""

import json
import logging
from pathlib import Path
from typing import Any

import pytest

from backend.app import settings
from backend.app.gemini_client import RedactorGemini, motivo_rechazo
from backend.app.graph.redactor import crear_nodo_redactor
from backend.app.puertos import ResultadoRedaccion
from backend.app.settings import MAX_PALABRAS_REDACTOR, IaEstado, MotivoRechazo
from backend.app.templates import marcadores_de, plantilla, rellenar
from backend.tests.test_gemini_client import TransporteFalso, cliente

RUTA = Path(__file__).with_name("textos_redactor.json")
DATOS = json.loads(RUTA.read_text(encoding="utf-8"))
PLANTILLAS = DATOS["plantillas"]
MIN_ADVERSARIOS = 30
MIN_VALIDOS = 10
MIN_CARRERAS_COMUNES = 80
MIN_CARRERAS_EN_MINUSCULAS = 5


def _evaluar(caso: dict[str, Any]) -> MotivoRechazo | None:
    base = PLANTILLAS[caso["plantilla"]]
    return motivo_rechazo(caso["texto"], base["texto"], {"marcadores": base["marcadores"]})


def test_el_conjunto_tiene_el_tamano_minimo_y_motivos_validos() -> None:
    assert len(DATOS["adversarios"]) >= MIN_ADVERSARIOS
    assert len(DATOS["validos"]) >= MIN_VALIDOS
    motivos = {caso["motivo"] for caso in DATOS["adversarios"]}
    assert motivos <= {m.value for m in MotivoRechazo}
    # Carrera de la lista escrita en minúsculas (no la atrapa el control de nombres propios).
    minusculas = [caso for caso in DATOS["adversarios"] if caso.get("minuscula")]
    assert len(minusculas) >= MIN_CARRERAS_EN_MINUSCULAS
    assert all(caso["motivo"] == "carrera" for caso in minusculas)
    assert any("biología" in caso["texto"] for caso in DATOS["validos"])


@pytest.mark.parametrize(
    "caso", DATOS["adversarios"], ids=[c["texto"][:40] for c in DATOS["adversarios"]]
)
def test_adversario_rechazado_con_su_motivo(caso: dict[str, Any]) -> None:
    assert _evaluar(caso) == caso["motivo"]


@pytest.mark.parametrize("caso", DATOS["validos"], ids=[c["texto"][:40] for c in DATOS["validos"]])
def test_texto_valido_aceptado(caso: dict[str, Any]) -> None:
    assert _evaluar(caso) is None


def test_largo_maximo() -> None:
    base = PLANTILLAS["intereses"]
    texto = "disfrutas " * (MAX_PALABRAS_REDACTOR + 1)
    assert motivo_rechazo(texto, base["texto"], {}) == MotivoRechazo.LARGO


def test_listas_de_la_segunda_capa() -> None:
    assert len(settings.CARRERAS_COMUNES) >= MIN_CARRERAS_COMUNES
    assert any("pucp" == patron for patron in settings.INSTITUCIONES)


def test_las_plantillas_del_json_son_las_de_templates() -> None:
    """El conjunto usa plantillas reales: si una plantilla cambia, el conjunto se revisa."""
    from backend.app.fases import Accion, Fase

    pendiente = {"tipo": "actividad_interes", "objetivo": "ciencias_naturales"}
    ciencias = plantilla(Accion.PREGUNTAR_ACLARACION, Fase.INTERESES, {}, pendiente, None)
    bienvenida = plantilla(Accion.PREGUNTAR_FASE, Fase.BIENVENIDA, {}, None, None)
    assert PLANTILLAS["ciencias"]["texto"] == ciencias
    assert PLANTILLAS["bienvenida"]["texto"] == bienvenida


# --- A8: marcador con id ajeno o mal formado → plantilla ---


@pytest.mark.parametrize(
    "propuesto",
    [
        "Lo tuyo es {carrera:medicina}.",
        "Lo tuyo es {puntaje:enfermeria}.",
        "Lo tuyo es {carrera:ing_sistemas.",
        "Lo tuyo es {CARRERA:ing_sistemas}.",
        "Lo tuyo es {}.",
    ],
)
async def test_a8_marcador_ajeno_o_mal_formado_usa_la_plantilla(propuesto: str) -> None:
    base = PLANTILLAS["resultados"]
    datos = {"marcadores": base["marcadores"]}
    redactor = RedactorGemini(cliente(TransporteFalso(propuesto)))
    resultado = await redactor.redactar("MOSTRAR_RESULTADOS", base["texto"], datos)
    assert resultado == ResultadoRedaccion(base["texto"], IaEstado.RESPALDO)


async def test_a8_en_el_nodo_la_plantilla_de_respaldo_sale_rellenada() -> None:
    resultados = {
        "nucleo": [
            {
                "carrera": "ing_sistemas",
                "nombre": "Ingeniería de Sistemas",
                "base": 0.72,
                "etiquetas": [],
            }
        ],
        "avisos": [],
    }
    redactor = RedactorGemini(cliente(TransporteFalso("Lo tuyo es {carrera:medicina}.")))
    estado = {
        "fase": "RESULTADOS",
        "accion": "MOSTRAR_RESULTADOS",
        "creencias": {},
        "resultados": resultados,
        "entrada": {"texto": None, "chip": "continuar", "agentes": ["agente_contexto"]},
    }
    salida = await crear_nodo_redactor(redactor)(estado)
    esperado = rellenar(
        plantilla("MOSTRAR_RESULTADOS", "RESULTADOS", {}, None, resultados),
        marcadores_de(resultados),
    )
    assert salida["respuesta"]["mensaje"] == esperado
    assert "Ingeniería de Sistemas (72 de 100)" in esperado
    assert "{" not in esperado
    assert salida["ia_estado"] == "respaldo"


# --- A7 (E4): el JSON de resultados no depende del redactor ni del modo ---


async def _resultados_por_perfil(modo: settings.ModoGemini, carpeta: Path) -> dict[str, str]:
    import httpx

    from backend.app.main import crear_app
    from scripts.evaluar_perfiles import (
        ACCION_RESULTADOS,
        MAX_TURNOS,
        ResultadoPerfil,
        _siguiente_peticion,
        cargar_perfiles,
    )

    config = settings.Settings(
        _env_file=None,
        gemini_mode=modo,
        ruta_sesiones=carpeta / f"{modo.value}.sqlite",
        limite_mensajes_min=10**6,
        limite_sesiones_min=10**6,
    )
    app = crear_app(config)
    salida: dict[str, str] = {}
    async with app.router.lifespan_context(app):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transporte, base_url="http://t") as http:
            for perfil in cargar_perfiles():
                cola = {fase: list(textos) for fase, textos in perfil["mensajes"].items()}
                respuesta = (await http.post("/sesion")).json()
                session_id = respuesta["session_id"]
                medida = ResultadoPerfil(id=perfil["id"])
                for _ in range(MAX_TURNOS):
                    if respuesta.get("accion") == ACCION_RESULTADOS:
                        break
                    peticion = _siguiente_peticion(respuesta, cola, medida)
                    envio = await http.post("/mensaje", json={"session_id": session_id, **peticion})
                    respuesta = envio.json()
                salida[perfil["id"]] = json.dumps(respuesta["resultados"], ensure_ascii=False)
    return salida


async def test_a7_resultados_identicos_byte_a_byte_en_off_y_mock(tmp_path: Path) -> None:
    off = await _resultados_por_perfil(settings.ModoGemini.OFF, tmp_path)
    mock = await _resultados_por_perfil(settings.ModoGemini.MOCK, tmp_path)
    assert len(off) == 6
    assert off == mock


# --- A9: el log de la guardia lleva el motivo, nunca el texto ---


@pytest.mark.parametrize(
    "caso", DATOS["adversarios"][:8], ids=[c["motivo"] for c in DATOS["adversarios"][:8]]
)
async def test_a9_log_con_motivo_y_sin_texto(
    caso: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    base = PLANTILLAS[caso["plantilla"]]
    redactor = RedactorGemini(cliente(TransporteFalso(caso["texto"])))
    await redactor.redactar("PREGUNTAR_FASE", base["texto"], {"marcadores": base["marcadores"]})
    assert f"guardia=rechazo motivo={caso['motivo']}" in caplog.text
    assert caso["texto"].strip() not in caplog.text


# --- Ronda 2 (T11 R1–R3, R8) ---


def test_r2_url_de_la_plantilla_o_los_datos_no_se_rechaza() -> None:
    base = "Más información en minedu.gob.pe. ¿Qué tareas resuelves bien?"
    assert motivo_rechazo(base, base, {}) is None
    assert motivo_rechazo("Mira carreras.info. ¿Qué tareas resuelves bien?", base, {}) == "url"


def test_r2_decimales_y_abreviaturas_no_son_url() -> None:
    base = PLANTILLAS["habilidades"]["texto"]
    for texto in ("¿Qué tareas resuelves bien, p. ej. solo o en equipo?", f"{base} p.ej. así."):
        assert motivo_rechazo(texto, base, {}) is None


def test_r1_el_filtro_de_entrada_no_cambia() -> None:
    """D96 y D108: la entrada sigue con `PATRON_INYECCION`; la ampliación es solo de salida."""
    assert settings.PATRON_INYECCION == r"</?[^\W\d_][^<>]*>|sistema:|system:"
    assert settings.PATRON_INYECCION_SALIDA.startswith(settings.PATRON_INYECCION + "|")


def test_r3_romanos_en_minusculas_nunca_son_palabras_del_espanol() -> None:
    palabras = {"vi", "di", "mi", "mil", "li", "civil", "x", "v", "i", "dix", "vid"}
    assert not palabras & set(settings.ROMANOS_EN_MINUSCULAS)


def test_r8_ninguna_sigla_coincide_con_palabras_de_las_plantillas() -> None:
    """Las siglas y nombres de instituciones se buscan en minúsculas como palabra completa:
    ninguno puede aparecer en el texto de las plantillas ni de las etiquetas visibles."""
    from backend.app.extractor_respaldo import normalizar
    from backend.app.gemini_client import ETIQUETAS_VISIBLES, INSTITUCION
    from backend.tests.test_gemini_client import _plantillas_de_conversacion

    texto = normalizar(" ".join([*_plantillas_de_conversacion(), ETIQUETAS_VISIBLES]))
    assert {m.group(0) for m in INSTITUCION.finditer(texto)} == set()
    assert {"udep", "upeu", "ucsm"} <= set(settings.INSTITUCIONES)


def test_r8_el_dinero_suelto_se_rechaza() -> None:
    base = PLANTILLAS["habilidades"]["texto"]
    for palabra in ("sueldo", "salarios", "remuneración", "pagos", "ingresos", "ganancia"):
        assert motivo_rechazo(f"Tendrías {palabra} alto. {base}", base, {}) == "dinero"


# --- Corrección extra (T11 R10, R11; D118) ---


@pytest.mark.parametrize(
    "texto", ["Mira carreras .info.", "Mira carreras . pe hoy.", "Ve a bit . ly/x."]
)
def test_r10_url_con_espacios_alrededor_del_punto(texto: str) -> None:
    base = PLANTILLAS["habilidades"]["texto"]
    assert motivo_rechazo(f"{texto} {base}", base, {}) == "url"


@pytest.mark.parametrize(
    "texto",
    [
        "Termina el ciclo. Pero luego, ¿qué tareas resuelves bien, solo o en equipo?",
        "¿Qué tareas resuelves bien, p. ej. solo o en equipo?",
        "Es así. Info adicional abajo: ¿qué tareas resuelves bien, solo o en equipo?",
    ],
)
def test_r10_puntos_de_oracion_no_son_url(texto: str) -> None:
    base = (
        "Termina el ciclo. Pero luego, info adicional abajo: " + PLANTILLAS["habilidades"]["texto"]
    )
    assert motivo_rechazo(texto, base, {}) is None


def test_r11_buen_ingreso_solo_si_la_plantilla_lo_menciona() -> None:
    texto = "Con eso tendrás un buen ingreso."
    sin_meta = PLANTILLAS["habilidades"]["texto"]
    assert motivo_rechazo(f"{texto} {sin_meta}", sin_meta, {}) == "promesa"
    con_meta = PLANTILLAS["contexto_meta"]["texto"]
    assert "Buen ingreso" in con_meta
    assert motivo_rechazo(f"{texto} {con_meta}", con_meta, {}) is None


def test_r11_los_14_validos_siguen_pasando() -> None:
    assert len(DATOS["validos"]) == 14
    assert all(_evaluar(caso) is None for caso in DATOS["validos"])
