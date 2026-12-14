"""Proceso del agente (CONTRATO §6, `pasos`): qué se ejecutó en un turno, sin texto del estudiante.

Función pura. Recibe el recorrido real del turno (nodos del grafo y sus actualizaciones, en
orden, tal como los emite LangGraph) y solo describe lo que esas actualizaciones prueban:
si un paso no dejó evidencia (por ejemplo, Prolog sin cobertura), no se afirma.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from backend.app import templates
from backend.app.settings import COBERTURA_MINIMA, META_QUITADA, NIVEL_DESCONOCIDO

# Nombres de los nodos del grafo (docs/grafo.md); se repiten aquí para no importar `graph/`.
NODO_ENTRADA = "entrada"
NODO_INTEGRADOR = "integrador"
NODO_EVALUAR = "evaluar_prolog"
NODO_PRESENTACION = "presentacion"
NODO_REDACTOR = "redactor"
NODO_VALIDAR = "validar"
NODO_RAZONAR = "razonar_prolog"
PREFIJO_AGENTE = "agente_"

# Cómo llegó la petición, antes de normalizarla (lo decide main.py).
PEDIDO_INICIO = "inicio"
PEDIDO_CHIP = "chip"
PEDIDO_CORRECCION = "correccion"
PEDIDO_HABILIDADES = "habilidades"
PEDIDO_TEXTO = "texto"
PEDIDO_VACIO = "vacio"

NOMBRE_AGENTE = {
    "intereses": "Agente de intereses",
    "habilidades": "Agente de habilidades",
    "contexto": "Agente de metas y contexto",
}
AGENTE_ENTRADA = "Entrada"
AGENTE_INTEGRADOR = "Integrador"
AGENTE_PROLOG = "Prolog"
AGENTE_PRESENTACION = "Presentación"
AGENTE_REDACTOR = "Redactor"

NOMBRE_FASE = {
    "BIENVENIDA": "intereses",
    "INTERESES": "intereses",
    "HABILIDADES": "habilidades",
    "CONTEXTO": "metas y contexto",
    "RESULTADOS": "resultados",
}
NOMBRES_DIMENSION: dict[str, dict[str, str]] = {
    "intereses": templates.NOMBRE_AREA,
    "habilidades": templates.NOMBRE_HABILIDAD,
    "metas": templates.NOMBRE_META,
    "formacion": templates.NOMBRE_FORMACION,
    "movilidad": templates.NOMBRE_MOVILIDAD,
}
# Claves: valores de `settings.IaEstado` (T06).
TEXTO_REDACTOR = {
    "off": "Escribí la respuesta con plantillas fijas, sin IA.",
    "respaldo": "Usé plantillas o palabras clave como respaldo de la IA.",
    "live": "Redacté la respuesta con IA sobre datos ya calculados.",
    "mock": "Usé respuestas de IA guardadas (modo de prueba) y plantillas fijas.",
}


@dataclass(frozen=True)
class NodoEjecutado:
    """Un nodo que corrió en el turno: subgrafo (`agente_*` o None), nombre y actualización."""

    subgrafo: str | None
    nodo: str
    actualizacion: Mapping[str, Any] = field(default_factory=dict)


def _paso(agente: str, texto: str) -> dict[str, str]:
    return {"agente": agente, "texto": texto}


def _entrada(actualizacion: Mapping[str, Any], pedido: str) -> str:
    entrada = actualizacion.get("entrada") or {}
    if entrada.get("correccion"):
        return "Recibí tus cambios y comprobé que eran válidos."
    if entrada.get("habilidades") is not None:
        return "Recibí tus niveles de habilidades y comprobé que eran válidos."
    if entrada.get("chip"):
        return "Recibí una opción de la lista y comprobé que era válida."
    if entrada.get("texto"):
        return "Recibí tu mensaje y lo limpié antes de analizarlo."
    if pedido == PEDIDO_INICIO:
        return "Empecé una consulta nueva."
    if pedido == PEDIDO_CORRECCION:
        return (
            "No tomé en cuenta tus cambios: llegaron antes de los resultados o ninguno era válido."
        )
    if pedido == PEDIDO_HABILIDADES:
        return (
            "No tomé en cuenta los niveles de habilidades: llegaron en otro momento o ninguno "
            "era válido."
        )
    if pedido == PEDIDO_CHIP:
        return "La opción no estaba entre las ofrecidas, así que no la tomé en cuenta."
    if pedido == PEDIDO_TEXTO:
        return "Tu mensaje quedó vacío al limpiarlo, así que no lo analicé."
    return "No llegó una respuesta nueva."


def _nombre_registro(dimension: str, atomo: str, valor: Any) -> str:
    nombre = NOMBRES_DIMENSION.get(dimension, {}).get(atomo, atomo)
    if valor == NIVEL_DESCONOCIDO:
        return f"{nombre} (sin experiencia)"
    if valor == META_QUITADA:
        return f"{nombre} (quitada)"
    if isinstance(valor, int) and not isinstance(valor, bool):
        return f"{nombre} (nivel {valor})"
    return nombre


def _objetivo(pendiente: Mapping[str, Any]) -> str:
    objetivo = pendiente.get("objetivo", "")
    for nombres in (templates.NOMBRE_AREA, templates.NOMBRE_HABILIDAD):
        if objetivo in nombres:
            return nombres[objetivo]
    return "tu respuesta"


def _especialista(propuesta: Mapping[str, Any]) -> str:
    """Lo que el especialista entendió, según su propuesta validada (lista blanca)."""
    if propuesta.get("por_correccion"):
        partes = ["Leí los cambios que enviaste."]
    elif propuesta.get("por_formulario"):
        partes = ["Leí los niveles que marcaste."]
    else:
        partes = ["Leí la opción elegida." if propuesta.get("por_chip") else "Analicé tu mensaje."]
    registro = [_nombre_registro(*item) for item in propuesta.get("registro") or []]
    if registro:
        partes.append(f"Entendí: {', '.join(registro)}.")
    if propuesta.get("confirmo"):
        partes.append("Confirmaste que eso es todo.")
    if propuesta.get("omitio"):
        partes.append("Preferiste no responder este tema.")
    if propuesta.get("por_correccion"):
        partes.append("Enviaste tus cambios.")
    elif propuesta.get("por_formulario"):
        partes.append("Enviaste tus niveles.")
    elif propuesta.get("continuo"):
        partes.append("Pediste continuar.")
    for pendiente in propuesta.get("pendiente_resultante") or []:
        partes.append(f"Necesito una aclaración sobre {_objetivo(pendiente)}.")
    if len(partes) == 1:
        partes.append("No reconocí nada nuevo de este tema.")
    return " ".join(partes)


def _cobertura(agente: str, cobertura: list[Mapping[str, Any]]) -> str:
    total = len(cobertura)
    if agente == "contexto":
        con_datos = sum(fila.get("evidencias", 0) > 0 for fila in cobertura)
        return f"Consulté a Prolog: {con_datos} de {total} carreras tienen datos de contexto."
    suficientes = sum(fila.get("evidencias", 0) >= COBERTURA_MINIMA for fila in cobertura)
    return (
        f"Consulté a Prolog: con esto, {suficientes} de {total} carreras tienen evidencia "
        "suficiente."
    )


def _pasos_especialista(nodo: NodoEjecutado) -> list[dict[str, str]]:
    agente = (nodo.subgrafo or "").removeprefix(PREFIJO_AGENTE)
    nombre = NOMBRE_AGENTE.get(agente)
    propuesta = (nodo.actualizacion.get("propuestas") or {}).get(agente) or {}
    if nombre is None or not propuesta:
        return []
    if nodo.nodo == NODO_VALIDAR:
        return [_paso(nombre, _especialista(propuesta))]
    cobertura = propuesta.get("cobertura") or []
    if nodo.nodo == NODO_RAZONAR and cobertura:  # sin cobertura, Prolog no respondió
        return [_paso(nombre, _cobertura(agente, cobertura))]
    return []


def _integrador(actualizacion: Mapping[str, Any]) -> str:
    accion = actualizacion.get("accion", "")
    fase = NOMBRE_FASE.get(actualizacion.get("fase", ""), "esta fase")
    textos = {
        "PREGUNTAR_FASE": f"Decidí seguir preguntando por {fase}.",
        "PREGUNTAR_ACLARACION": "Decidí pedirte una aclaración antes de avanzar.",
        "PEDIR_CONFIRMACION_INTERESES": "Decidí confirmar tus intereses antes de seguir.",
        "SIGUIENTE_FASE": f"Con lo reunido, pasé a {fase}.",
        "AVISAR_EVIDENCIA_INSUFICIENTE": f"Avisé que falta evidencia y pasé a {fase}.",
        "MOSTRAR_RESULTADOS": "Con todo reunido, pedí la evaluación final.",
    }
    return textos.get(accion, "Decidí el siguiente paso.")


def _evaluar(actualizacion: Mapping[str, Any]) -> str:
    crudo = actualizacion.get("resultados")
    if crudo is None:
        return "No respondió esta vez; tus respuestas siguen guardadas."
    return f"Evaluó las {len(crudo.get('carreras') or [])} carreras del catálogo con tus datos."


def _presentacion(resultados: Mapping[str, Any]) -> str:
    nucleo = resultados.get("nucleo") or []
    insuficientes = resultados.get("insuficientes") or []
    texto = (
        f"Ordené por puntaje: {len(nucleo)} con núcleo vocacional y {len(insuficientes)} "
        "sin información suficiente."
    )
    if any("empate" in item.get("etiquetas", []) for item in nucleo):
        texto += " Marqué un empate."
    return texto


def _paso_principal(nodo: NodoEjecutado, pedido: str) -> dict[str, str] | None:
    actualizacion = nodo.actualizacion
    if nodo.nodo == NODO_ENTRADA:
        return _paso(AGENTE_ENTRADA, _entrada(actualizacion, pedido))
    if nodo.nodo == NODO_INTEGRADOR:
        return _paso(AGENTE_INTEGRADOR, _integrador(actualizacion))
    if nodo.nodo == NODO_EVALUAR:
        return _paso(AGENTE_PROLOG, _evaluar(actualizacion))
    if nodo.nodo == NODO_PRESENTACION and actualizacion.get("resultados"):
        return _paso(AGENTE_PRESENTACION, _presentacion(actualizacion["resultados"]))
    if nodo.nodo == NODO_REDACTOR:
        estado_ia = actualizacion.get("ia_estado", "off")
        return _paso(AGENTE_REDACTOR, TEXTO_REDACTOR.get(estado_ia, TEXTO_REDACTOR["off"]))
    return None


def construir_pasos(recorrido: Iterable[NodoEjecutado], pedido: str) -> list[dict[str, str]]:
    """Pasos del turno en el orden en que corrieron; nunca incluye texto del estudiante."""
    pasos: list[dict[str, str]] = []
    for nodo in recorrido:
        if nodo.subgrafo:
            pasos.extend(_pasos_especialista(nodo))
        elif not nodo.nodo.startswith(PREFIJO_AGENTE):  # el subgrafo ya se describió por dentro
            paso = _paso_principal(nodo, pedido)
            if paso:
                pasos.append(paso)
    return pasos
