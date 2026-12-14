"""Verifica las fuentes del catálogo UNS (T15, D134) contra los PDF oficiales.

Sin opciones: descarga cada PDF de `docs/catalogo/evidencias_uns.json` a `fuentes_pdf/`
(ignorada por git), comprueba que la URL responde con un PDF, su sha256 y que cada cita
de modo «texto» está en la página indicada (página del archivo PDF, contada desde 1).
Normaliza espacios, mayúsculas, tildes y guiones entre letras (también los de fin de
línea). Las evidencias de modo «visual» (PDF escaneado) se listan para revisión a ojo,
y fallan si su página tiene texto extraíble (deberían ser «texto»). Toda cita debe tener
entre 5 y 25 palabras. Termina con código distinto de 0 si algo falla. Si una descarga
falla tras reintentar, escribe `fuentes_pdf/pendientes.html` con los enlaces para guardar
cada PDF a mano; no escribe fuera de `fuentes_pdf/` (salvo `--generar-fichas`).
Las opciones con ID solo aceptan ids de `fuentes` del JSON: para una fuente nueva,
añádela antes al JSON.

Uso (desde la raíz del repo):
    python scripts/verificar_fuentes.py                    # verificación completa
    python scripts/verificar_fuentes.py --sin-descarga     # usa los PDF ya descargados
    python scripts/verificar_fuentes.py --descargar ID URL # baja un PDF nuevo y da su sha256
    python scripts/verificar_fuentes.py --buscar ID "perfil de egreso"  # páginas que lo citan
    python scripts/verificar_fuentes.py --extraer ID --paginas 12-14     # texto de esas páginas
    python scripts/verificar_fuentes.py --imagen ID --paginas 12-14      # JPEG de escaneos
    python scripts/verificar_fuentes.py --citas ing_sistemas             # páginas citadas
    python scripts/verificar_fuentes.py --generar-fichas   # escribe docs/catalogo/fichas_uns.md
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[1]
RUTA_EVIDENCIAS = RAIZ_REPO / "docs" / "catalogo" / "evidencias_uns.json"
RUTA_FICHAS = RAIZ_REPO / "docs" / "catalogo" / "fichas_uns.md"
DIR_PDF = RAIZ_REPO / "fuentes_pdf"
NOMBRE_PENDIENTES = "pendientes.html"

PREFIJO_URL_OFICIAL = "https://www.uns.edu.pe/"
MODOS = ("texto", "visual")
MIN_PALABRAS_CITA = 5
MAX_PALABRAS_CITA = 25
# Caracteres de texto extraíble por encima de los cuales una página no se considera escaneada.
UMBRAL_TEXTO_ESCANEO = 50
REINTENTOS = 3
ESPERA_REINTENTO_S = 2.0
TIMEOUT_DESCARGA_S = 60
FIRMA_PDF = b"%PDF"
AGENTE_HTTP = "vocaccion-verificar-fuentes/1.0"
TAM_BLOQUE = 1 << 16

GUIONES = "‐‑‒–—―−"
COMILLAS = {"“": '"', "”": '"', "«": '"', "»": '"', "‘": "'", "’": "'"}


# --- Normalización ------------------------------------------------------------------


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes, guiones entre letras quitados y espacios colapsados."""
    texto = texto.replace("­", "")
    for guion in GUIONES:
        texto = texto.replace(guion, "-")
    for origen, destino in COMILLAS.items():
        texto = texto.replace(origen, destino)
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c)).lower()
    texto = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", texto)  # guion de fin de línea
    texto = re.sub(r"(\w)-(\w)", r"\1\2", texto)  # compuesto: socio-economico
    return re.sub(r"\s+", " ", texto).strip()


def cita_en_texto(cita: str, texto: str) -> bool:
    return normalizar(cita) in normalizar(texto)


def palabras_de(cita: str) -> int:
    return len(cita.split())


