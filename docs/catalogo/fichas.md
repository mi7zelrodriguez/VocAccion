# Catálogo — fichas de las 5 carreras (T01)

Fuente de los hechos de `prolog/catalogo.pl` (T02). Formato de ficha: `CONTRATO.md`, sección 8. Átomos: `CONTRATO.md`, sección 1 (congelada en T01).

**Sobre los pesos y las habilidades.** Los pesos de interés y la elección de las 3 habilidades son **criterio del equipo, respaldado cualitativamente por la fuente**; no son cifras de la fuente. Ninguna fuente publica pesos por área. Los pesos son múltiplos de 0.05, suman 1.0 y van ordenados por la prominencia del área en la fuente.

**Convenciones.**
- `pág. N` = número de página impreso en el pie del documento; `PDF p. N` = página del archivo PDF (se usa cuando el documento no numera sus páginas).
- **Inferido de nombres de curso**: el peso o la habilidad se apoya en el plan de estudios (nombres de asignaturas) y no en un perfil de ingreso o egreso publicado.
- `[abierta AAAA-MM-DD]`: afirmación comprobada en la fuente abierta en esa fecha. `[NO VERIFICADA]`: sin fuente abierta.
- Todas las fuentes se abrieron el 2026-12-09. No hay salarios, tasas de empleo ni cifras de mercado.
- Una fuente de otra ciudad no respalda oferta en Nuevo Chimbote; la institución y la ciudad de cada fuente se indican en su ficha.
- Cada habilidad aparece en 1 a 3 carreras, con una **excepción documentada (D29)**: `trabajo_equipo` aparece en 4 (ing_sistemas, administracion, comunicacion_social, diseno_grafico), porque en diseno_grafico tiene respaldo explícito de la fuente y la alternativa (`analisis_logico`) solo tenía inferencias. Las 5 ternas de habilidades siguen siendo distintas.

---

## 1. `ing_sistemas`

- **Carrera (id Prolog):** `ing_sistemas`
- **Nombre visible:** Ingeniería de Sistemas
- **Institución(es) / ciudad:** ULADECH Católica, Chimbote (`src_ing_sistemas_1`); Minedu, Catálogo Nacional de la Oferta Formativa, alcance nacional (`src_ing_sistemas_2`).
- **Intereses y pesos:** `informatica-0.5, gestion-0.35, matematica-0.15` (ajustado en T02, D35; criterio del equipo, D31)
  - `informatica-0.5`: el objetivo académico II y las competencias específicas a, c y d giran en torno a gestionar y optimizar las TIC en las organizaciones; el perfil de egreso (puntos 2 y 4) repite el uso de TIC (`src_ing_sistemas_1`, §1.4, §1.6 y §1.8, pág. 12–14).
  - `gestion-0.35`: segunda área por prominencia: el objetivo II pone las TIC al servicio de optimizar los procesos organizacionales y la competencia específica a pide automatizar procesos de las organizaciones (§1.4 y §1.6, pág. 12–13); el plan suma Administración de empresas, Inteligencia de negocios y Gestión de ERP (pág. 15–16) (`src_ing_sistemas_1`). La orientación de la fuente es la ingeniería de sistemas aplicada a la organización, no solo la técnica.
  - `matematica-0.15`: el perfil de ingreso pide conocimientos básicos de Matemática (§1.7, pág. 13); el plan incluye Matemática y lógica, Estadística, Cálculo diferencial e integral y Física I–II (§1.9.1, pág. 14–15), en parte **inferido de nombres de curso** (`src_ing_sistemas_1`). Es base instrumental, no el eje de los objetivos ni de las competencias específicas.
- **Habilidades (3):** `analisis_logico, programacion_tecnica, trabajo_equipo`
  - `analisis_logico`: cursos Matemática y lógica y Algoritmos y estructura de datos (§1.9.1, pág. 14), **inferido de nombres de curso**; la competencia genérica C pide proponer alternativas para resolver problemas (§1.5, pág. 12) (`src_ing_sistemas_1`).
  - `programacion_tecnica`: cursos Técnicas de programación, Programación visual I–II e Ingeniería de software I–II (§1.9.1, pág. 14–15), **inferido de nombres de curso** (`src_ing_sistemas_1`); la unidad de competencia 5 del programa técnico es programar componentes de soluciones TI (`src_ing_sistemas_2`, PDF p. 5).
  - `trabajo_equipo`: el objetivo I menciona el trabajo en equipo y la competencia genérica D promueve el trabajo autónomo y en equipo (§1.4 y §1.5, pág. 12) (`src_ing_sistemas_1`).
