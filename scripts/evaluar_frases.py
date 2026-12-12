"""Evalúa el extractor con las 20 frases de backend/tests/frases_extractor.json (meta ≥ 16).

Uso (desde la raíz del repo, con GEMINI_API_KEY y GEMINI_MODEL en .env):
    python scripts/evaluar_frases.py                    # live: ~19 llamadas a Gemini
    python scripts/evaluar_frases.py --guardar-dorados  # además reescribe mock_gemini.json
    python scripts/evaluar_frases.py --modo off         # sin red: el extractor de respaldo

Imprime ✓/✗ por frase con la diferencia y el total N/20. Con --guardar-dorados, solo las
respuestas de Gemini correctas pasan a ser dorados del modo mock. Las frases son ficticias.
"""

import argparse
import asyncio
import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RAIZ_REPO = Path(__file__).resolve().parents[1]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from backend.app.errores import ErrorGemini  # noqa: E402
from backend.app.extractor_respaldo import ExtractorPalabrasClave  # noqa: E402
from backend.app.gemini_client import (  # noqa: E402
    ClienteGemini,
    ExtractorGemini,
    ExtractorMock,
    TransporteGenai,
)
from backend.app.puertos import Extractor  # noqa: E402
from backend.app.settings import (  # noqa: E402
    NIVEL_DESCONOCIDO,
    NIVEL_MENCION_POSITIVA,
    RUTA_FRASES_EXTRACTOR,
    RUTA_MOCK_GEMINI,
    IaEstado,
    cargar_settings,
)
from backend.app.validator import validar_combinada  # noqa: E402

META_FRASES = 16
MODOS = ("live", "mock", "off")


@dataclass
class Evaluacion:
    """Resultado de una frase."""

    frase: dict[str, Any]
    ia_estado: str
    diferencias: list[str] = field(default_factory=list)
    crudo: dict[str, Any] | None = None  # salida de Gemini (solo en live, para dorados)

    @property
    def correcta(self) -> bool:
        return not self.diferencias


def cargar_frases(ruta: Path = RUTA_FRASES_EXTRACTOR) -> list[dict[str, Any]]:
    """Las frases con su salida esperada."""
    return json.loads(ruta.read_text(encoding="utf-8"))["frases"]


def resumir(datos: Mapping[str, Any]) -> dict[str, Any]:
    """Vista comparable de una extracción validada (nivel ausente = mención positiva)."""

    def nivel(item: Mapping[str, Any]) -> Any:
        if item.get("sin_experiencia"):
            return NIVEL_DESCONOCIDO
        return NIVEL_MENCION_POSITIVA if item.get("nivel") is None else item["nivel"]

    return {
        "intereses": {i["area"]: nivel(i) for i in datos["intereses"]},
        "habilidades": {h["habilidad"]: nivel(h) for h in datos["habilidades"]},
        "metas": sorted(datos["contexto"]["metas"]),
        "formacion": datos["contexto"]["formacion"],
        "movilidad": datos["contexto"]["movilidad"],
        "omitido": datos["omitido_explicitamente"],
    }


def _comparar_niveles(nombre: str, esperado: Mapping[str, Any], obtenido: Mapping[str, Any]):
    diferencias = []
    if set(esperado) != set(obtenido):
        diferencias.append(f"{nombre}: esperado {sorted(esperado)}, obtenido {sorted(obtenido)}")
        return diferencias
    for atomo, rango in esperado.items():
        valor = obtenido[atomo]
        bien = valor == rango if isinstance(rango, str) else rango[0] <= valor <= rango[1]
        if not bien:
            diferencias.append(f"{nombre}.{atomo}: esperado {rango}, obtenido {valor}")
    return diferencias


def comparar(esperado: Mapping[str, Any], datos: Mapping[str, Any]) -> list[str]:
    """Diferencias entre lo esperado y la extracción (vacía = correcta)."""
    obtenido = resumir(validar_combinada(datos))
    diferencias = _comparar_niveles("intereses", esperado["intereses"], obtenido["intereses"])
    diferencias += _comparar_niveles(
        "habilidades", esperado["habilidades"], obtenido["habilidades"]
    )
    for clave in ("formacion", "movilidad", "omitido"):
        if esperado[clave] != obtenido[clave]:
            diferencias.append(f"{clave}: esperado {esperado[clave]}, obtenido {obtenido[clave]}")
    if sorted(esperado["metas"]) != obtenido["metas"]:
        diferencias.append(
            f"metas: esperado {sorted(esperado['metas'])}, obtenido {obtenido['metas']}"
        )
    return diferencias


