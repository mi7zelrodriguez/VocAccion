:- encoding(utf8).
% catalogo.pl — datos del catálogo (compartido por los especialistas y el integrador).
% GENERADO por `python scripts/generar_catalogo.py` desde docs/catalogo/evidencias_uns.json
% (D136) y contexto_uns.json (D143). No editar a mano.
% Formato de los hechos: docs/CONTRATO.md, sección 3.
% Sin 'indistinto' (D23). Pesos de interés: criterio del equipo (D31).

:- discontiguous
    carrera/1, nombre_carrera/2, perfil_interes/2, perfil_habilidad/2,
    relacion_meta/2, ruta/2, soporta_movilidad/2, fuente/2, fuente_doc/4.

% cobertura_minima(-N): evidencias conocidas mínimas por especialista (CONTRATO §4).
cobertura_minima(2).

% nivel_maximo(-N): nivel máximo de interés y habilidad (CONTRATO §1).
nivel_maximo(4).

% --- 1. ing_energia ---
carrera(ing_energia).
nombre_carrera(ing_energia, 'Ingeniería en Energía').
perfil_interes(ing_energia, [ciencias_naturales-0.45, gestion-0.35, matematica-0.2]).
perfil_habilidad(ing_energia, [organizacion_liderazgo, creatividad, analisis_logico]).
relacion_meta(ing_energia, investigar).
relacion_meta(ing_energia, innovar_tecnologia).
relacion_meta(ing_energia, buen_ingreso).
ruta(ing_energia, universitaria).
soporta_movilidad(ing_energia, peru).
soporta_movilidad(ing_energia, extranjero).
fuente(ing_energia, src_energia).

% --- 2. ing_agroindustrial ---
carrera(ing_agroindustrial).
nombre_carrera(ing_agroindustrial, 'Ingeniería Agroindustrial').
perfil_interes(ing_agroindustrial, [ciencias_naturales-0.4, gestion-0.35, matematica-0.25]).
perfil_habilidad(ing_agroindustrial, [organizacion_liderazgo, analisis_logico, creatividad]).
relacion_meta(ing_agroindustrial, emprender).
relacion_meta(ing_agroindustrial, investigar).
relacion_meta(ing_agroindustrial, innovar_tecnologia).
ruta(ing_agroindustrial, universitaria).
soporta_movilidad(ing_agroindustrial, peru).
soporta_movilidad(ing_agroindustrial, extranjero).
fuente(ing_agroindustrial, src_agroindustrial).

% --- 3. ing_civil ---
carrera(ing_civil).
nombre_carrera(ing_civil, 'Ingeniería Civil').
perfil_interes(ing_civil, [matematica-0.4, gestion-0.3, ciencias_naturales-0.3]).
perfil_habilidad(ing_civil, [analisis_logico, organizacion_liderazgo, comunicacion_oral]).
relacion_meta(ing_civil, investigar).
relacion_meta(ing_civil, emprender).
relacion_meta(ing_civil, buen_ingreso).
ruta(ing_civil, universitaria).
soporta_movilidad(ing_civil, peru).
soporta_movilidad(ing_civil, extranjero).
fuente(ing_civil, src_civil).

% --- 4. ing_sistemas ---
carrera(ing_sistemas).
nombre_carrera(ing_sistemas, 'Ingeniería de Sistemas e Informática').
perfil_interes(ing_sistemas, [informatica-0.55, gestion-0.25, matematica-0.2]).
perfil_habilidad(ing_sistemas, [programacion_tecnica, analisis_logico, organizacion_liderazgo]).
relacion_meta(ing_sistemas, innovar_tecnologia).
relacion_meta(ing_sistemas, emprender).
relacion_meta(ing_sistemas, investigar).
relacion_meta(ing_sistemas, buen_ingreso).
ruta(ing_sistemas, universitaria).
soporta_movilidad(ing_sistemas, peru).
soporta_movilidad(ing_sistemas, extranjero).
fuente(ing_sistemas, src_sistemas).