- **Metas relacionadas:** `innovar_tecnologia, investigar`
  - `innovar_tecnologia`: perfil de egreso, punto 7: propone desarrollo e innovación en su campo (§1.8, pág. 14) `[abierta 2026-12-09]`.
  - `investigar`: perfil de egreso, punto 6 (evalúa proyectos TIC a través de la investigación) y competencia específica e (diseña y ejecuta investigación científica) (§1.6 y §1.8, pág. 13–14) `[abierta 2026-12-09]`.
- **Rutas formativas:** `universitaria, tecnica`
  - `universitaria`: escuela profesional universitaria de pregrado en ULADECH Católica (`src_ing_sistemas_1`, portada) `[abierta 2026-12-09]`.
  - `tecnica`: programa de nivel Profesional técnico "Desarrollo de soluciones de tecnologías de la información", código J2662-3-005 (`src_ing_sistemas_2`, PDF p. 1–2) `[abierta 2026-12-09]`. Es un programa técnico del mismo campo, no la ingeniería misma.
- **Movilidad:** `peru`
  - **Respaldo:** `peru`: programa dictado en Chimbote por ULADECH Católica (`src_ing_sistemas_1`, portada) `[abierta 2026-12-09]`. `extranjero`: no se escribe; la fuente solo menciona comunicarse en un idioma extranjero (§1.5 I, §1.8 punto 5), que no es movilidad.
- **Fuente 1:** `src_ing_sistemas_1` — ULADECH Católica - Proyecto educativo de la Escuela Profesional de Ingeniería de Sistemas v006 | https://www.uladech.edu.pe/wp-content/uploads/2023/04/proyecto_educativo_escuela_sistemas.pdf | 2026-12-09
  - Versión del documento: v006, código PE-EPIS, implementación 04-06-2022, aprobado por Resolución N° 561-2022-CU-ULADECH Católica. Tipo: perfil de ingreso y egreso, competencias y plan de estudios.
- **Fuente 2:** `src_ing_sistemas_2` — Minedu CNOF - Programa de estudio Desarrollo de soluciones de tecnologías de la información | https://cdn.www.gob.pe/uploads/document/file/6314589/5550391-programa-de-estudio-de-desarrollo-de-sistemas-de-informacion.pdf?v=1786381600 | 2026-12-09
  - Versión del documento: código J2662-3-005, catálogo aprobado por RVM N.° 049-2022-MINEDU (anexo A); publicado en gob.pe el 05-08-2026. Su NOTA 2 indica que actualiza a J2662-3-001 "Desarrollo de sistemas de información" y J2663-3-003 "Diseño y programación web". Tipo: CNOF.
- **Responsable de la ficha:** IMPL (Claude Code), T01
- **Revisado por:** pendiente (REV y revisión humana)

---

## 2. `enfermeria`

- **Carrera (id Prolog):** `enfermeria`
- **Nombre visible:** Enfermería
- **Institución(es) / ciudad:** ULADECH Católica, Chimbote (`src_enfermeria_1`); Minedu, Catálogo Nacional de la Oferta Formativa, alcance nacional (`src_enfermeria_2`).
- **Nota de respaldo:** `src_enfermeria_1` es **solo el plan de estudios** (no un perfil de egreso). Todos los pesos y habilidades de esta ficha son **inferidos de nombres de curso**. El CNOF técnico (`src_enfermeria_2`) solo respalda la ruta `tecnica` y la meta `ayudar_personas`; no respalda la ruta universitaria.
- **Intereses y pesos:** `ciencias_naturales-0.8, comunicacion-0.2`
  - `ciencias_naturales-0.8`: Biología celular y molecular, Anatomía y fisiología, Microbiología y parasitología, Bioquímica, Farmacología clínica y los cursos de cuidados de enfermería dominan el plan (§1.9.1, pág. 2–3), **inferido de nombres de curso** (`src_enfermeria_1`).
  - `comunicacion-0.2`: Comunicación oral y escrita (ciclo I) y Educación en enfermería (ciclo III) (pág. 2), **inferido de nombres de curso** (`src_enfermeria_1`).
