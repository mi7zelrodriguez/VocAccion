"""Verifica el entorno de VocAcción: Python, swipl, git, clave y modelos de Gemini.

Uso: python scripts/verificar_entorno.py [--sin-red] [--listar-modelos]
Sale con 0 si no hay ninguna FALLA y con 1 si hay alguna.
"""

from __future__ import annotations

import sys

# Se comprueba antes de importar nada que exija Python moderno. Es la única
# constante fuera de settings.py: settings.py necesita Python >= 3.11 para cargarse.
PYTHON_MINIMO = (3, 11)

if sys.version_info < PYTHON_MINIMO:
    actual = f"{sys.version_info[0]}.{sys.version_info[1]}"
    minimo = f"{PYTHON_MINIMO[0]}.{PYTHON_MINIMO[1]}"
    sys.stdout.write(f"FALLA  Python {actual} detectado; VocAcción necesita Python >= {minimo}.\n")
    sys.exit(1)

import argparse
import re
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parent.parent
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from pydantic import ValidationError

from backend.app.settings import (
    TIMEOUT_COMANDO_S,
    TIMEOUT_LISTAR_MODELOS_S,
    ModoGemini,
    Settings,
    cargar_settings,
)

CARACTERES_VISIBLES_CLAVE = 4
LONGITUD_MINIMA_PARA_MOSTRAR = 12
PREFIJO_MODELO = "models/"
MILISEGUNDOS_POR_SEGUNDO = 1000


class Estado(StrEnum):
    """Resultado de una comprobación."""

    OK = "OK"
    AVISO = "AVISO"
    FALLA = "FALLA"


@dataclass(frozen=True)
class Resultado:
    """Una fila de la tabla de verificación."""

    componente: str
    estado: Estado
    detalle: str


# --- Funciones puras -------------------------------------------------------


def verificar_python(version: tuple[int, ...]) -> Resultado:
    """Comprueba que la versión de Python sea al menos PYTHON_MINIMO."""
    texto = ".".join(str(parte) for parte in version[:3])
    if tuple(version[:2]) >= PYTHON_MINIMO:
        return Resultado("Python", Estado.OK, texto)
    minimo = ".".join(str(parte) for parte in PYTHON_MINIMO)
    return Resultado("Python", Estado.FALLA, f"{texto}; se necesita >= {minimo}")


def parsear_version(texto: str) -> tuple[int, ...] | None:
    """Extrae la primera versión X.Y.Z de una salida tipo 'git version 2.43.0'."""
    coincidencia = re.search(r"(\d+)\.(\d+)\.(\d+)", texto)
    if coincidencia is None:
        return None
    return tuple(int(parte) for parte in coincidencia.groups())


def enmascarar_clave(clave: str) -> str:
    """Oculta la clave y deja visibles solo sus últimos caracteres."""
    if len(clave) < LONGITUD_MINIMA_PARA_MOSTRAR:
        return "****"
    return "****" + clave[-CARACTERES_VISIBLES_CLAVE:]


def evaluar_clave(hay_clave: bool, modo: ModoGemini, clave_enmascarada: str) -> Resultado:
    """FALLA si falta la clave en modo live; AVISO si falta en off o mock."""
    if hay_clave:
        return Resultado("GEMINI_API_KEY", Estado.OK, f"presente ({clave_enmascarada})")
    if modo is ModoGemini.LIVE:
        return Resultado("GEMINI_API_KEY", Estado.FALLA, "ausente y GEMINI_MODE=live")
    return Resultado("GEMINI_API_KEY", Estado.AVISO, f"ausente (GEMINI_MODE={modo})")


def normalizar_nombre_modelo(nombre: str) -> str:
    """Quita el prefijo 'models/' que devuelve la API."""
    return nombre.removeprefix(PREFIJO_MODELO)


def estado_por_modo(modo: ModoGemini) -> Estado:
    """Un problema de Gemini es FALLA en live y AVISO en off o mock."""
    return Estado.FALLA if modo is ModoGemini.LIVE else Estado.AVISO


