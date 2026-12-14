"""Tests de `prolog_runner`: validación previa, ejecución real de swipl, fallos y timeout."""

import ctypes
import json
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from backend.app.errores import ErrorProlog, ErrorValidacion
from backend.app.prolog_runner import PrologRunner, hechos_desde_creencias, parsear_salida
from backend.app.settings import PREFIJO_TEMPORAL

# Perfil p1 de prolog/tests/perfiles (ranking esperado en prolog/tests/esperado.json).
CREENCIAS_P1: dict[str, Any] = {
    "intereses": {
        "matematica": 3,
        "informatica": 4,
        "comunicacion": 0,
        "ciencias_naturales": 0,
        "gestion": 0,
        "arte_diseno": 0,
    },
    "habilidades": {
        "analisis_logico": 4,
        "programacion_tecnica": 4,
        "comunicacion_oral": 1,
        "trabajo_equipo": 2,
        "creatividad": "desconocido",
        "organizacion_liderazgo": "desconocido",
    },
    "metas": ["innovar_tecnologia"],
    "formacion": "universitaria",
    "movilidad": "peru",
}
RANKING_P1 = json.loads(
    (Path(__file__).parents[2] / "prolog" / "tests" / "esperado.json").read_text(encoding="utf-8")
)["p1"]["ranking"]
TIMEOUT_CORTO_S = 1.0
MARGEN_TIMEOUT_S = 4.0
STILL_ACTIVE = 259
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def temporales(directorio: Path) -> list[Path]:
    """Archivos de hechos que quedaron en el directorio temporal."""
    return list(directorio.glob(f"{PREFIJO_TEMPORAL}*"))


def proceso_vivo(pid: int) -> bool:
    """Indica si el proceso sigue vivo, sin enviarle señales."""
    if sys.platform == "win32":
        kernel32 = ctypes.windll.kernel32
        manejador = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not manejador:
            return False
        codigo = ctypes.c_ulong()
        try:
            kernel32.GetExitCodeProcess(manejador, ctypes.byref(codigo))
        finally:
            kernel32.CloseHandle(manejador)
        return codigo.value == STILL_ACTIVE
    return Path(f"/proc/{pid}").exists()


def modulo_prolog(directorio: Path, nombre: str, codigo: str) -> Path:
    """Escribe un módulo Prolog de prueba que reemplaza a los del núcleo."""
    ruta = directorio / nombre
    ruta.write_text(codigo, encoding="utf-8")
    return ruta


# --- Validación y generación de hechos ---


def test_hechos_desde_creencias_genera_los_cinco_predicados() -> None:
    hechos = hechos_desde_creencias(CREENCIAS_P1)
    assert "interes(e1, informatica, 4)." in hechos
    assert "habilidad(e1, creatividad, desconocido)." in hechos
    assert "meta(e1, innovar_tecnologia)." in hechos
    assert "prefiere_formacion(e1, universitaria)." in hechos
    assert "movilidad(e1, peru)." in hechos


def test_hechos_desde_creencias_vacias_sin_hechos() -> None:
    assert "(" not in hechos_desde_creencias({}).replace(":- encoding(utf8).", "")


@pytest.mark.parametrize(
    "creencias",
    [
        {"intereses": {"x). halt. %": 3}},
        {"intereses": {"Matematica": 3}},
        {"intereses": {"matematica\n": 3}},
        {"intereses": {"matematica": 5}},
        {"intereses": {"matematica": -1}},
        {"intereses": {"matematica": True}},
        {"intereses": {"matematica": "desconocido"}},
        {"intereses": {"matematica": 2.5}},
        {"habilidades": {"creatividad": "nada"}},
        {"metas": ["emprender", "x). halt. %"]},
        {"formacion": "universitaria). halt. %"},
        {"movilidad": "Peru"},
        {"metas": "emprender"},
    ],
)
async def test_dato_invalido_se_rechaza_antes_de_escribir(
    creencias: dict[str, Any], tmp_path: Path
) -> None:
    runner = PrologRunner(dir_temporal=tmp_path)
    with pytest.raises(ErrorValidacion):
        await runner.evaluar(creencias)
    assert temporales(tmp_path) == []


# --- Ejecución real ---


async def test_evaluar_p1_da_el_ranking_esperado_y_borra_el_temporal(tmp_path: Path) -> None:
    resultado = await PrologRunner(dir_temporal=tmp_path).evaluar(CREENCIAS_P1)
    assert len(resultado["carreras"]) == 19
    nombres = {c["carrera"]: c["nombre"] for c in resultado["carreras"]}
    ranking = [
        fila["carrera"]
        for fila in sorted(
            resultado["vocacional"],
            key=lambda fila: (-fila["base"], nombres[fila["carrera"]]),
        )
    ]
    assert ranking == RANKING_P1
    assert all(traza["valor"] != "desconocido" for traza in resultado["trazas"])
    assert {fila["estado"] for fila in resultado["contexto"]} <= {
        "coincide",
        "no_registrado",
        "sin_datos",
    }
    assert resultado["fuentes"]
    assert temporales(tmp_path) == []


async def test_evaluar_sin_creencias_lista_las_carreras(tmp_path: Path) -> None:
    resultado = await PrologRunner(dir_temporal=tmp_path).evaluar({})
    assert len(resultado["carreras"]) == 19
    assert resultado["vocacional"] == []


