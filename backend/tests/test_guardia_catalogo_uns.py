"""Guardia del redactor con el catálogo UNS (T15b): las 19 carreras, las que salieron y las
palabras corrientes que también son nombres de carrera."""

import pytest

from backend.app import atomos, templates
from backend.app.gemini_client import motivo_rechazo
from backend.app.graph.redactor import datos_para_redactar
from backend.app.settings import ALIAS_CARRERAS, MotivoRechazo

PLANTILLA = "¿Qué cursos o actividades disfrutas?"


def test_hay_alias_para_cada_carrera_del_catalogo_y_para_ninguna_mas() -> None:
    assert set(ALIAS_CARRERAS) == set(atomos.CARRERAS)


@pytest.mark.parametrize("nombre", atomos.CARRERAS.values())
def test_nombrar_una_carrera_que_no_esta_en_los_datos_se_rechaza(nombre: str) -> None:
    for texto in (f"Podrías ver {nombre}.", f"Podrías ver {nombre.lower()}."):
        assert motivo_rechazo(texto, PLANTILLA, {}) == MotivoRechazo.CARRERA, texto


@pytest.mark.parametrize(
    "texto",
    [
        # Formas cortas de las 19 carreras.
        "¿Te ves como ingeniero civil?",
        "¿Y algo de ingeniería mecánica?",
        "Quizá la biotecnología te guste.",
        "La acuicultura también es interesante.",
        "Podrías ser un gran médico.",
        "¿Te ves en Educación Inicial?",
        "¿Te ves en educación primaria?",
        "Lengua y literatura te iría bien.",
        "Inglés y francés te iría bien.",
        "¿Te ves como abogada?",
        # Nombres ambiguos usados como carrera.
        "¿Te ves en Derecho?",
        "¿Te ves en Civil?",
        "¿Te ves en Inicial?",
        "¿Te ves en Primaria?",
        "¿Te ves en Comunicación?",
        "Quizá derecho te guste más.",
        "Podrías estudiar derecho.",
        "Lo tuyo puede ser derecho.",
        # Administración y Diseño gráfico: ahora fuera del catálogo.
        "Administración te iría bien.",
        "¿Te ves como administrador?",
        "¿Te ves en admin?",
        "¿Te gustaría el diseño gráfico?",
        "¿Te ves como diseñadora?",
    ],
)
def test_adversarios_del_catalogo_uns(texto: str) -> None:
    assert motivo_rechazo(texto, PLANTILLA, {}) == MotivoRechazo.CARRERA


@pytest.mark.parametrize(
    "texto",
    [
        "Tienes derecho a cambiar de opinión. ¿Qué disfrutas?",
        "Todo derecho a dudar. ¿Qué disfrutas?",
        "Piensa en tu derecho a elegir. ¿Qué disfrutas?",
        "¿Disfrutas algo de la sociedad civil?",
        "¿Qué disfrutabas en tu etapa inicial?",
        "¿Qué disfrutabas en primaria?",
        "¿Disfrutas la comunicación con otras personas?",
        "¿Qué tal un diseño propio? Cuéntame qué disfrutas.",
    ],
)
def test_palabras_corrientes_no_se_rechazan(texto: str) -> None:
    assert motivo_rechazo(texto, PLANTILLA, {}) is None


def _resultados(ids: list[str]) -> dict:
    return {
        "nucleo": [
            {"carrera": c, "nombre": atomos.CARRERAS[c], "base": 0.7, "etiquetas": ["empate"]}
            for c in ids
        ]
    }


@pytest.mark.parametrize("carrera", atomos.CARRERAS)
def test_la_plantilla_de_resultados_de_cada_carrera_pasa_la_guardia(carrera: str) -> None:
    resultados = _resultados([carrera])
    base = templates.plantilla("MOSTRAR_RESULTADOS", "RESULTADOS", {}, None, resultados)
    datos = {"marcadores": templates.marcadores_de(resultados)}
    assert motivo_rechazo(base, base, datos) is None
    escrita = templates.rellenar(base, {f"carrera:{carrera}": atomos.CARRERAS[carrera]})
    assert motivo_rechazo(escrita, base, datos) is None


def test_el_mensaje_de_resultados_nombra_como_maximo_tres_carreras() -> None:
    resultados = _resultados(list(atomos.CARRERAS))
    texto = templates.plantilla("MOSTRAR_RESULTADOS", "RESULTADOS", {}, None, resultados)
    ids = {c for c in atomos.CARRERAS if f"{{carrera:{c}}}" in texto}
    assert len(ids) == templates.MAX_CARRERAS_MENSAJE == 3


def test_la_bienvenida_dice_cuantas_carreras_son_sin_listarlas() -> None:
    texto = templates.mensaje("PREGUNTAR_FASE", "BIENVENIDA", {}, None, None)
    assert str(len(atomos.CARRERAS)) in texto
    assert len(texto.split("\n")) <= 2
    assert not any(nombre in texto for nombre in atomos.CARRERAS.values())


