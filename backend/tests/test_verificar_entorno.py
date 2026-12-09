"""Tests sin red de las funciones puras de scripts/verificar_entorno.py."""

import pytest

from backend.app.settings import ModoGemini
from scripts.verificar_entorno import (
    Estado,
    Resultado,
    codigo_salida,
    describir_error_validacion,
    enmascarar_clave,
    evaluar_clave,
    evaluar_error_red,
    evaluar_modelos,
    formatear_tabla,
    normalizar_nombre_modelo,
    parsear_version,
    verificar_python,
)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("SWI-Prolog version 11.0.2 for x64-win64", (11, 0, 2)),
        ("SWI-Prolog version 9.3.2 for x86_64-linux", (9, 3, 2)),
        ("git version 2.55.0.windows.5", (2, 55, 0)),
        ("git version 2.43.0", (2, 43, 0)),
    ],
)
def test_parsear_version_extrae_tupla(texto: str, esperado: tuple[int, ...]) -> None:
    assert parsear_version(texto) == esperado


@pytest.mark.parametrize("texto", ["", "sin numeros", "version x.y"])
def test_parsear_version_texto_invalido_devuelve_none(texto: str) -> None:
    assert parsear_version(texto) is None


def test_verificar_python_minimo_cumple() -> None:
    assert verificar_python((3, 13, 1)).estado is Estado.OK
    assert verificar_python((3, 11, 0)).estado is Estado.OK


def test_verificar_python_antiguo_falla() -> None:
    resultado = verificar_python((3, 10, 12))
    assert resultado.estado is Estado.FALLA
    assert "3.11" in resultado.detalle


def test_enmascarar_clave_muestra_solo_final() -> None:
    clave = "AIzaSyEjemploDeClaveLarga1234"
    enmascarada = enmascarar_clave(clave)
    assert enmascarada.endswith("1234")
    assert "AIza" not in enmascarada
    assert clave not in enmascarada


def test_enmascarar_clave_corta_oculta_todo() -> None:
    assert enmascarar_clave("abc") == "****"


@pytest.mark.parametrize(
    ("hay_clave", "modo", "estado"),
    [
        (False, ModoGemini.LIVE, Estado.FALLA),
        (False, ModoGemini.MOCK, Estado.AVISO),
        (False, ModoGemini.OFF, Estado.AVISO),
        (True, ModoGemini.LIVE, Estado.OK),
        (True, ModoGemini.OFF, Estado.OK),
    ],
)
def test_evaluar_clave_segun_modo(hay_clave: bool, modo: ModoGemini, estado: Estado) -> None:
    assert evaluar_clave(hay_clave, modo, "****1234").estado is estado


def test_evaluar_clave_nunca_incluye_clave_completa() -> None:
    resultado = evaluar_clave(True, ModoGemini.LIVE, "****1234")
    assert "****1234" in resultado.detalle


def test_normalizar_nombre_modelo_quita_prefijo() -> None:
    assert normalizar_nombre_modelo("models/modelo-a") == "modelo-a"
    assert normalizar_nombre_modelo("modelo-a") == "modelo-a"


def test_evaluar_modelos_presentes_ok() -> None:
    resultados = evaluar_modelos(
        {"modelo-a", "modelo-b"}, "modelo-a", "models/modelo-b", ModoGemini.LIVE
    )
    assert [r.estado for r in resultados] == [Estado.OK, Estado.OK]


def test_evaluar_modelos_ausente_en_live_falla() -> None:
    resultados = evaluar_modelos({"modelo-a"}, "modelo-x", "modelo-a", ModoGemini.LIVE)
    assert resultados[0].estado is Estado.FALLA
    assert resultados[1].estado is Estado.OK


def test_evaluar_modelos_ausente_en_off_avisa() -> None:
    resultados = evaluar_modelos({"modelo-a"}, "modelo-x", "modelo-y", ModoGemini.OFF)
    assert [r.estado for r in resultados] == [Estado.AVISO, Estado.AVISO]


def test_evaluar_modelos_sin_configurar_live_falla_off_avisa() -> None:
    en_live = evaluar_modelos({"modelo-a"}, "", "", ModoGemini.LIVE)
    en_off = evaluar_modelos({"modelo-a"}, "", "", ModoGemini.OFF)
    assert [r.estado for r in en_live] == [Estado.FALLA, Estado.FALLA]
    assert [r.estado for r in en_off] == [Estado.AVISO, Estado.AVISO]


def test_evaluar_error_red_segun_modo() -> None:
    assert evaluar_error_red("timeout", ModoGemini.LIVE).estado is Estado.FALLA
    assert evaluar_error_red("timeout", ModoGemini.MOCK).estado is Estado.AVISO


def test_codigo_salida_cero_sin_fallas() -> None:
    resultados = [Resultado("a", Estado.OK, ""), Resultado("b", Estado.AVISO, "")]
    assert codigo_salida(resultados) == 0


def test_codigo_salida_uno_con_alguna_falla() -> None:
    resultados = [Resultado("a", Estado.OK, ""), Resultado("b", Estado.FALLA, "")]
    assert codigo_salida(resultados) == 1


def test_formatear_tabla_incluye_estados_y_componentes() -> None:
    tabla = formatear_tabla(
        [Resultado("Python", Estado.OK, "3.13.1"), Resultado("Clave", Estado.AVISO, "ausente")]
    )
    assert "Python" in tabla and "OK" in tabla
    assert "Clave" in tabla and "AVISO" in tabla


def test_formatear_tabla_alinea_columna_estado() -> None:
    tabla = formatear_tabla([Resultado("Python", Estado.OK, "3.13.1")])
    cabecera, _, fila = tabla.splitlines()
    assert cabecera.index("Detalle") == fila.index("3.13.1")


def test_describir_error_validacion_nombra_variable_sin_valor() -> None:
    errores = [{"loc": ("gemini_mode",), "msg": "Input should be 'live', 'mock' or 'off'"}]
    detalle = describir_error_validacion(errores)
    assert detalle.startswith("GEMINI_MODE:")
    assert "live" in detalle