- **Habilidades (3):** `comunicacion_oral, organizacion_liderazgo, analisis_logico`
  - `comunicacion_oral`: Comunicación oral y escrita y Educación en enfermería (pág. 2), **inferido de nombres de curso** (`src_enfermeria_1`).
  - `organizacion_liderazgo`: Gerencia y gestión en enfermería y servicios de salud (ciclo VI, pág. 3) y el electivo Liderazgo empresarial (pág. 4), **inferido de nombres de curso** (`src_enfermeria_1`).
  - `analisis_logico`: Matemática y lógica, Estadística y Bioestadística (pág. 2), **inferido de nombres de curso** (`src_enfermeria_1`).
- **Metas relacionadas:** `ayudar_personas, investigar`
  - `ayudar_personas`: las unidades de competencia 3 y 4 del programa técnico son asistir en la atención de las necesidades básicas y en los cuidados integrales de salud de la persona (`src_enfermeria_2`, PDF p. 3–4) `[abierta 2026-12-09]`; el plan universitario se organiza en cursos de cuidados de enfermería por etapa de vida (`src_enfermeria_1`, pág. 2–3, inferido de nombres de curso) `[abierta 2026-12-09]`.
  - `investigar`: Taller de investigación I–IV y Tesis I–II (`src_enfermeria_1`, pág. 3), inferido de nombres de curso `[abierta 2026-12-09]`.
- **Rutas formativas:** `universitaria, tecnica`
  - `universitaria`: escuela profesional de la Facultad de Ciencias de la Salud de ULADECH Católica (`src_enfermeria_1`, PDF p. 1) `[abierta 2026-12-09]`.
  - `tecnica`: programa de nivel Profesional técnico "Enfermería técnica", código Q3286-3-003 (`src_enfermeria_2`, PDF p. 1–2) `[abierta 2026-12-09]`.
- **Movilidad:** `peru`
  - **Respaldo:** `peru`: escuela ubicada en Chimbote (`src_enfermeria_1`, PDF p. 1) `[abierta 2026-12-09]`. `extranjero`: sin respaldo; no se escribe.
- **Fuente 1:** `src_enfermeria_1` — ULADECH Católica - Plan de estudios de la Escuela Profesional de Enfermería v006 | https://www.uladech.edu.pe/wp-content/uploads/2023/08/plan_estudios_escuela_enfermeria.pdf | 2026-12-09
  - Versión del documento: proyecto educativo v006, código PE-EPE, implementación 04-06-2022, aprobado por Resolución Nº 0562-2022-CU-ULADECH Católica; plan de estudios V017. Tipo: plan de estudios (sin perfil).
- **Fuente 2:** `src_enfermeria_2` — Minedu CNOF - Programa de estudios Enfermería técnica | https://cdn.www.gob.pe/uploads/document/file/6784707/5877945-catalogo-de-enfermeria-tecnica.pdf?v=1723756074 | 2026-12-09
  - Versión del documento: código Q3286-3-003; el PDF cita "RVM N° 178-MINEDU, anexo A" (sin año en el texto; el resto del catálogo de esa serie cita RVM N.° 178-2018-MINEDU). El listado de gob.pe no muestra una versión posterior. Tipo: CNOF.
- **Responsable de la ficha:** IMPL (Claude Code), T01
- **Revisado por:** pendiente (REV y revisión humana)

---

## 3. `administracion`

- **Carrera (id Prolog):** `administracion`
- **Nombre visible:** Administración
- **Institución(es) / ciudad:** ULADECH Católica, Chimbote (`src_administracion_1`); Minedu, Catálogo Nacional de la Oferta Formativa, alcance nacional (`src_administracion_2`).
- **Intereses y pesos:** `gestion-0.7, matematica-0.15, comunicacion-0.15`
  - `gestion-0.7`: el objetivo II es la gestión de las organizaciones; la competencia específica c es planificar, organizar, dirigir y controlar sus procesos; el perfil de egreso (puntos 1, 4 y 5) gira en torno a la gestión de procesos (§1.4, §1.6 y §1.8, pág. 11–13) (`src_administracion_1`).
  - `matematica-0.15`: el perfil de ingreso pide conocimientos básicos de Matemática (§1.7, pág. 13); el plan incluye Matemática y lógica, Contabilidad I, Matemática financiera I–II y Estadística (pág. 14–15), en parte **inferido de nombres de curso** (`src_administracion_1`).
  - `comunicacion-0.15`: la competencia genérica F es desarrollar habilidades de comunicación e información (§1.5, pág. 12); el plan incluye Comunicación oral y escrita y Marketing empresarial (pág. 14–15) (`src_administracion_1`).
