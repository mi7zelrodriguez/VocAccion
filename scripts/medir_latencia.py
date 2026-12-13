"""Mide p50 y p95 por turno y por nodo con N flujos completos en proceso (cliente ASGI).

Uso: python scripts/medir_latencia.py [--modo off|mock|live] [--n 30]
Los tiempos salen de las mismas líneas de log que escribe la aplicación. Usa una base SQLite
temporal. `live` llama a Gemini y gasta cuota: solo si se pide a propósito.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import re
import statistics
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parent.parent
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

import httpx  # noqa: E402

from backend.app.main import crear_app  # noqa: E402
from backend.app.settings import ModoGemini, Settings  # noqa: E402

FLUJOS_POR_DEFECTO = 30
# Flujo completo por texto: intereses, confirmación, habilidades y contexto (resultados).
TURNOS = (
    "Me encanta programar y me gusta la matemática",
    "eso es todo",
    "Soy muy bueno en lógica, trabajo bien en equipo y se me da bien programar",
    "quiero innovar en tecnología, universidad, en Perú",
)
SIN_LIMITE = 1_000_000
NODO = re.compile(r"^nodo=(\S+) ms=([\d.]+)")
PROLOG = re.compile(r"^prolog_llamada ms=([\d.]+)")
TURNO = re.compile(r"^turno .*accion=(\S+) ms_total=([\d.]+)")


class Recolector(logging.Handler):
    """Guarda las duraciones que aparecen en los logs."""

    def __init__(self) -> None:
        super().__init__()
        self.turnos: dict[str, list[float]] = defaultdict(list)
        self.nodos: dict[str, list[float]] = defaultdict(list)
        self.indice = 0  # turno del flujo en curso; 0 = POST /sesion

    def emit(self, record: logging.LogRecord) -> None:
        linea = record.getMessage()
        if coincidencia := NODO.match(linea):
            self.nodos[coincidencia[1]].append(float(coincidencia[2]))
        elif coincidencia := PROLOG.match(linea):
            self.nodos["prolog (swipl)"].append(float(coincidencia[1]))
        elif coincidencia := TURNO.match(linea):
            nombre = "POST /sesion" if self.indice == 0 else f"/mensaje turno {self.indice}"
            self.turnos[nombre].append(float(coincidencia[2]))


def percentil(valores: list[float], p: int) -> float:
    """Percentil p (1..99) por interpolación lineal."""
    if len(valores) == 1:
        return valores[0]
    return statistics.quantiles(valores, n=100, method="inclusive")[p - 1]


def tabla(titulo: str, filas: dict[str, list[float]]) -> str:
    lineas = [f"| {titulo} | n | p50 ms | p95 ms |", "|---|---|---|---|"]
    for nombre, valores in filas.items():
        p50, p95 = percentil(valores, 50), percentil(valores, 95)
        lineas.append(f"| {nombre} | {len(valores)} | {p50:.1f} | {p95:.1f} |")
    return "\n".join(lineas)


async def medir(modo: ModoGemini, flujos: int) -> Recolector:
    recolector = Recolector()
    with tempfile.TemporaryDirectory() as carpeta:
        settings = Settings(
            gemini_mode=modo,
            ruta_sesiones=Path(carpeta) / "medicion.sqlite",
            limite_mensajes_min=SIN_LIMITE,
            limite_sesiones_min=SIN_LIMITE,
            log_level="INFO",
        )
        app = crear_app(settings)
        raiz = logging.getLogger()
        raiz.handlers = [recolector]  # sin eco en consola
        async with app.router.lifespan_context(app):
            transporte = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transporte, base_url="http://test") as cliente:
                for _ in range(flujos):
                    recolector.indice = 0
                    sesion = (await cliente.post("/sesion")).raise_for_status().json()
                    for numero, texto in enumerate(TURNOS, start=1):
                        recolector.indice = numero
                        cuerpo = {"session_id": sesion["session_id"], "texto": texto}
                        respuesta = (await cliente.post("/mensaje", json=cuerpo)).raise_for_status()
                    if respuesta.json()["accion"] != "MOSTRAR_RESULTADOS":
                        raise RuntimeError("el flujo no llegó a resultados")
    return recolector


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Mide p50 y p95 de VocAcción.")
    parser.add_argument("--modo", choices=[m.value for m in ModoGemini], default="off")
    parser.add_argument("--n", type=int, default=FLUJOS_POR_DEFECTO, help="flujos completos")
    opciones = parser.parse_args(argv)
    if opciones.n < 1:
        parser.error("--n debe ser 1 o más")
    recolector = asyncio.run(medir(ModoGemini(opciones.modo), opciones.n))
    turnos = dict(recolector.turnos)
    turnos["todos los /mensaje"] = [
        v for nombre, valores in turnos.items() if nombre.startswith("/mensaje") for v in valores
    ]
    print(f"modo={opciones.modo} flujos={opciones.n}\n")
    print(tabla("Turno", turnos))
    print()
    print(tabla("Nodo", dict(recolector.nodos)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
