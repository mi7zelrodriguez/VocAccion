"""Extractor por palabras clave (GEMINI_MODE=off): forma de CONTRATO §5 y reglas de T04."""

import asyncio
from typing import Any

import pytest

from backend.app.extractor_respaldo import (
    ExtractorPalabrasClave,
    es_frase_de_cierre,
    nivel_expresado,
)
from backend.app.settings import NIVEL_MENCION_POSITIVA, IaEstado
from backend.app.validator import porcion, validar_combinada, validar_extraccion


def extraer(fase: str, texto: str) -> dict[str, Any]:
    """Porción de la fase (forma de T04) de la extracción combinada (T06)."""
    resultado = asyncio.run(ExtractorPalabrasClave().extraer(fase, texto, None))
    return porcion(fase, resultado.datos, es_de_fase=True)


def intereses(texto: str) -> dict[str, tuple[int | None, str | None]]:
    detectados = extraer("INTERESES", texto)["intereses_detectados"]
    return {d["area"]: (d.get("nivel"), d.get("actividad_concreta")) for d in detectados}


def habilidades(texto: str) -> dict[str, Any]:
    detectadas = extraer("HABILIDADES", texto)["habilidades_detectadas"]
    return {
        d["habilidad"]: ("sin_experiencia" if d["sin_experiencia"] else d.get("nivel"))
        for d in detectadas
    }


# --- Forma ---


@pytest.mark.parametrize("fase", ["INTERESES", "HABILIDADES", "CONTEXTO"])
@pytest.mark.parametrize("texto", ["", "asdf qwerty", "me encanta programar", "x" * 500])
def test_salida_tiene_la_forma_del_contrato_y_pasa_la_lista_blanca(fase: str, texto: str) -> None:
    salida = extraer(fase, texto)
    assert validar_extraccion(fase, salida) == salida


def test_fase_desconocida_no_lanza() -> None:
    resultado = asyncio.run(ExtractorPalabrasClave().extraer("RESULTADOS", "hola", None))
    assert resultado.datos == VACIA
    assert resultado.ia_estado is IaEstado.OFF


def test_nunca_lanza_con_entrada_rara() -> None:
    resultado = asyncio.run(ExtractorPalabrasClave().extraer("INTERESES", None, None))  # type: ignore[arg-type]
    assert resultado.datos == VACIA


# --- Forma combinada (T06, D77) ---

VACIA = {
    "intereses": [],
    "habilidades": [],
    "contexto": {"metas": [], "formacion": "no_indica", "movilidad": "no_indica"},
    "ambiguedades": [],
    "omitido_explicitamente": False,
}


@pytest.mark.parametrize("texto", ["", "asdf qwerty", "me encanta programar", "x" * 500])
def test_extraccion_combinada_pasa_la_lista_blanca(texto: str) -> None:
    datos = asyncio.run(ExtractorPalabrasClave().extraer("INTERESES", texto, None)).datos
    assert validar_combinada(datos) == datos


def test_frase_d77_trae_interes_y_meta_a_la_vez() -> None:
    texto = "me gusta la tecnología y quiero trabajar de forma independiente"
    datos = asyncio.run(ExtractorPalabrasClave().extraer("INTERESES", texto, None)).datos
    assert datos["intereses"] == [
        {"area": "informatica", "nivel": 3, "actividad_concreta": "tecnologia"}
    ]
    assert datos["contexto"]["metas"] == ["emprender"]


@pytest.mark.parametrize(
    ("texto", "area"),
    [
        ("me gusta la tecnologia", "informatica"),
        ("me encantan las computadoras", "informatica"),
        ("me interesa lo tecnológico", "informatica"),
    ],
)
def test_sinonimos_de_tecnologia(texto: str, area: str) -> None:
    assert area in intereses(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "quiero ser mi propio jefe",
        "trabajar por mi cuenta",
        "tener mi propio negocio",
        "trabajar de forma independiente",
    ],
)
def test_sinonimos_de_emprender(texto: str) -> None:
    assert extraer("CONTEXTO", texto)["metas"] == ["emprender"]


def test_programo_bien_es_habilidad_con_nivel() -> None:
    assert habilidades("programo bien") == {"programacion_tecnica": 3}


def test_omision_solo_si_no_hay_nada_en_ninguna_porcion() -> None:
    datos = asyncio.run(ExtractorPalabrasClave().extraer("HABILIDADES", "no sé", None)).datos
    assert datos["omitido_explicitamente"] is True


