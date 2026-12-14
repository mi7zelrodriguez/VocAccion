"""`decidir()` (supervisor BDI): función pura, una prueba por rama a)–f) (A10, A11)."""

import copy
from typing import Any

import pytest

from backend.app import atomos
from backend.app.graph.integrador import Decision, decidir
from backend.app.graph.state import Accion, Fase
from backend.app.settings import MAX_ACLARACIONES, MAX_REPREGUNTAS, NIVEL_MENCION_POSITIVA

AGENTE_POR_FASE = {"INTERESES": "intereses", "HABILIDADES": "habilidades", "CONTEXTO": "contexto"}


def propuesta(**valores: Any) -> dict[str, Any]:
    base = {
        "reconocido": False,
        "nuevos": [],
        "confirmo": False,
        "omitio": False,
        "continuo": False,
        "por_chip": False,
        "cobertura": [],
    }
    return {**base, **valores}


def estado(
    fase: Fase,
    texto: str | None = "algo",
    creencias: dict[str, Any] | None = None,
    pendiente: dict[str, Any] | None = None,
    control: dict[str, Any] | None = None,
    **valores_propuesta: Any,
) -> dict[str, Any]:
    agente = AGENTE_POR_FASE.get(fase.value)
    return {
        "fase": fase.value,
        "entrada": {"texto": texto, "chip": None},
        "creencias": creencias or {},
        "pendiente": pendiente,
        "control": control or {},
        "omitidos": [],
        "propuestas": {agente: propuesta(**valores_propuesta)} if agente else {},
    }


def pendiente_de(tipo: str, objetivo: str, intentos: int, provisional: int | None = None):
    return {
        "tipo": tipo,
        "objetivo": objetivo,
        "nivel_provisional": provisional,
        "intentos": intentos,
    }


def test_decidir_es_pura() -> None:
    entrada = estado(Fase.INTERESES, creencias={"intereses": {"gestion": 3, "matematica": 2}})
    copia = copy.deepcopy(entrada)
    assert decidir(entrada) == decidir(entrada)
    assert entrada == copia
    assert isinstance(decidir(entrada), Decision)


# --- a) Entrada vacía ---


@pytest.mark.parametrize("fase", [Fase.BIENVENIDA, Fase.INTERESES, Fase.HABILIDADES, Fase.CONTEXTO])
def test_a_entrada_vacia_repite_la_pregunta_sin_cambios(fase: Fase) -> None:
    decision = decidir(estado(fase, texto=None, control={"intentos": {fase.value: 1}}))
    assert decision == Decision(accion=Accion.PREGUNTAR_FASE, fase=fase)


def test_a_entrada_vacia_con_pendiente_repite_la_aclaracion() -> None:
    pendiente = pendiente_de("actividad_interes", "matematica", 1)
    decision = decidir(estado(Fase.INTERESES, texto=None, pendiente=pendiente))
    assert decision == Decision(accion=Accion.PREGUNTAR_ACLARACION, fase=Fase.INTERESES)


def test_a_entrada_vacia_con_confirmacion_pedida_la_repite() -> None:
    control = {"confirmacion_pedida": True}
    decision = decidir(estado(Fase.INTERESES, texto=None, control=control))
    assert decision == Decision(accion=Accion.PEDIR_CONFIRMACION_INTERESES, fase=Fase.INTERESES)


# --- b) Pendiente ---


def test_b_pendiente_con_intentos_disponibles_pide_aclaracion() -> None:
    pendiente = pendiente_de("nivel_interes", "gestion", MAX_ACLARACIONES - 1)
    decision = decidir(estado(Fase.INTERESES, pendiente=pendiente))
    assert decision.accion is Accion.PREGUNTAR_ACLARACION
    assert decision.creencias == {}
    assert not decision.cerrar_pendiente


@pytest.mark.parametrize(("provisional", "nivel"), [(1, 1), (None, NIVEL_MENCION_POSITIVA)])
def test_b_pendiente_agotado_se_cierra_y_evalua_la_fase(
    provisional: int | None, nivel: int
) -> None:
    pendiente = pendiente_de("actividad_interes", "matematica", MAX_ACLARACIONES, provisional)
    decision = decidir(estado(Fase.INTERESES, pendiente=pendiente))
    assert decision.cerrar_pendiente
    assert decision.creencias == {"intereses": {"matematica": nivel}}
    assert decision.accion is Accion.PREGUNTAR_FASE  # 1 área y quedan repreguntas


