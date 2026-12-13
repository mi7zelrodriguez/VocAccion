"""Ejecuta `swipl` con el comando D34 y parsea la salida D33 (CONTRATO §4).

Cada evaluación es un proceso aparte con un archivo temporal propio (uuid del servidor),
borrado en `finally`. Sin shell. Esta comprobación de forma no reemplaza a la lista blanca
de `validator.py` (T04): solo impide que un dato rompa la sintaxis del archivo de hechos.
"""

import asyncio
import logging
import re
import subprocess
import tempfile
import time
import uuid
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from backend.app.errores import ErrorProlog, ErrorValidacion
from backend.app.puertos import ResultadoEvaluacion
from backend.app.settings import (
    DIR_PROLOG,
    ESTUDIANTE,
    MODULOS_PROLOG,
    NIVEL_DESCONOCIDO,
    NIVEL_MAXIMO,
    NIVEL_MINIMO,
    OBJETIVO_EVALUACION,
    OPCIONES_SWIPL,
    PATRON_ATOMO,
    PREFIJO_TEMPORAL,
    SWIPL_EJECUTABLE,
    TIMEOUT_PROLOG_S,
)

logger = logging.getLogger(__name__)

CODIFICACION = "utf-8"
SEPARADOR = "|"
SIN_PESO = "-"
_ATOMO = re.compile(PATRON_ATOMO)


# --- Hechos de sesión ---


def _atomo(valor: Any) -> str:
    """Devuelve el valor si es un átomo seguro; si no, ErrorValidacion."""
    if not isinstance(valor, str) or not _ATOMO.fullmatch(valor):
        raise ErrorValidacion("átomo con forma inválida")
    return valor


def _nivel(valor: Any, admite_desconocido: bool) -> str:
    """Devuelve el nivel como texto Prolog: entero 0..4 o, si se admite, `desconocido`."""
    if admite_desconocido and valor == NIVEL_DESCONOCIDO:
        return NIVEL_DESCONOCIDO
    es_entero = isinstance(valor, int) and not isinstance(valor, bool)
    if not es_entero or not NIVEL_MINIMO <= valor <= NIVEL_MAXIMO:
        raise ErrorValidacion("nivel fuera de rango")
    return str(valor)


def _pares(creencias: dict[str, Any], clave: str) -> dict[str, Any]:
    valor = creencias.get(clave) or {}
    if not isinstance(valor, dict):
        raise ErrorValidacion(f"{clave} debe ser un diccionario")
    return valor


def hechos_desde_creencias(creencias: dict[str, Any]) -> str:
    """Convierte las creencias en hechos de sesión (CONTRATO §2), validando su forma."""
    hechos = [":- encoding(utf8)."]
    for area, nivel in _pares(creencias, "intereses").items():
        hechos.append(f"interes({ESTUDIANTE}, {_atomo(area)}, {_nivel(nivel, False)}).")
    for habilidad, nivel in _pares(creencias, "habilidades").items():
        hechos.append(f"habilidad({ESTUDIANTE}, {_atomo(habilidad)}, {_nivel(nivel, True)}).")
    metas = creencias.get("metas") or []
    if not isinstance(metas, list):
        raise ErrorValidacion("metas debe ser una lista")
    hechos += [f"meta({ESTUDIANTE}, {_atomo(meta)})." for meta in metas]
    for clave, predicado in (("formacion", "prefiere_formacion"), ("movilidad", "movilidad")):
        if creencias.get(clave) is not None:
            hechos.append(f"{predicado}({ESTUDIANTE}, {_atomo(creencias[clave])}).")
    return "\n".join(hechos) + "\n"


# --- Parseo D33 ---


def _fila_carrera(campos: list[str]) -> dict[str, Any]:
    return {"carrera": campos[1], "nombre": campos[2]}


def _fila_vocacional(campos: list[str]) -> dict[str, Any]:
    return {
        "carrera": campos[1],
        "interes": float(campos[2]),
        "habilidad": float(campos[3]),
        "base": float(campos[4]),
        "ni": int(campos[5]),
        "nh": int(campos[6]),
    }


def _fila_traza(campos: list[str]) -> dict[str, Any]:
    return {
        "carrera": campos[1],
        "tipo": campos[2],
        "atomo": campos[3],
        "valor": int(campos[4]),
        "peso": None if campos[5] == SIN_PESO else float(campos[5]),
    }


def _fila_contexto(campos: list[str]) -> dict[str, Any]:
    return {"carrera": campos[1], "dimension": campos[2], "valor": campos[3], "estado": campos[4]}


