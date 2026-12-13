"""Sesiones: persistencia sin texto del estudiante, candados, TTL y límite de tasa (T07).

`CheckpointerPrivado` limpia el estado justo antes de escribirlo: así el texto no llega al disco
tampoco cuando un turno falla o se cancela (LangGraph guarda entonces el estado a medias).
"""

import asyncio
import logging
import time
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import aiosqlite
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph.state import CompiledStateGraph

from backend.app.errores import ErrorVocAccion
from backend.app.graph.build import config_turno
from backend.app.pasos import NodoEjecutado
from backend.app.puertos import Dependencias
from backend.app.settings import VENTANA_TASA_S, IaEstado

logger = logging.getLogger(__name__)

# Campos con texto del estudiante o fragmentos suyos (principio 9).
ENTRADA_PRIVADA = ("texto", "extraccion")
PROPUESTA_PRIVADA = ("extraccion", "extraccion_cruda")
# Se guarda al cerrar cada turno, nunca los pasos intermedios.
DURABILIDAD = "exit"


# --- Limpieza del estado persistido ---


def _limpiar_canal(canal: str, valor: Any) -> Any:
    if canal == "__error__" and isinstance(valor, BaseException):
        return type(valor).__name__  # el mensaje de la excepción podría llevar texto
    if not isinstance(valor, Mapping):
        return valor
    if canal == "entrada":
        return {k: None if k in ENTRADA_PRIVADA else v for k, v in valor.items()}
    if canal == "propuestas":
        return {
            agente: {k: v for k, v in propuesta.items() if k not in PROPUESTA_PRIVADA}
            for agente, propuesta in valor.items()
        }
    if canal == "__start__":
        return limpiar_estado(valor)
    return valor


def limpiar_estado(valores: Mapping[str, Any]) -> dict[str, Any]:
    """Copia de los canales sin texto ni fragmentos de extracción (pura)."""
    return {canal: _limpiar_canal(canal, valor) for canal, valor in valores.items()}


