"""API HTTP de VocAcción (CONTRATO §6). Sin lógica de negocio: cada petición es un turno.

Arranque: uvicorn backend.app.main:app
"""

import asyncio
import logging
import mimetypes
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Annotated, Any

import aiosqlite
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app import templates
from backend.app.errores import ErrorVocAccion
from backend.app.gemini_client import crear_servicios_ia, estado_de_modo
from backend.app.graph.build import build_graph, config_turno
from backend.app.graph.state import Accion, Fase
from backend.app.log_config import configurar_logging
from backend.app.pasos import (
    PEDIDO_CHIP,
    PEDIDO_HABILIDADES,
    PEDIDO_INICIO,
    PEDIDO_TEXTO,
    PEDIDO_VACIO,
    NodoEjecutado,
    construir_pasos,
)
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.settings import (
    ARCHIVO_INDEX,
    DIR_FRONTEND,
    MAX_HABILIDADES_FORMULARIO,
    MAX_LARGO_ATOMO,
    MAX_LARGO_MENSAJE,
    MENSAJE_ERROR_INTERNO,
    MENSAJE_PETICION_INVALIDA,
    MENSAJE_SIN_SESION,
    PREFIJO_ESTATICOS,
    TIPOS_MIME_FRONTEND,
    IaEstado,
    Settings,
    cargar_settings,
)

logger = logging.getLogger(__name__)

SWIPL_OK = "ok"
SWIPL_ERROR = "error"


# --- Modelos HTTP ---


class Chip(BaseModel):
    id: str
    texto: str


class Paso(BaseModel):
    agente: str
    texto: str


class Progreso(BaseModel):
    fase: str
    paso: int
    total: int


ClaveHabilidad = Annotated[str, Field(max_length=MAX_LARGO_ATOMO)]
ValorHabilidad = StrictInt | Annotated[StrictStr, Field(max_length=MAX_LARGO_ATOMO)]


