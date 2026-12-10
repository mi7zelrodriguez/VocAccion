"""Pruebas del núcleo Prolog (T02): formato, catálogo, cobertura, ranking, contexto y errores.

Cada prueba lanza un proceso `swipl` con lista de argumentos (sin shell), como lo hará el backend.
"""

import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest

DIR_PROLOG = Path(__file__).resolve().parents[1]
DIR_TESTS = DIR_PROLOG / "tests"
DIR_PERFILES = DIR_TESTS / "perfiles"
FICHAS = DIR_PROLOG.parent / "docs" / "catalogo" / "fichas.md"
ESPERADO = json.loads((DIR_TESTS / "esperado.json").read_text(encoding="utf-8"))

CATALOGO = DIR_PROLOG / "catalogo.pl"
ESPECIALISTAS = ("intereses.pl", "habilidades.pl", "contexto.pl")
MODULOS = [
    CATALOGO,
    *(DIR_PROLOG / nombre for nombre in ESPECIALISTAS),
    DIR_PROLOG / "integrador.pl",
]
PERFILES = sorted(ESPERADO)

# Comando D34 (CONTRATO §4): un error o aviso de carga nunca termina con código 0.
OPCIONES_SWIPL = ["--on-error=status", "--on-warning=status", "-q", "-f", "none", "-F", "none"]
OBJETIVO_EVALUACION = "ejecutar_evaluacion(e1)"
TIMEOUT_SWIPL_S = 5  # el mismo límite que usará el backend (CONTRATO §4)

CAMPOS_POR_TIPO = {"CARRERA": 3, "VOCACIONAL": 7, "TRAZA": 6, "CONTEXTO": 5, "FUENTE": 6}
DIMENSIONES = {"meta", "formacion", "movilidad"}
ESTADOS_CONTEXTO = {"coincide", "no_registrado", "sin_datos"}
CARRERAS = {"ing_sistemas", "enfermeria", "administracion", "comunicacion_social", "diseno_grafico"}
NOMBRES_CON_TILDE = ("Ingeniería de Sistemas", "Diseño Profesional Gráfico")


@dataclass
class Evaluacion:
    """Salida de `ejecutar_evaluacion/1` separada por tipo de línea."""

    codigo: int
    stderr: bytes
    lineas: list[list[str]]
    carreras: dict[str, str] = field(default_factory=dict)
    vocacional: dict[str, list[str]] = field(default_factory=dict)
    trazas: list[list[str]] = field(default_factory=list)
    contexto: list[tuple[str, str, str, str]] = field(default_factory=list)
    fuentes: list[list[str]] = field(default_factory=list)


def ejecutar_swipl(
    archivos: list[Path], objetivo: str, entorno: dict[str, str] | None = None
) -> subprocess.CompletedProcess[bytes]:
    """Carga los archivos con el comando D34, ejecuta el objetivo y devuelve el proceso."""
    argumentos = ["swipl", *OPCIONES_SWIPL]
    for archivo in archivos:
        argumentos += ["-s", str(archivo)]
    argumentos += ["-g", objetivo, "-t", "halt"]
    return subprocess.run(
        argumentos, capture_output=True, timeout=TIMEOUT_SWIPL_S, check=False, env=entorno
    )


def evaluar(hechos: Path, objetivo: str = OBJETIVO_EVALUACION) -> Evaluacion:
    """Evalúa un archivo de hechos de sesión con todos los módulos y parsea la salida."""
    proceso = ejecutar_swipl([*MODULOS, hechos], objetivo)
    lineas = [linea.split("|") for linea in proceso.stdout.decode("utf-8").splitlines()]
    evaluacion = Evaluacion(proceso.returncode, proceso.stderr, lineas)
    for campos in lineas:
        tipo, resto = campos[0], campos[1:]
        if tipo == "CARRERA":
            evaluacion.carreras[resto[0]] = resto[1]
        elif tipo == "VOCACIONAL":
            evaluacion.vocacional[resto[0]] = resto[1:]
        elif tipo == "TRAZA":
            evaluacion.trazas.append(resto)
        elif tipo == "CONTEXTO":
            evaluacion.contexto.append(tuple(resto))
        elif tipo == "FUENTE":
            evaluacion.fuentes.append(resto)
    return evaluacion


