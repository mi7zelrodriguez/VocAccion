# ESTADO del proyecto

**Fuente de verdad del estado.** Vive en el repo y se actualiza **siempre, antes del commit** de cada ticket. Tras el push se copia a mano al Proyecto de Claude, reemplazando la copia anterior. Regla completa en `FLUJO.md`, sección 4.

**Última sincronización:** ninguna (proyecto sin iniciar)

**Estados:** `PENDIENTE` · `EN CURSO` · `EN REVISIÓN` · `CAMBIOS` · `CERRADO`

| Ticket | Nombre | Estado | Rev | Ronda |
|---|---|---|---|---|
| T00 | Preparación del repo y del entorno | PENDIENTE | ligera | — |
| T01 | Catálogo: 5 carreras con fuentes | PENDIENTE | humana + REV | — |
| T02 | Núcleo Prolog | PENDIENTE | completa | — |
| T03 | Esqueleto LangGraph, estado y persistencia | PENDIENTE | completa | — |
| T04 | Agentes especialistas y supervisor (sin Gemini) | PENDIENTE | completa | — |
| T05 | Frontend v1 y Hito 1 | PENDIENTE | ligera | — |
| T06 | Integración con Gemini | PENDIENTE | completa | — |
| T07 | Robustez, seguridad y observabilidad | PENDIENTE | completa | — |
| T08 | Frontend final y corrección de datos | PENDIENTE | ligera + humana | — |
| T09 | Empaquetado y documentación | PENDIENTE | ligera | — |
| T10 | Evaluación y cierre | PENDIENTE | completa | — |

## Ticket actual
Ninguno.

## Deuda técnica abierta
(ninguna)

## Bloqueos
(ninguno)

## Última sesión
(sin sesiones todavía)

## Mapa del código

Una fila por archivo o carpeta. El implementador actualiza las filas que toca en cada ticket; el coordinador la usa para dar rutas exactas en el prompt P1; el revisor comprueba que el diff coincide con el mapa. Así nadie recorre el proyecto entero. Estados: `PLANEADO` · `CREADO` · `ESTABLE`. En "Ticket", `T03→T04` significa creado como esqueleto en T03 y completado en T04.

| Ruta | Responsabilidad | Ticket | Estado |
|---|---|---|---|
| `scripts/verificar_entorno.py` | Comprueba Python, swipl, git, clave y modelo | T00 | PLANEADO |
| `.github/workflows/ci.yml` | Corre `ruff` y `pytest` | T00 | PLANEADO |
| `requirements.txt`, `.env.example` | Dependencias ancladas y variables de entorno | T00 | PLANEADO |
| `docs/catalogo/fichas.md` | Fichas de las 5 carreras con fuentes | T01 | PLANEADO |
| `prolog/catalogo.pl` | Datos: carreras, perfiles, rutas, fuentes | T02 | PLANEADO |
| `prolog/intereses.pl` | `puntaje_interes/4` | T02 | PLANEADO |
| `prolog/habilidades.pl` | `puntaje_habilidad/4` | T02 | PLANEADO |
| `prolog/contexto.pl` | `compatible_contexto/5` | T02 | PLANEADO |
| `prolog/integrador.pl` | `base_vocacional/7` y `ejecutar_evaluacion/1` | T02 | PLANEADO |
| `prolog/tests/` | Perfiles ficticios y runner de pruebas | T02 | PLANEADO |
| `backend/app/settings.py` | Configuración desde entorno y constantes (`MAX_ACLARACIONES`, umbrales) | T03 | PLANEADO |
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
| `Dockerfile`, `README.md` | Empaquetado y guía de instalación | T09 | PLANEADO |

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
