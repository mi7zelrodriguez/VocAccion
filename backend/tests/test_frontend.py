"""Tests del frontend servido por FastAPI: página, estáticos, /etiquetas y reglas del código."""

import json
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import pytest

from backend.app import atomos
from backend.app.main import crear_app
from backend.app.settings import DIR_FRONTEND, MAX_LARGO_MENSAJE, Settings

# Única URL absoluta permitida en el frontend: el espacio de nombres de SVG.
NAMESPACE_SVG = "http://www.w3.org/2000/svg"
EXTENSIONES_CODIGO = {".html", ".css", ".js"}
ARCHIVOS_ESPERADOS = (
    "index.html",
    "manifest.webmanifest",
    "favicon.svg",
    "tema.js",
    "app.js",
    "api.js",
    "dom.js",
    "trazo.js",
    "resultados.js",
    "proceso.js",
    "historial.js",
    "paneles.js",
    "habilidades.js",
    "iconos/icono-192.png",
    "iconos/icono-512.png",
    *(
        f"css/{nombre}.css"
        for nombre in (
            "tokens",
            "base",
            "layout",
            "chat",
            "proceso",
            "perfil",
            "historial",
            "resultados",
            "movimiento",
            "impresion",
            "habilidades",
        )
    ),
)
PROHIBIDO = ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(")
CLAVES_ETIQUETAS = {
    "areas": atomos.AREAS,
    "habilidades": atomos.HABILIDADES,
    "metas": atomos.METAS,
    "metas_ofrecidas": tuple(m for m in atomos.METAS if m not in atomos.METAS_NO_OFRECIDAS),
    "formacion": atomos.FORMACIONES,
    "movilidad": atomos.MOVILIDADES,
    "carreras": tuple(atomos.CARRERAS),
}
RUTAS_FUERA_DE_FRONTEND = (
    "/static/..%2Fbackend%2Fapp%2Fmain.py",
    "/static/%2e%2e/backend/app/main.py",
    "/static/../backend/app/main.py",
    "/static/..%5Cbackend%5Capp%5Cmain.py",
    "/static/fonts/..%2F..%2F.env",
)


@asynccontextmanager
async def abrir_cliente(tmp_path: Path) -> AsyncIterator[httpx.AsyncClient]:
    """App con su lifespan y la base SQLite en tmp_path."""
    settings = Settings(_env_file=None, ruta_sesiones=tmp_path / "sesiones.sqlite")
    app = crear_app(settings)
    async with app.router.lifespan_context(app):
        transporte = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transporte, base_url="http://test") as cliente:
            yield cliente


def archivos_de_codigo() -> list[Path]:
    """Archivos .html, .css y .js del frontend (las licencias OFL no se escanean)."""
    return sorted(ruta for ruta in DIR_FRONTEND.rglob("*") if ruta.suffix in EXTENSIONES_CODIGO)


def test_existen_los_archivos_del_frontend() -> None:
    for nombre in ARCHIVOS_ESPERADOS:
        assert (DIR_FRONTEND / nombre).is_file(), nombre