def _fila_fuente(campos: list[str]) -> dict[str, Any]:
    claves = ("carrera", "id", "titulo", "url", "fecha")
    return dict(zip(claves, campos[1:], strict=True))


# Tipo de línea → (clave del resultado, número de campos, conversor).
_FORMATO: dict[str, tuple[str, int, Callable[[list[str]], dict[str, Any]]]] = {
    "CARRERA": ("carreras", 3, _fila_carrera),
    "VOCACIONAL": ("vocacional", 7, _fila_vocacional),
    "TRAZA": ("trazas", 6, _fila_traza),
    "CONTEXTO": ("contexto", 5, _fila_contexto),
    "FUENTE": ("fuentes", 6, _fila_fuente),
}


def parsear_salida(texto: str) -> ResultadoEvaluacion:
    """Parsea la salida D33; una línea fuera de formato es ErrorProlog."""
    resultado: ResultadoEvaluacion = {
        "carreras": [],
        "vocacional": [],
        "trazas": [],
        "contexto": [],
        "fuentes": [],
    }
    for linea in texto.splitlines():
        campos = linea.split(SEPARADOR)
        formato = _FORMATO.get(campos[0])
        if formato is None or len(campos) != formato[1]:
            raise ErrorProlog("línea fuera del formato D33")
        clave, _, conversor = formato
        try:
            resultado[clave].append(conversor(campos))  # type: ignore[literal-required]
        except ValueError as error:
            raise ErrorProlog("valor numérico inválido en la salida") from error
    return resultado


# --- Ejecución ---


class PrologRunner:
    """Implementa EvaluadorProlog con un proceso `swipl` por evaluación."""

    def __init__(
        self,
        modulos: Sequence[Path] | None = None,
        timeout_s: float = TIMEOUT_PROLOG_S,
        ejecutable: str = SWIPL_EJECUTABLE,
        dir_temporal: Path | None = None,
    ) -> None:
        self._modulos = [
            ruta.resolve() for ruta in (modulos or [DIR_PROLOG / n for n in MODULOS_PROLOG])
        ]
        self._timeout_s = timeout_s
        self._ejecutable = ejecutable
        self._dir_temporal = dir_temporal

    def _argumentos(self, archivo_hechos: Path) -> list[str]:
        argumentos = [self._ejecutable, *OPCIONES_SWIPL]
        for ruta in [*self._modulos, archivo_hechos]:
            argumentos += ["-s", str(ruta)]
        return [*argumentos, "-g", OBJETIVO_EVALUACION, "-t", "halt"]

    def _ejecutar(self, archivo_hechos: Path) -> subprocess.CompletedProcess[bytes]:
        try:
            # Lista de argumentos y sin shell; run mata y recoge el proceso si vence el tiempo.
            return subprocess.run(
                self._argumentos(archivo_hechos),
                capture_output=True,
                timeout=self._timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise ErrorProlog("swipl excedió el tiempo máximo") from error
        except OSError as error:
            raise ErrorProlog("no se pudo ejecutar swipl") from error

    async def evaluar(self, creencias: dict[str, Any]) -> ResultadoEvaluacion:
        """Evalúa las creencias; con cualquier fallo lanza ErrorProlog y descarta la salida."""
        hechos = hechos_desde_creencias(creencias)
        directorio = self._dir_temporal or Path(tempfile.gettempdir())
        archivo = directorio / f"{PREFIJO_TEMPORAL}{uuid.uuid4().hex}.pl"
        try:
            try:
                with archivo.open("x", encoding=CODIFICACION) as destino:
                    destino.write(hechos)
            except OSError as error:
                raise ErrorProlog("no se pudo escribir el archivo de hechos") from error
            inicio = time.perf_counter()
            resultado = "fallo"
            try:
                proceso = await asyncio.to_thread(self._ejecutar, archivo.resolve())
                resultado = "ok" if proceso.returncode == 0 and not proceso.stderr else "fallo"
            finally:
                logger.info(
                    "prolog_llamada ms=%.1f resultado=%s",
                    (time.perf_counter() - inicio) * 1000,
                    resultado,
                )
        finally:
            archivo.unlink(missing_ok=True)
        if proceso.returncode != 0 or proceso.stderr:
            logger.warning(
                "swipl_fallo codigo=%s stderr_bytes=%s", proceso.returncode, len(proceso.stderr)
            )
            raise ErrorProlog("swipl terminó con error")
        try:
            texto = proceso.stdout.decode(CODIFICACION)
        except UnicodeDecodeError as error:
            raise ErrorProlog("salida de swipl no es UTF-8") from error
        return parsear_salida(texto)