class CheckpointerPrivado(AsyncSqliteSaver):
    """`AsyncSqliteSaver` que escribe el estado ya limpio; en memoria no cambia nada."""

    async def aput(self, config, checkpoint, metadata, new_versions):
        limpio = {**checkpoint, "channel_values": limpiar_estado(checkpoint["channel_values"])}
        return await super().aput(config, limpio, metadata, new_versions)

    async def aput_writes(
        self,
        config,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        limpias = [(canal, _limpiar_canal(canal, valor)) for canal, valor in writes]
        await super().aput_writes(config, limpias, task_id, task_path)


def abrir_checkpointer(conexion: aiosqlite.Connection) -> CheckpointerPrivado:
    """Checkpointer con msgpack estricto: solo deserializa tipos seguros de LangGraph."""
    return CheckpointerPrivado(conexion, serde=JsonPlusSerializer(allowed_msgpack_modules=None))


# --- Límite de tasa ---


class Limitador:
    """Ventana deslizante en memoria: `maximo` peticiones por clave cada `ventana_s`."""

    def __init__(
        self,
        maximo: int,
        reloj: Callable[[], float] = time.monotonic,
        ventana_s: float = VENTANA_TASA_S,
    ) -> None:
        self._maximo = maximo
        self._ventana_s = ventana_s
        self._reloj = reloj
        self._marcas: dict[str, deque[float]] = {}

    def _vigentes(self, clave: str) -> deque[float]:
        marcas = self._marcas.setdefault(clave, deque())
        limite = self._reloj() - self._ventana_s
        while marcas and marcas[0] <= limite:
            marcas.popleft()
        return marcas

    def permitir(self, clave: str) -> bool:
        """Cuenta la petición si cabe en la ventana; si no, devuelve False."""
        marcas = self._vigentes(clave)
        if len(marcas) >= self._maximo:
            return False
        marcas.append(self._reloj())
        return True

    def olvidar(self, clave: str) -> None:
        self._marcas.pop(clave, None)

    def purgar(self) -> None:
        """Quita las claves sin peticiones dentro de la ventana."""
        for clave in list(self._marcas):
            if not self._vigentes(clave):
                del self._marcas[clave]

    def __contains__(self, clave: str) -> bool:
        return clave in self._marcas

    def __len__(self) -> int:
        return len(self._marcas)


# --- Servicio de sesiones ---


@dataclass
class Sesiones:
    """Grafo, almacén y un candado por sesión para que dos turnos no se pisen."""

    grafo: CompiledStateGraph
    checkpointer: AsyncSqliteSaver
    deps: Dependencias
    recursion_limit: int
    estado_ia: Callable[[], IaEstado]
    limite_mensajes: Limitador
    limite_sesiones: Limitador
    ttl_s: float
    reloj: Callable[[], float] = time.time  # de pared: la actividad sobrevive a reinicios
    candados: dict[str, asyncio.Lock] = field(default_factory=dict)

    # --- Actividad y TTL ---

    async def _sql(self, sentencia: str, parametros: tuple[Any, ...] = ()) -> list[Any]:
        """Sentencia propia sobre la misma conexión, sin mezclarse con las del checkpointer."""
        async with self.checkpointer.lock:
            cursor = await self.checkpointer.conn.execute(sentencia, parametros)
            filas = await cursor.fetchall()
            await cursor.close()
            await self.checkpointer.conn.commit()
        return list(filas)

    async def preparar(self) -> None:
        """Crea las tablas; `secure_delete` sobrescribe con ceros lo que se borra."""
        await self.checkpointer.setup()
        await self._sql("PRAGMA secure_delete=ON")
        await self._sql(
            "CREATE TABLE IF NOT EXISTS actividad_sesion "
            "(session_id TEXT PRIMARY KEY, ultima REAL NOT NULL)"
        )

    async def tocar(self, session_id: str) -> None:
        await self._sql(
            "INSERT OR REPLACE INTO actividad_sesion (session_id, ultima) VALUES (?, ?)",
            (session_id, self.reloj()),
        )

    async def olvidar_actividad(self, session_id: str) -> None:
        await self._sql("DELETE FROM actividad_sesion WHERE session_id = ?", (session_id,))

    async def vencida(self, session_id: str) -> bool:
        filas = await self._sql(
            "SELECT ultima FROM actividad_sesion WHERE session_id = ?", (session_id,)
        )
        return bool(filas) and self.reloj() - filas[0][0] > self.ttl_s

    async def borrar(self, session_id: str) -> None:
        """Borra hilo, actividad y contador. Quien llama tiene el candado de la sesión."""
        await self.checkpointer.adelete_thread(session_id)
        await self.olvidar_actividad(session_id)
        self.limite_mensajes.olvidar(session_id)

    async def _expirar(self, session_id: str) -> bool:
        """Borra la sesión si sigue vencida al tener su candado."""
        candado = self.candados.setdefault(session_id, asyncio.Lock())
        async with candado:
            if not await self.vencida(session_id):
                return False
            await self.borrar(session_id)
            self.liberar(session_id, candado)
        logger.info("sesion_expirada session_id=%s", session_id)
        return True

    async def limpiar_vencidas(self) -> int:
        """Borra las vencidas y los hilos sin actividad (anteriores a T07: guardan texto)."""
        limite = self.reloj() - self.ttl_s
        filas = await self._sql(
            "SELECT session_id FROM actividad_sesion WHERE ultima < ?", (limite,)
        )
        borradas = sum([await self._expirar(fila[0]) for fila in filas])
        # La fila de actividad se escribe antes que el primer checkpoint: sin fila, es huérfano.
        huerfanos = await self._sql(
            "SELECT DISTINCT thread_id FROM checkpoints WHERE thread_id NOT IN "
            "(SELECT session_id FROM actividad_sesion)"
        )
        for (session_id,) in huerfanos:
            await self.checkpointer.adelete_thread(session_id)
        self.limite_mensajes.purgar()
        self.limite_sesiones.purgar()
        total = borradas + len(huerfanos)
        if total:
            await self._sql("PRAGMA wal_checkpoint(TRUNCATE)")
            logger.info("limpieza_sesiones borradas=%d", total)
        return total

    # --- Candados y turnos ---

    def candado_nuevo(self, session_id: str) -> asyncio.Lock:
        """Candado de una sesión recién creada (uuid del servidor, nunca reutilizado)."""
        return self.candados.setdefault(session_id, asyncio.Lock())

    async def candado_existente(self, session_id: str) -> asyncio.Lock | None:
        """Candado de una sesión guardada y vigente, o None (sin dejar entrada)."""
        if await self.vencida(session_id):
            await self._expirar(session_id)
        if session_id not in self.candados and await self.estado(session_id) is None:
            return None
        # setdefault no cede el control: dos turnos concurrentes obtienen el mismo candado.
        return self.candados.setdefault(session_id, asyncio.Lock())

    def liberar(self, session_id: str, candado: asyncio.Lock) -> None:
        """Olvida el candado de una sesión que ya no existe (borrada o inexistente).

        Solo se llama con la sesión ausente del checkpointer; como los ids no se reutilizan,
        ningún turno posterior de esa sesión puede ejecutarse y no hay dos turnos a la vez.
        """
        if self.candados.get(session_id) is candado:
            del self.candados[session_id]

    def config(self, session_id: str) -> dict[str, Any]:
        return config_turno(session_id, self.recursion_limit)

    async def estado(self, session_id: str) -> dict[str, Any] | None:
        """Valores guardados de la sesión, o None si no existe."""
        instantanea = await self.grafo.aget_state(self.config(session_id))
        return instantanea.values or None

    async def estado_vigente(self, session_id: str) -> dict[str, Any] | None:
        """Como `estado`, pero una sesión vencida se borra y no existe."""
        if await self.vencida(session_id):
            await self._expirar(session_id)
        return await self.estado(session_id)

    async def turno(
        self, session_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[NodoEjecutado]]:
        """Ejecuta el grafo una vez y devuelve el estado final y los nodos que corrieron."""
        await self.tocar(session_id)
        recorrido: list[NodoEjecutado] = []
        flujo = self.grafo.astream(
            entrada,
            self.config(session_id),
            stream_mode="updates",
            subgraphs=True,
            durability=DURABILIDAD,
        )
        async for espacio, actualizaciones in flujo:
            subgrafo = espacio[0].split(":")[0] if espacio else None
            for nodo, actualizacion in actualizaciones.items():
                recorrido.append(NodoEjecutado(subgrafo, nodo, actualizacion or {}))
        estado = await self.estado(session_id)
        if estado is None:  # no ocurre: el turno acaba de escribir el checkpoint
            raise ErrorVocAccion("estado_ausente")
        return estado, recorrido
