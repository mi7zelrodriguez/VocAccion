:- encoding(utf8).
% catalogo.pl — datos del catálogo (compartido por los especialistas y el integrador).
% Transcripción literal de la tabla resumen y de la tabla de fuentes de
% docs/catalogo/fichas.md (test_catalogo_coincide_con_fichas lo comprueba).
% Formato de los hechos: docs/CONTRATO.md, sección 3. Sin 'indistinto' ni
% 'extranjero' (D23, D27). Pesos de interés: criterio del equipo (D31, D35).

:- discontiguous
    carrera/1, nombre_carrera/2, perfil_interes/2, perfil_habilidad/2,
    relacion_meta/2, ruta/2, soporta_movilidad/2, fuente/2, fuente_doc/4.

% cobertura_minima(-N): evidencias conocidas mínimas por especialista (CONTRATO §4).
cobertura_minima(2).

% nivel_maximo(-N): nivel máximo de interés y habilidad (CONTRATO §1).
nivel_maximo(4).

% --- 1. ing_sistemas ---------------------------------------------------------
carrera(ing_sistemas).
nombre_carrera(ing_sistemas, 'Ingeniería de Sistemas').
perfil_interes(ing_sistemas, [informatica-0.5, gestion-0.35, matematica-0.15]).
perfil_habilidad(ing_sistemas, [analisis_logico, programacion_tecnica, trabajo_equipo]).
relacion_meta(ing_sistemas, innovar_tecnologia).
relacion_meta(ing_sistemas, investigar).
ruta(ing_sistemas, universitaria).
ruta(ing_sistemas, tecnica).
soporta_movilidad(ing_sistemas, peru).
fuente(ing_sistemas, src_ing_sistemas_1).
fuente(ing_sistemas, src_ing_sistemas_2).
fuente_doc(src_ing_sistemas_1,
    'ULADECH Católica - Proyecto educativo de la Escuela Profesional de Ingeniería de Sistemas v006',
    'https://www.uladech.edu.pe/wp-content/uploads/2023/04/proyecto_educativo_escuela_sistemas.pdf',
    '2026-12-09').
fuente_doc(src_ing_sistemas_2,
    'Minedu CNOF - Programa de estudio Desarrollo de soluciones de tecnologías de la información',
    'https://cdn.www.gob.pe/uploads/document/file/6314589/5550391-programa-de-estudio-de-desarrollo-de-sistemas-de-informacion.pdf?v=1786381600',
    '2026-12-09').

% --- 2. enfermeria -----------------------------------------------------------
carrera(enfermeria).
nombre_carrera(enfermeria, 'Enfermería').
perfil_interes(enfermeria, [ciencias_naturales-0.8, comunicacion-0.2]).
perfil_habilidad(enfermeria, [comunicacion_oral, organizacion_liderazgo, analisis_logico]).
relacion_meta(enfermeria, ayudar_personas).
relacion_meta(enfermeria, investigar).
ruta(enfermeria, universitaria).
ruta(enfermeria, tecnica).
soporta_movilidad(enfermeria, peru).
fuente(enfermeria, src_enfermeria_1).
fuente(enfermeria, src_enfermeria_2).
fuente_doc(src_enfermeria_1,
    'ULADECH Católica - Plan de estudios de la Escuela Profesional de Enfermería v006',
    'https://www.uladech.edu.pe/wp-content/uploads/2023/08/plan_estudios_escuela_enfermeria.pdf',
    '2026-12-09').
fuente_doc(src_enfermeria_2,
    'Minedu CNOF - Programa de estudios Enfermería técnica',
    'https://cdn.www.gob.pe/uploads/document/file/6784707/5877945-catalogo-de-enfermeria-tecnica.pdf?v=1723756074',
    '2026-12-09').

% --- 3. administracion -------------------------------------------------------
carrera(administracion).
nombre_carrera(administracion, 'Administración').
perfil_interes(administracion, [gestion-0.7, matematica-0.15, comunicacion-0.15]).
perfil_habilidad(administracion, [organizacion_liderazgo, trabajo_equipo, comunicacion_oral]).
relacion_meta(administracion, emprender).
relacion_meta(administracion, investigar).
ruta(administracion, universitaria).
ruta(administracion, tecnica).
soporta_movilidad(administracion, peru).
fuente(administracion, src_administracion_1).
fuente(administracion, src_administracion_2).
fuente_doc(src_administracion_1,
    'ULADECH Católica - Proyecto educativo de la Escuela Profesional de Administración v006',
    'https://www.uladech.edu.pe/wp-content/uploads/2023/04/proyecto_educativo_escuela_administracion.pdf',
    '2026-12-09').
fuente_doc(src_administracion_2,
    'Minedu CNOF - Programa de estudios Gestión administrativa',
    'https://cdn.www.gob.pe/uploads/document/file/6790743/5881960-catalogo-de-gestion-administrativa.pdf?v=1723840864',
    '2026-12-09').

% --- 4. comunicacion_social --------------------------------------------------
carrera(comunicacion_social).
nombre_carrera(comunicacion_social, 'Ciencias de la Comunicación').
perfil_interes(comunicacion_social, [comunicacion-0.65, gestion-0.2, arte_diseno-0.15]).
perfil_habilidad(comunicacion_social, [comunicacion_oral, trabajo_equipo, creatividad]).
relacion_meta(comunicacion_social, emprender).
relacion_meta(comunicacion_social, investigar).
ruta(comunicacion_social, universitaria).
soporta_movilidad(comunicacion_social, peru).
fuente(comunicacion_social, src_comunicacion_social_1).
fuente_doc(src_comunicacion_social_1,
    'Plan de estudios del Programa Académico de Ciencias de la Comunicación P08 2021 (UNICA)',
    'https://www.unica.edu.pe/cctya/info/estudios/2021/P08%20-%20Plan%202021.pdf',
    '2026-12-09').

% --- 5. diseno_grafico -------------------------------------------------------
carrera(diseno_grafico).
nombre_carrera(diseno_grafico, 'Diseño Profesional Gráfico').
perfil_interes(diseno_grafico, [arte_diseno-0.7, comunicacion-0.15, informatica-0.15]).
perfil_habilidad(diseno_grafico, [creatividad, organizacion_liderazgo, trabajo_equipo]).
relacion_meta(diseno_grafico, innovar_tecnologia).
ruta(diseno_grafico, universitaria).
ruta(diseno_grafico, tecnica).
soporta_movilidad(diseno_grafico, peru).
fuente(diseno_grafico, src_diseno_grafico_1).
fuente(diseno_grafico, src_diseno_grafico_2).
fuente_doc(src_diseno_grafico_1,
    'UTP - Diseño Profesional Gráfico, página de la carrera',
    'https://utp.edu.pe/pregrado/facultad-de-comunicaciones/diseno-profesional-grafico',
    '2026-12-09').
fuente_doc(src_diseno_grafico_2,
    'Minedu CNOF - Programa de estudios Diseño Gráfico',
    'https://cdn.www.gob.pe/uploads/document/file/6785558/5878446-catalogo-de-diseno-grafico.pdf?v=1723762032',
    '2026-12-09').