def evaluar_modelos(
    disponibles: Iterable[str], modelo: str, respaldo: str, modo: ModoGemini
) -> list[Resultado]:
    """Comprueba que GEMINI_MODEL y GEMINI_MODEL_FALLBACK existan entre los disponibles."""
    nombres = {normalizar_nombre_modelo(nombre) for nombre in disponibles}
    resultados = []
    for variable, valor in (("GEMINI_MODEL", modelo), ("GEMINI_MODEL_FALLBACK", respaldo)):
        buscado = normalizar_nombre_modelo(valor)
        if not buscado:
            resultados.append(Resultado(variable, estado_por_modo(modo), "sin configurar"))
        elif buscado in nombres:
            resultados.append(Resultado(variable, Estado.OK, f"{buscado} disponible"))
        else:
            resultados.append(Resultado(variable, estado_por_modo(modo), f"{buscado} no existe"))
    return resultados


def evaluar_error_red(mensaje: str, modo: ModoGemini) -> Resultado:
    """Convierte un error de red o de API en una fila legible, sin traza."""
    return Resultado("Modelos Gemini", estado_por_modo(modo), f"no se pudo listar: {mensaje}")


def evaluar_trazado(activo: bool) -> Resultado:
    """AVISO si hay trazado externo activo: enviaría las conversaciones a un tercero."""
    if activo:
        detalle = "ACTIVO: envía conversaciones a un tercero"
        return Resultado("Trazado externo", Estado.AVISO, detalle)
    return Resultado("Trazado externo", Estado.OK, "apagado")


def codigo_salida(resultados: Iterable[Resultado]) -> int:
    """Devuelve 1 si hay alguna FALLA y 0 en otro caso."""
    return 1 if any(resultado.estado is Estado.FALLA for resultado in resultados) else 0


def formatear_tabla(resultados: list[Resultado]) -> str:
    """Da formato de tabla de texto a los resultados."""
    ancho_componente = max([len("Componente")] + [len(r.componente) for r in resultados])
    ancho_estado = max([len("Estado")] + [len(estado.value) for estado in Estado])
    lineas = [f"{'Componente':<{ancho_componente}}  {'Estado':<{ancho_estado}}  Detalle"]
    lineas.append("-" * (ancho_componente + ancho_estado + 4 + len("Detalle")))
    for r in resultados:
        lineas.append(
            f"{r.componente:<{ancho_componente}}  {r.estado:<{ancho_estado}}  {r.detalle}"
        )
    return "\n".join(lineas)


# --- Entrada y salida ------------------------------------------------------


def ejecutar_comando(argumentos: list[str], timeout_s: float) -> str | None:
    """Ejecuta un comando sin shell y devuelve su salida, o None si no se pudo."""
    try:
        completado = subprocess.run(
            argumentos, capture_output=True, text=True, timeout=timeout_s, check=False
        )
    except (FileNotFoundError, PermissionError, subprocess.TimeoutExpired):
        return None
    if completado.returncode != 0:
        return None
    return (completado.stdout or completado.stderr).strip()


def verificar_programa(nombre: str, argumentos: list[str]) -> Resultado:
    """Comprueba que un programa externo responda a su opción de versión."""
    salida = ejecutar_comando(argumentos, TIMEOUT_COMANDO_S)
    if salida is None:
        return Resultado(nombre, Estado.FALLA, "no encontrado en el PATH o no responde")
    version = parsear_version(salida)
    if version is None:
        return Resultado(nombre, Estado.AVISO, f"versión no reconocida: {salida[:60]}")
    return Resultado(nombre, Estado.OK, ".".join(str(parte) for parte in version))


def listar_modelos(clave: str, timeout_s: float) -> list[str]:
    """Lista los modelos disponibles con google-genai (hace una llamada de red)."""
    from google import genai
    from google.genai import types

    cliente = genai.Client(
        api_key=clave,
        http_options=types.HttpOptions(timeout=int(timeout_s * MILISEGUNDOS_POR_SEGUNDO)),
    )
    return sorted(normalizar_nombre_modelo(modelo.name or "") for modelo in cliente.models.list())