- **Habilidades (3):** `organizacion_liderazgo, trabajo_equipo, comunicacion_oral`
  - `organizacion_liderazgo`: la competencia específica c pide dirigir procesos "demostrando liderazgo, habilidad como estratega" (§1.6, pág. 12); curso Liderazgo empresarial (pág. 15) (`src_administracion_1`).
  - `trabajo_equipo`: el perfil de ingreso pide actitud de liderazgo y trabajo en equipo; el objetivo I y la competencia genérica D lo reiteran (§1.4, §1.5 y §1.7, pág. 11–13) (`src_administracion_1`).
  - `comunicacion_oral`: la competencia genérica F (habilidades de comunicación) y la específica c (capacidad para relacionarse con las personas) (§1.5 y §1.6, pág. 12); curso Comunicación oral y escrita (pág. 14) (`src_administracion_1`).
- **Metas relacionadas:** `emprender, investigar`
  - `emprender`: la competencia específica f se basa en el emprendimiento, el perfil de egreso (punto 3) implementa proyectos para generar empresas y el perfil de ingreso pide interés por el emprendimiento (§1.6–§1.8, pág. 12–13) `[abierta 2026-12-09]`.
  - `investigar`: la competencia específica e (diseña y ejecuta investigación científica) y el perfil de egreso, punto 4 (propone mejoras a través de la investigación) (§1.6 y §1.8, pág. 12–13) `[abierta 2026-12-09]`.
- **Rutas formativas:** `universitaria, tecnica`
  - `universitaria`: escuela profesional universitaria de pregrado en ULADECH Católica (`src_administracion_1`, portada) `[abierta 2026-12-09]`.
  - `tecnica`: programa de nivel Profesional técnico "Gestión administrativa", código M2982-3-001 (`src_administracion_2`, PDF p. 1–2) `[abierta 2026-12-09]`.
- **Movilidad:** `peru`
  - **Respaldo:** `peru`: escuela ubicada en Chimbote (`src_administracion_1`, portada) `[abierta 2026-12-09]`. `extranjero`: no se escribe; el curso Finanzas internacionales y el idioma extranjero no son movilidad.
- **Fuente 1:** `src_administracion_1` — ULADECH Católica - Proyecto educativo de la Escuela Profesional de Administración v006 | https://www.uladech.edu.pe/wp-content/uploads/2023/04/proyecto_educativo_escuela_administracion.pdf | 2026-12-09
  - Versión del documento: v006, código PE-EPA, implementación 04-06-2022, aprobado por Resolución Nro 0556-2022-CU-ULADECH Católica. Tipo: perfil de ingreso y egreso, competencias y plan de estudios.
- **Fuente 2:** `src_administracion_2` — Minedu CNOF - Programa de estudios Gestión administrativa | https://cdn.www.gob.pe/uploads/document/file/6790743/5881960-catalogo-de-gestion-administrativa.pdf?v=1723840864 | 2026-12-09
  - Versión del documento: código M2982-3-001, catálogo aprobado por RVM N.° 178-2018-MINEDU (anexo A). El listado de gob.pe no muestra una versión posterior. Tipo: CNOF.
- **Responsable de la ficha:** IMPL (Claude Code), T01
- **Revisado por:** pendiente (REV y revisión humana)

---

## 4. `comunicacion_social`

