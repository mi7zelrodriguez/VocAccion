"""`scripts/evaluar_frases.py` (R7): los dorados solo salen de respuestas de live correctas."""

import json
from pathlib import Path
from typing import Any

from backend.app.gemini_client import ClienteGemini, ExtractorGemini, Peticion
from scripts.evaluar_frases import Evaluacion, evaluar, guardar_dorados

VACIO = {"intereses": {}, "habilidades": {}, "metas": [], "formacion": "no_indica"}
ESPERADO_BASE = {**VACIO, "movilidad": "no_indica", "omitido": False}


def frase(texto: str, intereses: dict[str, list[int]]) -> dict[str, Any]:
    esperado = {**ESPERADO_BASE, "intereses": intereses}
    return {"id": 1, "fase": "INTERESES", "pendiente": None, "texto": texto, "esperado": esperado}


def salida(area: str) -> dict[str, Any]:
    return {
        "intereses": [{"area": area, "nivel": 4, "actividad_concreta": "x"}],
        "habilidades": [],
        "contexto": {"metas": [], "formacion": "no_indica", "movilidad": "no_indica"},
        "ambiguedades": [],
        "omitido_explicitamente": False,
    }


def test_guarda_solo_las_correctas_con_respuesta_y_texto(tmp_path: Path) -> None:
    ruta = tmp_path / "mock.json"
    evaluaciones = [
        Evaluacion(frase("me encanta dibujar", {}), "live", [], salida("arte_diseno")),
        Evaluacion(frase("me gusta la química", {}), "live", ["intereses: mal"], salida("gestion")),
        Evaluacion(frase("me gusta programar", {}), "respaldo", [], None),
        Evaluacion(frase("   ", {}), "live", [], salida("arte_diseno")),
    ]
    assert guardar_dorados(evaluaciones, ruta) == 1
    contenido = json.loads(ruta.read_text(encoding="utf-8"))
    assert contenido["fuente"] == "live"
    assert contenido["dorados"] == {"me encanta dibujar": salida("arte_diseno")}


async def test_evaluar_en_live_marca_y_guarda_solo_lo_que_coincide(tmp_path: Path) -> None:
    class Transporte:
        async def generar(self, modelo: str, peticion: Peticion) -> str:
            return json.dumps(salida("arte_diseno"))

        async def listar_modelos(self) -> set[str]:
            return set()

    extractor = ExtractorGemini(ClienteGemini(Transporte(), "m"))
    frases = [
        frase("me encanta dibujar", {"arte_diseno": [3, 4]}),
        frase("me gusta la química", {"ciencias_naturales": [3, 4]}),
        frase("   ", {}),
    ]
    evaluaciones = await evaluar(extractor, frases)
    assert [item.correcta for item in evaluaciones] == [True, False, True]
    ruta = tmp_path / "mock.json"
    assert guardar_dorados(evaluaciones, ruta) == 1
    assert list(json.loads(ruta.read_text(encoding="utf-8"))["dorados"]) == ["me encanta dibujar"]