def test_b_pendiente_de_habilidad_agotado_se_cierra_en_habilidades() -> None:
    pendiente = pendiente_de("nivel_habilidad", "creatividad", MAX_ACLARACIONES)
    decision = decidir(estado(Fase.HABILIDADES, pendiente=pendiente))
    assert decision.creencias["habilidades"] == {"creatividad": NIVEL_MENCION_POSITIVA}


# --- c) INTERESES ---


def test_c_sin_areas_y_quedan_repreguntas_pregunta_y_cuenta() -> None:
    decision = decidir(estado(Fase.INTERESES, control={"intentos": {"INTERESES": 1}}))
    assert decision.accion is Accion.PREGUNTAR_FASE
    assert decision.control == {"intentos": {"INTERESES": 2}}


def test_c_sin_areas_y_omitio_avisa_y_pasa_sin_ceros() -> None:
    decision = decidir(estado(Fase.INTERESES, omitio=True))
    assert decision.accion is Accion.AVISAR_EVIDENCIA_INSUFICIENTE
    assert decision.fase is Fase.HABILIDADES
    assert decision.omitidos == ("intereses",)
    assert "intereses" not in decision.creencias


def test_c_sin_areas_tras_repreguntas_avisa() -> None:
    control = {"intentos": {"INTERESES": MAX_REPREGUNTAS}}
    decision = decidir(estado(Fase.INTERESES, control=control))
    assert decision.accion is Accion.AVISAR_EVIDENCIA_INSUFICIENTE
    assert decision.omitidos == ("intereses",)


@pytest.mark.parametrize("bandera", ["confirmo", "continuo", "omitio"])
def test_c_con_areas_y_cierre_confirma_y_rellena_ceros(bandera: str) -> None:
    creencias = {"intereses": {"informatica": 4}}
    decision = decidir(estado(Fase.INTERESES, creencias=creencias, **{bandera: True}))
    assert decision.accion is Accion.SIGUIENTE_FASE
    assert decision.fase is Fase.HABILIDADES
    ceros = {area: 0 for area in atomos.AREAS if area != "informatica"}
    assert decision.creencias == {"intereses": ceros, "intereses_confirmados": True}


def test_c_una_area_con_repreguntas_pregunta() -> None:
    creencias = {"intereses": {"informatica": 4}}
    decision = decidir(estado(Fase.INTERESES, creencias=creencias, reconocido=True))
    assert decision.accion is Accion.PREGUNTAR_FASE
    assert decision.control == {"intentos": {"INTERESES": 1}}


def test_c_una_area_sin_repreguntas_pide_confirmacion() -> None:
    creencias = {"intereses": {"informatica": 4}}
    control = {"intentos": {"INTERESES": MAX_REPREGUNTAS}}
    decision = decidir(estado(Fase.INTERESES, creencias=creencias, control=control))
    assert decision.accion is Accion.PEDIR_CONFIRMACION_INTERESES


def test_c_dos_areas_pide_confirmacion_y_la_marca() -> None:
    creencias = {"intereses": {"informatica": 4, "matematica": 3}}
    decision = decidir(estado(Fase.INTERESES, creencias=creencias, reconocido=True))
    assert decision.accion is Accion.PEDIR_CONFIRMACION_INTERESES
    assert decision.control == {"confirmacion_pedida": True}
    assert decision.fase is Fase.INTERESES


def test_c_pedida_y_area_nueva_pide_otra_vez() -> None:
    creencias = {"intereses": {"informatica": 4, "matematica": 3, "gestion": 2}}
    decision = decidir(
        estado(
            Fase.INTERESES,
            creencias=creencias,
            control={"confirmacion_pedida": True},
            reconocido=True,
            nuevos=[{"atomo": "gestion", "nivel": 2}],
        )
    )
    assert decision.accion is Accion.PEDIR_CONFIRMACION_INTERESES
    assert decision.creencias == {}


def test_c_pedida_con_las_seis_areas_confirma() -> None:
    creencias = {"intereses": dict.fromkeys(atomos.AREAS, 2)}
    decision = decidir(
        estado(
            Fase.INTERESES,
            creencias=creencias,
            control={"confirmacion_pedida": True},
            reconocido=True,
            nuevos=[{"atomo": "gestion", "nivel": 2}],
        )
    )
    assert decision.accion is Accion.SIGUIENTE_FASE
    assert decision.creencias == {"intereses": {}, "intereses_confirmados": True}