def pagina_escaneada(texto: str) -> bool:
    """Una página sin texto extraíble (o casi) es una imagen: su cita solo puede ser visual."""
    return len(texto.strip()) <= UMBRAL_TEXTO_ESCANEO


# --- Datos --------------------------------------------------------------------------


def cargar(ruta: Path = RUTA_EVIDENCIAS) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def todas_las_evidencias(datos: dict) -> list[tuple[str, dict]]:
    """(dueño, evidencia) de la lista oficial y de cada carrera."""
    pares = [("lista_oficial", datos["lista_oficial"]["evidencia"])]
    for carrera in datos["carreras"]:
        pares += [(carrera["id"], ev) for ev in carrera["evidencias"]]
    return pares


def ruta_pdf(id_fuente: str) -> Path:
    return DIR_PDF / f"{id_fuente}.pdf"


def sha256_de(ruta: Path) -> str:
    resumen = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(TAM_BLOQUE), b""):
            resumen.update(bloque)
    return resumen.hexdigest()


# --- Descarga -----------------------------------------------------------------------


class ErrorDescarga(Exception):
    pass


def descargar(url: str, destino: Path) -> None:
    """Baja `url` a `destino` con reintentos; exige Content-Type PDF y firma %PDF."""
    if not url.startswith(PREFIJO_URL_OFICIAL):
        raise ErrorDescarga(f"URL fuera de {PREFIJO_URL_OFICIAL}: {url}")
    ultimo = ""
    for intento in range(1, REINTENTOS + 1):
        try:
            peticion = urllib.request.Request(url, headers={"User-Agent": AGENTE_HTTP})
            with urllib.request.urlopen(peticion, timeout=TIMEOUT_DESCARGA_S) as respuesta:
                tipo = respuesta.headers.get("Content-Type", "")
                contenido = respuesta.read()
            if "pdf" not in tipo.lower():
                raise ErrorDescarga(f"Content-Type «{tipo}», no PDF: {url}")
            if not contenido.startswith(FIRMA_PDF):
                raise ErrorDescarga(f"el contenido no empieza por %PDF: {url}")
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(contenido)
            return
        except ErrorDescarga:
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            ultimo = str(error)
            if intento < REINTENTOS:
                time.sleep(ESPERA_REINTENTO_S * intento)
    raise ErrorDescarga(f"falló tras {REINTENTOS} intentos ({ultimo}): {url}")


def ruta_pendientes() -> Path:
    return DIR_PDF / NOMBRE_PENDIENTES


def escribir_pendientes(pendientes: list[tuple[str, str]]) -> Path:
    """Página local con el enlace y el nombre de archivo de cada PDF que no se pudo bajar."""
    filas = "\n".join(
        f'<li><a href="{html.escape(url)}">{html.escape(url)}</a> → guardar como '
        f"<code>fuentes_pdf/{html.escape(id_fuente)}.pdf</code></li>"
        for id_fuente, url in pendientes
    )
    destino = ruta_pendientes()
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        '<!DOCTYPE html>\n<html lang="es"><meta charset="utf-8"><title>PDF pendientes'
        f"</title>\n<h1>PDF pendientes</h1>\n<ul>\n{filas}\n</ul>\n</html>\n",
        encoding="utf-8",
        newline="\n",
    )
    return destino


# --- Texto de los PDF ---------------------------------------------------------------

_CACHE_PAGINAS: dict[Path, list[str]] = {}


def paginas_de(ruta: Path) -> list[str]:
    """Texto de cada página del PDF (índice 0 = página 1 del archivo)."""
    if ruta not in _CACHE_PAGINAS:
        from pypdf import PdfReader  # dependencia solo de desarrollo

        lector = PdfReader(ruta)
        _CACHE_PAGINAS[ruta] = [pagina.extract_text() or "" for pagina in lector.pages]
    return _CACHE_PAGINAS[ruta]


