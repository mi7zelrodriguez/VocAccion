"""API HTTP de VocAcción (CONTRATO §6). Sin lógica de negocio: cada petición es un turno.

Arranque: uvicorn backend.app.main:app
"""

import asyncio
import logging
import mimetypes
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from typing import Annotated, Any

import aiosqlite
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.app import templates
from backend.app.errores import ErrorVocAccion
from backend.app.fases import Accion, Fase
from backend.app.gemini_client import crear_servicios_ia, estado_de_modo
from backend.app.graph.build import build_graph
from backend.app.log_config import (
    SIN_TRAZA,
    abrir_contexto,
    cerrar_contexto,
    configurar_logging,
    contexto_actual,
)
from backend.app.pasos import (
    PEDIDO_CHIP,
    PEDIDO_CORRECCION,
    PEDIDO_HABILIDADES,
    PEDIDO_INICIO,
    PEDIDO_TEXTO,
    PEDIDO_VACIO,
    NodoEjecutado,
    construir_pasos,
)
from backend.app.prolog_runner import PrologRunner
from backend.app.puertos import Dependencias
from backend.app.sesiones import Limitador, Sesiones, abrir_checkpointer
from backend.app.settings import (
    ARCHIVO_INDEX,
    CABECERA_TRACE,
    CABECERAS_CORS,
    DIR_FRONTEND,
    MAX_BYTES_CUERPO,
    MAX_HABILIDADES_FORMULARIO,
    MAX_LARGO_ATOMO,
    MAX_LARGO_MENSAJE,
    MAX_METAS_CORRECCION,
    MENSAJE_CUERPO_GRANDE,
    MENSAJE_DEMASIADAS_PETICIONES,
    MENSAJE_ERROR_INTERNO,
    MENSAJE_PETICION_INVALIDA,
    MENSAJE_SIN_SESION,
    METODOS_CORS,
    PREFIJO_ESTATICOS,
    SEGUNDOS_POR_MINUTO,
    TIPOS_MIME_FRONTEND,
    VENTANA_TASA_S,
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


ClaveAtomo = Annotated[str, Field(max_length=MAX_LARGO_ATOMO)]  # clave de área o habilidad
ValorHabilidad = StrictInt | Annotated[StrictStr, Field(max_length=MAX_LARGO_ATOMO)]


TextoAtomo = Annotated[StrictStr, Field(max_length=MAX_LARGO_ATOMO)]


class Correccion(BaseModel):
    """Corrección puntual (T13, CONTRATO §6): solo forma y tamaño; la lista blanca va después
    en `validator.validar_correccion`."""

    model_config = ConfigDict(extra="forbid")

    intereses: dict[ClaveAtomo, StrictInt] | None = Field(
        default=None, max_length=MAX_HABILIDADES_FORMULARIO
    )
    habilidades: dict[ClaveAtomo, ValorHabilidad] | None = Field(
        default=None, max_length=MAX_HABILIDADES_FORMULARIO
    )
    metas: list[TextoAtomo] | None = Field(default=None, max_length=MAX_METAS_CORRECCION)
    formacion: TextoAtomo | None = None
    movilidad: TextoAtomo | None = None


class PeticionMensaje(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    texto: str | None = Field(default=None, max_length=MAX_LARGO_MENSAJE)
    chip: str | None = Field(default=None, max_length=MAX_LARGO_MENSAJE)
    habilidades: dict[ClaveAtomo, ValorHabilidad] | None = Field(
        default=None, max_length=MAX_HABILIDADES_FORMULARIO
    )
    correccion: Correccion | None = None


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


# --- Middlewares (ASGI puro: comparten el contextvar y ven todas las respuestas) ---


def _respuesta_error(codigo: int, detalle: str) -> JSONResponse:
    return JSONResponse(status_code=codigo, content={"detalle": detalle})


class MiddlewareTraza:
    """`trace_id` por petición, cabecera `X-Trace-Id` y último recurso ante errores.

    El 500 se emite aquí: el manejador de `Exception` de Starlette queda fuera de los
    middlewares y su respuesta saldría sin traza ni CORS.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        traza = str(uuid.uuid4())
        token = abrir_contexto(traza)
        iniciada = False

        async def enviar(evento: Message) -> None:
            nonlocal iniciada
            if evento["type"] == "http.response.start":
                iniciada = True
                MutableHeaders(scope=evento)[CABECERA_TRACE] = traza
            await send(evento)

        try:
            await self.app(scope, receive, enviar)
        except Exception as error:  # noqa: BLE001 — el estudiante nunca ve una traza
            logger.error("error_interno ruta=%s tipo=%s", scope["path"], type(error).__name__)
            if iniciada:
                raise
            await _respuesta_error(500, MENSAJE_ERROR_INTERNO)(scope, receive, enviar)
        finally:
            cerrar_contexto(token)


class MiddlewareCuerpo:
    """Rechaza cuerpos demasiado grandes (413) o que no son UTF-8 (422), sin eco."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        declarado = Headers(scope=scope).get("content-length", "")
        if declarado.isdigit() and int(declarado) > MAX_BYTES_CUERPO:
            await _respuesta_error(413, MENSAJE_CUERPO_GRANDE)(scope, receive, send)
            return
        cuerpo = bytearray()
        evento: Message = {"type": "http.request", "more_body": True}
        while evento.get("more_body", False):
            evento = await receive()
            if evento["type"] == "http.disconnect":
                return
            cuerpo += evento.get("body", b"")
            if len(cuerpo) > MAX_BYTES_CUERPO:  # sin Content-Length o con uno falso
                await _respuesta_error(413, MENSAJE_CUERPO_GRANDE)(scope, receive, send)
                return
        try:
            cuerpo.decode("utf-8")
        except UnicodeDecodeError:
            logger.info("peticion_invalida ruta=%s motivo=utf8", scope["path"])
            await _respuesta_error(422, MENSAJE_PETICION_INVALIDA)(scope, receive, send)
            return
        pendiente: list[Message] = [
            {"type": "http.request", "body": bytes(cuerpo), "more_body": False}
        ]

        async def recibir() -> Message:
            return pendiente.pop() if pendiente else await receive()

        await self.app(scope, recibir, send)


def _pedido(peticion: "PeticionMensaje") -> str:
    """Cómo llegó la petición, antes de normalizarla (solo para describir los pasos)."""
    if peticion.correccion is not None:
        return PEDIDO_CORRECCION
    if peticion.habilidades is not None:
        return PEDIDO_HABILIDADES
    if peticion.chip and peticion.chip.strip():
        return PEDIDO_CHIP
    if peticion.texto and peticion.texto.strip():
        return PEDIDO_TEXTO
    return PEDIDO_VACIO


def _sesiones(request: Request) -> Sesiones:
    return request.app.state.sesiones


async def _limpiar_periodicamente(
    sesiones: Sesiones, intervalo_s: float, dormir: Callable[[float], Awaitable[None]]
) -> None:
    while True:
        await dormir(intervalo_s)
        try:
            await sesiones.limpiar_vencidas()
        except Exception as error:  # noqa: BLE001 — un fallo no detiene la limpieza
            logger.warning("limpieza_fallida tipo=%s", type(error).__name__)


def crear_app(
    settings: Settings | None = None,
    deps: Dependencias | None = None,
    *,
    reloj: Callable[[], float] = time.time,
    reloj_tasa: Callable[[], float] = time.monotonic,
    dormir: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> FastAPI:
    """Crea la app; las dependencias se resuelven al arrancar si no se inyectan.

    `reloj` (TTL), `reloj_tasa` y `dormir` (limpieza periódica) los sustituyen los tests.
    """
    config = settings or cargar_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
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
            checkpointer = abrir_checkpointer(conexion)
            sesiones = Sesiones(
                build_graph(dependencias, checkpointer),
                checkpointer,
                dependencias,
                config.recursion_limit,
                estado_ia,
                Limitador(config.limite_mensajes_min, reloj_tasa),
                Limitador(config.limite_sesiones_min, reloj_tasa),
                config.ttl_sesion_min * SEGUNDOS_POR_MINUTO,
                reloj,
            )
            await sesiones.preparar()
            await sesiones.limpiar_vencidas()
            app.state.sesiones = sesiones
            app.state.plazo_ia_s = config.plazo_ia_turno_s
            app.state.limpieza = asyncio.create_task(
                _limpiar_periodicamente(sesiones, config.limpieza_sesiones_s, dormir)
            )
            logger.info("app_lista")
            try:
                yield
            finally:
                app.state.limpieza.cancel()
                with suppress(asyncio.CancelledError):
                    await app.state.limpieza

    app = FastAPI(title="VocAcción", lifespan=lifespan)
    app.add_exception_handler(RequestValidationError, _peticion_invalida)
    app.add_exception_handler(StarletteHTTPException, _error_http)
    # El último añadido queda por fuera: traza > CORS > cuerpo.
    app.add_middleware(MiddlewareCuerpo)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.lista_origenes_cors,
        allow_methods=METODOS_CORS,
        allow_headers=CABECERAS_CORS,
        expose_headers=[CABECERA_TRACE],
    )
    app.add_middleware(MiddlewareTraza)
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


def _demasiadas() -> HTTPException:
    # La ventana entera: pasado ese tiempo no queda ninguna marca y la petición cabe (CONTRATO §6).
    return HTTPException(
        status_code=429,
        detail=MENSAJE_DEMASIADAS_PETICIONES,
        headers={"Retry-After": str(int(VENTANA_TASA_S))},
    )


async def _turno_medido(
    request: Request, session_id: str, entrada: dict[str, Any]
) -> tuple[dict[str, Any], list[NodoEjecutado]]:
    """Un turno con plazo de IA y su línea de log (sin texto del estudiante)."""
    contexto = contexto_actual()
    if contexto is not None:
        contexto.plazo_fin = time.monotonic() + request.app.state.plazo_ia_s
    inicio = time.perf_counter()
    estado, recorrido = await _sesiones(request).turno(session_id, entrada)
    modelos = contexto.modelos if contexto else []
    logger.info(
        "turno session_id=%s trace_id=%s fase=%s accion=%s ms_total=%.1f ia_estado=%s "
        "modelo=%s respaldo=%s",
        session_id,
        contexto.trace_id if contexto else SIN_TRAZA,
        estado["fase"],
        estado["accion"],
        (time.perf_counter() - inicio) * 1000,
        estado["ia_estado"],
        ",".join(dict.fromkeys(modelos)) or "ninguno",
        "si" if estado["ia_estado"] == IaEstado.RESPALDO.value else "no",
    )
    return estado, recorrido


def _registrar_rutas(app: FastAPI) -> None:
    @app.post("/sesion")
    async def crear_sesion(request: Request) -> RespuestaSesion:
        sesiones = _sesiones(request)
        origen = request.client.host if request.client else SIN_TRAZA
        if not sesiones.limite_sesiones.permitir(origen):
            raise _demasiadas()
        session_id = str(uuid.uuid4())
        inicial = {
            "session_id": session_id,
            "fase": Fase.BIENVENIDA.value,
            "entrada": {"texto": None, "chip": None},
            "ia_estado": IaEstado.OFF.value,  # el redactor fija el real en el mismo turno
        }
        async with sesiones.candado_nuevo(session_id):
            estado, recorrido = await _turno_medido(request, session_id, inicial)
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
        if not sesiones.limite_mensajes.permitir(session_id):
            raise _demasiadas()
        async with candado:
            if await sesiones.estado(session_id) is None:  # borrada mientras esperaba
                sesiones.liberar(session_id, candado)
                raise _sin_sesion()
            entrada = {"texto": peticion.texto, "chip": peticion.chip}
            if peticion.habilidades is not None:
                entrada["habilidades"] = peticion.habilidades
            if peticion.correccion is not None:
                entrada["correccion"] = peticion.correccion.model_dump(exclude_none=True)
            estado, recorrido = await _turno_medido(request, session_id, {"entrada": entrada})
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
        estado = await _sesiones(request).estado_vigente(session_id)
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
            await sesiones.borrar(session_id)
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