def test_c_pedida_y_no_reconocido_repite_una_sola_vez() -> None:
    creencias = {"intereses": {"informatica": 4, "matematica": 3}}
    primera = decidir(
        estado(Fase.INTERESES, creencias=creencias, control={"confirmacion_pedida": True})
    )
    assert primera.accion is Accion.PEDIR_CONFIRMACION_INTERESES
    assert primera.control == {"confirmacion_repetida": True}
    control = {"confirmacion_pedida": True, "confirmacion_repetida": True}
    segunda = decidir(estado(Fase.INTERESES, creencias=creencias, control=control))
    assert segunda.accion is Accion.SIGUIENTE_FASE


def test_c_pedida_y_reconocido_sin_area_nueva_confirma() -> None:
    creencias = {"intereses": {"informatica": 4, "matematica": 3}}
    decision = decidir(
        estado(
            Fase.INTERESES,
            creencias=creencias,
            control={"confirmacion_pedida": True},
            reconocido=True,
        )
    )
    assert decision.accion is Accion.SIGUIENTE_FASE


# --- d) HABILIDADES ---


def test_d_tres_niveles_numericos_avanza_y_rellena_desconocido() -> None:
    creencias = {"habilidades": {"analisis_logico": 4, "trabajo_equipo": 3, "creatividad": 1}}
    decision = decidir(estado(Fase.HABILIDADES, creencias=creencias, reconocido=True))
    assert decision.accion is Accion.SIGUIENTE_FASE
    assert decision.fase is Fase.CONTEXTO
    faltantes = {"programacion_tecnica", "comunicacion_oral", "organizacion_liderazgo"}
    assert decision.creencias == {"habilidades": dict.fromkeys(faltantes, "desconocido")}
    assert decision.omitidos == ()


def test_d_desconocido_no_cuenta_como_nivel_numerico() -> None:
    creencias = {
        "habilidades": {"analisis_logico": 4, "trabajo_equipo": 3, "creatividad": "desconocido"}
    }
    decision = decidir(estado(Fase.HABILIDADES, creencias=creencias, reconocido=True))
    assert decision.accion is Accion.PREGUNTAR_FASE
    assert decision.control == {"intentos": {"HABILIDADES": 1}}


def test_d_omitir_avanza_con_todo_desconocido() -> None:
    decision = decidir(estado(Fase.HABILIDADES, omitio=True))
    assert decision.fase is Fase.CONTEXTO
    assert decision.creencias == {"habilidades": dict.fromkeys(atomos.HABILIDADES, "desconocido")}
    assert decision.omitidos == ("habilidades",)


def test_d_continuar_avanza() -> None:
    creencias = {"habilidades": {"creatividad": 2}}
    decision = decidir(estado(Fase.HABILIDADES, creencias=creencias, continuo=True))
    assert decision.fase is Fase.CONTEXTO


def test_d_tras_repreguntas_avanza() -> None:
    control = {"intentos": {"HABILIDADES": MAX_REPREGUNTAS}}
    decision = decidir(estado(Fase.HABILIDADES, control=control))
    assert decision.accion is Accion.SIGUIENTE_FASE
    assert decision.omitidos == ()


# --- e) CONTEXTO ---


def test_e_chip_de_contexto_sigue_preguntando() -> None:
    decision = decidir(estado(Fase.CONTEXTO, por_chip=True, reconocido=True))
    assert decision == Decision(accion=Accion.PREGUNTAR_FASE, fase=Fase.CONTEXTO)


@pytest.mark.parametrize(
    "valores",
    [
        {},
        {"reconocido": True},
        {"por_chip": True, "continuo": True},
        {"por_chip": True, "omitio": True},
    ],
)
def test_e_texto_continuar_u_omitir_muestra_resultados(valores: dict[str, Any]) -> None:
    decision = decidir(estado(Fase.CONTEXTO, **valores))
    assert decision.accion is Accion.MOSTRAR_RESULTADOS
    assert decision.fase is Fase.RESULTADOS
    assert decision.omitidos == (("contexto",) if valores.get("omitio") else ())


# --- f) RESULTADOS ---


@pytest.mark.parametrize("texto", [None, "otra vez"])
def test_f_resultados_siempre_muestra(texto: str | None) -> None:
    decision = decidir(estado(Fase.RESULTADOS, texto=texto))
    assert decision == Decision(accion=Accion.MOSTRAR_RESULTADOS, fase=Fase.RESULTADOS)


# --- No repreguntar: una fase ya completa se salta (T06, D77) ---

HABILIDADES_TRES = {"analisis_logico": 4, "programacion_tecnica": 3, "trabajo_equipo": 3}
CONTEXTO_COMPLETO = {"metas": ["emprender"], "formacion": "universitaria", "movilidad": "peru"}


