"""`scripts/generar_catalogo.py` (T15b, D136): `catalogo.pl` es exactamente lo que dice el JSON."""

import json
import subprocess

import pytest

from scripts import generar_catalogo as generador

DATOS = generador.cargar()
CONTEXTO = generador.cargar_contexto()
# Vuelca cada hecho del catálogo como una línea JSON [predicado, argumentos…].
VOLCADO = (
    "forall(member(N/A, [carrera/1, nombre_carrera/2, perfil_interes/2, perfil_habilidad/2,"
    " relacion_meta/2, ruta/2, soporta_movilidad/2, fuente/2, fuente_doc/4]),"
    " (functor(H, N, A), forall(H, (H =.. L, maplist(plano, L, P),"
    " atom_json_term(J, P, [as(atom), width(0)]), writeln(J)))))"
)
PLANO = "plano(X-Y, [X, Y]) :- !. plano(L, P) :- is_list(L), !, maplist(plano, L, P). plano(X, X)."


def volcar(tmp_path) -> list[list]:
    programa = tmp_path / "plano.pl"
    programa.write_text(f":- use_module(library(http/json)).\n{PLANO}\n", encoding="utf-8")
    comando = [
        "swipl", "--on-error=status", "--on-warning=status", "-q", "-f", "none", "-F", "none",
        "-s", str(generador.RUTA_CATALOGO), "-s", str(programa),
        "-g", "set_stream(user_output, encoding(utf8))", "-g", VOLCADO, "-t", "halt",
    ]  # fmt: skip
    proceso = subprocess.run(comando, capture_output=True, encoding="utf-8", timeout=30)
    assert proceso.returncode == 0, proceso.stderr
    return [json.loads(linea) for linea in proceso.stdout.splitlines()]


def test_el_archivo_es_el_que_genera_el_json() -> None:
    assert generador.RUTA_CATALOGO.read_text(encoding="utf-8") == generador.generar(DATOS, CONTEXTO)


def test_catalogo_coincide_con_el_json_campo_a_campo(tmp_path) -> None:
    hechos = volcar(tmp_path)

    def de(predicado: str) -> list[list]:
        return [h[1:] for h in hechos if h[0] == predicado]

    carreras = DATOS["carreras"]
    assert len(carreras) == 19
    assert [h[0] for h in de("carrera")] == [c["id"] for c in carreras]
    assert dict(de("nombre_carrera")) == {c["id"]: c["nombre"] for c in carreras}
    pesos = {cid: {a: p for a, p in pares} for cid, pares in de("perfil_interes")}
    assert pesos == {c["id"]: c["areas"] for c in carreras}
    assert dict(de("perfil_habilidad")) == {c["id"]: c["habilidades"] for c in carreras}
    ingresos = generador.con_buen_ingreso(CONTEXTO)
    assert de("relacion_meta") == [
        [c["id"], v]
        for c in carreras
        for v in c["metas"] + (["buen_ingreso"] if c["id"] in ingresos else [])
    ]
    assert de("ruta") == [[c["id"], v] for c in carreras for v in c["rutas"]]
    assert de("soporta_movilidad") == [
        [c["id"], v] for c in carreras for v in [*c["movilidad"], "extranjero"]
    ]
    assert de("fuente") == [[c["id"], f] for c in carreras for f in generador.fuentes_citadas(c)]
    citadas = {f for c in carreras for f in generador.fuentes_citadas(c)}
    assert {h[0]: h[1:] for h in de("fuente_doc")} == {
        f: [DATOS["fuentes"][f]["titulo"], DATOS["fuentes"][f]["url"], DATOS["fecha_consulta"]]
        for f in citadas
    }
    assert len(de("fuente_doc")) == len(citadas)


def test_no_hay_campos_con_barra_vertical_ni_movilidad_del_estudiante() -> None:
    contenido = generador.generar(DATOS, CONTEXTO)
    assert "|" not in contenido
    assert "indistinto)" not in contenido


@pytest.mark.parametrize("valor", ["a|b", "a\nb"])
def test_un_campo_que_rompe_el_formato_de_salida_se_rechaza(valor: str) -> None:
    with pytest.raises(ValueError):
        generador.texto(valor)


def test_las_comillas_se_escapan() -> None:
    assert generador.texto("d'Or") == "'d''Or'"


def test_comprobar_devuelve_cero_si_esta_al_dia() -> None:
    assert generador.main(["--comprobar"]) == 0