- **Carrera (id Prolog):** `comunicacion_social` (el id `comunicacion` se descarta porque colisiona con el átomo de área `comunicacion`)
- **Nombre visible:** Ciencias de la Comunicación (denominación de la fuente; confirmado por el COORD)
- **Institución(es) / ciudad:** Universidad Nacional San Luis Gonzaga (UNICA), Ica (`src_comunicacion_social_1`). **Nota:** la atribución a UNICA se apoya en el dominio `unica.edu.pe` y en el propio texto, que nombra a la UNICA (PDF p. 26: "el rol de la UNICA en el desarrollo de la Región de Ica"; también PDF p. 91 y 113–118). El nombre completo "San Luis Gonzaga" no aparece en el texto extraíble. No respalda oferta en Nuevo Chimbote.
- **Intereses y pesos:** `comunicacion-0.65, gestion-0.2, arte_diseno-0.15`
  - `comunicacion-0.65`: el objetivo general forma expertos en información, publicidad y medios (prensa, cine, radio, televisión y web), y las competencias profesionales tratan procesos y productos comunicativos (§1.1 y §2.2.2, PDF p. 9–11).
  - `gestion-0.2`: un objetivo académico es diseñar, dirigir y ejecutar planes y proyectos comunicacionales en organizaciones; las competencias profesionales incluyen gestionar acciones comunicacionales y evaluar la gestión por resultados (§1.2 y §2.2.2, PDF p. 9–11).
  - `arte_diseno-0.15`: el referente nacional citado incluye diseñar y editar material promocional e identidad visual (§1.3 a, PDF p. 9).
- **Habilidades (3):** `comunicacion_oral, trabajo_equipo, creatividad`
  - `comunicacion_oral`: competencia general: comunica información, propuestas y opiniones de forma clara, oral y escrita (§2.2.1, PDF p. 10).
  - `trabajo_equipo`: competencia general: integra los recursos del grupo en un trabajo comprometido y colaborativo (§2.2.1, PDF p. 10).
  - `creatividad`: la misma competencia general califica ese trabajo como creativo, y el aprendizaje basado en problemas se describe como promotor de la creatividad (§2.2.1 y §4.1 a, PDF p. 10–11).
- **Metas relacionadas:** `emprender, investigar`
  - `emprender`: el objetivo general dice que podrán establecer su propia empresa y un objetivo académico forma profesionales emprendedores (§1.1 y §1.2, PDF p. 9) `[abierta 2026-12-09]`.
  - `investigar`: objetivo académico: forma profesionales que desarrollen investigación científica y tecnológica (§1.2, PDF p. 9) `[abierta 2026-12-09]`.
- **Rutas formativas:** `universitaria`
  - `universitaria`: otorga Bachiller en Ciencias de la Comunicación y título de Licenciado (§1.3–§1.4, PDF p. 10) `[abierta 2026-12-09]`. `tecnica`: no se escribe (sin programa CNOF localizado).
- **Movilidad:** `peru`
  - **Respaldo:** `peru`: programa de una universidad nacional peruana (UNICA, Ica; atribución por dominio y por el texto, PDF p. 26) `[abierta 2026-12-09]`. `extranjero`: no se escribe; las "referencias internacionales" (§1.3 b) son referentes curriculares, no movilidad.
- **Fuente 1:** `src_comunicacion_social_1` — Plan de estudios del Programa Académico de Ciencias de la Comunicación P08 2021 (UNICA) | https://www.unica.edu.pe/cctya/info/estudios/2021/P08%20-%20Plan%202021.pdf | 2026-12-09
  - Versión del documento: Plan 2021, código P08, basado en el anexo 01 de la RCD N° 043-SUNEDU. Atribución a UNICA por dominio y por el texto (PDF p. 26, 91 y 113–118 nombran a la UNICA). Tipo: perfil del estudiante y del egresado, y plan de estudios.
- **Fuente 2 (opcional):** ninguna (ver Hallazgos del cierre de T01).
- **Responsable de la ficha:** IMPL (Claude Code), T01
- **Revisado por:** pendiente (REV y revisión humana)

---

## 5. `diseno_grafico`