def escribir_hechos(directorio: Path, contenido: str) -> Path:
    """Escribe un archivo de hechos de sesión temporal y devuelve su ruta."""
    ruta = directorio / "hechos.pl"
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def estados_contexto(evaluacion: Evaluacion, dimension: str) -> dict[tuple[str, str], str]:
    """Mapa (carrera, valor) → estado para una dimensión del contexto."""
    return {
        (carrera, valor): estado
        for carrera, dim, valor, estado in evaluacion.contexto
        if dim == dimension
    }


@pytest.fixture(scope="module")
def evaluaciones() -> dict[str, Evaluacion]:
    """Evalúa una vez cada perfil ficticio p1..p7."""
    return {perfil: evaluar(DIR_PERFILES / f"{perfil}.pl") for perfil in PERFILES}


# --- A1: formato D33 ---------------------------------------------------------


@pytest.mark.parametrize("perfil", PERFILES)
def test_salida_cumple_formato_d33(evaluaciones: dict[str, Evaluacion], perfil: str) -> None:
    evaluacion = evaluaciones[perfil]
    assert evaluacion.codigo == 0
    assert evaluacion.stderr == b""
    for campos in evaluacion.lineas:
        assert campos[0] in CAMPOS_POR_TIPO, campos
        assert len(campos) == CAMPOS_POR_TIPO[campos[0]], campos
    assert set(evaluacion.carreras) == CARRERAS
    for interes, habilidad, base, ni, nh in evaluacion.vocacional.values():
        for valor in (interes, habilidad, base):
            assert re.fullmatch(r"[01]\.\d{4}", valor)
        assert ni.isdigit() and nh.isdigit()
    for carrera, tipo, atomo, valor, peso in evaluacion.trazas:
        assert carrera in CARRERAS and atomo
        assert valor in {"0", "1", "2", "3", "4"}
        assert re.fullmatch(r"0\.\d{2}", peso) if tipo == "interes" else peso == "-"
    for carrera, dimension, valor, estado in evaluacion.contexto:
        assert carrera in CARRERAS and valor
        assert dimension in DIMENSIONES and estado in ESTADOS_CONTEXTO
    for carrera, fuente_id, titulo, url, fecha in evaluacion.fuentes:
        assert carrera in CARRERAS and fuente_id.startswith("src_") and titulo
        assert url.startswith("https://")
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha)


@pytest.mark.parametrize("perfil", PERFILES)
def test_cobertura_coincide_con_numero_de_trazas(
    evaluaciones: dict[str, Evaluacion], perfil: str
) -> None:
    evaluacion = evaluaciones[perfil]
    for carrera, (_, _, _, ni, nh) in evaluacion.vocacional.items():
        tipos = [t for c, t, *_ in evaluacion.trazas if c == carrera]
        assert tipos.count("interes") == int(ni)
        assert tipos.count("habilidad") == int(nh)


# --- A2: catalogo.pl = fichas.md -------------------------------------------


def _lista(celda: str) -> list[str]:
    """Convierte '[a, b]' o 'a, b' en ['a', 'b'] sin espacios."""
    return [parte.strip() for parte in celda.strip().strip("[]").split(",") if parte.strip()]


