"""Genera `prolog/catalogo.pl` desde `docs/catalogo/evidencias_uns.json` (D136) y
`docs/catalogo/contexto_uns.json` (D143: `buen_ingreso` y `extranjero`).

Los dos JSON son la fuente del catálogo; el `.pl` no se edita a mano y un test falla si difiere.
De cada carrera solo se emiten las fuentes que citan sus evidencias, con la fecha de consulta.

    python scripts/generar_catalogo.py              # escribe prolog/catalogo.pl
    python scripts/generar_catalogo.py --comprobar  # código 1 si el archivo difiere
"""

import argparse
import json
import statistics
import sys
from collections.abc import Sequence
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[1]
RUTA_EVIDENCIAS = RAIZ_REPO / "docs" / "catalogo" / "evidencias_uns.json"
RUTA_CONTEXTO = RAIZ_REPO / "docs" / "catalogo" / "contexto_uns.json"
RUTA_CATALOGO = RAIZ_REPO / "prolog" / "catalogo.pl"
# Parámetros del núcleo (CONTRATO §1 y §4).
COBERTURA_MINIMA = 2
NIVEL_MAXIMO = 4

CABECERA = f""":- encoding(utf8).
% catalogo.pl — datos del catálogo (compartido por los especialistas y el integrador).
% GENERADO por `python scripts/generar_catalogo.py` desde docs/catalogo/evidencias_uns.json
% (D136) y contexto_uns.json (D143). No editar a mano.
% Formato de los hechos: docs/CONTRATO.md, sección 3.
% Sin 'indistinto' (D23). Pesos de interés: criterio del equipo (D31).

:- discontiguous
    carrera/1, nombre_carrera/2, perfil_interes/2, perfil_habilidad/2,
    relacion_meta/2, ruta/2, soporta_movilidad/2, fuente/2, fuente_doc/4.

% cobertura_minima(-N): evidencias conocidas mínimas por especialista (CONTRATO §4).
cobertura_minima({COBERTURA_MINIMA}).

% nivel_maximo(-N): nivel máximo de interés y habilidad (CONTRATO §1).
nivel_maximo({NIVEL_MAXIMO}).
"""


def cargar(ruta: Path = RUTA_EVIDENCIAS) -> dict:
    """El JSON de evidencias."""
    return json.loads(ruta.read_text(encoding="utf-8"))


def cargar_contexto(ruta: Path = RUTA_CONTEXTO) -> dict:
    """El JSON de datos de contexto."""
    return json.loads(ruta.read_text(encoding="utf-8"))


def con_buen_ingreso(contexto: dict) -> set[str]:
    """Carreras con cifra de ingreso igual o sobre la mediana de las que tienen cifra."""
    cifras = {cid: d["cifra"] for cid, d in contexto["ingresos"]["carreras"].items()}
    mediana = statistics.median(cifras.values())
    return {cid for cid, cifra in cifras.items() if cifra >= mediana}


def fuentes_citadas(carrera: dict) -> list[str]:
    """Ids de las fuentes que citan las evidencias de la carrera, en orden de primera cita."""
    return list(dict.fromkeys(e["fuente"] for e in carrera["evidencias"]))


def texto(valor: str) -> str:
    """Átomo Prolog entre comillas. `|` rompería el formato de salida (D33)."""
    if "|" in valor or "\n" in valor:
        raise ValueError(f"campo con «|» o salto de línea: {valor!r}")
    return "'" + valor.replace("\\", "\\\\").replace("'", "''") + "'"


def _bloque(numero: int, carrera: dict, buen_ingreso: bool) -> list[str]:
    cid = carrera["id"]
    areas = ", ".join(f"{area}-{peso}" for area, peso in carrera["areas"].items())
    lineas = [
        "",
        f"% --- {numero}. {cid} ---",
        f"carrera({cid}).",
        f"nombre_carrera({cid}, {texto(carrera['nombre'])}).",
        f"perfil_interes({cid}, [{areas}]).",
        f"perfil_habilidad({cid}, [{', '.join(carrera['habilidades'])}]).",
    ]
    metas = carrera["metas"] + (["buen_ingreso"] if buen_ingreso else [])
    lineas += [f"relacion_meta({cid}, {meta})." for meta in metas]
    lineas += [f"ruta({cid}, {ruta})." for ruta in carrera["rutas"]]
    movilidad = [*carrera["movilidad"], "extranjero"]
    lineas += [f"soporta_movilidad({cid}, {m})." for m in movilidad]
    lineas += [f"fuente({cid}, {fuente})." for fuente in fuentes_citadas(carrera)]
    return lineas


def generar(datos: dict, contexto: dict) -> str:
    """Texto determinista de `catalogo.pl`."""
    lineas: list[str] = []
    citadas: dict[str, None] = {}
    buen_ingreso = con_buen_ingreso(contexto)
    for numero, carrera in enumerate(datos["carreras"], start=1):
        lineas += _bloque(numero, carrera, carrera["id"] in buen_ingreso)
        citadas.update(dict.fromkeys(fuentes_citadas(carrera)))
    lineas += ["", "% --- Fuentes citadas ---"]
    fecha = texto(datos["fecha_consulta"])
    for fid in citadas:
        fuente = datos["fuentes"][fid]
        lineas += [
            f"fuente_doc({fid},",
            f"    {texto(fuente['titulo'])},",
            f"    {texto(fuente['url'])},",
            f"    {fecha}).",
        ]
    return CABECERA + "\n".join(lineas) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Genera prolog/catalogo.pl desde el JSON.")
    parser.add_argument("--comprobar", action="store_true", help="no escribe; falla si difiere")
    args = parser.parse_args(argv)
    nuevo = generar(cargar(), cargar_contexto())
    if args.comprobar:
        igual = RUTA_CATALOGO.read_text(encoding="utf-8") == nuevo
        print("catalogo.pl al día" if igual else "catalogo.pl difiere del JSON")
        return 0 if igual else 1
    RUTA_CATALOGO.write_text(nuevo, encoding="utf-8", newline="\n")
    print(f"escrito {RUTA_CATALOGO.relative_to(RAIZ_REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