class PeticionMensaje(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    texto: str | None = Field(default=None, max_length=MAX_LARGO_MENSAJE)
    chip: str | None = Field(default=None, max_length=MAX_LARGO_MENSAJE)
    habilidades: dict[ClaveHabilidad, ValorHabilidad] | None = Field(
        default=None, max_length=MAX_HABILIDADES_FORMULARIO
    )


class RespuestaSesion(BaseModel):
    session_id: str
    mensaje: str
    chips: list[Chip]
    progreso: Progreso
    pasos: list[Paso]


class RespuestaMensaje(BaseModel):
    """`resultados` solo se fija (y se serializa) al mostrar resultados (CONTRATO §6)."""

    accion: str
    mensaje: str
    chips: list[Chip]
    progreso: Progreso
    ia_estado: str
    pasos: list[Paso]
    resultados: dict[str, Any] | None = None


class EstadoSesion(BaseModel):
    session_id: str
    fase: str
    creencias: dict[str, Any]


class Salud(BaseModel):
    swipl: str
    gemini: str


# --- Servicio de sesiones ---


@dataclass
class Sesiones:
    """Grafo, almacén y un candado por sesión para que dos turnos no se pisen."""

    grafo: CompiledStateGraph
    checkpointer: AsyncSqliteSaver
    deps: Dependencias
    recursion_limit: int
    estado_ia: Callable[[], IaEstado]
    candados: dict[str, asyncio.Lock] = field(default_factory=dict)

    def candado_nuevo(self, session_id: str) -> asyncio.Lock:
        """Candado de una sesión recién creada (uuid del servidor, nunca reutilizado)."""
        return self.candados.setdefault(session_id, asyncio.Lock())

    async def candado_existente(self, session_id: str) -> asyncio.Lock | None:
        """Candado de una sesión guardada, o None si no existe (sin dejar entrada)."""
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

    async def turno(
        self, session_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[NodoEjecutado]]:
        """Ejecuta el grafo una vez y devuelve el estado final y los nodos que corrieron."""
        recorrido: list[NodoEjecutado] = []
        flujo = self.grafo.astream(
            entrada, self.config(session_id), stream_mode="updates", subgraphs=True
        )
        async for espacio, actualizaciones in flujo:
            subgrafo = espacio[0].split(":")[0] if espacio else None
            for nodo, actualizacion in actualizaciones.items():
                recorrido.append(NodoEjecutado(subgrafo, nodo, actualizacion or {}))
        estado = await self.estado(session_id)
        if estado is None:  # no ocurre: el turno acaba de escribir el checkpoint
            raise ErrorVocAccion("estado_ausente")
        return estado, recorrido


def _pedido(peticion: "PeticionMensaje") -> str:
    """Cómo llegó la petición, antes de normalizarla (solo para describir los pasos)."""
    if peticion.habilidades is not None:
        return PEDIDO_HABILIDADES
    if peticion.chip and peticion.chip.strip():
        return PEDIDO_CHIP
    if peticion.texto and peticion.texto.strip():
        return PEDIDO_TEXTO
    return PEDIDO_VACIO


def _sesiones(request: Request) -> Sesiones:
    return request.app.state.sesiones


def _abrir_checkpointer(conexion: aiosqlite.Connection) -> AsyncSqliteSaver:
    """Checkpointer con msgpack estricto: solo deserializa tipos seguros de LangGraph."""
    return AsyncSqliteSaver(conexion, serde=JsonPlusSerializer(allowed_msgpack_modules=None))


def crear_app(settings: Settings | None = None, deps: Dependencias | None = None) -> FastAPI:
    """Crea la app; settings y dependencias se resuelven al arrancar si no se inyectan."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        config = settings or cargar_settings()
        configurar_logging(config.log_level)
        if deps is None:
            servicios = crear_servicios_ia(config)
            await servicios.verificar_modelos()
            dependencias = Dependencias(
                evaluador=PrologRunner(),
                extractor=servicios.extractor,
                redactor=servicios.redactor,
            )
        else:  # tests: dependencias inyectadas; el estado de /salud sale del modo
            servicios, dependencias = None, deps
        modo = config.gemini_mode
        estado_ia = servicios.estado if servicios else (lambda: estado_de_modo(modo))
        logger.info("gemini_modo modo=%s", config.gemini_mode.value)
        config.ruta_sesiones.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(config.ruta_sesiones) as conexion:
            checkpointer = _abrir_checkpointer(conexion)
            await checkpointer.setup()
            grafo = build_graph(dependencias, checkpointer)
            app.state.sesiones = Sesiones(
                grafo, checkpointer, dependencias, config.recursion_limit, estado_ia
            )
            logger.info("app_lista")
            yield

    app = FastAPI(title="VocAcción", lifespan=lifespan)
    app.add_exception_handler(RequestValidationError, _peticion_invalida)
    app.add_exception_handler(StarletteHTTPException, _error_http)
    app.add_exception_handler(Exception, _error_interno)
    _registrar_rutas(app)
    _registrar_frontend(app)
    return app


def _registrar_frontend(app: FastAPI) -> None:
    """Página, estáticos de frontend/ (StaticFiles no sale del directorio) y /etiquetas."""
    for extension, tipo in TIPOS_MIME_FRONTEND.items():
        mimetypes.add_type(tipo, extension)
    app.mount(PREFIJO_ESTATICOS, StaticFiles(directory=DIR_FRONTEND), name="static")

    @app.get("/", include_in_schema=False)
    async def pagina() -> FileResponse:
        return FileResponse(ARCHIVO_INDEX, media_type="text/html")

    @app.get("/etiquetas")
    async def etiquetas() -> dict[str, dict[str, str]]:
        return templates.etiquetas()


def _sin_sesion() -> HTTPException:
    return HTTPException(status_code=404, detail=MENSAJE_SIN_SESION)


async def _peticion_invalida(request: Request, error: Exception) -> JSONResponse:
    """422 con texto fijo: nunca devuelve el contenido de la petición (input, ctx ni msg)."""
    logger.info("peticion_invalida ruta=%s", request.url.path)
    return JSONResponse(status_code=422, content={"detalle": MENSAJE_PETICION_INVALIDA})


async def _error_http(request: Request, error: StarletteHTTPException) -> JSONResponse:
    """404, 405 y demás con la forma {"detalle": ...}; el detalle siempre es un texto fijo."""
    return JSONResponse(
        status_code=error.status_code,
        content={"detalle": str(error.detail)},
        headers=getattr(error, "headers", None),
    )


async def _error_interno(request: Request, error: Exception) -> JSONResponse:
    """Nunca devuelve la traza al estudiante; el log solo lleva el tipo de error."""
    logger.error("error_interno ruta=%s tipo=%s", request.url.path, type(error).__name__)
    return JSONResponse(status_code=500, content={"detalle": MENSAJE_ERROR_INTERNO})


def _registrar_rutas(app: FastAPI) -> None:
    @app.post("/sesion")
    async def crear_sesion(request: Request) -> RespuestaSesion:
        sesiones = _sesiones(request)
        session_id = str(uuid.uuid4())
        inicial = {
            "session_id": session_id,
            "fase": Fase.BIENVENIDA.value,
            "entrada": {"texto": None, "chip": None},
            "ia_estado": IaEstado.OFF.value,  # el redactor fija el real en el mismo turno
        }
        async with sesiones.candado_nuevo(session_id):
            estado, recorrido = await sesiones.turno(session_id, inicial)
        logger.info("sesion_creada session_id=%s", session_id)
        pasos = construir_pasos(recorrido, PEDIDO_INICIO)
        return RespuestaSesion(session_id=session_id, pasos=pasos, **estado["respuesta"])

    @app.post("/mensaje", response_model_exclude_unset=True)
    async def enviar_mensaje(peticion: PeticionMensaje, request: Request) -> RespuestaMensaje:
        sesiones = _sesiones(request)
        session_id = peticion.session_id
        candado = await sesiones.candado_existente(session_id)
        if candado is None:
            raise _sin_sesion()
        async with candado:
            if await sesiones.estado(session_id) is None:  # borrada mientras esperaba
                sesiones.liberar(session_id, candado)
                raise _sin_sesion()
            entrada = {"texto": peticion.texto, "chip": peticion.chip}
            if peticion.habilidades is not None:
                entrada["habilidades"] = peticion.habilidades
            estado, recorrido = await sesiones.turno(session_id, {"entrada": entrada})
        logger.info(
            "turno session_id=%s fase=%s accion=%s", session_id, estado["fase"], estado["accion"]
        )
        extra: dict[str, Any] = {}
        resultados = estado.get("resultados")
        if estado["accion"] == Accion.MOSTRAR_RESULTADOS.value and resultados is not None:
            extra["resultados"] = resultados
        return RespuestaMensaje(
            accion=estado["accion"],
            ia_estado=estado["ia_estado"],
            pasos=construir_pasos(recorrido, _pedido(peticion)),
            **estado["respuesta"],
            **extra,
        )

    @app.get("/sesion/{session_id}")
    async def leer_sesion(session_id: str, request: Request) -> EstadoSesion:
        estado = await _sesiones(request).estado(session_id)
        if estado is None:
            raise _sin_sesion()
        return EstadoSesion(
            session_id=session_id, fase=estado["fase"], creencias=estado.get("creencias", {})
        )

    @app.delete("/sesion/{session_id}", status_code=204)
    async def borrar_sesion(session_id: str, request: Request) -> Response:
        sesiones = _sesiones(request)
        candado = await sesiones.candado_existente(session_id)
        if candado is None:
            raise _sin_sesion()
        async with candado:
            if await sesiones.estado(session_id) is None:  # otro DELETE ganó
                sesiones.liberar(session_id, candado)
                raise _sin_sesion()
            await sesiones.checkpointer.adelete_thread(session_id)
            # Dentro del candado: un turno que esperaba verá la sesión borrada y dará 404.
            sesiones.liberar(session_id, candado)
        logger.info("sesion_borrada session_id=%s", session_id)
        return Response(status_code=204)

    @app.get("/salud")
    async def salud(request: Request) -> Salud:
        try:
            await _sesiones(request).deps.evaluador.evaluar({})
            swipl = SWIPL_OK
        except ErrorVocAccion:
            swipl = SWIPL_ERROR
        return Salud(swipl=swipl, gemini=_sesiones(request).estado_ia().value)


app = crear_app()