def leer_fichas() -> tuple[dict[str, dict], dict[str, list[str]]]:
    """Lee de fichas.md la tabla resumen, los nombres visibles y la tabla de fuentes."""
    texto = FICHAS.read_text(encoding="utf-8")
    nombres = dict(
        re.findall(
            r"\*\*Carrera \(id Prolog\):\*\* `(\w+)`.*?\n- \*\*Nombre visible:\*\* ([^\n(]+)",
            texto,
            flags=re.DOTALL,
        )
    )
    resumen: dict[str, dict] = {}
    fuentes: dict[str, list[str]] = {}
    for linea in texto.splitlines():
        celdas = [celda.strip() for celda in linea.strip().strip("|").split("|")]
        if celdas[0] in CARRERAS and len(celdas) == 7:
            resumen[celdas[0]] = {
                "nombre": nombres[celdas[0]].strip(),
                "perfil_interes": _lista(celdas[1]),
                "perfil_habilidad": _lista(celdas[2]),
                "metas": _lista(celdas[3]),
                "rutas": _lista(celdas[4]),
                "movilidad": _lista(celdas[5]),
                "fuentes": _lista(celdas[6]),
            }
        elif celdas[0].startswith("src_") and len(celdas) == 4:
            fuentes[celdas[0]] = celdas[1:]
    return resumen, fuentes


OBJETIVO_VOLCADO = (
    "set_stream(user_output, encoding(utf8)),"
    "forall(carrera(C), ("
    " once(nombre_carrera(C, N)), perfil_interes(C, PI), perfil_habilidad(C, PH),"
    " findall(M, relacion_meta(C, M), Ms), findall(R, ruta(C, R), Rs),"
    " findall(Mo, soporta_movilidad(C, Mo), Mos), findall(F, fuente(C, F), Fs),"
    " format('CAT|~w|~w|~w|~w|~w|~w|~w|~w~n', [C, N, PI, PH, Ms, Rs, Mos, Fs]))),"
    "forall(fuente_doc(Id, T, U, Fe), format('DOC|~w|~w|~w|~w~n', [Id, T, U, Fe])),"
    "cobertura_minima(Min), nivel_maximo(Max), format('PARAM|~w|~w~n', [Min, Max])"
)


def test_catalogo_coincide_con_fichas() -> None:
    proceso = ejecutar_swipl([CATALOGO], OBJETIVO_VOLCADO)
    assert proceso.returncode == 0 and proceso.stderr == b""
    catalogo: dict[str, dict] = {}
    documentos: dict[str, list[str]] = {}
    parametros: list[str] = []
    for linea in proceso.stdout.decode("utf-8").splitlines():
        tipo, *campos = linea.split("|")
        if tipo == "CAT":
            carrera, nombre, pi, ph, metas, rutas, movilidad, fuentes = campos
            catalogo[carrera] = {
                "nombre": nombre,
                "perfil_interes": _lista(pi),
                "perfil_habilidad": _lista(ph),
                "metas": _lista(metas),
                "rutas": _lista(rutas),
                "movilidad": _lista(movilidad),
                "fuentes": _lista(fuentes),
            }
        elif tipo == "DOC":
            documentos[campos[0]] = campos[1:]
        elif tipo == "PARAM":
            parametros = campos

    resumen, fuentes_fichas = leer_fichas()
    assert set(resumen) == CARRERAS
    assert catalogo == resumen
    assert documentos == fuentes_fichas
    assert parametros == ["2", "4"]
    for datos in catalogo.values():
        pesos = [float(par.split("-")[1]) for par in datos["perfil_interes"]]
        assert sum(pesos) == pytest.approx(1.0)
        assert not {"extranjero", "indistinto"} & set(datos["movilidad"])


def test_ing_sistemas_usa_pesos_d35() -> None:
    resumen, _ = leer_fichas()
    assert resumen["ing_sistemas"]["perfil_interes"] == [
        "informatica-0.5",
        "gestion-0.35",
        "matematica-0.15",
    ]


# --- A3 y A4: desconocido, cobertura y hechos repetidos ----------------------

INTERESES_TECNICOS = """
interes(e1, matematica, 4).
interes(e1, informatica, 4).
interes(e1, gestion, 4).
"""


