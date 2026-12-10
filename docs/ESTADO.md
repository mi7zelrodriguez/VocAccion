# ESTADO del proyecto

**Fuente de verdad del estado.** Vive en el repo y se actualiza **siempre, antes del commit** de cada ticket. Tras el push se copia a mano al Proyecto de Claude, reemplazando la copia anterior. Regla completa en `FLUJO.md`, sección 4.

**Última sincronización:** T01 CERRADO · 2026-12-09

**Estados:** `PENDIENTE` · `EN CURSO` · `EN REVISIÓN` · `CAMBIOS` · `CERRADO`

| Ticket | Nombre | Estado | Rev | Ronda |
|---|---|---|---|---|
| T00 | Preparación del repo y del entorno | CERRADO | ligera | 1 |
| T01 | Catálogo: 5 carreras con fuentes | CERRADO | ligera + humana | 1 |
| T02 | Núcleo Prolog | PENDIENTE | completa | — |
| T03 | Esqueleto LangGraph, estado y persistencia | PENDIENTE | ligera | — |
| T04 | Agentes especialistas y supervisor (sin Gemini) | PENDIENTE | completa | — |
| T05 | Frontend v1 y Hito 1 | PENDIENTE | ligera | — |
| T06 | Integración con Gemini | PENDIENTE | completa | — |
| T07 | Robustez, seguridad y observabilidad | PENDIENTE | ligera | — |
| T08 | Frontend final y reinicio | PENDIENTE | ligera + humana | — |
| T09 | Empaquetado y documentación | PENDIENTE | ligera | — |
| T10 | Evaluación y cierre | PENDIENTE | completa | — |

## Ticket actual
Ninguno (T01 cerrado; siguiente: T02).

## Deuda técnica abierta
- MENOR · T00 · `PYTHON_MINIMO` vive en `scripts/verificar_entorno.py` y no en `settings.py` (justificado: se comprueba antes de importar settings).
- MENOR · T01 (R3) → T02 · `movilidad_ok(indistinto, C)` solo funciona con `C` ligada; T02 lo blinda con `carrera(C)` y añade un test.
- MENOR · T01 · Fuentes más sólidas para Enfermería (solo plan de estudios), Comunicación (UNICA, Ica) y Diseño (UTP, Lima, sin fecha visible); tras T02, si sobra tiempo.
- MENOR · T06 · Verificar con el SDK instalado si el esquema exige tipos en minúscula (los bloques de §5 usan `OBJECT`; no se tocaron).
- DISEÑO · T02 · `compatible_contexto` exige meta, formación y movilidad a la vez: si falta uno de los tres, desaparece la compatibilidad de meta. Se decide al abrir T02.

## Bloqueos
(ninguno)

## Última sesión
2026-12-09 · T01 · IMPL (Opus): catálogo de 5 carreras en `docs/catalogo/fichas.md` (ing_sistemas, enfermeria, administracion, comunicacion_social, diseno_grafico), con 9 fuentes oficiales abiertas el 2026-12-09 y una tabla resumen para T02.
`CONTRATO.md`: §1 átomos CONGELADOS, §5 esquema de la fase intereses, §4 regla de `indistinto` (`movilidad_ok/2`), §0 fila 7. Decisiones D22–D31.
Revisión ligera + humana: APROBADO en la ronda 1 (0 bloqueantes, 0 importantes, 4 menores: R1–R3 corregidos y R4 en este cierre; R3 pasa a deuda de T02). 50 tests y ruff en verde.

## Mapa del código

Una fila por archivo o carpeta. El implementador actualiza las filas que toca en cada ticket; el coordinador la usa para dar rutas exactas en el prompt P1; el revisor comprueba que el diff coincide con el mapa. Así nadie recorre el proyecto entero. Estados: `PLANEADO` · `CREADO` · `ESTABLE`. En "Ticket", `T03→T04` significa creado como esqueleto en T03 y completado en T04.

