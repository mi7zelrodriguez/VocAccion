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
# Formaciones que alguna carrera del catálogo ofrece: con otra, aviso de «sin datos» (D138).
FORMACIONES_CATALOGO: frozenset[str] = frozenset({"universitaria"})
MOVILIDADES: tuple[str, ...] = ("peru", "extranjero", "indistinto")
# Movilidades que el catálogo respalda (D23: `indistinto` es solo del estudiante; D27).
MOVILIDADES_CATALOGO: frozenset[str] = frozenset({"peru"})

# Carreras en el orden del catálogo: id → nombre visible (D30).
CARRERAS: dict[str, str] = {
    "ing_energia": "Ingeniería en Energía",
    "ing_agroindustrial": "Ingeniería Agroindustrial",
    "ing_civil": "Ingeniería Civil",
    "ing_sistemas": "Ingeniería de Sistemas e Informática",
    "ing_agronoma": "Ingeniería Agrónoma",
    "ing_mecanica": "Ingeniería Mecánica",
    "enfermeria": "Enfermería",
    "biologia_acuicultura": "Biología en Acuicultura",
    "biotecnologia": "Biotecnología",
    "medicina_humana": "Medicina Humana",
    "edu_inicial": "Educación Inicial",
    "edu_primaria": "Educación Primaria",
    "edu_sec_lengua_literatura": "Educación Secundaria: Lengua y Literatura",
    "edu_sec_matematica_fisica": "Educación Secundaria: Matemática, Computación y Física",
    "edu_sec_historia_geografia": "Educación Secundaria: Historia, Geografía y Ciencias Sociales",
    "edu_sec_filosofia_psicologia": (
        "Educación Secundaria: Filosofía, Psicología y Ciencias Sociales"
    ),
    "edu_sec_ingles_frances": "Educación Secundaria: Inglés y Francés",
    "comunicacion_social": "Comunicación Social",
    "derecho_ciencias_politicas": "Derecho y Ciencias Políticas",
}