def test_desconocido_no_aparece_en_traza_ni_cuenta_como_cero(tmp_path: Path) -> None:
    hechos = escribir_hechos(
        tmp_path,
        INTERESES_TECNICOS
        + """
habilidad(e1, analisis_logico, 4).
habilidad(e1, programacion_tecnica, 2).
habilidad(e1, trabajo_equipo, desconocido).
""",
    )
    evaluacion = evaluar(hechos)
    assert evaluacion.codigo == 0
    assert all(valor != "desconocido" for *_, valor, _ in evaluacion.trazas)
    habilidades = {atomo for c, t, atomo, *_ in evaluacion.trazas if t == "habilidad"}
    assert "trabajo_equipo" not in habilidades
    _, habilidad, _, _, nh = evaluacion.vocacional["ing_sistemas"]
    assert nh == "2"
    assert habilidad == "0.7500"  # (4 + 2) / 8; con desconocido = 0 sería 0.5000


def test_carrera_con_una_evidencia_sale_en_carrera_y_no_en_vocacional(tmp_path: Path) -> None:
    hechos = escribir_hechos(
        tmp_path,
        INTERESES_TECNICOS
        + """
habilidad(e1, analisis_logico, 4).
habilidad(e1, programacion_tecnica, desconocido).
habilidad(e1, trabajo_equipo, desconocido).
""",
    )
    evaluacion = evaluar(hechos)
    assert evaluacion.codigo == 0
    assert set(evaluacion.carreras) == CARRERAS
    assert "ing_sistemas" not in evaluacion.vocacional
    assert evaluacion.vocacional == {}


def test_hecho_repetido_no_cuenta_dos_veces(tmp_path: Path) -> None:
    hechos = escribir_hechos(
        tmp_path,
        """
interes(e1, informatica, 4).
interes(e1, informatica, 4).
interes(e1, matematica, 2).
habilidad(e1, analisis_logico, 4).
habilidad(e1, analisis_logico, 4).
habilidad(e1, programacion_tecnica, 4).
""",
    )
    evaluacion = evaluar(hechos)
    assert evaluacion.codigo == 0
    _, _, _, ni, nh = evaluacion.vocacional["ing_sistemas"]
    assert (ni, nh) == ("2", "2")
    trazas = [(c, t, a) for c, t, a, *_ in evaluacion.trazas if c == "ing_sistemas"]
    assert len(trazas) == len(set(trazas)) == 4


def test_hecho_repetido_no_alcanza_la_cobertura(tmp_path: Path) -> None:
    hechos = escribir_hechos(
        tmp_path,
        INTERESES_TECNICOS
        + """
interes(e1, ciencias_naturales, 4).
interes(e1, ciencias_naturales, 4).
habilidad(e1, analisis_logico, 4).
habilidad(e1, analisis_logico, 4).
""",
    )
    evaluacion = evaluar(hechos)
    assert evaluacion.codigo == 0
    assert "ing_sistemas" not in evaluacion.vocacional
    assert "enfermeria" not in evaluacion.vocacional


# Sesión completa con los 5 predicados intercalados y dos hechos repetidos (D36).
SESION_INTERCALADA = [
    "interes(e1, informatica, 4).",
    "habilidad(e1, analisis_logico, 4).",
    "meta(e1, emprender).",
    "interes(e1, gestion, 3).",
    "movilidad(e1, peru).",
    "habilidad(e1, programacion_tecnica, 3).",
    "prefiere_formacion(e1, universitaria).",
    "meta(e1, investigar).",
    "interes(e1, informatica, 4).",
    "habilidad(e1, trabajo_equipo, 2).",
    "interes(e1, matematica, 1).",
    "habilidad(e1, analisis_logico, 4).",
]
ORDEN_PREDICADOS = ["interes", "habilidad", "meta", "prefiere_formacion", "movilidad"]


