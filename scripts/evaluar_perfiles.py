"""Evalúa conversaciones completas con 6 perfiles ficticios.

Uso: python scripts/evaluar_perfiles.py --modo off|live [--json RUTA] [--pausa SEGUNDOS]

Recorre cada perfil de backend/tests/perfiles_conversacion.json por la API en proceso y reporta
precisión de extracción, carrera top 1, turnos, tasa de respaldo del extractor y del redactor
(por separado, con el motivo) y p50/p95 por turno. La carrera esperada sale de ejecutar Prolog
sobre las creencias esperadas, así un error de extracción no se confunde con uno de ranking.
La salida no contiene ningún mensaje de los perfiles. `live` gasta cuota de Gemini.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import re
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

RAIZ_REPO = Path(__file__).resolve().parents[1]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

import httpx  # noqa: E402

from backend.app import atomos  # noqa: E402
from backend.app.gemini_client import crear_servicios_ia  # noqa: E402
from backend.app.graph.presentacion import presentar  # noqa: E402
from backend.app.main import crear_app  # noqa: E402
from backend.app.prolog_runner import PrologRunner  # noqa: E402
from backend.app.puertos import (  # noqa: E402
    Dependencias,
    Extractor,
    Redactor,
    ResultadoExtraccion,
    ResultadoRedaccion,
)
from backend.app.settings import (  # noqa: E402
    NIVEL_DESCONOCIDO,
    UMBRAL_EMPATE,
    IaEstado,
    ModoGemini,
    Settings,
    cargar_settings,
)
from scripts.medir_latencia import percentil, tabla  # noqa: E402

RUTA_PERFILES = RAIZ_REPO / "backend" / "tests" / "perfiles_conversacion.json"
MODOS = (ModoGemini.OFF.value, ModoGemini.LIVE.value)
# En live, pausa entre turnos (fuera del tiempo medido) para no agotar la cuota por minuto.
PAUSA_LIVE_S = 5.0
MAX_TURNOS = 20
SIN_LIMITE = 1_000_000
# Chips para avanzar cuando ya no quedan mensajes de la fase, en orden de preferencia.
CHIPS_DE_AVANCE = ("confirmar", "continuar", "omitir", "nivel:3")
ACCION_RESULTADOS = "MOSTRAR_RESULTADOS"
MOTIVO = re.compile(r"^(extractor_respaldo|redactor_respaldo|redactor_guardia)\b.*?motivo=(\S+)")


@dataclass
class ResultadoPerfil:
    """Lo medido en un perfil (sin ningún texto de sus mensajes)."""

    id: str
    esperadas: int = 0
    correctas: int = 0
    de_mas: int = 0
    fallos: list[str] = field(default_factory=list)
    carreras_esperadas: list[str] = field(default_factory=list)
    carrera_obtenida: str | None = None
    turnos: int = 0
    chips_de_avance: int = 0
    completo: bool = False
    error: str | None = None
    tiempos_ms: list[float] = field(default_factory=list)

    @property
    def top1(self) -> bool:
        return self.carrera_obtenida in self.carreras_esperadas


class ContadorExtractor:
    """Envuelve el extractor y cuenta sus llamadas y respaldos."""

    def __init__(self, interno: Extractor) -> None:
        self.interno = interno
        self.llamadas = 0
        self.respaldos = 0

    async def extraer(
        self, fase: str, texto: str, pendiente: Mapping[str, Any] | None
    ) -> ResultadoExtraccion:
        resultado = await self.interno.extraer(fase, texto, pendiente)
        self.llamadas += 1
        self.respaldos += resultado.ia_estado == IaEstado.RESPALDO
        return resultado


class ContadorRedactor:
    """Envuelve el redactor y cuenta sus llamadas y respaldos."""

    def __init__(self, interno: Redactor) -> None:
        self.interno = interno
        self.llamadas = 0
        self.respaldos = 0

    async def redactar(
        self, accion: str, plantilla: str, datos: Mapping[str, Any]
    ) -> ResultadoRedaccion:
        resultado = await self.interno.redactar(accion, plantilla, datos)
        self.llamadas += 1
        self.respaldos += resultado.ia_estado == IaEstado.RESPALDO
        return resultado


class Motivos(logging.Handler):
    """Cuenta los motivos de respaldo que la aplicación escribe en sus logs."""

    def __init__(self) -> None:
        super().__init__()
        self.conteo: Counter[str] = Counter()

    def emit(self, record: logging.LogRecord) -> None:
        coincidencia = MOTIVO.match(record.getMessage())
        if coincidencia and coincidencia[2] != "ninguno":
            origen = "guardia" if coincidencia[1] == "redactor_guardia" else coincidencia[1]
            self.conteo[f"{origen}:{coincidencia[2]}"] += 1


@dataclass
class Informe:
    modo: str
    fecha: str
    perfiles: list[ResultadoPerfil]
    respaldo: dict[str, dict[str, int]]
    motivos: dict[str, int]


def cargar_perfiles(ruta: Path = RUTA_PERFILES) -> list[dict[str, Any]]:
    """Los perfiles ficticios."""
    return json.loads(ruta.read_text(encoding="utf-8"))["perfiles"]


def creencias_completas(esperadas: Mapping[str, Any]) -> dict[str, Any]:
    """Áreas no listadas = 0 y habilidades no listadas = desconocido."""
    return {
        "intereses": {a: esperadas["intereses"].get(a, 0) for a in atomos.AREAS},
        "habilidades": {
            h: esperadas["habilidades"].get(h, NIVEL_DESCONOCIDO) for h in atomos.HABILIDADES
        },
        "metas": list(esperadas["metas"]),
        "formacion": esperadas["formacion"],
        "movilidad": esperadas["movilidad"],
    }


async def carreras_esperadas(esperadas: Mapping[str, Any]) -> list[str]:
    """Carreras en cabeza (con sus empates, CONTRATO §6) según Prolog."""
    crudo = await PrologRunner().evaluar(creencias_completas(esperadas))
    nucleo = presentar(crudo)["nucleo"]
    cabeza = nucleo[:1]
    for item in nucleo[1:]:
        if round(cabeza[-1]["base"] - item["base"], 4) > UMBRAL_EMPATE:
            break
        cabeza.append(item)
    return [item["carrera"] for item in cabeza]


def _dimensiones(creencias: Mapping[str, Any]) -> dict[str, Any]:
    """Cada dato afirmado como `dimension.atomo`; 0 por defecto y `desconocido` no cuentan."""
    planas: dict[str, Any] = {}
    for grupo in ("intereses", "habilidades"):
        for atomo, nivel in (creencias.get(grupo) or {}).items():
            planas[f"{grupo}.{atomo}"] = nivel
    for meta in creencias.get("metas") or []:
        planas[f"metas.{meta}"] = True
    for clave in ("formacion", "movilidad"):
        if creencias.get(clave):
            planas[clave] = creencias[clave]
    return planas


def comparar_creencias(
    esperadas: Mapping[str, Any], obtenidas: Mapping[str, Any]
) -> tuple[int, int, int, list[str]]:
    """(correctas, esperadas, de más, dimensiones falladas)."""
    esperado = _dimensiones(esperadas)
    obtenido = _dimensiones(obtenidas)
    fallos = [clave for clave, valor in esperado.items() if obtenido.get(clave) != valor]
    de_mas = sum(
        clave not in esperado and valor not in (0, NIVEL_DESCONOCIDO)
        for clave, valor in obtenido.items()
    )
    return len(esperado) - len(fallos), len(esperado), de_mas, fallos


def _siguiente_peticion(
    respuesta: Mapping[str, Any], cola: dict[str, list[str]], resultado: ResultadoPerfil
) -> dict[str, str]:
    """El próximo mensaje de la fase; si no quedan, un chip para avanzar."""
    fase = respuesta["progreso"]["fase"]
    fase = "INTERESES" if fase == "BIENVENIDA" else fase
    if cola.get(fase):
        return {"texto": cola[fase].pop(0)}
    ofrecidos = {chip["id"] for chip in respuesta["chips"]}
    for chip in CHIPS_DE_AVANCE:
        if chip in ofrecidos:
            resultado.chips_de_avance += 1
            return {"chip": chip}
    raise RuntimeError(f"sin mensaje ni chip para avanzar en {fase}")


async def recorrer(
    cliente: httpx.AsyncClient, perfil: Mapping[str, Any], pausa_s: float
) -> ResultadoPerfil:
    """Una conversación completa de un perfil."""
    esperadas = perfil["creencias_esperadas"]
    resultado = ResultadoPerfil(id=perfil["id"])
    resultado.carreras_esperadas = await carreras_esperadas(esperadas)
    cola = {fase: list(textos) for fase, textos in perfil["mensajes"].items()}
    sesion = (await cliente.post("/sesion")).raise_for_status().json()
    session_id = sesion["session_id"]
    respuesta = sesion
    try:
        while respuesta.get("accion") != ACCION_RESULTADOS:
            if resultado.turnos >= MAX_TURNOS:
                raise RuntimeError("se alcanzó el máximo de turnos")
            peticion = _siguiente_peticion(respuesta, cola, resultado)
            await asyncio.sleep(pausa_s)
            inicio = time.perf_counter()
            envio = await cliente.post("/mensaje", json={"session_id": session_id, **peticion})
            resultado.tiempos_ms.append((time.perf_counter() - inicio) * 1000)
            respuesta = envio.raise_for_status().json()
            resultado.turnos += 1
        nucleo = (respuesta.get("resultados") or {}).get("nucleo") or []
        resultado.completo = "resultados" in respuesta
        resultado.carrera_obtenida = nucleo[0]["carrera"] if nucleo else None
    except (RuntimeError, httpx.HTTPStatusError) as error:
        resultado.error = type(error).__name__
    estado = (await cliente.get(f"/sesion/{session_id}")).raise_for_status().json()
    (
        resultado.correctas,
        resultado.esperadas,
        resultado.de_mas,
        resultado.fallos,
    ) = comparar_creencias(esperadas, estado["creencias"])
    return resultado


async def evaluar(settings: Settings, pausa_s: float) -> Informe:
    """Los 6 perfiles contra la app en proceso, con una base SQLite temporal."""
    servicios = crear_servicios_ia(settings)
    extractor = ContadorExtractor(servicios.extractor)
    redactor = ContadorRedactor(servicios.redactor)
    deps = Dependencias(evaluador=PrologRunner(), extractor=extractor, redactor=redactor)
    motivos = Motivos()
    raiz = logging.getLogger()
    manejadores, nivel = raiz.handlers, raiz.level
    raiz.handlers = [motivos]  # sin eco en consola
    try:
        with tempfile.TemporaryDirectory() as carpeta:
            config = settings.model_copy(
                update={"ruta_sesiones": Path(carpeta) / "evaluacion.sqlite"}
            )
            app = crear_app(config, deps)
            async with app.router.lifespan_context(app):
                transporte = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transporte, base_url="http://test"
                ) as cliente:
                    perfiles = [
                        await recorrer(cliente, perfil, pausa_s) for perfil in cargar_perfiles()
                    ]
    finally:
        raiz.handlers = manejadores
        raiz.setLevel(nivel)
    respaldo = {
        nombre: {"llamadas": c.llamadas, "respaldo": c.respaldos}
        for nombre, c in (("extractor", extractor), ("redactor", redactor))
    }
    return Informe(
        settings.gemini_mode.value,
        date.today().isoformat(),
        perfiles,
        respaldo,
        dict(motivos.conteo),
    )


def _porcentaje(parte: int, total: int) -> str:
    return f"{100 * parte / total:.0f}%" if total else "n/a"


def texto_informe(informe: Informe) -> str:
    """Tablas en Markdown."""
    lineas = [
        f"modo={informe.modo} fecha={informe.fecha}",
        "",
        "| Perfil | Creencias correctas | De más | Top 1 esperado | Obtenido | Top 1 "
        "| Turnos | Chips de avance | Completó |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for p in informe.perfiles:
        lineas.append(
            f"| {p.id} | {p.correctas}/{p.esperadas} | {p.de_mas} "
            f"| {' = '.join(p.carreras_esperadas)} | {p.carrera_obtenida or '—'} "
            f"| {'sí' if p.top1 else 'no'} | {p.turnos} | {p.chips_de_avance} "
            f"| {'sí' if p.completo else 'no'} |"
        )
    correctas = sum(p.correctas for p in informe.perfiles)
    esperadas = sum(p.esperadas for p in informe.perfiles)
    aciertos = sum(p.top1 for p in informe.perfiles)
    lineas += [
        "",
        f"Precisión de extracción: {correctas}/{esperadas} ({_porcentaje(correctas, esperadas)})",
        f"Top 1 acertado: {aciertos}/{len(informe.perfiles)}",
        f"Turnos totales: {sum(p.turnos for p in informe.perfiles)}",
    ]
    for p in informe.perfiles:
        if p.fallos or p.error:
            detalle = ", ".join(p.fallos) or "ninguna"
            lineas.append(f"- {p.id}: falladas: {detalle}; error: {p.error or 'ninguno'}")
    lineas.append("")
    for nombre, datos in informe.respaldo.items():
        tasa = (
            "n/a (off: es el único camino)"
            if informe.modo == ModoGemini.OFF.value
            else f"{datos['respaldo']}/{datos['llamadas']} "
            f"({_porcentaje(datos['respaldo'], datos['llamadas'])})"
        )
        lineas.append(f"Respaldo del {nombre}: {tasa}; llamadas: {datos['llamadas']}")
    motivos = ", ".join(f"{m}={n}" for m, n in sorted(informe.motivos.items()))
    lineas.append(f"Motivos de respaldo: {motivos or 'ninguno'}")
    tiempos = [t for p in informe.perfiles for t in p.tiempos_ms]
    if tiempos:
        lineas += ["", tabla("Turno", {"/mensaje": tiempos})]
        lineas.append(f"p50={percentil(tiempos, 50):.1f} ms p95={percentil(tiempos, 95):.1f} ms")
    return "\n".join(lineas)


def crear_settings(modo: ModoGemini) -> Settings:
    """Configuración de la evaluación; live exige clave y modelo."""
    base = cargar_settings()
    if modo is ModoGemini.LIVE and (base.gemini_api_key is None or not base.gemini_model):
        raise SystemExit("Faltan GEMINI_API_KEY o GEMINI_MODEL en .env para el modo live.")
    return base.model_copy(
        update={
            "gemini_mode": modo,
            "limite_mensajes_min": SIN_LIMITE,
            "limite_sesiones_min": SIN_LIMITE,
            "log_level": "INFO",
        }
    )


def main(argumentos: list[str] | None = None) -> int:
    """Corre los perfiles; código 0 si todos completan el flujo."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--modo", choices=MODOS, default=ModoGemini.OFF.value)
    parser.add_argument("--json", type=Path, help="guardar el informe en esta ruta")
    parser.add_argument("--pausa", type=float, help="segundos entre turnos")
    opciones = parser.parse_args(argumentos)
    modo = ModoGemini(opciones.modo)
    pausa = opciones.pausa
    if pausa is None:
        pausa = PAUSA_LIVE_S if modo is ModoGemini.LIVE else 0.0
    informe = asyncio.run(evaluar(crear_settings(modo), pausa))
    print(texto_informe(informe))
    if opciones.json:
        datos = json.dumps(asdict(informe), ensure_ascii=False, indent=2) + "\n"
        opciones.json.write_text(datos, encoding="utf-8", newline="\n")
    return 0 if all(p.completo for p in informe.perfiles) else 1


if __name__ == "__main__":
    sys.exit(main())