% --- 5. ing_agronoma ---
carrera(ing_agronoma).
nombre_carrera(ing_agronoma, 'Ingeniería Agrónoma').
perfil_interes(ing_agronoma, [ciencias_naturales-0.6, gestion-0.4]).
perfil_habilidad(ing_agronoma, [analisis_logico, organizacion_liderazgo, trabajo_equipo]).
relacion_meta(ing_agronoma, investigar).
relacion_meta(ing_agronoma, innovar_tecnologia).
relacion_meta(ing_agronoma, emprender).
ruta(ing_agronoma, universitaria).
soporta_movilidad(ing_agronoma, peru).
soporta_movilidad(ing_agronoma, extranjero).
fuente(ing_agronoma, src_agronoma).

% --- 6. ing_mecanica ---
carrera(ing_mecanica).
nombre_carrera(ing_mecanica, 'Ingeniería Mecánica').
perfil_interes(ing_mecanica, [matematica-0.4, ciencias_naturales-0.4, informatica-0.2]).
perfil_habilidad(ing_mecanica, [analisis_logico, programacion_tecnica, organizacion_liderazgo]).
relacion_meta(ing_mecanica, investigar).
relacion_meta(ing_mecanica, innovar_tecnologia).
relacion_meta(ing_mecanica, buen_ingreso).
ruta(ing_mecanica, universitaria).
soporta_movilidad(ing_mecanica, peru).
soporta_movilidad(ing_mecanica, extranjero).
fuente(ing_mecanica, src_mecanica).

% --- 7. enfermeria ---
carrera(enfermeria).
nombre_carrera(enfermeria, 'Enfermería').
perfil_interes(enfermeria, [ciencias_naturales-0.6, gestion-0.25, comunicacion-0.15]).
perfil_habilidad(enfermeria, [comunicacion_oral, organizacion_liderazgo, analisis_logico]).
relacion_meta(enfermeria, ayudar_personas).
relacion_meta(enfermeria, investigar).
relacion_meta(enfermeria, buen_ingreso).
ruta(enfermeria, universitaria).
soporta_movilidad(enfermeria, peru).
soporta_movilidad(enfermeria, extranjero).
fuente(enfermeria, src_enfermeria).

% --- 8. biologia_acuicultura ---
carrera(biologia_acuicultura).
nombre_carrera(biologia_acuicultura, 'Biología en Acuicultura').
perfil_interes(biologia_acuicultura, [ciencias_naturales-0.7, gestion-0.3]).
perfil_habilidad(biologia_acuicultura, [analisis_logico, comunicacion_oral, organizacion_liderazgo]).
relacion_meta(biologia_acuicultura, investigar).
relacion_meta(biologia_acuicultura, emprender).
relacion_meta(biologia_acuicultura, buen_ingreso).
ruta(biologia_acuicultura, universitaria).
soporta_movilidad(biologia_acuicultura, peru).
soporta_movilidad(biologia_acuicultura, extranjero).
fuente(biologia_acuicultura, src_acuicultura).

% --- 9. biotecnologia ---
carrera(biotecnologia).
nombre_carrera(biotecnologia, 'Biotecnología').
perfil_interes(biotecnologia, [ciencias_naturales-0.7, gestion-0.3]).
perfil_habilidad(biotecnologia, [analisis_logico, organizacion_liderazgo, creatividad]).
relacion_meta(biotecnologia, investigar).
relacion_meta(biotecnologia, emprender).
relacion_meta(biotecnologia, innovar_tecnologia).
relacion_meta(biotecnologia, buen_ingreso).
ruta(biotecnologia, universitaria).
soporta_movilidad(biotecnologia, peru).
soporta_movilidad(biotecnologia, extranjero).
fuente(biotecnologia, src_biotecnologia).

