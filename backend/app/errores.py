"""Excepciones propias de VocAcción. El estudiante nunca ve su traza."""


class ErrorVocAccion(Exception):
    """Raíz de los errores del proyecto."""


class ErrorProlog(ErrorVocAccion):
    """swipl falló, excedió el tiempo o devolvió una salida fuera del formato D33."""


class ErrorGemini(ErrorVocAccion):
    """La API de Gemini falló o devolvió algo inválido (T06)."""


class ErrorValidacion(ErrorVocAccion):
    """Un dato no cumple la forma exigida para convertirse en hecho Prolog."""