# --- Intereses ---


def test_flujo_a1_intereses() -> None:
    assert intereses("Me encanta programar y me gusta la matemática") == {
        "informatica": (4, "programar"),
        "matematica": (3, None),
    }


def test_normaliza_tildes_y_mayusculas_y_palabra_completa() -> None:
    assert intereses("ME GUSTA LA BIOLOGÍA") == {"ciencias_naturales": (3, "biologia")}
    # "arte" dentro de "parte" no cuenta.
    assert intereses("me gusta la parte final") == {}


def test_marcador_mas_largo_gana() -> None:
    assert intereses("no me gusta el dibujo") == {"arte_diseno": (0, "dibujo")}


@pytest.mark.parametrize("texto", ["no me interesa la quimica", "no disfruto la quimica"])
def test_negacion_de_cualquier_marcador_es_cero(texto: str) -> None:
    assert intereses(texto) == {"ciencias_naturales": (0, "quimica")}


def test_marcador_siguiente_si_no_hay_anterior() -> None:
    assert intereses("la estadistica me apasiona") == {"matematica": (4, "estadistica")}


def test_sin_marcador_no_lleva_nivel() -> None:
    assert intereses("algebra") == {"matematica": (None, "algebra")}


def test_clausulas_separadas_por_pero() -> None:
    assert intereses("me encanta dibujar pero las finanzas regular") == {
        "arte_diseno": (4, "dibujar"),
        "gestion": (2, "finanzas"),
    }


def test_marcador_no_cruza_la_coma() -> None:
    assert intereses("odio la quimica, programar") == {
        "ciencias_naturales": (0, "quimica"),
        "informatica": (None, "programar"),
    }


@pytest.mark.parametrize(
    ("texto", "nivel"),
    [
        ("amo la geometria", 4),
        ("disfruto la geometria", 3),
        ("la geometria mas o menos", 2),
        ("un poco la geometria", 1),
        ("detesto la geometria", 0),
        ("nada la geometria", 0),
    ],
)
def test_niveles_de_interes(texto: str, nivel: int) -> None:
    assert intereses(texto)["matematica"][0] == nivel


def test_nombre_de_area_es_mencion_generica() -> None:
    assert intereses("me gustan las ciencias naturales") == {"ciencias_naturales": (3, None)}
    assert intereses("me gusta el arte y el diseño") == {"arte_diseno": (3, None)}


def test_actividad_gana_a_la_mencion_generica_de_la_misma_area() -> None:
    assert intereses("me gusta la matematica, sobre todo el calculo") == {
        "matematica": (3, "calculo")
    }


def test_frases_de_varias_palabras() -> None:
    assert intereses("me interesan las paginas web y organizar eventos") == {
        "informatica": (3, "paginas web"),
        "gestion": (3, "organizar eventos"),
    }


@pytest.mark.parametrize("texto", ["no sé", "Prefiero no decir", "paso", "ni idea"])
def test_omision_explicita(texto: str) -> None:
    salida = extraer("INTERESES", texto)
    assert salida["omitido_explicitamente"] is True
    assert salida["intereses_detectados"] == []


def test_omision_no_cuenta_si_hay_atomos() -> None:
    assert extraer("INTERESES", "no sé, quizá programar")["omitido_explicitamente"] is False


# --- Habilidades ---


def test_flujo_a1_habilidades() -> None:
    texto = "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar"
    assert habilidades(texto) == {
        "analisis_logico": 4,
        "trabajo_equipo": 3,
        "programacion_tecnica": 3,
    }


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("excelente para exponer", 4),
        ("me resulta facil colaborar", 3),
        ("regular para liderar", 2),
        ("me cuesta hablar en publico", 1),
        ("no soy bueno con el codigo", 1),
        ("nunca he liderado", None),
        ("nunca lidero", "sin_experiencia"),
        ("sin experiencia en programacion", "sin_experiencia"),
        ("no he dirigido ni organizo nada", "sin_experiencia"),
    ],
)
def test_niveles_de_habilidad(texto: str, esperado: Any) -> None:
    detectadas = habilidades(texto)
    if esperado is None:
        assert detectadas == {}
    else:
        assert list(detectadas.values()) == [esperado]


def test_creatividad_con_ideas() -> None:
    assert habilidades("tengo buenas ideas") == {"creatividad": None}