def intentar_listar_modelos(clave: str, modo: ModoGemini) -> tuple[list[str] | None, Resultado]:
    """Lista modelos y convierte cualquier error en una fila de la tabla."""
    try:
        modelos = listar_modelos(clave, TIMEOUT_LISTAR_MODELOS_S)
    except Exception as error:  # cualquier fallo de red o API se informa, no se lanza
        codigo_http = getattr(error, "code", None)
        sufijo = f" (HTTP {codigo_http})" if isinstance(codigo_http, int) else ""
        return None, evaluar_error_red(f"{type(error).__name__}{sufijo}", modo)
    return modelos, Resultado("Modelos Gemini", Estado.OK, f"{len(modelos)} disponibles")


def verificar_gemini(settings: Settings, sin_red: bool) -> tuple[list[Resultado], list[str]]:
    """Comprueba la clave y, si hay red, los modelos configurados."""
    clave = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    modo = settings.gemini_mode
    resultados = [Resultado("GEMINI_MODE", Estado.OK, str(modo))]
    resultados.append(evaluar_clave(bool(clave), modo, enmascarar_clave(clave)))
    if not clave:
        return resultados, []
    if sin_red:
        resultados.append(Resultado("Modelos Gemini", Estado.AVISO, "omitido (--sin-red)"))
        return resultados, []
    modelos, fila = intentar_listar_modelos(clave, modo)
    resultados.append(fila)
    if modelos is None:
        return resultados, []
    resultados.extend(
        evaluar_modelos(modelos, settings.gemini_model, settings.gemini_model_fallback, modo)
    )
    return resultados, modelos


def describir_error_validacion(errores: list[dict]) -> str:
    """Resume los errores de validación como 'VARIABLE: motivo', sin traza ni valores."""
    partes = []
    for error in errores:
        variable = ".".join(str(parte) for parte in error.get("loc", ())).upper()
        partes.append(f"{variable or 'configuración'}: {error.get('msg', 'valor no válido')}")
    return "; ".join(partes)


def cargar_configuracion() -> tuple[Settings | None, Resultado]:
    """Carga settings y convierte un error de validación en una fila FALLA."""
    try:
        settings = cargar_settings()
    except ValidationError as error:
        detalle = describir_error_validacion(error.errors(include_input=False))
        return None, Resultado("Configuración (.env)", Estado.FALLA, detalle)
    except Exception as error:  # se informa al usuario sin traza
        return None, Resultado("Configuración (.env)", Estado.FALLA, type(error).__name__)
    return settings, Resultado("Configuración (.env)", Estado.OK, "cargada")


def crear_parser() -> argparse.ArgumentParser:
    """Define las opciones de línea de comandos."""
    parser = argparse.ArgumentParser(description="Verifica el entorno de VocAcción.")
    parser.add_argument("--sin-red", action="store_true", help="no consulta la API de Gemini")
    parser.add_argument(
        "--listar-modelos", action="store_true", help="imprime los modelos disponibles"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Ejecuta todas las comprobaciones, imprime la tabla y devuelve el código de salida."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    opciones = crear_parser().parse_args(argv)
    resultados = [verificar_python(tuple(sys.version_info[:3]))]
    resultados.append(verificar_programa("SWI-Prolog", ["swipl", "--version"]))
    resultados.append(verificar_programa("git", ["git", "--version"]))
    settings, fila_config = cargar_configuracion()
    resultados.append(fila_config)
    modelos: list[str] = []
    if settings is not None:
        resultados.append(evaluar_trazado(settings.trazado_externo))
        filas_gemini, modelos = verificar_gemini(settings, opciones.sin_red)
        resultados.extend(filas_gemini)
    print(formatear_tabla(resultados))
    if opciones.listar_modelos:
        print(
            "\nModelos disponibles:"
            if modelos
            else "\nSin lista de modelos (falta clave, red o --sin-red)."
        )
        for nombre in modelos:
            print(f"  {nombre}")
    return codigo_salida(resultados)


if __name__ == "__main__":
    sys.exit(main())