def test_el_redactor_solo_recibe_las_carreras_que_nombra_la_plantilla() -> None:
    """D137: con 19 resultados, Gemini no puede añadir una cuarta carrera al mensaje."""
    resultados = _resultados(list(atomos.CARRERAS))
    base = templates.plantilla("MOSTRAR_RESULTADOS", "RESULTADOS", {}, None, resultados)
    datos = datos_para_redactar(resultados, base)
    carreras = [clave for clave in datos["marcadores"] if clave.startswith("carrera:")]
    assert len(carreras) == templates.MAX_CARRERAS_MENSAJE
    fuera = list(atomos.CARRERAS)[templates.MAX_CARRERAS_MENSAJE]
    texto = f"{base} Mira también {{carrera:{fuera}}}."
    assert motivo_rechazo(texto, base, datos) == MotivoRechazo.MARCADOR_AJENO


# --- Ronda 2 (R1, R4, R5) ---


def _datos(*ids: str) -> dict:
    return {"marcadores": {f"carrera:{c}": atomos.CARRERAS[c] for c in ids}}


@pytest.mark.parametrize(
    "texto",
    [
        "Considera Historia.",
        "Te iría bien Física.",
        "Mira Energía.",
        "Te iría bien Inglés.",
        "Piensa en Francés.",
        "Quizá te guste Secundaria.",
        "Revisa las Ciencias Sociales.",
        "Mira las Políticas.",
        "Te iría bien Lengua.",
        "Piensa en algo de Humana.",
    ],
)
def test_r1_una_palabra_de_un_nombre_de_carrera_ajena_no_pasa(texto: str) -> None:
    motivo = motivo_rechazo(texto, PLANTILLA, _datos("ing_sistemas"))
    assert motivo == MotivoRechazo.NOMBRE_PROPIO


@pytest.mark.parametrize("carrera", atomos.CARRERAS)
def test_r1_el_nombre_completo_de_una_carrera_de_los_datos_pasa(carrera: str) -> None:
    texto = f"Mira {atomos.CARRERAS[carrera]} con calma."
    assert motivo_rechazo(texto, PLANTILLA, _datos(carrera)) is None


@pytest.mark.parametrize(
    ("carrera", "texto"),
    [
        ("ing_sistemas", "Mira Sistemas e Informática con calma."),
        ("ing_sistemas", "Te ves como Ingeniero de Sistemas."),
        ("enfermeria", "Te ves como Enfermera."),
        ("comunicacion_social", "Te ves como Comunicadora."),
        ("biotecnologia", "Lo Biotecnológico encaja contigo."),
        ("edu_sec_ingles_frances", "Mira Inglés y Francés."),
    ],
)
def test_r1_los_alias_de_una_carrera_de_los_datos_pasan(carrera: str, texto: str) -> None:
    assert motivo_rechazo(texto, PLANTILLA, _datos(carrera)) is None


@pytest.mark.parametrize(
    "texto",
    [
        "Es tu derecho elegir con calma. ¿Qué disfrutas?",
        "Tienes todo el derecho de cambiar tus datos. ¿Qué disfrutas?",
        "Piensa en el derecho de elegir. ¿Qué disfrutas?",
        "Está el derecho a dudar. ¿Qué disfrutas?",
    ],
)
def test_r4_derecho_como_palabra_corriente_pasa(texto: str) -> None:
    assert motivo_rechazo(texto, PLANTILLA, {}) is None


@pytest.mark.parametrize(
    "texto",
    [
        "Te iría bien el derecho.",
        "Elige derecho.",
        "Mira la carrera de derecho.",
        "Puedes estudiar el derecho de familia.",
        "¿Qué tal tu Derecho?",
        "Piensa en el Derecho de la empresa.",
    ],
)
def test_r4_derecho_como_carrera_ajena_se_rechaza(texto: str) -> None:
    assert motivo_rechazo(texto, PLANTILLA, {}) == MotivoRechazo.CARRERA


@pytest.mark.parametrize(
    ("ids", "esperado"),
    [
        (
            ["ing_civil", "ing_mecanica", "enfermeria"],
            "{carrera:ing_civil}, {carrera:ing_mecanica} y {carrera:enfermeria}",
        ),
        (
            ["derecho_ciencias_politicas", "edu_sec_matematica_fisica", "enfermeria"],
            "{carrera:derecho_ciencias_politicas}; {carrera:edu_sec_matematica_fisica}; "
            "y {carrera:enfermeria}",
        ),
        (["ing_civil", "enfermeria"], "{carrera:ing_civil} y {carrera:enfermeria}"),
    ],
)
def test_r5_la_frase_de_empate_se_lee(ids: list[str], esperado: str) -> None:
    resultados = _resultados(ids)
    texto = templates.plantilla("MOSTRAR_RESULTADOS", "RESULTADOS", {}, None, resultados)
    assert f"Hay un empate entre {esperado}." in texto
    datos = {"marcadores": templates.marcadores_de(resultados)}
    assert motivo_rechazo(texto, texto, datos) is None
