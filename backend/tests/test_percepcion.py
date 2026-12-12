"""Percepción de los especialistas: aclaraciones, cierre y re-menciones (R2, R5, R6)."""

import asyncio
from typing import Any

from backend.app.extractor_respaldo import ExtractorPalabrasClave
from backend.app.graph.agentes import Percepcion, habilidades, intereses
from backend.app.validator import porcion, validar_extraccion


def percibir(modulo: Any, fase: str, texto: str, **estado: Any) -> Percepcion:
    combinada = asyncio.run(ExtractorPalabrasClave().extraer(fase, texto, None)).datos
    crudo = porcion(fase, combinada, es_de_fase=True)
    return modulo.percibir(estado, validar_extraccion(fase, crudo), None, texto)


def pendiente(tipo: str, objetivo: str) -> dict[str, Any]:
    return {"tipo": tipo, "objetivo": objetivo, "nivel_provisional": None, "intentos": 0}


def registro(percepcion: Percepcion) -> dict[str, Any]:
    return {atomo: valor for _, atomo, valor in percepcion.registro}


# --- R2: una intensidad de otra mención no resuelve la aclaración ---


def test_r2_intereses_otra_area_no_resuelve_el_pendiente() -> None:
    abierto = pendiente("nivel_interes", "matematica")
    resultado = percibir(intereses, "INTERESES", "odio la biología", pendiente=abierto)
    assert registro(resultado) == {"ciencias_naturales": 0}
    assert resultado.pendiente == {**abierto, "intentos": 1}


def test_r2_intereses_intensidad_libre_resuelve() -> None:
    abierto = pendiente("nivel_interes", "matematica")
    resultado = percibir(intereses, "INTERESES", "mucho", pendiente=abierto)
    assert registro(resultado) == {"matematica": 4}
    assert resultado.pendiente is None


def test_r2_intereses_libre_y_otra_mencion() -> None:
    abierto = pendiente("nivel_interes", "matematica")
    resultado = percibir(intereses, "INTERESES", "mucho, pero odio la biología", pendiente=abierto)
    assert registro(resultado) == {"matematica": 4, "ciencias_naturales": 0}
    assert resultado.pendiente is None


def test_r2_habilidades_otra_habilidad_no_resuelve_el_pendiente() -> None:
    abierto = pendiente("nivel_habilidad", "creatividad")
    resultado = percibir(habilidades, "HABILIDADES", "soy muy bueno en equipo", pendiente=abierto)
    assert registro(resultado) == {"trabajo_equipo": 4}
    assert resultado.pendiente == {**abierto, "intentos": 1}


# --- R5: frase de cierre en habilidades ---


def test_r5_frase_de_cierre_en_habilidades_es_continuar() -> None:
    for texto in ("eso es todo", "nada más", "listo", "no"):
        resultado = percibir(habilidades, "HABILIDADES", texto, pendiente=None)
        assert resultado.continuo is True
        assert resultado.reconocido is True


# --- R6: una mención sin marcador no cambia un nivel ya registrado ---


def test_r6_intereses_remencion_sin_marcador_no_cambia_nada() -> None:
    creencias = {"intereses": {"arte_diseno": 4}}
    resultado = percibir(intereses, "INTERESES", "el arte", creencias=creencias)
    assert registro(resultado) == {}
    assert resultado.pendiente is None
    resultado = percibir(intereses, "INTERESES", "dibujar", creencias=creencias)
    assert registro(resultado) == {}


def test_r6_intereses_remencion_con_marcador_o_negacion_cambia() -> None:
    creencias = {"intereses": {"arte_diseno": 4}}
    resultado = percibir(intereses, "INTERESES", "odio el arte", creencias=creencias)
    assert registro(resultado) == {"arte_diseno": 0}
    assert resultado.pendiente is None
    resultado = percibir(intereses, "INTERESES", "no me gusta dibujar", creencias=creencias)
    assert registro(resultado) == {"arte_diseno": 0}


def test_r6_habilidades_desconocido_se_puede_sobrescribir() -> None:
    creencias = {"habilidades": {"creatividad": 4, "trabajo_equipo": "desconocido"}}
    resultado = percibir(
        habilidades, "HABILIDADES", "creatividad y equipo", creencias=creencias, pendiente=None
    )
    assert registro(resultado) == {"trabajo_equipo": 3}


# --- R8: negación pospuesta con aclaración abierta ---


def test_r8_negacion_pospuesta_resuelve_la_aclaracion() -> None:
    abierto = pendiente("nivel_interes", "matematica")
    resultado = percibir(intereses, "INTERESES", "la matemática no", pendiente=abierto)
    assert registro(resultado) == {"matematica": 0}
    assert resultado.pendiente is None