% --- 10. medicina_humana ---
carrera(medicina_humana).
nombre_carrera(medicina_humana, 'Medicina Humana').
perfil_interes(medicina_humana, [ciencias_naturales-0.75, gestion-0.25]).
perfil_habilidad(medicina_humana, [analisis_logico, organizacion_liderazgo, comunicacion_oral]).
relacion_meta(medicina_humana, ayudar_personas).
relacion_meta(medicina_humana, investigar).
relacion_meta(medicina_humana, buen_ingreso).
ruta(medicina_humana, universitaria).
soporta_movilidad(medicina_humana, peru).
soporta_movilidad(medicina_humana, extranjero).
fuente(medicina_humana, src_medicina).

% --- 11. edu_inicial ---
carrera(edu_inicial).
nombre_carrera(edu_inicial, 'Educación Inicial').
perfil_interes(edu_inicial, [comunicacion-0.6, gestion-0.4]).
perfil_habilidad(edu_inicial, [comunicacion_oral, organizacion_liderazgo, creatividad]).
relacion_meta(edu_inicial, ayudar_personas).
relacion_meta(edu_inicial, investigar).
relacion_meta(edu_inicial, emprender).
ruta(edu_inicial, universitaria).
soporta_movilidad(edu_inicial, peru).
soporta_movilidad(edu_inicial, extranjero).
fuente(edu_inicial, src_inicial).

% --- 12. edu_primaria ---
carrera(edu_primaria).
nombre_carrera(edu_primaria, 'Educación Primaria').
perfil_interes(edu_primaria, [comunicacion-0.6, gestion-0.4]).
perfil_habilidad(edu_primaria, [organizacion_liderazgo, comunicacion_oral, analisis_logico]).
relacion_meta(edu_primaria, ayudar_personas).
relacion_meta(edu_primaria, investigar).
ruta(edu_primaria, universitaria).
soporta_movilidad(edu_primaria, peru).
soporta_movilidad(edu_primaria, extranjero).
fuente(edu_primaria, src_primaria).

% --- 13. edu_sec_lengua_literatura ---
carrera(edu_sec_lengua_literatura).
nombre_carrera(edu_sec_lengua_literatura, 'Educación Secundaria: Lengua y Literatura').
perfil_interes(edu_sec_lengua_literatura, [comunicacion-0.75, gestion-0.25]).
perfil_habilidad(edu_sec_lengua_literatura, [comunicacion_oral, creatividad, organizacion_liderazgo]).
relacion_meta(edu_sec_lengua_literatura, ayudar_personas).
relacion_meta(edu_sec_lengua_literatura, investigar).
ruta(edu_sec_lengua_literatura, universitaria).
soporta_movilidad(edu_sec_lengua_literatura, peru).
soporta_movilidad(edu_sec_lengua_literatura, extranjero).
fuente(edu_sec_lengua_literatura, src_secundaria).

% --- 14. edu_sec_matematica_fisica ---
carrera(edu_sec_matematica_fisica).
nombre_carrera(edu_sec_matematica_fisica, 'Educación Secundaria: Matemática, Computación y Física').
perfil_interes(edu_sec_matematica_fisica, [matematica-0.55, informatica-0.25, ciencias_naturales-0.2]).
perfil_habilidad(edu_sec_matematica_fisica, [analisis_logico, programacion_tecnica, comunicacion_oral]).
relacion_meta(edu_sec_matematica_fisica, ayudar_personas).
relacion_meta(edu_sec_matematica_fisica, investigar).
ruta(edu_sec_matematica_fisica, universitaria).
soporta_movilidad(edu_sec_matematica_fisica, peru).
soporta_movilidad(edu_sec_matematica_fisica, extranjero).
fuente(edu_sec_matematica_fisica, src_secundaria).

% --- 15. edu_sec_historia_geografia ---
carrera(edu_sec_historia_geografia).
nombre_carrera(edu_sec_historia_geografia, 'Educación Secundaria: Historia, Geografía y Ciencias Sociales').
perfil_interes(edu_sec_historia_geografia, [comunicacion-0.5, gestion-0.3, ciencias_naturales-0.2]).
perfil_habilidad(edu_sec_historia_geografia, [analisis_logico, organizacion_liderazgo, comunicacion_oral]).
relacion_meta(edu_sec_historia_geografia, ayudar_personas).
relacion_meta(edu_sec_historia_geografia, investigar).
ruta(edu_sec_historia_geografia, universitaria).
soporta_movilidad(edu_sec_historia_geografia, peru).
soporta_movilidad(edu_sec_historia_geografia, extranjero).
fuente(edu_sec_historia_geografia, src_sec_historia).