# --- Contexto ---


def test_flujo_a1_contexto() -> None:
    salida = extraer("CONTEXTO", "quiero innovar en tecnología, universidad, en Perú")
    assert salida["metas"] == ["innovar_tecnologia"]
    assert salida["formacion"] == "universitaria"
    assert salida["movilidad"] == "peru"


@pytest.mark.parametrize(
    ("texto", "metas"),
    [
        ("quiero un trabajo estable", ["estabilidad_laboral"]),
        ("tener mi empresa o un negocio propio", ["emprender"]),
        ("ayudar a la gente e investigar", ["ayudar_personas", "investigar"]),
        ("ganar bien, buen sueldo", ["buen_ingreso"]),
        ("crear tecnologia", ["innovar_tecnologia"]),
    ],
)
def test_metas(texto: str, metas: list[str]) -> None:
    assert extraer("CONTEXTO", texto)["metas"] == metas


@pytest.mark.parametrize(
    ("texto", "formacion", "movilidad"),
    [
        ("un instituto aqui en chimbote", "tecnica", "peru"),
        ("en otro pais", "no_indica", "extranjero"),
        ("fuera del pais, carrera tecnica", "tecnica", "extranjero"),
        ("me da igual", "no_indica", "indistinto"),
        ("cualquiera", "no_indica", "indistinto"),
    ],
)
def test_formacion_y_movilidad(texto: str, formacion: str, movilidad: str) -> None:
    salida = extraer("CONTEXTO", texto)
    assert (salida["formacion"], salida["movilidad"]) == (formacion, movilidad)


# --- Ayudas para aclaraciones y confirmación ---


@pytest.mark.parametrize("texto", ["no", "No.", "eso es todo", "Eso es todo!", "nada más", "listo"])
def test_frase_de_cierre_con_el_mensaje_entero(texto: str) -> None:
    assert es_frase_de_cierre(texto)


@pytest.mark.parametrize("texto", ["no me gusta nada", "listo para programar", "", "algo mas"])
def test_no_es_frase_de_cierre(texto: str) -> None:
    assert not es_frase_de_cierre(texto)


@pytest.mark.parametrize(
    ("fase", "texto", "esperado"),
    [
        ("INTERESES", "mucho", 4),
        ("INTERESES", "un poco nomas", 1),
        ("INTERESES", "no", 0),
        ("INTERESES", "para nada", 0),
        ("INTERESES", "hola", None),
        ("HABILIDADES", "muy bien", 4),
        ("HABILIDADES", "nunca lo hice", "sin_experiencia"),
        ("HABILIDADES", "quien sabe", None),
    ],
)
def test_nivel_expresado(fase: str, texto: str, esperado: Any) -> None:
    assert nivel_expresado(fase, texto) == esperado


# --- Ronda 2: segmentos por "y"/"e"/"ni" y negación (R1) ---


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("programar me encanta y dibujar no me gusta", {"informatica": 4, "arte_diseno": 0}),
        ("no me gusta mucho dibujar", {"arte_diseno": 1}),
        ("no me gusta nada dibujar", {"arte_diseno": 0}),
        ("me gusta programar y dibujar", {"informatica": 3, "arte_diseno": 3}),
        ("programar y dibujar me encantan", {"informatica": 4, "arte_diseno": 4}),
        ("no me gusta ni dibujar ni pintar", {"arte_diseno": 0}),
        ("me gusta la biología y no el dibujo", {"ciencias_naturales": 3, "arte_diseno": 0}),
        ("me encanta programar pero no la matemática", {"informatica": 4, "matematica": 0}),
        ("no me gusta dibujar me encanta programar", {"arte_diseno": 0, "informatica": 4}),
        ("no sé programar", {}),
        ("ni la matemática ni el arte", {"matematica": 0, "arte_diseno": 0}),
        ("no solo me gusta programar", {"informatica": 3}),
    ],
)
def test_r1_segmentos_y_negacion_en_intereses(texto: str, esperado: dict[str, int]) -> None:
    assert {area: nivel for area, (nivel, _) in intereses(texto).items()} == esperado


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("no soy muy bueno en lógica", {"analisis_logico": 1}),
        ("no sé programar", {"programacion_tecnica": "sin_experiencia"}),
        (
            "soy muy bueno en lógica y no sé programar",
            {"analisis_logico": 4, "programacion_tecnica": "sin_experiencia"},
        ),
        (
            "programar se me da muy bien y exponer me cuesta",
            {"programacion_tecnica": 4, "comunicacion_oral": 1},
        ),
        ("no me cuesta exponer", {"comunicacion_oral": 3}),
        ("no se me da bien programar", {"programacion_tecnica": 1}),
        ("soy bueno en lógica y no en equipo", {"analisis_logico": 3, "trabajo_equipo": 1}),
    ],
)
def test_r1_segmentos_y_negacion_en_habilidades(texto: str, esperado: dict[str, Any]) -> None:
    assert habilidades(texto) == esperado