def volcar_imagenes(id_fuente: str, numeros: range) -> list[Path]:
    """Guarda en `fuentes_pdf/paginas/` el JPEG de cada página escaneada (revisión visual)."""
    from pypdf import PdfReader  # dependencia solo de desarrollo

    lector = PdfReader(ruta_pdf(id_fuente))
    escritas: list[Path] = []
    for numero in numeros:
        recursos = lector.pages[numero - 1].get("/Resources", {})
        objetos = recursos.get_object().get("/XObject", {}) if recursos else {}
        imagenes = [obj.get_object() for obj in objetos.get_object().values()] if objetos else []
        imagenes = [img for img in imagenes if img.get("/Subtype") == "/Image"]
        if not imagenes:
            continue
        mayor = max(imagenes, key=lambda img: img["/Width"] * img["/Height"])
        filtros = mayor.get("/Filter")
        filtros = filtros if isinstance(filtros, list) else [filtros]
        if "/DCTDecode" not in filtros:
            continue
        destino = DIR_PDF / "paginas" / f"{id_fuente}_p{numero:03d}.jpg"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(mayor.get_data())
        escritas.append(destino)
    return escritas


def rango(texto: str) -> range:
    inicio, _, fin = texto.partition("-")
    return range(int(inicio), int(fin or inicio) + 1)


# --- Verificación -------------------------------------------------------------------


def verificar(datos: dict, *, con_descarga: bool) -> int:
    fallos: list[str] = []
    pendientes: list[tuple[str, str]] = []
    disponibles: set[str] = set()
    for id_fuente, fuente in datos["fuentes"].items():
        destino = ruta_pdf(id_fuente)
        if con_descarga:
            try:
                descargar(fuente["url"], destino)
            except ErrorDescarga as error:
                fallos.append(f"{id_fuente}: {error}")
                pendientes.append((id_fuente, fuente["url"]))
        if not destino.is_file():
            fallos.append(f"{id_fuente}: falta {destino.name} en fuentes_pdf/")
            continue
        real = sha256_de(destino)
        if real != fuente["sha256"]:
            fallos.append(f"{id_fuente}: sha256 {real} distinto del JSON")
            continue
        disponibles.add(id_fuente)
        print(f"OK  fuente {id_fuente}  sha256 {real[:12]}…")

    citas_ok = 0
    visuales: list[str] = []
    for dueno, ev in todas_las_evidencias(datos):
        etiqueta = f"{dueno} · {ev.get('campo', 'lista')}:{ev.get('atomo', '-')}"
        if ev["fuente"] not in datos["fuentes"]:
            fallos.append(f"{etiqueta}: fuente desconocida {ev['fuente']}")
            continue
        if not MIN_PALABRAS_CITA <= palabras_de(ev["cita"]) <= MAX_PALABRAS_CITA:
            fallos.append(
                f"{etiqueta}: cita de {palabras_de(ev['cita'])} palabras "
                f"(se piden {MIN_PALABRAS_CITA} a {MAX_PALABRAS_CITA})"
            )
            continue
        if ev["modo"] not in MODOS:
            fallos.append(f"{etiqueta}: modo desconocido {ev['modo']}")
            continue
        if ev["fuente"] not in disponibles:
            fallos.append(f"{etiqueta}: sin PDF verificado de {ev['fuente']}")
            continue
        paginas = paginas_de(ruta_pdf(ev["fuente"]))
        if not 1 <= ev["pagina"] <= len(paginas):
            fallos.append(f"{etiqueta}: página {ev['pagina']} fuera de 1..{len(paginas)}")
        elif ev["modo"] == "visual":
            if pagina_escaneada(paginas[ev["pagina"] - 1]):
                visuales.append(f"{etiqueta} → {ev['fuente']} PDF p. {ev['pagina']}")
            else:
                fallos.append(
                    f"{etiqueta}: PDF p. {ev['pagina']} tiene texto; la cita debe ser «texto»"
                )
        elif not cita_en_texto(ev["cita"], paginas[ev["pagina"] - 1]):
            fallos.append(f"{etiqueta}: cita no hallada en PDF p. {ev['pagina']}")
        else:
            citas_ok += 1

    if pendientes:
        pagina = escribir_pendientes(pendientes)
        print(f"\nPDF pendientes: guárdalos a mano según {pagina}")
    print(f"\nCitas automáticas verificadas: {citas_ok}")
    print(f"Evidencias visuales (revisión a ojo): {len(visuales)}")
    for linea in visuales:
        print(f"  VISUAL  {linea}")
    print(f"Carreras: {len(datos['carreras'])} · excluidas: {len(datos['excluidas'])}")
    for fallo in fallos:
        print(f"FALLO  {fallo}")
    print("RESULTADO:", "FALLO" if fallos else "OK")
    return 1 if fallos else 0


