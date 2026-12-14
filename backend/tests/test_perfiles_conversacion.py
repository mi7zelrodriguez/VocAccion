"""`scripts/evaluar_perfiles.py` (T10): en `off` los 6 perfiles completan el flujo.

Comprueba el flujo y el método, no la precisión de extracción.
"""

from typing import Any

import pytest

from backend.app import atomos
from backend.app.settings import ModoGemini, Settings
from scripts import evaluar_perfiles, generar_catalogo
from scripts.evaluar_perfiles import (
    cargar_perfiles,
    carreras_esperadas,
    comparar_creencias,
    evaluar,
    texto_informe,
)

PERFILES = cargar_perfiles()
CATALOGO = generar_catalogo.cargar()["carreras"]


def settings_off() -> Settings:
    return Settings(
        _env_file=None,
        gemini_mode=ModoGemini.OFF,
        limite_mensajes_min=1_000_000,
        limite_sesiones_min=1_000_000,
        log_level="INFO",
    )


def test_hay_seis_perfiles_con_las_tres_fases_y_solo_atomos_validos() -> None:
    assert len(PERFILES) == 6
    for perfil in PERFILES:
        assert set(perfil["mensajes"]) == {"INTERESES", "HABILIDADES", "CONTEXTO"}
        creencias = perfil["creencias_esperadas"]
        assert set(creencias["intereses"]) <= set(atomos.AREAS)
        assert set(creencias["habilidades"]) <= set(atomos.HABILIDADES)
        assert set(creencias["metas"]) <= set(atomos.METAS)
        assert creencias["formacion"] in atomos.FORMACIONES
        assert creencias["movilidad"] in atomos.MOVILIDADES
        assert set(perfil["disenado_para"]) <= set(atomos.CARRERAS)


@pytest.mark.parametrize("perfil", PERFILES, ids=[p["id"] for p in PERFILES])
async def test_prolog_da_la_carrera_para_la_que_se_disenio(perfil: dict[str, Any]) -> None:
    esperadas = await carreras_esperadas(perfil["creencias_esperadas"])
    assert set(perfil["disenado_para"]) <= set(esperadas)


@pytest.mark.parametrize("carrera", atomos.CARRERAS)
async def test_cada_carrera_queda_arriba_con_su_perfil_ideal(carrera: str) -> None:
    """Con 6 perfiles no se cubren 19 carreras (T15b): cada una se prueba con sus propias áreas
    y habilidades al máximo y debe quedar en el grupo de arriba (los empates valen)."""
    datos = next(c for c in CATALOGO if c["id"] == carrera)
    creencias = {
        "intereses": {area: 4 if area in datos["areas"] else 0 for area in atomos.AREAS},
        "habilidades": {habilidad: 4 for habilidad in datos["habilidades"]},
        "metas": [],
        "formacion": "universitaria",
        "movilidad": "peru",
    }
    assert carrera in await carreras_esperadas(creencias)


def test_comparar_creencias_no_cuenta_los_valores_por_defecto_como_de_mas() -> None:
    esperadas = {"intereses": {"informatica": 4}, "habilidades": {}, "metas": ["emprender"]}
    obtenidas = {
        "intereses": {"informatica": 3, "gestion": 0, "arte_diseno": 3},
        "habilidades": {"creatividad": "desconocido"},
        "metas": ["emprender"],
    }
    assert comparar_creencias(esperadas, obtenidas) == (1, 2, 1, ["intereses.informatica"])


async def test_en_off_los_seis_perfiles_completan_el_flujo() -> None:
    informe = await evaluar(settings_off(), pausa_s=0.0)
    assert [p.error for p in informe.perfiles] == [None] * 6
    assert all(p.completo for p in informe.perfiles)
    salida = texto_informe(informe)
    for perfil in PERFILES:
        for textos in perfil["mensajes"].values():
            assert not any(texto in salida for texto in textos)


def test_live_sin_clave_termina_con_un_mensaje_y_sin_traza(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        evaluar_perfiles,
        "cargar_settings",
        lambda: Settings(_env_file=None, gemini_api_key=None, gemini_model="modelo"),
    )
    with pytest.raises(SystemExit, match="Faltan GEMINI_API_KEY o GEMINI_MODEL"):
        evaluar_perfiles.main(["--modo", "live"])