| Ruta | Responsabilidad | Ticket | Estado |
|---|---|---|---|
| `scripts/verificar_entorno.py` | Comprueba Python, swipl, git, clave y modelo | T00 | ESTABLE |
| `.github/workflows/ci.yml` | Corre `ruff`, `pytest` y `verificar_entorno.py --sin-red` (Python 3.13, SWI-Prolog por PPA) | T00 | ESTABLE |
| `requirements.txt`, `.env.example` | Dependencias ancladas y variables de entorno | T00 | ESTABLE |
| `requirements-dev.txt` | Dependencias de desarrollo y CI ancladas (`pytest`, `pytest-asyncio`, `ruff`) | T00 | ESTABLE |
| `pyproject.toml` | Configuración de `ruff` y `pytest` (imports `backend.app.*` desde la raíz) | T00 | ESTABLE |
| `.gitignore`, `.gitattributes` | Archivos ignorados (secretos, SQLite, temporales, `traspasos/`) y finales de línea LF | T00 | ESTABLE |
| `backend/tests/test_humo.py` | Humo: imports, estructura de carpetas, `.env.example`, versiones exactas | T00 | ESTABLE |
| `docs/catalogo/fichas.md` | Fichas de las 5 carreras con fuentes | T01 | ESTABLE |
| `prolog/catalogo.pl` | Datos: carreras, perfiles, rutas, fuentes | T02 | PLANEADO |
| `prolog/intereses.pl` | `puntaje_interes/4` | T02 | PLANEADO |
| `prolog/habilidades.pl` | `puntaje_habilidad/4` | T02 | PLANEADO |
| `prolog/contexto.pl` | `compatible_contexto/5` | T02 | PLANEADO |
| `prolog/integrador.pl` | `base_vocacional/7` y `ejecutar_evaluacion/1` | T02 | PLANEADO |
| `prolog/tests/` | Perfiles ficticios y runner de pruebas | T02 | PLANEADO |
| `backend/app/settings.py` | Configuración desde entorno y constantes (`MAX_ACLARACIONES`, umbrales) | T00→T03 | CREADO |
| `backend/app/errores.py` | Jerarquía de excepciones propias | T03 | PLANEADO |
| `backend/app/puertos.py` | Protocols (`Extractor`, `Redactor`, `EvaluadorProlog`) y contenedor `Dependencias` | T03 | PLANEADO |
| `backend/app/log_config.py` | Logging estructurado | T03→T07 | PLANEADO |
| `backend/app/main.py` | Endpoints HTTP; sin lógica de negocio | T03→T08 | PLANEADO |
| `backend/app/prolog_runner.py` | Ejecuta `swipl` y parsea la salida | T03 | PLANEADO |
| `backend/app/graph/state.py` | `VocState` y reductores | T03 | PLANEADO |
| `backend/app/graph/build.py` | Construye el grafo con dependencias inyectadas | T03→T04 | PLANEADO |
| `backend/app/graph/entrada.py` | Sanitiza y elige agente según la fase | T03→T04 | PLANEADO |
| `backend/app/graph/agentes/*.py` | Subgrafos de intereses, habilidades y contexto | T03→T04 | PLANEADO |
| `backend/app/graph/integrador.py` | `decidir()` (función pura) y enrutamiento | T03→T04 | PLANEADO |
| `backend/app/graph/evaluar.py` | Nodo que llama a Prolog | T03→T04 | PLANEADO |
| `backend/app/graph/presentacion.py` | Empates, desacuerdos y cobertura (funciones puras) | T04 | PLANEADO |
| `backend/app/graph/redactor.py` | Nodo redactor | T03→T06 | PLANEADO |
| `backend/app/atomos.py` | Fuente única de átomos válidos | T04 | PLANEADO |
| `backend/app/validator.py` | Lista blanca, clamp y sanitización | T04 | PLANEADO |
| `backend/app/templates.py` | Textos de respaldo | T04 | PLANEADO |
| `backend/app/gemini_client.py` | Extractor y redactor Gemini, breaker, caché, modos | T06 | PLANEADO |
| `backend/tests/` | Tests unitarios, de grafo y de caída | T03→T07 | PLANEADO |
| `docs/grafo.md` | Diagrama Mermaid del grafo real | T03 | PLANEADO |
| `frontend/index.html`, `app.js`, `styles.css` | Interfaz de chat | T05→T08 | PLANEADO |
| `scripts/arrancar.ps1`, `scripts/arrancar.sh`, `README.md` | Arranque en un paso y guía de instalación | T09 | PLANEADO |