- **Carrera (id Prolog):** `diseno_grafico`
- **Nombre visible:** Diseño Profesional Gráfico
- **Institución(es) / ciudad:** Universidad Tecnológica del Perú (UTP), Lima, campus Lima Centro y Lima Norte (`src_diseno_grafico_1`); Minedu, Catálogo Nacional de la Oferta Formativa, alcance nacional (`src_diseno_grafico_2`). No respalda oferta en Nuevo Chimbote.
- **Intereses y pesos:** `arte_diseno-0.7, comunicacion-0.15, informatica-0.15`
  - `arte_diseno-0.7`: la sección "¿Qué aprenderás?" se centra en comunicación visual, diseño gráfico y diseño en movimiento; la de "¿Qué hace un Diseñador Profesional Gráfico?" en logotipos, identidad de marca, publicaciones y envases (`src_diseno_grafico_1`).
  - `comunicacion-0.15`: la comunicación visual se presenta como forma de comunicar ideas y mensajes; la malla incluye Fundamentos de la comunicación audiovisual y Publicidad y marketing (`src_diseno_grafico_1`, en parte **inferido de nombres de curso**); la unidad de competencia 1 del programa técnico trabaja según objetivos de comunicación (`src_diseno_grafico_2`, PDF p. 2).
  - `informatica-0.15`: la sección "Tecnologías digitales" enseña software de diseño, ilustración y animación; la malla incluye Digitalización 1–2, IA + Data y Diseño gráfico interactivo (`src_diseno_grafico_1`, en parte **inferido de nombres de curso**).
- **Habilidades (3):** `creatividad, organizacion_liderazgo, trabajo_equipo`
  - `creatividad`: "¿Qué hace...?": desarrolla ideas creativas y conceptos visuales (`src_diseno_grafico_1`); la unidad de competencia 1 del programa técnico parte de conceptualizar la propuesta creativa (`src_diseno_grafico_2`, PDF p. 2).
  - `organizacion_liderazgo`: "Diseño estratégico": conceptos para dirigir un equipo de diseño y arte; "¿Qué hace...?": administra el proceso de diseño y cumple plazos; malla: Gestión y presupuestos (`src_diseno_grafico_1`).
  - `trabajo_equipo`: "¿Qué hace un Diseñador Profesional Gráfico?": desarrolla conceptos visuales "trabajando en estrecha colaboración con clientes o equipos creativos"; "Diseño estratégico" incluye la revisión de pares (`src_diseno_grafico_1`). Excepción documentada D29: cuarta carrera con esta habilidad.
- **Metas relacionadas:** `innovar_tecnologia`
  - `innovar_tecnologia`: "¿Por qué estudiar...?", punto 5: incorpora inteligencia artificial para desarrollar soluciones innovadoras; malla: Taller de innovación multidisciplinar (`src_diseno_grafico_1`) `[abierta 2026-12-09]`.
- **Rutas formativas:** `universitaria, tecnica`
  - `universitaria`: otorga Bachiller Universitario y título de Licenciado en Diseño Profesional Gráfico (`src_diseno_grafico_1`, "Grados y títulos") `[abierta 2026-12-09]`.
  - `tecnica`: programa de nivel Profesional técnico "Diseño Gráfico", código M2974-3-003 (`src_diseno_grafico_2`, PDF p. 1–2) `[abierta 2026-12-09]`.
- **Movilidad:** `peru`
  - **Respaldo:** `peru`: campus Lima Centro y Lima Norte (`src_diseno_grafico_1`) `[abierta 2026-12-09]`. `extranjero`: no se escribe; la única mención es una frase promocional ligada a aprender inglés, que no es respaldo explícito (decisión del COORD, ver Hallazgos del cierre).
- **Fuente 1:** `src_diseno_grafico_1` — UTP - Diseño Profesional Gráfico, página de la carrera | https://utp.edu.pe/pregrado/facultad-de-comunicaciones/diseno-profesional-grafico | 2026-12-09
  - Versión del documento: página web sin fecha visible; redirige a `https://www.utp.edu.pe/...`. Incluye la malla curricular en el cuerpo de la página. Tipo: página oficial de la carrera (qué hace, qué aprenderás, malla).
- **Fuente 2:** `src_diseno_grafico_2` — Minedu CNOF - Programa de estudios Diseño Gráfico | https://cdn.www.gob.pe/uploads/document/file/6785558/5878446-catalogo-de-diseno-grafico.pdf?v=1723762032 | 2026-12-09
  - Versión del documento: código M2974-3-003, catálogo aprobado por RVM N.° 049-2022-MINEDU (anexo A). El listado de gob.pe no muestra una versión posterior. Tipo: CNOF.
- **Responsable de la ficha:** IMPL (Claude Code), T01
- **Revisado por:** pendiente (REV y revisión humana)

---

## Tabla resumen (para transcribir a `catalogo.pl` en T02)

