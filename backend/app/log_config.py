"""Configuración del logging: formato `clave=valor`, nunca el texto del estudiante.

T07 añade `trace_id`, latencia por nodo y respaldo usado.
"""

import logging

from backend.app.settings import NivelLog

FORMATO_LOG = "%(asctime)s nivel=%(levelname)s modulo=%(name)s %(message)s"


def configurar_logging(nivel: NivelLog) -> None:
    """Fija el nivel y el formato del logger raíz."""
    logging.basicConfig(level=nivel, format=FORMATO_LOG)
    logging.getLogger().setLevel(nivel)