# --- Fichas -------------------------------------------------------------------------

ETIQUETAS_CAMPO = {
    "area": "Intereses y pesos",
    "habilidad": "Habilidades (3)",
    "meta": "Metas relacionadas",
    "ruta": "Rutas formativas",
    "movilidad": "Movilidad",
}


def _linea_evidencia(ev: dict) -> str:
    marcas = [f"`{ev['fuente']}`", f"PDF p. {ev['pagina']}", ev["modo"]]
    if ev.get("inferida"):
        marcas.append("**inferida de nombres de curso**")
    nota = f" {ev['nota']}" if ev.get("nota") else ""
    return f"    - «{ev['cita']}» ({', '.join(marcas)}).{nota}"


def generar_fichas(datos: dict) -> str:
    """Markdown determinista de las fichas, solo desde el JSON (no editar a mano)."""
    lista = datos["lista_oficial"]
    salida = [
        "# Catálogo UNS — fichas (T15)",
        "",
        "**Generado por `python scripts/verificar_fuentes.py --generar-fichas` desde "
        "`docs/catalogo/evidencias_uns.json`; no editar a mano.** Es el catálogo que usa la "
        "aplicación (`prolog/catalogo.pl` se genera del mismo JSON, T15b).",
        "",
        "Pesos y habilidades: criterio del equipo respaldado por la fuente (D31); las fuentes "
        "no publican pesos. `PDF p. N` es la página del archivo PDF, contada desde 1. "
        "`texto`: cita comprobada por el script; `visual`: PDF escaneado, revisado a ojo.",
        "",
        f"Fecha de consulta: {datos['fecha_consulta']}.",
        "",
        "## Lista oficial de programas",
        "",
        _linea_evidencia(lista["evidencia"]).strip(),
        "",
    ]
    salida += [f"1. {programa}" for programa in lista["programas"]]
    salida += ["", "## Fuentes", ""]
    for id_fuente, fuente in datos["fuentes"].items():
        salida.append(
            f"- `{id_fuente}` — {fuente['titulo']} | {fuente['url']} | "
            f"sha256 `{fuente['sha256'][:16]}…` | {fuente['tipo']}"
        )
    for numero, carrera in enumerate(datos["carreras"], start=1):
        salida += [
            "",
            "---",
            "",
            f"## {numero}. `{carrera['id']}`",
            "",
            f"- **Nombre visible:** {carrera['nombre']}",
            f"- **Programa en la lista oficial:** {carrera['programa']}",
            f"- **Facultad:** {carrera['facultad']}",
        ]
        valores = {
            "area": [f"{a}-{p}" for a, p in carrera["areas"].items()],
            "habilidad": carrera["habilidades"],
            "meta": carrera["metas"],
            "ruta": carrera["rutas"],
            "movilidad": carrera["movilidad"],
        }
        atomos_de = {
            "area": list(carrera["areas"]),
            "habilidad": carrera["habilidades"],
            "meta": carrera["metas"],
            "ruta": carrera["rutas"],
            "movilidad": carrera["movilidad"],
        }
        for campo, etiqueta in ETIQUETAS_CAMPO.items():
            lista_valores = ", ".join(valores[campo]) or "ninguna con respaldo explícito"
            salida.append(f"- **{etiqueta}:** `{lista_valores}`")
            for atomo, valor in zip(atomos_de[campo], valores[campo], strict=True):
                salida.append(f"  - `{valor}`")
                salida += [
                    _linea_evidencia(ev)
                    for ev in carrera["evidencias"]
                    if ev["campo"] == campo and ev["atomo"] == atomo
                ]
        if carrera.get("limitaciones"):
            salida.append(f"- **Limitaciones:** {carrera['limitaciones']}")
    salida += ["", "---", "", "## Excluidas", ""]
    salida += [f"- {ex['programa']}: {ex['motivo']}" for ex in datos["excluidas"]] or ["Ninguna."]
    return "\n".join(salida) + "\n"


