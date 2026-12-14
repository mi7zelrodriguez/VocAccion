"""Coherencia de los lockfiles (T12, D119).

`requirements.txt` y `requirements-dev.txt` son la entrada (solo directas con `==`);
`requirements.lock.txt` y `requirements-dev.lock.txt` salen de `uv pip compile --universal
--generate-hashes`. Estos tests fallan si se edita un pin directo sin regenerar los locks.
"""

import re
from pathlib import Path

import pytest

RAIZ_REPO = Path(__file__).resolve().parents[2]
ENTRADA_EJECUCION = RAIZ_REPO / "requirements.txt"
ENTRADA_DESARROLLO = RAIZ_REPO / "requirements-dev.txt"
LOCK_EJECUCION = RAIZ_REPO / "requirements.lock.txt"
LOCK_DESARROLLO = RAIZ_REPO / "requirements-dev.lock.txt"
COMANDO_REGENERACION = "uv pip compile --universal --generate-hashes --python-version 3.11"
PREFIJO_HASH = "--hash=sha256:"
PATRON_PIN = re.compile(r"^(?P<nombre>[A-Za-z0-9][A-Za-z0-9._-]*)==(?P<version>[^\s;]+)$")


def normalizar(nombre: str) -> str:
    """Nombre canónico de PEP 503 (`Pydantic_Settings` y `pydantic-settings` son el mismo)."""
    return re.sub(r"[-_.]+", "-", nombre).lower()


def lineas_logicas(ruta: Path) -> list[str]:
    """Líneas sin comentarios, con las continuaciones `\\` unidas."""
    logicas: list[str] = []
    actual = ""
    for cruda in ruta.read_text(encoding="utf-8").splitlines():
        linea = cruda.split(" #", 1)[0].strip() if not cruda.lstrip().startswith("#") else ""
        if linea.endswith("\\"):
            actual += linea[:-1].strip() + " "
            continue
        actual += linea
        if actual.strip():
            logicas.append(actual.strip())
        actual = ""
    if actual.strip():
        logicas.append(actual.strip())
    return logicas


def pines_directos(ruta: Path) -> dict[str, str]:
    """Pines `nombre==versión` de un archivo de entrada, siguiendo `-r`."""
    pines: dict[str, str] = {}
    for linea in lineas_logicas(ruta):
        if linea.startswith("-r "):
            pines.update(pines_directos(ruta.parent / linea[3:].strip()))
            continue
        coincidencia = PATRON_PIN.match(linea)
        assert coincidencia, f"{ruta.name}: «{linea}» no es un pin con =="
        pines[normalizar(coincidencia["nombre"])] = coincidencia["version"]
    return pines


def entradas_lock(ruta: Path) -> dict[str, tuple[str, list[str]]]:
    """Paquetes de un lock: nombre → (versión, hashes). Falla si alguno no tiene `==`."""
    paquetes: dict[str, tuple[str, list[str]]] = {}
    for linea in lineas_logicas(ruta):
        partes = linea.split()
        requisito = linea.split(";", 1)[0].split(PREFIJO_HASH, 1)[0].strip()
        coincidencia = PATRON_PIN.match(requisito)
        assert coincidencia, f"{ruta.name}: «{requisito}» sin versión exacta"
        hashes = [parte for parte in partes if parte.startswith(PREFIJO_HASH)]
        paquetes[normalizar(coincidencia["nombre"])] = (coincidencia["version"], hashes)
    return paquetes


LOCKS = [LOCK_EJECUCION, LOCK_DESARROLLO]


@pytest.mark.parametrize("lock", LOCKS, ids=lambda ruta: ruta.name)
def test_lock_existe_con_la_cabecera_de_regeneracion(lock: Path) -> None:
    assert lock.is_file(), f"falta {lock.name}: regenéralo (README, Desarrollo)"
    cabecera = lock.read_text(encoding="utf-8").splitlines()[:3]
    assert any(COMANDO_REGENERACION in linea for linea in cabecera)


@pytest.mark.parametrize("lock", LOCKS, ids=lambda ruta: ruta.name)
def test_todo_paquete_del_lock_tiene_pin_y_hash(lock: Path) -> None:
    paquetes = entradas_lock(lock)
    assert paquetes
    sin_hash = [nombre for nombre, (_, hashes) in paquetes.items() if not hashes]
    assert sin_hash == []


@pytest.mark.parametrize(
    ("entrada", "lock"),
    [
        (ENTRADA_EJECUCION, LOCK_EJECUCION),
        (ENTRADA_EJECUCION, LOCK_DESARROLLO),
        (ENTRADA_DESARROLLO, LOCK_DESARROLLO),
    ],
    ids=["ejecucion-en-lock", "ejecucion-en-lock-dev", "desarrollo-en-lock-dev"],
)
def test_cada_pin_directo_esta_identico_en_el_lock(entrada: Path, lock: Path) -> None:
    paquetes = entradas_lock(lock)
    distintos = {
        nombre: (version, paquetes.get(nombre, ("ausente", []))[0])
        for nombre, version in pines_directos(entrada).items()
        if paquetes.get(nombre, ("ausente", []))[0] != version
    }
    assert distintos == {}, f"pin directo distinto del lock (regenera): {distintos}"


def test_los_paquetes_comunes_de_los_dos_locks_tienen_la_misma_version() -> None:
    ejecucion = entradas_lock(LOCK_EJECUCION)
    desarrollo = entradas_lock(LOCK_DESARROLLO)
    assert set(ejecucion) <= set(desarrollo)
    distintos = {
        nombre: (version, desarrollo[nombre][0])
        for nombre, (version, _) in ejecucion.items()
        if desarrollo[nombre][0] != version
    }
    assert distintos == {}


def test_el_parser_detecta_un_pin_cambiado(tmp_path: Path) -> None:
    entrada = tmp_path / "requirements.txt"
    entrada.write_text("# comentario\nFast_API==1.0\n", encoding="utf-8")
    lock = tmp_path / "requirements.lock.txt"
    lock.write_text(
        "fast-api==1.1 ; sys_platform != 'emscripten' \\\n    --hash=sha256:abc\n    # via x\n",
        encoding="utf-8",
    )
    assert pines_directos(entrada) == {"fast-api": "1.0"}
    assert entradas_lock(lock) == {"fast-api": ("1.1", ["--hash=sha256:abc"])}
