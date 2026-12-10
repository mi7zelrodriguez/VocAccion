"""Fuente única de los átomos válidos (CONTRATO §1) y de las carreras del catálogo.

`test_atomos.py` lee `prolog/catalogo.pl` con swipl y falla si esta lista difiere.
"""

AREAS: tuple[str, ...] = (
    "matematica",
    "informatica",
    "comunicacion",
    "ciencias_naturales",
    "gestion",
    "arte_diseno",
)
HABILIDADES: tuple[str, ...] = (
    "analisis_logico",
    "programacion_tecnica",
    "comunicacion_oral",
    "trabajo_equipo",
    "creatividad",
    "organizacion_liderazgo",
)
METAS: tuple[str, ...] = (
    "estabilidad_laboral",
    "emprender",
    "ayudar_personas",
    "investigar",
    "innovar_tecnologia",
    "buen_ingreso",
)
# Metas válidas que ninguna carrera respalda (D26): el sistema avisa que no tiene datos.
METAS_SIN_DATOS: frozenset[str] = frozenset({"buen_ingreso", "estabilidad_laboral"})
FORMACIONES: tuple[str, ...] = ("universitaria", "tecnica")
MOVILIDADES: tuple[str, ...] = ("peru", "extranjero", "indistinto")
# Movilidades que el catálogo respalda (D23: `indistinto` es solo del estudiante; D27).
MOVILIDADES_CATALOGO: frozenset[str] = frozenset({"peru"})

# Carreras en el orden del catálogo: id → nombre visible (D30).
CARRERAS: dict[str, str] = {
    "ing_sistemas": "Ingeniería de Sistemas",
    "enfermeria": "Enfermería",
    "administracion": "Administración",
    "comunicacion_social": "Ciencias de la Comunicación",
    "diseno_grafico": "Diseño Profesional Gráfico",
}