def test_hechos_intercalados_dan_la_misma_salida_que_agrupados(tmp_path: Path) -> None:
    agrupada = sorted(SESION_INTERCALADA, key=lambda h: ORDEN_PREDICADOS.index(h.split("(")[0]))
    (tmp_path / "intercalada").mkdir()
    (tmp_path / "agrupada").mkdir()
    intercalada = evaluar(
        escribir_hechos(tmp_path / "intercalada", "\n".join(SESION_INTERCALADA) + "\n")
    )
    agrupada_eval = evaluar(escribir_hechos(tmp_path / "agrupada", "\n".join(agrupada) + "\n"))
    for evaluacion in (intercalada, agrupada_eval):
        assert evaluacion.codigo == 0
        assert evaluacion.stderr == b""
    assert intercalada.lineas == agrupada_eval.lineas
    # Los repetidos (informatica, analisis_logico) no inflan la cobertura.
    _, _, _, ni, nh = intercalada.vocacional["ing_sistemas"]
    assert (ni, nh) == ("3", "3")
    assert len(estados_contexto(intercalada, "meta")) == 2 * len(CARRERAS)


# --- A5: ranking de los 7 perfiles ------------------------------------------


@pytest.mark.parametrize("perfil", PERFILES)
def test_ranking_de_perfil_coincide_con_esperado(
    evaluaciones: dict[str, Evaluacion], perfil: str
) -> None:
    evaluacion = evaluaciones[perfil]
    assert evaluacion.codigo == 0
    # Lo ordena el test, no Prolog: base descendente y desempate por nombre (CONTRATO §4).
    ranking = sorted(
        evaluacion.vocacional,
        key=lambda carrera: (
            -float(evaluacion.vocacional[carrera][2]),
            evaluacion.carreras[carrera],
        ),
    )
    insuficientes = set(evaluacion.carreras) - set(evaluacion.vocacional)
    assert ranking == ESPERADO[perfil]["ranking"]
    assert insuficientes == set(ESPERADO[perfil]["insuficientes"])


# --- A6: contexto por dimensión (D32) ---------------------------------------


def test_contexto_coincide_y_no_registrado(evaluaciones: dict[str, Evaluacion]) -> None:
    p1 = evaluaciones["p1"]
    assert len(p1.contexto) == 3 * len(CARRERAS)
    metas = estados_contexto(p1, "meta")
    assert metas[("ing_sistemas", "innovar_tecnologia")] == "coincide"
    assert metas[("diseno_grafico", "innovar_tecnologia")] == "coincide"
    assert metas[("enfermeria", "innovar_tecnologia")] == "no_registrado"
    assert set(estados_contexto(p1, "formacion").values()) == {"coincide"}
    assert set(estados_contexto(p1, "movilidad").values()) == {"coincide"}
    formacion_p2 = estados_contexto(evaluaciones["p2"], "formacion")
    assert formacion_p2[("comunicacion_social", "tecnica")] == "no_registrado"
    assert formacion_p2[("enfermeria", "tecnica")] == "coincide"


def test_contexto_sin_datos_si_ninguna_carrera_lo_registra(
    evaluaciones: dict[str, Evaluacion],
) -> None:
    p5 = evaluaciones["p5"]
    metas = estados_contexto(p5, "meta")
    movilidad = estados_contexto(p5, "movilidad")
    assert set(metas) == {(carrera, "buen_ingreso") for carrera in CARRERAS}
    assert set(metas.values()) == {"sin_datos"}
    assert set(movilidad) == {(carrera, "extranjero") for carrera in CARRERAS}
    assert set(movilidad.values()) == {"sin_datos"}


def test_dimension_ausente_no_produce_linea(evaluaciones: dict[str, Evaluacion]) -> None:
    p4_dimensiones = {dim for _, dim, _, _ in evaluaciones["p4"].contexto}
    p6_dimensiones = {dim for _, dim, _, _ in evaluaciones["p6"].contexto}
    assert p4_dimensiones == {"meta", "formacion"}
    assert p6_dimensiones == {"meta", "movilidad"}


