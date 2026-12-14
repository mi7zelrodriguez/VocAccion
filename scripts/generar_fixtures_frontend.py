"""Genera las respuestas de la API que usan los tests del frontend (T12, D122).

Uso: python scripts/generar_fixtures_frontend.py

Recorre el perfil `sistemas` de backend/tests/perfiles_conversacion.json con la app en proceso
(`TestClient`, GEMINI_MODE=off, SQLite temporal) hasta los resultados y escribe en
tests/frontend/fixtures/ la primera respuesta de cada fase, /etiquetas, /sesion, el estado de
la sesión con creencias, una corrección puntual (T13) y un 404.
`backend/tests/test_fixtures_frontend.py` comprueba que su forma sigue siendo la de la API real:
si falla, vuelve a ejecutar este script.
"""

from __future__ import annotations

import json
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

RAIZ_REPO = Path(__file__).resolve().parents[1]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import crear_app  # noqa: E402
from backend.app.prolog_runner import PrologRunner  # noqa: E402
from backend.app.puertos import Dependencias  # noqa: E402
from backend.app.settings import ModoGemini, Settings  # noqa: E402
from scripts.evaluar_perfiles import (  # noqa: E402
    ACCION_RESULTADOS,
    CHIPS_DE_AVANCE,
    MAX_TURNOS,
    SIN_LIMITE,
    cargar_perfiles,
)

DIR_FIXTURES = RAIZ_REPO / "tests" / "frontend" / "fixtures"
PERFIL = "sistemas"
# Sustituye al uuid del servidor para que regenerar no cambie los archivos sin motivo.
SESSION_ID_FIJO = "sesion-de-prueba"
SESION_INEXISTENTE = "no-existe"
CORRECCION = {"intereses": {"arte_diseno": 4}}
NOMBRE_POR_FASE = {
    "INTERESES": "mensaje_intereses",
    "HABILIDADES": "mensaje_habilidades",
    "CONTEXTO": "mensaje_contexto",
}


def settings_fixtures(ruta_sesiones: Path) -> Settings:
    """Configuración aislada del .env: modo off, sin límite de tasa y SQLite temporal."""
    return Settings(
        _env_file=None,
        gemini_mode=ModoGemini.OFF,
        ruta_sesiones=ruta_sesiones,
        limite_mensajes_min=SIN_LIMITE,
        limite_sesiones_min=SIN_LIMITE,
    )


def _fijar_session_id(valor: Any, session_id: str) -> Any:
    """Copia de la respuesta con el `session_id` del servidor sustituido por el fijo."""
    if isinstance(valor, dict):
        return {clave: _fijar_session_id(v, session_id) for clave, v in valor.items()}
    if isinstance(valor, list):
        return [_fijar_session_id(v, session_id) for v in valor]
    return SESSION_ID_FIJO if valor == session_id else valor


def _siguiente(respuesta: Mapping[str, Any], cola: dict[str, list[str]]) -> dict[str, str]:
    """El próximo mensaje de la fase; si no quedan, un chip para avanzar."""
    fase = respuesta["progreso"]["fase"]
    fase = "INTERESES" if fase == "BIENVENIDA" else fase
    if cola.get(fase):
        return {"texto": cola[fase].pop(0)}
    ofrecidos = {chip["id"] for chip in respuesta["chips"]}
    chip = next((chip for chip in CHIPS_DE_AVANCE if chip in ofrecidos), None)
    if chip is None:
        raise RuntimeError(f"sin mensaje ni chip para avanzar en {fase}")
    return {"chip": chip}


def recorrer(cliente: TestClient) -> dict[str, Any]:
    """Una conversación completa: devuelve las respuestas por nombre de fixture."""
    perfil = next(p for p in cargar_perfiles() if p["id"] == PERFIL)
    cola = {fase: list(textos) for fase, textos in perfil["mensajes"].items()}
    respuestas: dict[str, Any] = {"etiquetas": cliente.get("/etiquetas").raise_for_status().json()}
    sesion = cliente.post("/sesion").raise_for_status().json()
    session_id = sesion["session_id"]
    respuestas["sesion"] = sesion
    respuesta = sesion
    for _ in range(MAX_TURNOS):
        cuerpo = {"session_id": session_id, **_siguiente(respuesta, cola)}
        respuesta = cliente.post("/mensaje", json=cuerpo).raise_for_status().json()
        if respuesta.get("accion") == ACCION_RESULTADOS and respuesta.get("resultados"):
            respuestas["mensaje_resultados"] = respuesta
            break
        nombre = NOMBRE_POR_FASE.get(respuesta["progreso"]["fase"])
        if nombre is not None:
            respuestas.setdefault(nombre, respuesta)
    else:
        raise RuntimeError("se alcanzó el máximo de turnos sin resultados")
    faltan = set(NOMBRE_POR_FASE.values()) - set(respuestas)
    if faltan:
        raise RuntimeError(f"el recorrido no pasó por: {sorted(faltan)}")
    respuestas["estado_sesion"] = cliente.get(f"/sesion/{session_id}").raise_for_status().json()
    # T13: una corrección puntual tras los resultados (después de leer el estado, que conserva
    # las creencias del recorrido).
    cuerpo = {"session_id": session_id, "correccion": CORRECCION}
    correccion = cliente.post("/mensaje", json=cuerpo).raise_for_status()
    respuestas["mensaje_correccion"] = correccion.json()
    respuestas["error_404"] = cliente.get(f"/sesion/{SESION_INEXISTENTE}").json()
    return _fijar_session_id(respuestas, session_id)


def generar_respuestas(settings: Settings | None = None) -> dict[str, Any]:
    """Respuestas reales de la API en off; con `settings` None usa una SQLite temporal."""
    with tempfile.TemporaryDirectory() as carpeta:
        config = settings or settings_fixtures(Path(carpeta) / "fixtures.sqlite")
        app = crear_app(config, Dependencias(evaluador=PrologRunner()))
        with TestClient(app) as cliente:
            return recorrer(cliente)


def escribir(respuestas: Mapping[str, Any], destino: Path = DIR_FIXTURES) -> list[Path]:
    """Escribe cada respuesta como `<nombre>.json` (UTF-8, LF) y devuelve las rutas."""
    destino.mkdir(parents=True, exist_ok=True)
    rutas = []
    for nombre, cuerpo in respuestas.items():
        ruta = destino / f"{nombre}.json"
        texto = json.dumps(cuerpo, ensure_ascii=False, indent=2) + "\n"
        ruta.write_text(texto, encoding="utf-8", newline="\n")
        rutas.append(ruta)
    return rutas


def main() -> int:
    for ruta in escribir(generar_respuestas()):
        print(ruta.relative_to(RAIZ_REPO).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