% --- 16. edu_sec_filosofia_psicologia ---
carrera(edu_sec_filosofia_psicologia).
nombre_carrera(edu_sec_filosofia_psicologia, 'Educación Secundaria: Filosofía, Psicología y Ciencias Sociales').
perfil_interes(edu_sec_filosofia_psicologia, [comunicacion-0.7, gestion-0.3]).
perfil_habilidad(edu_sec_filosofia_psicologia, [analisis_logico, comunicacion_oral, organizacion_liderazgo]).
relacion_meta(edu_sec_filosofia_psicologia, ayudar_personas).
relacion_meta(edu_sec_filosofia_psicologia, investigar).
ruta(edu_sec_filosofia_psicologia, universitaria).
soporta_movilidad(edu_sec_filosofia_psicologia, peru).
soporta_movilidad(edu_sec_filosofia_psicologia, extranjero).
fuente(edu_sec_filosofia_psicologia, src_secundaria).

% --- 17. edu_sec_ingles_frances ---
carrera(edu_sec_ingles_frances).
nombre_carrera(edu_sec_ingles_frances, 'Educación Secundaria: Inglés y Francés').
perfil_interes(edu_sec_ingles_frances, [comunicacion-0.8, gestion-0.2]).
perfil_habilidad(edu_sec_ingles_frances, [comunicacion_oral, creatividad, organizacion_liderazgo]).
relacion_meta(edu_sec_ingles_frances, investigar).
relacion_meta(edu_sec_ingles_frances, ayudar_personas).
ruta(edu_sec_ingles_frances, universitaria).
soporta_movilidad(edu_sec_ingles_frances, peru).
soporta_movilidad(edu_sec_ingles_frances, extranjero).
fuente(edu_sec_ingles_frances, src_sec_ingles).

% --- 18. comunicacion_social ---
carrera(comunicacion_social).
nombre_carrera(comunicacion_social, 'Comunicación Social').
perfil_interes(comunicacion_social, [comunicacion-0.6, arte_diseno-0.2, gestion-0.2]).
perfil_habilidad(comunicacion_social, [comunicacion_oral, creatividad, organizacion_liderazgo]).
relacion_meta(comunicacion_social, investigar).
relacion_meta(comunicacion_social, emprender).
relacion_meta(comunicacion_social, buen_ingreso).
ruta(comunicacion_social, universitaria).
soporta_movilidad(comunicacion_social, peru).
soporta_movilidad(comunicacion_social, extranjero).
fuente(comunicacion_social, src_comunicacion).

% --- 19. derecho_ciencias_politicas ---
carrera(derecho_ciencias_politicas).
nombre_carrera(derecho_ciencias_politicas, 'Derecho y Ciencias Políticas').
perfil_interes(derecho_ciencias_politicas, [comunicacion-0.5, gestion-0.5]).
perfil_habilidad(derecho_ciencias_politicas, [analisis_logico, comunicacion_oral, organizacion_liderazgo]).
relacion_meta(derecho_ciencias_politicas, ayudar_personas).
relacion_meta(derecho_ciencias_politicas, investigar).
relacion_meta(derecho_ciencias_politicas, emprender).
relacion_meta(derecho_ciencias_politicas, buen_ingreso).
ruta(derecho_ciencias_politicas, universitaria).
soporta_movilidad(derecho_ciencias_politicas, peru).
soporta_movilidad(derecho_ciencias_politicas, extranjero).
fuente(derecho_ciencias_politicas, src_derecho).