def test_vocacional_y_trazas_iguales_con_y_sin_contexto(
    evaluaciones: dict[str, Evaluacion], tmp_path: Path
) -> None:
    hechos_contexto = ("meta(", "prefiere_formacion(", "movilidad(")
    p1 = (DIR_PERFILES / "p1.pl").read_text(encoding="utf-8").splitlines()
    sin_contexto = [linea for linea in p1 if not linea.startswith(hechos_contexto)]
    assert len(sin_contexto) == len(p1) - len(hechos_contexto)
    evaluacion = evaluar(escribir_hechos(tmp_path, "\n".join(sin_contexto) + "\n"))
    assert evaluacion.codigo == 0
    assert evaluacion.contexto == []

    def nucleo(resultado: Evaluacion) -> list[list[str]]:
        return [campos for campos in resultado.lineas if campos[0] in {"VOCACIONAL", "TRAZA"}]

    assert nucleo(evaluacion) == nucleo(evaluaciones["p1"])
    assert evaluacion.vocacional


def test_sin_hechos_de_contexto_no_hay_lineas_contexto(tmp_path: Path) -> None:
    evaluacion = evaluar(escribir_hechos(tmp_path, INTERESES_TECNICOS))
    assert evaluacion.codigo == 0
    assert evaluacion.contexto == []


def test_movilidad_indistinto_coincide_y_muestra_indistinto(
    evaluaciones: dict[str, Evaluacion],
) -> None:
    for perfil in ("p3", "p6"):
        movilidad = estados_contexto(evaluaciones[perfil], "movilidad")
        assert set(movilidad) == {(carrera, "indistinto") for carrera in CARRERAS}
        assert set(movilidad.values()) == {"coincide"}


def test_varias_metas_producen_una_linea_cada_una(evaluaciones: dict[str, Evaluacion]) -> None:
    metas = estados_contexto(evaluaciones["p6"], "meta")
    assert len(metas) == 2 * len(CARRERAS)
    assert metas[("administracion", "emprender")] == "coincide"
    assert metas[("ing_sistemas", "emprender")] == "no_registrado"
    assert metas[("ing_sistemas", "innovar_tecnologia")] == "coincide"


# --- A7: movilidad_ok/2 ------------------------------------------------------


def _consultar_contexto(objetivo: str) -> str:
    proceso = ejecutar_swipl([CATALOGO, DIR_PROLOG / "contexto.pl"], objetivo)
    assert proceso.returncode == 0 and proceso.stderr == b""
    return proceso.stdout.decode("utf-8").strip()


def test_movilidad_ok_indistinto_con_carrera_libre_da_cada_carrera_una_vez() -> None:
    salida = _consultar_contexto(
        "findall(C, movilidad_ok(indistinto, C), L), atomic_list_concat(L, ',', A),"
        " format('~w~n', [A])"
    )
    carreras = salida.split(",")
    assert len(carreras) == len(set(carreras)) == len(CARRERAS)
    assert set(carreras) == CARRERAS


def test_movilidad_ok_con_movilidad_libre_no_fuerza_indistinto() -> None:
    salida = _consultar_contexto(
        "findall(M, movilidad_ok(M, _), L), atomic_list_concat(L, ',', A), format('~w~n', [A])"
    )
    movilidades = salida.split(",")
    assert len(movilidades) == len(CARRERAS)
    assert set(movilidades) == {"peru"}


# --- A8: códigos de salida (D34) ---------------------------------------------


def test_exito_termina_con_codigo_cero(evaluaciones: dict[str, Evaluacion]) -> None:
    assert all(evaluacion.codigo == 0 for evaluacion in evaluaciones.values())


@pytest.mark.parametrize(
    "contenido",
    [
        pytest.param("interes(e1, matematica 4).\n", id="sintaxis_rota"),
        pytest.param("interes(e1, Area, 4).\n", id="aviso_variable_singleton"),
    ],
)
def test_error_de_carga_no_termina_con_cero(tmp_path: Path, contenido: str) -> None:
    evaluacion = evaluar(escribir_hechos(tmp_path, contenido))
    assert evaluacion.codigo != 0
    assert evaluacion.stderr