async def test_raiz_entrega_index_html(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        respuesta = await cliente.get("/")
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"].startswith("text/html")
    assert "VocAcción" in respuesta.text


@pytest.mark.parametrize(
    ("ruta", "tipo"),
    [
        ("/static/app.js", "text/javascript"),
        ("/static/api.js", "text/javascript"),
        ("/static/css/tokens.css", "text/css"),
        ("/static/fonts/unbounded-latin-wght.woff2", "font/woff2"),
        ("/static/fonts/manrope-latin-wght.woff2", "font/woff2"),
        ("/static/manifest.webmanifest", "application/manifest+json"),
        ("/static/iconos/icono-192.png", "image/png"),
        ("/static/favicon.svg", "image/svg+xml"),
    ],
)
async def test_static_sirve_con_su_tipo(tmp_path: Path, ruta: str, tipo: str) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        respuesta = await cliente.get(ruta)
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"].split(";")[0] == tipo


async def test_static_inexistente_da_404_con_detalle(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        respuesta = await cliente.get("/static/no_existe.js")
    assert respuesta.status_code == 404
    assert set(respuesta.json()) == {"detalle"}


@pytest.mark.parametrize("ruta", RUTAS_FUERA_DE_FRONTEND)
async def test_static_no_sale_de_frontend(tmp_path: Path, ruta: str) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        respuesta = await cliente.get(ruta)
    assert respuesta.status_code == 404
    assert set(respuesta.json()) == {"detalle"}


async def test_etiquetas_coincide_con_atomos(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        respuesta = await cliente.get("/etiquetas")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert set(cuerpo) == set(CLAVES_ETIQUETAS)
    for clave, atomos_validos in CLAVES_ETIQUETAS.items():
        assert list(cuerpo[clave]) == list(atomos_validos), clave
        assert all(nombre.strip() for nombre in cuerpo[clave].values()), clave


async def test_bienvenida_tiene_como_maximo_dos_lineas(tmp_path: Path) -> None:
    async with abrir_cliente(tmp_path) as cliente:
        mensaje = (await cliente.post("/sesion")).json()["mensaje"]
    assert 1 <= len(mensaje.splitlines()) <= 2


@pytest.mark.parametrize("ruta", archivos_de_codigo(), ids=lambda ruta: ruta.name)
def test_frontend_sin_recursos_externos(ruta: Path) -> None:
    texto = ruta.read_text(encoding="utf-8").replace(NAMESPACE_SVG, "")
    assert not re.search(r"https?://", texto, re.IGNORECASE), ruta.name
    assert "//cdn" not in texto and "@import" not in texto, ruta.name


@pytest.mark.parametrize("ruta", archivos_de_codigo(), ids=lambda ruta: ruta.name)
def test_frontend_sin_html_inyectado(ruta: Path) -> None:
    texto = ruta.read_text(encoding="utf-8")
    for prohibido in PROHIBIDO:
        assert prohibido not in texto, f"{ruta.name}: {prohibido}"


def test_index_sin_scripts_ni_estilos_en_linea() -> None:
    html = (DIR_FRONTEND / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)", html), "script en línea"
    assert "<style" not in html
    assert not re.search(r"\sstyle\s*=", html)
    assert not re.search(r"\son[a-z]+\s*=", html), "manejador en línea"
    # Todo recurso es local (los anclas #id del mismo documento no son recursos).
    for recurso in re.findall(r'(?:src|href)="([^"#][^"]*)"', html):
        assert recurso.startswith("/static/"), recurso


def test_la_caja_usa_el_limite_de_settings() -> None:
    html = (DIR_FRONTEND / "index.html").read_text(encoding="utf-8")
    assert re.findall(r'maxlength="(\d+)"', html) == [str(MAX_LARGO_MENSAJE)]
    assert f'<span id="contador">0</span>/{MAX_LARGO_MENSAJE}<' in html


def test_manifiesto_instalable_con_iconos_locales() -> None:
    manifiesto = json.loads((DIR_FRONTEND / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifiesto["start_url"] == "/" and manifiesto["display"] == "standalone"
    tamanos = {icono["sizes"] for icono in manifiesto["icons"]}
    assert {"192x192", "512x512"} <= tamanos
    for icono in manifiesto["icons"]:
        assert icono["src"].startswith("/static/")
        assert (DIR_FRONTEND / icono["src"].removeprefix("/static/")).is_file()


def test_fuentes_con_licencia_ofl() -> None:
    fuentes = sorted((DIR_FRONTEND / "fonts").glob("*.woff2"))
    licencias = sorted((DIR_FRONTEND / "fonts").glob("OFL-*.txt"))
    assert len(fuentes) == len(licencias) == 2
    for licencia in licencias:
        assert "SIL Open Font License, Version 1.1" in licencia.read_text(encoding="utf-8")