@pytest.mark.parametrize(
    ("fase", "texto"),
    [
        ("INTERESES", "no me gusta mucho dibujar"),
        ("INTERESES", "no me gusta ni dibujar ni pintar"),
        ("HABILIDADES", "no soy muy bueno en lógica"),
        ("HABILIDADES", "no tampoco nunca me fue muy bien en equipo"),
    ],
)
def test_r1_la_negacion_nunca_da_nivel_2_o_mas(fase: str, texto: str) -> None:
    salida = extraer(fase, texto)
    clave = "intereses_detectados" if fase == "INTERESES" else "habilidades_detectadas"
    assert all((item["nivel"] or 0) < 2 for item in salida[clave])


# --- Marcadores libres para aclaraciones (R2) ---


@pytest.mark.parametrize(
    ("fase", "texto", "esperado"),
    [
        ("INTERESES", "odio la biología", None),
        ("INTERESES", "me encanta la química", None),
        ("INTERESES", "mucho, pero odio la biología", 4),
        ("INTERESES", "no mucho", 1),
        ("INTERESES", "hmm no estoy seguro", None),
        ("INTERESES", "no, tampoco", 0),
        ("HABILIDADES", "soy muy bueno en equipo", None),
        ("HABILIDADES", "me cuesta exponer", None),
        ("HABILIDADES", "más o menos", 2),
    ],
)
def test_r2_nivel_expresado_ignora_marcadores_de_otras_menciones(
    fase: str, texto: str, esperado: Any
) -> None:
    assert nivel_expresado(fase, texto) == esperado


# --- R3: "ciencias de ..." ---


def test_r3_ciencias_de_la_comunicacion_y_computacion() -> None:
    assert intereses("me gustan las ciencias de la comunicación") == {"comunicacion": (3, None)}
    assert intereses("estudiar ciencias de la computación") == {"informatica": (None, None)}
    assert intereses("me gustan las ciencias") == {"ciencias_naturales": (3, None)}


# --- R4: la omisión es el mensaje entero ---


@pytest.mark.parametrize("texto", ["paso tiempo pintando", "no sé bien qué decir", "paso de eso"])
def test_r4_omision_solo_con_el_mensaje_entero(texto: str) -> None:
    assert extraer("INTERESES", texto)["omitido_explicitamente"] is False


# --- R8: negación pospuesta ---


def registrado(texto: str) -> dict[str, int]:
    """Nivel que se registraría: el extraído o, sin marcador, la mención positiva."""
    return {
        area: NIVEL_MENCION_POSITIVA if nivel is None else nivel
        for area, (nivel, _) in intereses(texto).items()
    }


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("me encanta programar y la matemática no", {"informatica": 4, "matematica": 0}),
        ("me gusta programar y dibujar tampoco", {"informatica": 3, "arte_diseno": 0}),
        ("me gusta programar pero la matemática nunca", {"informatica": 3, "matematica": 0}),
        ("la matemática no mucho", {"matematica": 1}),
        ("programar no, dibujar sí", {"informatica": 0, "arte_diseno": 3}),
    ],
)
def test_r8_negacion_pospuesta_en_intereses(texto: str, esperado: dict[str, int]) -> None:
    assert registrado(texto) == esperado


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("soy bueno en lógica y exponer no", {"analisis_logico": 3, "comunicacion_oral": 1}),
        (
            "soy bueno en lógica y exponer nunca",
            {"analisis_logico": 3, "comunicacion_oral": "sin_experiencia"},
        ),
        ("exponer no me cuesta", {"comunicacion_oral": 3}),
    ],
)
def test_r8_negacion_pospuesta_en_habilidades(texto: str, esperado: dict[str, Any]) -> None:
    assert habilidades(texto) == esperado