def test_archivo_inexistente_no_termina_con_cero(tmp_path: Path) -> None:
    evaluacion = evaluar(tmp_path / "no_existe.pl")
    assert evaluacion.codigo != 0
    assert evaluacion.stderr


@pytest.mark.parametrize(
    "objetivo",
    [
        pytest.param("ejecutar_evaluacion(e1), throw(error_de_prueba)", id="excepcion"),
        pytest.param("ejecutar_evaluacion(e1), atom_length(_, _)", id="error_de_instanciacion"),
        pytest.param("ejecutar_evaluacion(e1), fail", id="objetivo_falla"),
    ],
)
def test_error_en_el_objetivo_no_termina_con_cero(objetivo: str) -> None:
    evaluacion = evaluar(DIR_PERFILES / "p1.pl", objetivo)
    assert evaluacion.codigo != 0


# --- A9: UTF-8 ---------------------------------------------------------------


@pytest.mark.parametrize(
    "variables",
    [pytest.param({}, id="entorno_actual"), pytest.param({"LC_ALL": "C", "LANG": "C"}, id="C")],
)
def test_nombres_con_tilde_llegan_como_utf8(variables: dict[str, str]) -> None:
    entorno = {**os.environ, **variables}
    proceso = ejecutar_swipl([*MODULOS, DIR_PERFILES / "p1.pl"], OBJETIVO_EVALUACION, entorno)
    assert proceso.returncode == 0 and proceso.stderr == b""
    for nombre in NOMBRES_CON_TILDE:
        assert f"|{nombre}".encode() in proceso.stdout


# --- A10: cada especialista carga solo con el catálogo -----------------------


@pytest.mark.parametrize("especialista", ESPECIALISTAS)
def test_especialista_carga_solo_con_catalogo(especialista: str) -> None:
    proceso = ejecutar_swipl([CATALOGO, DIR_PROLOG / especialista], "true")
    assert proceso.returncode == 0
    assert proceso.stderr == b""


OBJETIVO_POR_ESPECIALISTA = {
    "intereses.pl": "forall(puntaje_interes(e1, C, P, N), format('~w|~4f|~w~n', [C, P, N]))",
    "habilidades.pl": "forall(puntaje_habilidad(e1, C, P, N), format('~w|~4f|~w~n', [C, P, N]))",
    "contexto.pl": (
        "forall(evaluar_contexto(e1, C, D, V, S), format('~w|~w|~w|~w~n', [C, D, V, S]))"
    ),
}


@pytest.mark.parametrize("especialista", ESPECIALISTAS)
def test_especialista_evalua_solo_con_catalogo(especialista: str) -> None:
    proceso = ejecutar_swipl(
        [CATALOGO, DIR_PROLOG / especialista, DIR_PERFILES / "p1.pl"],
        OBJETIVO_POR_ESPECIALISTA[especialista],
    )
    assert proceso.returncode == 0
    assert proceso.stderr == b""
    assert proceso.stdout.strip()


@pytest.mark.parametrize("especialista", ESPECIALISTAS)
def test_especialista_solo_acepta_sesion_completa_intercalada(
    tmp_path: Path, especialista: str
) -> None:
    hechos = escribir_hechos(tmp_path, "\n".join(SESION_INTERCALADA) + "\n")
    proceso = ejecutar_swipl(
        [CATALOGO, DIR_PROLOG / especialista, hechos], OBJETIVO_POR_ESPECIALISTA[especialista]
    )
    assert proceso.returncode == 0
    assert proceso.stderr == b""
    assert proceso.stdout.strip()


def test_modulos_cargan_juntos_sin_hechos_de_sesion() -> None:
    proceso = ejecutar_swipl(MODULOS, OBJETIVO_EVALUACION)
    assert proceso.returncode == 0 and proceso.stderr == b""
    tipos = {linea.split("|")[0] for linea in proceso.stdout.decode("utf-8").splitlines()}
    assert tipos == {"CARRERA", "FUENTE"}