% --- Fuentes citadas ---
fuente_doc(src_energia,
    'UNS - Currículo de la Escuela Profesional de Ingeniería en Energía (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/29d5c06c03338e9c2a38c124f2966fdc.pdf',
    '2026-12-13').
fuente_doc(src_agroindustrial,
    'UNS - Currículo por competencias de la Escuela Profesional de Ingeniería Agroindustrial (2018)',
    'https://www.uns.edu.pe/transparencia/recursos/491-2018-CU-R-UNS-2018.pdf',
    '2026-12-13').
fuente_doc(src_civil,
    'UNS - Currículo de la Escuela Profesional de Ingeniería Civil (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/9ee437f1994417fb3201d997612e05d3.pdf',
    '2026-12-13').
fuente_doc(src_sistemas,
    'UNS - Currículo de la Escuela Profesional de Ingeniería de Sistemas e Informática (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/fb3d4de3e28c7ec997303e8d15832e09.pdf',
    '2026-12-13').
fuente_doc(src_agronoma,
    'UNS - Plan curricular de la Escuela Profesional de Ingeniería Agrónoma (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/c8cb097d17be547db455cb2a18585d7d.pdf',
    '2026-12-13').
fuente_doc(src_mecanica,
    'UNS - Plan curricular de la Escuela Profesional de Ingeniería Mecánica (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/e5ea85008d063f93b0e4216f8503add8.pdf',
    '2026-12-13').
fuente_doc(src_enfermeria,
    'UNS - Currículo del programa de estudio de Enfermería (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/8287a076d3a6728ffdc7549f101d56a0.pdf',
    '2026-12-13').
fuente_doc(src_acuicultura,
    'UNS - Currículo de la Escuela Profesional de Biología en Acuicultura (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/4c487c268a40e84b6d19506c24990962.pdf',
    '2026-12-13').
fuente_doc(src_biotecnologia,
    'UNS - Currículo del programa de estudios de Biotecnología (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/b5f3c87d5a80eb99b7203240d18c3eac.pdf',
    '2026-12-13').
fuente_doc(src_medicina,
    'UNS - Plan curricular del programa de estudios de Medicina Humana (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/f2b813b788efad9ac843e65238b94726.pdf',
    '2026-12-13').
fuente_doc(src_inicial,
    'UNS - Currículo de la Escuela Profesional de Educación Inicial (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/6e2a59d23bb40fe8df4973e4c4d9a49c.pdf',
    '2026-12-13').
fuente_doc(src_primaria,
    'UNS - Currículo del programa de estudios de Educación Primaria (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/0df740f996e3cec2964aba3593fa4cd0.pdf',
    '2026-12-13').
fuente_doc(src_secundaria,
    'UNS - Currículo basado en competencias de la Escuela Profesional de Educación Secundaria (2018)',
    'https://www.uns.edu.pe/transparencia/recursos/548-2018-CU-R-UNS-2018.pdf',
    '2026-12-13').
fuente_doc(src_sec_historia,
    'UNS - Plan curricular del programa de estudios de Educación Secundaria: especialidad Historia, Geografía y Ciencias Sociales (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/69e2e538c0222a9bc7767e170e2ac7ee.pdf',
    '2026-12-13').
fuente_doc(src_sec_ingles,
    'UNS - Currículo basado en competencias de la especialidad de Idiomas: Inglés-Francés (2018)',
    'https://www.uns.edu.pe/transparencia/recursos/656-2018-CU-R-UNS-2018.pdf',
    '2026-12-13').
fuente_doc(src_comunicacion,
    'UNS - Currículo de la Escuela Profesional de Comunicación Social (2018)',
    'https://www.uns.edu.pe/transparencia/recursos/608-2018-CU-R-UNS-2018.pdf',
    '2026-12-13').
fuente_doc(src_derecho,
    'UNS - Currículo de la Escuela Profesional de Derecho y Ciencias Políticas (2025)',
    'https://www.uns.edu.pe/transparencia/recursos/137b65adbbbc2beb48b63aeac04eb479.pdf',
    '2026-12-13').