def test_salto_confirmar_intereses_con_habilidades_completas_pasa_a_contexto() -> None:
    creencias = {"intereses": {"informatica": 4}, "habilidades": dict(HABILIDADES_TRES)}
    decision = decidir(estado(Fase.INTERESES, creencias=creencias, confirmo=True))
    assert decision.accion is Accion.SIGUIENTE_FASE
    assert decision.fase is Fase.CONTEXTO
    faltantes = set(atomos.HABILIDADES) - set(HABILIDADES_TRES)
    assert decision.creencias["habilidades"] == dict.fromkeys(faltantes, "desconocido")
    assert decision.creencias["intereses_confirmados"] is True


def test_salto_con_habilidades_y_contexto_completos_muestra_resultados() -> None:
    creencias = {
        "intereses": {"informatica": 4},
        "habilidades": dict(HABILIDADES_TRES),
        **CONTEXTO_COMPLETO,
    }
    decision = decidir(estado(Fase.INTERESES, creencias=creencias, confirmo=True))
    assert decision.accion is Accion.MOSTRAR_RESULTADOS
    assert decision.fase is Fase.RESULTADOS


def test_salto_habilidades_con_contexto_completo_muestra_resultados() -> None:
    creencias = {"habilidades": dict(HABILIDADES_TRES), **CONTEXTO_COMPLETO}
    decision = decidir(estado(Fase.HABILIDADES, creencias=creencias, reconocido=True))
    assert decision.accion is Accion.MOSTRAR_RESULTADOS
    assert decision.fase is Fase.RESULTADOS


def test_sin_salto_si_el_contexto_esta_incompleto() -> None:
    creencias = {"habilidades": dict(HABILIDADES_TRES), "metas": ["emprender"]}
    decision = decidir(estado(Fase.HABILIDADES, creencias=creencias, reconocido=True))
    assert decision == Decision(
        accion=Accion.SIGUIENTE_FASE,
        fase=Fase.CONTEXTO,
        creencias={
            "habilidades": dict.fromkeys(
                set(atomos.HABILIDADES) - set(HABILIDADES_TRES), "desconocido"
            )
        },
    )


def test_salto_tras_aviso_de_evidencia_insuficiente() -> None:
    creencias = {"habilidades": dict(HABILIDADES_TRES)}
    decision = decidir(estado(Fase.INTERESES, creencias=creencias, omitio=True))
    assert decision.accion is Accion.AVISAR_EVIDENCIA_INSUFICIENTE
    assert decision.fase is Fase.CONTEXTO
    assert decision.omitidos == ("intereses",)


def test_dos_habilidades_no_saltan_la_fase() -> None:
    creencias = {
        "intereses": {"informatica": 4},
        "habilidades": {"analisis_logico": 4, "creatividad": 3},
    }
    decision = decidir(estado(Fase.INTERESES, creencias=creencias, confirmo=True))
    assert decision.fase is Fase.HABILIDADES
    assert "habilidades" not in decision.creencias


# --- T05b: un turno que registra algo nuevo no suma repregunta ---


def test_d_registrar_algo_nuevo_no_suma_repregunta() -> None:
    creencias = {"habilidades": {"creatividad": "desconocido", "analisis_logico": 4}}
    control = {"intentos": {"HABILIDADES": 1}}
    nuevos = [{"atomo": "analisis_logico", "nivel": 4}]
    decision = decidir(
        estado(
            Fase.HABILIDADES,
            creencias=creencias,
            control=control,
            reconocido=True,
            nuevos=nuevos,
        )
    )
    assert decision == Decision(accion=Accion.PREGUNTAR_FASE, fase=Fase.HABILIDADES)


def test_d_pantalla_con_pocos_niveles_avanza_sin_marcar_omision() -> None:
    creencias = {"habilidades": dict.fromkeys(atomos.HABILIDADES, "desconocido")}
    decision = decidir(estado(Fase.HABILIDADES, creencias=creencias, continuo=True))
    assert decision.fase is Fase.CONTEXTO
    assert decision.omitidos == ()


def test_f_resultados_con_correccion_sigue_mostrando_y_es_pura() -> None:
    """T13 (D124): la corrección no cambia la acción; decidir() no muta el estado."""
    entrada = {"texto": None, "chip": None, "correccion": {"metas": []}, "tras_resultados": True}
    original = {**estado(Fase.RESULTADOS, texto=None), "entrada": entrada}
    copia = copy.deepcopy(original)
    decision = decidir(original)
    assert decision == Decision(accion=Accion.MOSTRAR_RESULTADOS, fase=Fase.RESULTADOS)
    assert original == copia
