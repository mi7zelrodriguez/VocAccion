"""T07 A8: concurrencia determinista con asyncio.Event (sin depender del orden de gather)."""

import asyncio
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from backend.app.extractor_respaldo import ExtractorPalabrasClave
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias, ResultadoExtraccion
from backend.tests.test_api import abrir_app, crear_sesion, crear_settings, fase_de, mensaje


class ExtractorConCompuerta:
    """El texto que contiene `bloquea` se queda dentro del turno hasta `soltar`."""

    def __init__(self) -> None:
        self.dentro = asyncio.Event()
        self.soltar = asyncio.Event()
        self.orden: list[str] = []
        self._real = ExtractorPalabrasClave()

    async def extraer(
        self, fase: str, texto: str, pendiente: Mapping[str, Any] | None
    ) -> ResultadoExtraccion:
        self.orden.append(f"entra {texto}")
        if "bloquea" in texto:
            self.dentro.set()
            await self.soltar.wait()
        self.orden.append(f"sale {texto}")
        return await self._real.extraer(fase, texto, pendiente)


def preparar(tmp_path: Path) -> tuple[Any, ExtractorConCompuerta]:
    extractor = ExtractorConCompuerta()
    deps = Dependencias(evaluador=PrologRunner(), extractor=extractor)
    return abrir_app(crear_settings(tmp_path), deps), extractor


async def esperando(candado: asyncio.Lock) -> None:
    """Cede el control hasta que haya alguien en la cola del candado."""
    while not candado._waiters:
        await asyncio.sleep(0)


async def test_concurrencia_misma_sesion_en_serie(tmp_path: Path) -> None:
    app_ctx, extractor = preparar(tmp_path)
    async with app_ctx as (app, cliente):
        sid = await crear_sesion(cliente)
        primero = asyncio.create_task(mensaje(cliente, sid, texto="bloquea"))
        await extractor.dentro.wait()
        segundo = asyncio.create_task(mensaje(cliente, sid, texto="dos"))
        await esperando(app.state.sesiones.candados[sid])
        assert extractor.orden == ["entra bloquea"]
        extractor.soltar.set()
        assert (await primero).status_code == 200
        assert (await segundo).status_code == 200
        assert extractor.orden == ["entra bloquea", "sale bloquea", "entra dos", "sale dos"]


async def test_concurrencia_delete_durante_un_turno(tmp_path: Path) -> None:
    app_ctx, extractor = preparar(tmp_path)
    async with app_ctx as (app, cliente):
        sid = await crear_sesion(cliente)
        turno = asyncio.create_task(mensaje(cliente, sid, texto="bloquea"))
        await extractor.dentro.wait()
        candado = app.state.sesiones.candados[sid]
        borrado = asyncio.create_task(cliente.delete(f"/sesion/{sid}"))
        await esperando(candado)
        tardio = asyncio.create_task(mensaje(cliente, sid, texto="tarde"))
        while len(candado._waiters) < 2:
            await asyncio.sleep(0)
        extractor.soltar.set()
        assert (await turno).status_code == 200
        assert (await borrado).status_code == 204
        assert (await tardio).status_code == 404
        assert app.state.sesiones.candados == {}
        assert (await cliente.get(f"/sesion/{sid}")).status_code == 404


async def test_concurrencia_dos_sesiones_sin_mezcla(tmp_path: Path) -> None:
    app_ctx, extractor = preparar(tmp_path)
    async with app_ctx as (_, cliente):
        una, otra = await crear_sesion(cliente), await crear_sesion(cliente)
        lento = asyncio.create_task(
            mensaje(cliente, una, texto="bloquea me encanta programar y la matemática")
        )
        await extractor.dentro.wait()
        assert (await mensaje(cliente, otra, texto="hola")).status_code == 200
        extractor.soltar.set()
        assert (await lento).status_code == 200
        creencias = [(await cliente.get(f"/sesion/{s}")).json()["creencias"] for s in (una, otra)]
        assert set(creencias[0]["intereses"]) == {"informatica", "matematica"}
        assert creencias[1] == {}
        assert await fase_de(cliente, otra) == "INTERESES"
