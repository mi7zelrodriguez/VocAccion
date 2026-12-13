"""T07 A7: expiración de sesiones con reloj y espera inyectados."""

import asyncio
from pathlib import Path

import aiosqlite

from backend.app.settings import MENSAJE_SIN_SESION
from backend.tests.test_api import abrir_app, crear_sesion, crear_settings, mensaje

UNA_HORA_Y_PICO = 3601.0
MEDIA_HORA = 1800.0


class Reloj:
    def __init__(self) -> None:
        self.ahora = 1_000_000.0

    def __call__(self) -> float:
        return self.ahora


class Dormir:
    """Espera controlada por el test: cada `despertar` deja pasar una vuelta."""

    def __init__(self) -> None:
        self.dormida = asyncio.Event()
        self._seguir = asyncio.Event()

    async def __call__(self, segundos: float) -> None:
        self.dormida.set()
        await self._seguir.wait()
        self._seguir.clear()

    async def despertar(self) -> None:
        await self.dormida.wait()
        self.dormida.clear()
        self._seguir.set()
        await self.dormida.wait()  # la limpieza terminó y la tarea volvió a dormir


async def hilos(ruta: Path) -> set[str]:
    async with aiosqlite.connect(ruta) as conexion:
        cursor = await conexion.execute("SELECT DISTINCT thread_id FROM checkpoints")
        return {fila[0] for fila in await cursor.fetchall()}


async def test_a7_limpieza_periodica(tmp_path: Path) -> None:
    reloj, dormir = Reloj(), Dormir()
    async with abrir_app(crear_settings(tmp_path), reloj=reloj, dormir=dormir) as (app, cliente):
        vieja = await crear_sesion(cliente)
        await mensaje(cliente, vieja)
        reloj.ahora += MEDIA_HORA
        vigente = await crear_sesion(cliente)
        reloj.ahora += MEDIA_HORA + 1
        await dormir.despertar()
        sesiones = app.state.sesiones
        assert await hilos(tmp_path / "sesiones.sqlite") == {vigente}
        assert vieja not in sesiones.candados
        assert vieja not in sesiones.limite_mensajes
        assert (await cliente.get(f"/sesion/{vieja}")).status_code == 404
        respuesta = await mensaje(cliente, vieja)
        assert respuesta.status_code == 404
        assert respuesta.json() == {"detalle": MENSAJE_SIN_SESION}
        assert (await mensaje(cliente, vigente)).status_code == 200
        tarea = app.state.limpieza
    assert tarea.cancelled()


async def test_a7_al_arrancar_borra_vencidas_y_huerfanas(tmp_path: Path) -> None:
    reloj = Reloj()
    settings = crear_settings(tmp_path)
    async with abrir_app(settings, reloj=reloj) as (app, cliente):
        vieja = await crear_sesion(cliente)
        huerfana = await crear_sesion(cliente)  # como una sesión anterior a T07
        await app.state.sesiones.olvidar_actividad(huerfana)
        reloj.ahora += UNA_HORA_Y_PICO
        vigente = await crear_sesion(cliente)
    async with abrir_app(settings, reloj=reloj) as (_, cliente):
        assert await hilos(tmp_path / "sesiones.sqlite") == {vigente}
        for borrada in (vieja, huerfana):
            assert (await mensaje(cliente, borrada)).status_code == 404


async def test_a7_una_vencida_no_responde_aunque_no_haya_pasado_la_limpieza(
    tmp_path: Path,
) -> None:
    reloj = Reloj()
    async with abrir_app(crear_settings(tmp_path), reloj=reloj) as (app, cliente):
        uno, dos, tres = [await crear_sesion(cliente) for _ in range(3)]
        reloj.ahora += UNA_HORA_Y_PICO
        assert (await mensaje(cliente, uno)).status_code == 404
        assert (await cliente.get(f"/sesion/{dos}")).status_code == 404
        assert (await cliente.delete(f"/sesion/{tres}")).status_code == 404
        assert app.state.sesiones.candados == {}