## Decisiones

Una línea por decisión: `ID · fecha · ticket · decisión — motivo`.

- D01 · 2026-12-08 · inicial · Prolog decide; Gemini solo traduce y redacta — trazabilidad y explicabilidad.
- D02 · 2026-12-08 · inicial · Arquitectura multiagente con LangGraph: tres especialistas como subgrafos y un integrador supervisor determinista (sin LLM) — estabilidad y requisito del curso. Pendiente de confirmar con el docente.
- D03 · 2026-12-08 · inicial · No usar `langgraph-supervisor` — su repositorio indica que ya no se mantiene activamente.
- D04 · 2026-12-08 · inicial · El sistema funciona con `GEMINI_MODE=off` — respaldo ante fallos de la API.
- D05 · 2026-12-08 · inicial · Flujo de tres roles (COORD, IMPL, REV) y un commit único por ticket — ver `FLUJO.md`.
- D06 · 2026-12-08 · inicial · Carreras iniciales (a confirmar en T01): Ing. de Sistemas, Administración, Comunicación, Enfermería, Diseño gráfico — cubren áreas distintas.
- D07 · 2026-12-08 · inicial · Documentación reducida a 5 documentos (`ARQUITECTURA`, `CONTRATO`, `PLAN`, `FLUJO`, `ESTADO`) más `CLAUDE.md`; cierres y revisiones en `traspasos/` (ignorado por git).
- D08 · 2026-12-09 · inicial · Un solo repo (monorepo): backend FastAPI y frontend vanilla en carpetas separadas, desacoplados por la API de `CONTRATO.md` — un solo equipo, 7 días; dos repos duplicarían CI, CORS y versionado sin beneficio.
- D09 · 2026-12-09 · inicial · Convenciones de nombres, capas y SOLID definidas en `ARQUITECTURA.md` (sección Convenciones); se verifican en cada revisión.
- D10 · 2026-12-09 · inicial · `ESTADO.md` se actualiza siempre antes del commit de cada ticket y, tras el push, se copia al Proyecto de Claude junto con los documentos estables que hayan cambiado; el coordinador comprueba la marca "Última sincronización" al abrir cada ticket. En los chats solo viajan prompts y resúmenes cortos.
- D11 · 2026-12-09 · inicial · Un solo chat por ticket y por rol: `[COORD]` de apertura a cierre; `[IMPL]` y `[REV]` en Claude Code.
- D12 · 2026-12-09 · inicial · Desarrollo en Windows 11 (PowerShell) con ruta con espacios; CI en Linux. Todo debe funcionar en ambos.
- D13 · 2026-12-09 · T00 · Python 3.13 en local y en CI — última versión con todas las ruedas disponibles en la máquina; 3.14 descartado por riesgo de ruedas binarias.
- D14 · 2026-12-09 · T00 · Imports desde la raíz como `backend.app.*` (pytest `pythonpath=["."]`, `--import-mode=importlib`; el verificador añade la raíz a `sys.path`) — coincide con `uvicorn backend.app.main:app` de CLAUDE.md; una sola raíz de import.
- D15 · 2026-12-09 · T00 · Solo se anclan con `==` las dependencias directas; las transitivas las resuelve pip — el ticket pide versiones exactas de los directos; anclar con lock completo se deja para T09 si hace falta reproducibilidad total.
- D16 · 2026-12-09 · T00 · Temporales de Prolog en el directorio temporal del sistema (`tempfile`) con prefijo `vocaccion_`; `.gitignore` ignora `vocaccion_*.pl` como defensa — no ensucia el repo.
- D17 · 2026-12-09 · T00 · SWI-Prolog en CI desde el PPA oficial `swi-prolog/stable` — misma versión (11.0.2) que en local; el apt de Ubuntu trae versiones más viejas.
- D18 · 2026-12-09 · T00 · Fecha límite domingo 13 de diciembre (máximo lunes 14). Calendario comprimido y recortes 1–3 de PLAN.md aplicados: sin paralelismo, script de arranque en lugar de Docker y "Reiniciar" en lugar de la corrección puntual (se eliminan /corregir, la fase CORRECCION y APLICAR_CORRECCION) — plazo.
- D19 · 2026-12-09 · T00 · Revisión completa solo en T02, T04, T06 y T10; el resto es ligera — plazo.
- D20 · 2026-12-09 · T00 · La clave y el modelo de Gemini son obligatorios solo con GEMINI_MODE=live; con off o mock solo avisan. Se permite subir la rama del ticket para correr la CI y se borra tras el squash — principio de funcionamiento sin Gemini y CI verificable antes de aprobar.
- D21 · 2026-12-09 · T00 · Modelos Gemini: GEMINI_MODEL=gemini-3.5-flash-lite y GEMINI_MODEL_FALLBACK=gemini-3.1-flash-lite (estables; 500 RPD cada uno en el nivel gratuito según AI Studio el 2026-12-09); descartados 3.8 Flash y 4 Hydrogen (20 RPD) y Argon, Carbon y Neon (sin cuota gratuita) — cuota suficiente para pruebas y demo. Solo perfiles ficticios en live: el nivel gratuito permite a Google usar los datos para mejorar sus productos.
- D22 · 2026-12-09 · T01 · Ningún id de carrera puede coincidir con un átomo de §1: `comunicacion` pasa a `comunicacion_social` — evita ambigüedad en la lista blanca única (`atomos.py`).
- D23 · 2026-12-09 · T01 · `indistinto` es un valor solo del estudiante y nunca aparece en el catálogo; es compatible con cualquier carrera que tenga al menos un `soporta_movilidad` (CONTRATO §4, boceto `movilidad_ok/2`, sintaxis validada con swipl; T02 lo implementa y prueba) — sin esta regla nadie con `indistinto` obtiene contexto.
- D24 · 2026-12-09 · T01 · En el esquema de intereses (CONTRATO §5), `nivel` es INTEGER sin `minimum`/`maximum` y fuera de `required` — el backend hace clamp y pregunta el nivel con chips cuando falta; coherente con habilidades.
- D25 · 2026-12-09 · T01 · Fuentes sustitutas: dpaunt.edu.pe no resuelve, y el catálogo usa UNICA (Plan 2021) para comunicación y el plan de estudios de ULADECH para enfermería. UNS no se cita (portal SPA sin página citable) y su oferta queda solo en Hallazgos; la malla de UTP (404) tampoco — solo fuentes oficiales abiertas y leídas el 2026-12-09.
- D26 · 2026-12-09 · T01 · `buen_ingreso` y `estabilidad_laboral` se mantienen como átomos válidos sin carrera relacionada (ninguna fuente las respalda sin cifras); el sistema las entiende y responde que no hay datos respaldados. T04 debe cubrir la plantilla de "meta sin datos".
- D27 · 2026-12-09 · T01 · Ninguna carrera declara `extranjero` (sin respaldo explícito); el catálogo solo soporta `peru` y el contexto para `extranjero` responde "sin datos".
- D28 · 2026-12-09 · T01 · `programacion_tecnica` significa solo programar; cada átomo conserva un único significado en todo el catálogo — evita sesgar el ranking.
- D29 · 2026-12-09 · T01 · `trabajo_equipo` puede aparecer en hasta 4 carreras (las demás habilidades, en 1 a 3) — tiene respaldo explícito en 4 fuentes; el límite era una heurística de discriminación, no del contrato.
- D30 · 2026-12-09 · T01 · Nombre visible de `comunicacion_social`: "Ciencias de la Comunicación", el de la fuente; el id es solo técnico.
- D31 · 2026-12-09 · T01 · Los pesos de interés son criterio del equipo, respaldados cualitativamente por las fuentes y no tomados de ellas; múltiplos de 0.05 y 2 o 3 áreas por carrera por la cobertura mínima de §4 — T02 los pone a prueba con los 6 perfiles ficticios.