async def evaluar(extractor: Extractor, frases: list[dict[str, Any]]) -> list[Evaluacion]:
    """Pasa cada frase por el extractor (en live, guarda la salida cruda de Gemini)."""
    evaluaciones = []
    for frase in frases:
        crudo = None
        if isinstance(extractor, ExtractorGemini):
            try:
                crudo = await extractor.extraer_crudo(
                    frase["fase"], frase["texto"], frase["pendiente"]
                )
                datos, ia_estado = crudo, IaEstado.LIVE.value
            except ErrorGemini:
                resultado = await ExtractorPalabrasClave().extraer(frase["fase"], frase["texto"])
                datos, ia_estado = resultado.datos, IaEstado.RESPALDO.value
        else:
            resultado = await extractor.extraer(frase["fase"], frase["texto"], frase["pendiente"])
            datos, ia_estado = resultado.datos, resultado.ia_estado.value
        evaluaciones.append(Evaluacion(frase, ia_estado, comparar(frase["esperado"], datos), crudo))
    return evaluaciones


def informe(evaluaciones: list[Evaluacion]) -> str:
    """Una línea por frase y el total."""
    lineas = []
    for item in evaluaciones:
        frase = item.frase
        marca = "✓" if item.correcta else "✗"
        lineas.append(
            f"{marca} {frase['id']:02d} [{frase['categoria']}] {frase['fase']} ({item.ia_estado}) "
            f"«{frase['texto']}»"
        )
        lineas += [f"    - {diferencia}" for diferencia in item.diferencias]
    correctas = sum(item.correcta for item in evaluaciones)
    estado = "META CUMPLIDA" if correctas >= META_FRASES else f"meta: {META_FRASES}"
    lineas.append(f"Resultado: {correctas}/{len(evaluaciones)} ({estado})")
    return "\n".join(lineas)


def guardar_dorados(evaluaciones: list[Evaluacion], ruta: Path = RUTA_MOCK_GEMINI) -> int:
    """Escribe como dorados las respuestas de Gemini correctas; devuelve cuántas."""
    dorados = {
        item.frase["texto"]: item.crudo
        for item in evaluaciones
        if item.correcta and item.crudo is not None and item.frase["texto"].strip()
    }
    contenido = {
        "_nota": "Dorados del modo mock por texto (se normaliza al cargar). Generados con "
        "'python scripts/evaluar_frases.py --guardar-dorados' en live: solo respuestas correctas.",
        "fuente": "live",
        "dorados": dorados,
    }
    texto = json.dumps(contenido, ensure_ascii=False, indent=2) + "\n"
    ruta.write_text(texto, encoding="utf-8", newline="\n")
    return len(dorados)


def crear_extractor(modo: str) -> Extractor:
    """Extractor del modo pedido; live exige clave y modelo."""
    if modo == "off":
        return ExtractorPalabrasClave()
    if modo == "mock":
        return ExtractorMock()
    settings = cargar_settings()
    if settings.gemini_api_key is None or not settings.gemini_model:
        raise SystemExit("Faltan GEMINI_API_KEY o GEMINI_MODEL en .env para el modo live.")
    transporte = TransporteGenai(settings.gemini_api_key.get_secret_value())
    cliente = ClienteGemini(transporte, settings.gemini_model, settings.gemini_model_fallback)
    return ExtractorGemini(cliente)


def main(argumentos: list[str] | None = None) -> int:
    """Corre el set y muestra N/20; código 0 si se cumple la meta."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--modo", choices=MODOS, default="live")
    parser.add_argument("--guardar-dorados", action="store_true")
    opciones = parser.parse_args(argumentos)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    evaluaciones = asyncio.run(evaluar(crear_extractor(opciones.modo), cargar_frases()))
    print(informe(evaluaciones))
    if opciones.guardar_dorados:
        if opciones.modo != "live":
            raise SystemExit("--guardar-dorados solo tiene sentido en live.")
        print(f"Dorados guardados: {guardar_dorados(evaluaciones)} en {RUTA_MOCK_GEMINI.name}")
    return 0 if sum(item.correcta for item in evaluaciones) >= META_FRASES else 1


if __name__ == "__main__":
    sys.exit(main())