async def test_codigo_distinto_de_cero_descarta_toda_la_salida(tmp_path: Path) -> None:
    modulo = modulo_prolog(
        tmp_path,
        "falla.pl",
        "ejecutar_evaluacion(_) :- format('CARRERA|x|X~n'), fail.\n",
    )
    dir_hechos = tmp_path / "hechos"
    dir_hechos.mkdir()
    runner = PrologRunner(modulos=[modulo], dir_temporal=dir_hechos)
    with pytest.raises(ErrorProlog):
        await runner.evaluar({})
    assert temporales(dir_hechos) == []


async def test_stderr_no_vacio_es_error(tmp_path: Path) -> None:
    modulo = modulo_prolog(
        tmp_path,
        "aviso.pl",
        "ejecutar_evaluacion(_) :- format(user_error, 'aviso~n', []).\n",
    )
    with pytest.raises(ErrorProlog):
        await PrologRunner(modulos=[modulo], dir_temporal=tmp_path).evaluar({})


async def test_ejecutable_inexistente_es_error_prolog(tmp_path: Path) -> None:
    runner = PrologRunner(ejecutable="swipl_que_no_existe", dir_temporal=tmp_path)
    with pytest.raises(ErrorProlog):
        await runner.evaluar({})
    assert temporales(tmp_path) == []


async def test_timeout_mata_el_proceso_y_borra_el_temporal(tmp_path: Path) -> None:
    archivo_pid = tmp_path / "pid.txt"
    modulo = modulo_prolog(
        tmp_path,
        "bucle.pl",
        "ejecutar_evaluacion(_) :- current_prolog_flag(pid, P),\n"
        f"    open('{archivo_pid.as_posix()}', write, S), write(S, P), close(S),\n"
        "    repeat, fail.\n",
    )
    dir_hechos = tmp_path / "hechos"
    dir_hechos.mkdir()
    runner = PrologRunner(modulos=[modulo], timeout_s=TIMEOUT_CORTO_S, dir_temporal=dir_hechos)
    inicio = time.monotonic()
    with pytest.raises(ErrorProlog):
        await runner.evaluar({})
    assert time.monotonic() - inicio < TIMEOUT_CORTO_S + MARGEN_TIMEOUT_S
    assert temporales(dir_hechos) == []
    pid = int(archivo_pid.read_text(encoding="utf-8"))
    assert not proceso_vivo(pid)


class _ArchivoQueFalla:
    """Envoltorio de un archivo recién creado cuya escritura falla (disco lleno simulado)."""

    def __init__(self, archivo: Any) -> None:
        self._archivo = archivo

    def __enter__(self) -> "_ArchivoQueFalla":
        return self

    def __exit__(self, *excepcion: object) -> None:
        self._archivo.close()

    def write(self, texto: str) -> int:
        raise OSError("disco lleno (simulado)")


async def test_fallo_al_escribir_el_temporal_lo_borra(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R5: el archivo ya existe cuando falla la escritura; ErrorProlog y el finally lo borra."""
    abrir_original = Path.open
    creados: list[Path] = []

    def abrir_y_fallar(ruta: Path, *args: Any, **kwargs: Any) -> Any:
        archivo = abrir_original(ruta, *args, **kwargs)
        if ruta.name.startswith(PREFIJO_TEMPORAL):
            creados.append(ruta)
            return _ArchivoQueFalla(archivo)
        return archivo

    monkeypatch.setattr(Path, "open", abrir_y_fallar)
    with pytest.raises(ErrorProlog):
        await PrologRunner(dir_temporal=tmp_path).evaluar(CREENCIAS_P1)
    assert len(creados) == 1
    assert temporales(tmp_path) == []


# --- Parseo D33 ---


def test_parsear_salida_acepta_finales_de_linea_windows() -> None:
    texto = (
        "CARRERA|ing_sistemas|Ingeniería de Sistemas\r\n"
        "VOCACIONAL|ing_sistemas|0.6125|0.8333|0.7229|3|3\r\n"
        "TRAZA|ing_sistemas|interes|informatica|4|0.50\r\n"
        "TRAZA|ing_sistemas|habilidad|analisis_logico|4|-\r\n"
        "CONTEXTO|ing_sistemas|meta|innovar_tecnologia|coincide\r\n"
        "FUENTE|ing_sistemas|src_1|Título|https://x|2026-12-09\r\n"
    )
    resultado = parsear_salida(texto)
    assert resultado["carreras"] == [
        {"carrera": "ing_sistemas", "nombre": "Ingeniería de Sistemas"}
    ]
    assert resultado["vocacional"][0]["base"] == pytest.approx(0.7229)
    assert resultado["vocacional"][0]["ni"] == 3
    assert resultado["trazas"][0]["peso"] == pytest.approx(0.5)
    assert resultado["trazas"][1]["peso"] is None
    assert resultado["contexto"][0]["estado"] == "coincide"
    assert resultado["fuentes"][0]["fecha"] == "2026-12-09"


@pytest.mark.parametrize(
    "linea",
    ["CARRERA|x", "VOCACIONAL|x|0.1|0.2|0.3|1", "DESCONOCIDO|x", "VOCACIONAL|x|a|b|c|1|1"],
)
def test_parsear_salida_rechaza_lineas_fuera_de_formato(linea: str) -> None:
    with pytest.raises(ErrorProlog):
        parsear_salida(linea + "\n")