| id | perfil_interes | perfil_habilidad | metas | rutas | movilidad | fuentes |
|---|---|---|---|---|---|---|
| ing_sistemas | [informatica-0.5, gestion-0.35, matematica-0.15] | [analisis_logico, programacion_tecnica, trabajo_equipo] | innovar_tecnologia, investigar | universitaria, tecnica | peru | src_ing_sistemas_1, src_ing_sistemas_2 |
| enfermeria | [ciencias_naturales-0.8, comunicacion-0.2] | [comunicacion_oral, organizacion_liderazgo, analisis_logico] | ayudar_personas, investigar | universitaria, tecnica | peru | src_enfermeria_1, src_enfermeria_2 |
| administracion | [gestion-0.7, matematica-0.15, comunicacion-0.15] | [organizacion_liderazgo, trabajo_equipo, comunicacion_oral] | emprender, investigar | universitaria, tecnica | peru | src_administracion_1, src_administracion_2 |
| comunicacion_social | [comunicacion-0.65, gestion-0.2, arte_diseno-0.15] | [comunicacion_oral, trabajo_equipo, creatividad] | emprender, investigar | universitaria | peru | src_comunicacion_social_1 |
| diseno_grafico | [arte_diseno-0.7, comunicacion-0.15, informatica-0.15] | [creatividad, organizacion_liderazgo, trabajo_equipo] | innovar_tecnologia | universitaria, tecnica | peru | src_diseno_grafico_1, src_diseno_grafico_2 |

### Fuentes (para `fuente_doc/4`)

| id | título | URL | fecha de consulta |
|---|---|---|---|
| src_ing_sistemas_1 | ULADECH Católica - Proyecto educativo de la Escuela Profesional de Ingeniería de Sistemas v006 | https://www.uladech.edu.pe/wp-content/uploads/2023/04/proyecto_educativo_escuela_sistemas.pdf | 2026-12-09 |
| src_ing_sistemas_2 | Minedu CNOF - Programa de estudio Desarrollo de soluciones de tecnologías de la información | https://cdn.www.gob.pe/uploads/document/file/6314589/5550391-programa-de-estudio-de-desarrollo-de-sistemas-de-informacion.pdf?v=1786381600 | 2026-12-09 |
| src_enfermeria_1 | ULADECH Católica - Plan de estudios de la Escuela Profesional de Enfermería v006 | https://www.uladech.edu.pe/wp-content/uploads/2023/08/plan_estudios_escuela_enfermeria.pdf | 2026-12-09 |
| src_enfermeria_2 | Minedu CNOF - Programa de estudios Enfermería técnica | https://cdn.www.gob.pe/uploads/document/file/6784707/5877945-catalogo-de-enfermeria-tecnica.pdf?v=1723756074 | 2026-12-09 |
| src_administracion_1 | ULADECH Católica - Proyecto educativo de la Escuela Profesional de Administración v006 | https://www.uladech.edu.pe/wp-content/uploads/2023/04/proyecto_educativo_escuela_administracion.pdf | 2026-12-09 |
| src_administracion_2 | Minedu CNOF - Programa de estudios Gestión administrativa | https://cdn.www.gob.pe/uploads/document/file/6790743/5881960-catalogo-de-gestion-administrativa.pdf?v=1723840864 | 2026-12-09 |
| src_comunicacion_social_1 | Plan de estudios del Programa Académico de Ciencias de la Comunicación P08 2021 (UNICA) | https://www.unica.edu.pe/cctya/info/estudios/2021/P08%20-%20Plan%202021.pdf | 2026-12-09 |
| src_diseno_grafico_1 | UTP - Diseño Profesional Gráfico, página de la carrera | https://utp.edu.pe/pregrado/facultad-de-comunicaciones/diseno-profesional-grafico | 2026-12-09 |
| src_diseno_grafico_2 | Minedu CNOF - Programa de estudios Diseño Gráfico | https://cdn.www.gob.pe/uploads/document/file/6785558/5878446-catalogo-de-diseno-grafico.pdf?v=1723762032 | 2026-12-09 |

Metas sin carrera relacionada: `estabilidad_laboral` y `buen_ingreso`. Siguen siendo átomos válidos (§1), pero ninguna fuente abierta las respalda de forma explícita y sin cifras. El backend (T04) debe tratarlas como "meta sin datos en el catálogo".

Movilidad `extranjero`: ninguna carrera la respalda. Todas las carreras llevan solo `peru`.