# --- CLI ----------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--sin-descarga", action="store_true", help="usa fuentes_pdf/")
    grupo.add_argument("--descargar", nargs=2, metavar=("ID", "URL"))
    grupo.add_argument("--buscar", nargs=2, metavar=("ID", "TEXTO"))
    grupo.add_argument("--extraer", metavar="ID")
    grupo.add_argument("--imagen", metavar="ID", help="JPEG de páginas escaneadas (--paginas)")
    grupo.add_argument("--citas", metavar="ID_CARRERA")
    grupo.add_argument("--generar-fichas", action="store_true")
    parser.add_argument("--paginas", default="", help="rango para --extraer o --imagen: 12-14")
    args = parser.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")
    datos = cargar()
    con_id = args.descargar or args.buscar or args.extraer or args.imagen
    if con_id:
        id_fuente = con_id if isinstance(con_id, str) else con_id[0]
        if id_fuente not in datos["fuentes"]:
            parser.error(f"ID de fuente desconocido «{id_fuente}»: usa uno de `fuentes` del JSON")

    if args.descargar:
        id_fuente, url = args.descargar
        descargar(url, ruta_pdf(id_fuente))
        paginas = paginas_de(ruta_pdf(id_fuente))
        vacias = sum(1 for texto in paginas if not texto.strip())
        print(f"{id_fuente}: {len(paginas)} páginas ({vacias} sin texto)")
        print(f"sha256 {sha256_de(ruta_pdf(id_fuente))}")
        return 0
    if args.buscar:
        id_fuente, termino = args.buscar
        paginas = paginas_de(ruta_pdf(id_fuente))
        halladas = [n for n, texto in enumerate(paginas, 1) if cita_en_texto(termino, texto)]
        print(f"«{termino}» en PDF p.: {halladas}")
        return 0
    if args.extraer:
        paginas = paginas_de(ruta_pdf(args.extraer))
        numeros = rango(args.paginas) if args.paginas else range(1, len(paginas) + 1)
        for numero in numeros:
            print(f"===== {args.extraer} PDF p. {numero} =====\n{paginas[numero - 1]}")
        return 0
    if args.imagen:
        for escrita in volcar_imagenes(args.imagen, rango(args.paginas or "1")):
            print(escrita)
        return 0
    if args.citas:
        carrera = next(c for c in datos["carreras"] if c["id"] == args.citas)
        citadas = sorted({(ev["fuente"], ev["pagina"]) for ev in carrera["evidencias"]})
        for id_fuente, numero in citadas:
            texto = paginas_de(ruta_pdf(id_fuente))[numero - 1]
            print(f"===== {id_fuente} PDF p. {numero} =====\n{texto}")
        return 0
    if args.generar_fichas:
        RUTA_FICHAS.write_text(generar_fichas(datos), encoding="utf-8", newline="\n")
        print(f"escrito {RUTA_FICHAS.relative_to(RAIZ_REPO)}")
        return 0
    return verificar(datos, con_descarga=not args.sin_descarga)


if __name__ == "__main__":
    sys.exit(main())
