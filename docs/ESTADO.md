# ESTADO del proyecto

**Fuente de verdad del estado.** Vive en el repo y se actualiza **siempre, antes del commit** de cada ticket. Tras el push se copia a mano al Proyecto de Claude, reemplazando la copia anterior. Regla completa en `FLUJO.md`, sección 4.

**Última sincronización:** T04 CERRADO · 2026-12-09

**Estados:** `PENDIENTE` · `EN CURSO` · `EN REVISIÓN` · `CAMBIOS` · `CERRADO`

| Ticket | Nombre | Estado | Rev | Ronda |
|---|---|---|---|---|
| T00 | Preparación del repo y del entorno | CERRADO | ligera | 1 |
| T01 | Catálogo: 5 carreras con fuentes | CERRADO | ligera + humana | 1 |
| T02 | Núcleo Prolog | CERRADO | completa | 2 |
| T03 | Esqueleto LangGraph, estado y persistencia | CERRADO | ligera | 2 |
| T04 | Agentes especialistas y supervisor (sin Gemini) | CERRADO | completa | 2 |
| T05 | Frontend v1 y Hito 1 | PENDIENTE | ligera | — |
| T06 | Integración con Gemini | PENDIENTE | completa | — |
| T07 | Robustez, seguridad y observabilidad | PENDIENTE | ligera | — |
| T08 | Frontend final y reinicio | PENDIENTE | ligera + humana | — |
| T09 | Empaquetado y documentación | PENDIENTE | ligera | — |
| T10 | Evaluación y cierre | PENDIENTE | completa | — |

## Ticket actual
T05 · Frontend v1 y Hito 1 · PENDIENTE (siguiente).

## Deuda técnica abierta
- MENOR · T00 · `PYTHON_MINIMO` vive en `scripts/verificar_entorno.py` y no en `settings.py` (justificado: se comprueba antes de importar settings).
- MENOR · T01 · Fuentes más sólidas para Enfermería (solo plan de estudios), Comunicación (UNICA, Ica) y Diseño (UTP, Lima, sin fecha visible); tras T02, si sobra tiempo.
- MENOR · T06 · (T04 R9) El extractor de respaldo no distingue dudas ni frases rebuscadas: «no sé si me gusta la química» da 3, «no dibujo nada bien pero me gusta» da 0 y «nada más» como respuesta a una aclaración de nivel da 0 (la frase de cierre solo se aplica sin pendiente). Lo cubre Gemini en T06; revisar también los chips de aclaración.
- MENOR · T06 · (T04 R11) Matices dentro de una misma área: gana la última mención con nivel, así que «me gusta la química y la biología no» da `ciencias_naturales 0`, «las finanzas no, los negocios sí» da `gestion 0` y «me gusta la química pero no tanto» da 3 (el «no tanto» queda en otra cláusula). Lo cubre Gemini en T06, con chips.
- MENOR · T06 · El extractor de respaldo es léxico: no entiende sinónimos fuera de la lista ni la negación en contexto («no quiero emprender» registra la meta). La tabla frase → niveles de `test_extractor_respaldo.py` sirve de regresión para comparar Gemini con el respaldo.
- MENOR · T06 · `build_graph` usa `ExtractorPalabrasClave` por defecto; al integrar Gemini, inyectar el extractor de forma explícita.
- MENOR · T06 · Verificar con el SDK instalado si el esquema exige tipos en minúscula (los bloques de §5 usan `OBJECT`; no se tocaron).
- MENOR · T06 · (T03 R6) El valor `"off"` de `ia_estado`/`gemini` está repetido en `GEMINI_SIN_CLIENTE` e `IA_ESTADO_INICIAL` (`main.py`) e `IA_ESTADO_OFF` (`redactor.py`); unificar en una constante de `settings.py` o un `StrEnum` cuando T06 introduzca el estado real.
- MENOR · T07 · (T04) `entrada.texto` queda en el checkpoint SQLite y `propuestas[*].extraccion` guarda fragmentos del estudiante (`actividad_concreta`, `evidencia`); decidir si se limpian al cerrar el turno (principio 9).
- MENOR · T07 · (T04) `razonar_prolog` lanza un `swipl` por cada turno de especialista (~100–300 ms) solo para la cobertura informativa; limitarlo a turnos con registro si la latencia molesta.
- MENOR · T07 · (T04) Las fases y acciones en `templates.py` son `str` literales porque `templates` (servicios) no importa `graph/state.py`; valorar mover `Fase` y `Accion` a un módulo neutral.
- MENOR · T07 · (T03 R7) Un cuerpo JSON con UTF-8 inválido responde `400 {"detalle": "There was an error parsing the body"}` (HTTPException interno de FastAPI, sin eco): mapearlo a `MENSAJE_PETICION_INVALIDA` o documentar el 400 en CONTRATO §6.
- MENOR · T07 · (T03 R8) `test_delete_concurrente_con_turnos_no_deja_candado` no fuerza el entrelazado (orden de `asyncio.gather` no determinista); convertir los escenarios con `asyncio.Event` del revisor en tests deterministas.

## Bloqueos
(ninguno)

## Última sesión
2026-12-09 · T04 · CERRADO. Agente real sin Gemini: `atomos.py` y `validator.py` (lista blanca), `ExtractorPalabrasClave` (segmentos, herencia y negación antepuesta y pospuesta), `decidir()` puro, `presentacion.py` puro, `templates.py` con chips por fase y `resultados` en la API.
Revisión completa: ronda 1 y ronda 2 con CAMBIOS_REQUERIDOS (R1–R8); corrección extra de R8 y R10 con verificación dirigida APROBADO (D53). 448 tests, ruff limpio, CI de Linux en verde; A1 por API con swipl real (base 0.7229).
Documentos: CONTRATO §5, §6 y §7; ARQUITECTURA (flujo, grafo, estado, BDI). Decisiones D43–D55. Siguiente: T05.

## Mapa del código

Una fila por archivo o carpeta. El implementador actualiza las filas que toca en cada ticket; el coordinador la usa para dar rutas exactas en el prompt P1; el revisor comprueba que el diff coincide con el mapa. Así nadie recorre el proyecto entero. Estados: `PLANEADO` · `CREADO` · `ESTABLE`. En "Ticket", `T03→T04` significa creado como esqueleto en T03 y completado en T04.

| Ruta | Responsabilidad | Ticket | Estado |
|---|---|---|---|
| `scripts/verificar_entorno.py` | Comprueba Python, swipl, git, clave y modelo | T00 | ESTABLE |
| `.github/workflows/ci.yml` | Corre `ruff`, `pytest` y `verificar_entorno.py --sin-red` (Python 3.13, SWI-Prolog por PPA) | T00 | ESTABLE |
| `requirements.txt`, `.env.example` | Dependencias ancladas (T03: `langgraph-checkpoint`, `aiosqlite`) y variables de entorno (T03: `RUTA_SESIONES`, `RECURSION_LIMIT`) | T00, T03 | ESTABLE |
| `requirements-dev.txt` | Dependencias de desarrollo y CI ancladas (`pytest`, `pytest-asyncio`, `ruff`) | T00 | ESTABLE |
| `pyproject.toml` | Configuración de `ruff` y `pytest` (imports `backend.app.*` desde la raíz; `testpaths` incluye `prolog/tests`) | T00, T02 | ESTABLE |
| `.gitignore`, `.gitattributes` | Archivos ignorados (secretos, SQLite, temporales, `traspasos/`) y finales de línea LF | T00 | ESTABLE |
| `backend/tests/test_humo.py` | Humo: imports, estructura de carpetas, `.env.example`, versiones exactas | T00 | ESTABLE |
| `scripts/exportar_grafo.py` | Regenera `docs/grafo.md` desde el grafo compilado (`get_graph(xray=True)`) | T03 | ESTABLE |
| `docs/catalogo/fichas.md` | Fichas de las 5 carreras con fuentes (pesos de `ing_sistemas` ajustados en T02, D35) | T01, T02 | ESTABLE |
| `prolog/catalogo.pl` | Datos: carreras, perfiles, metas, rutas, movilidad, fuentes, `cobertura_minima/1`, `nivel_maximo/1` | T02 | ESTABLE |
| `prolog/intereses.pl` | `evidencia_interes/5`, `puntaje_interes/4` | T02 | ESTABLE |
| `prolog/habilidades.pl` | `evidencia_habilidad/4`, `puntaje_habilidad/4` | T02 | ESTABLE |
| `prolog/contexto.pl` | `movilidad_ok/2`, `evaluar_contexto/5` (meta, formacion, movilidad) | T02 | ESTABLE |
| `prolog/integrador.pl` | `base_vocacional/7` y `ejecutar_evaluacion/1` (salida D33 en UTF-8) | T02 | ESTABLE |
| `prolog/tests/` | `perfiles/p1..p7.pl`, `esperado.json` y `test_nucleo.py` (pytest lanza `swipl` con el comando D34) | T02 | ESTABLE |
| `backend/app/settings.py` | Configuración desde entorno y constantes (Prolog, API, grafo, textos de error; `ruta_sesiones`, `recursion_limit`; T04: constantes BDI y de presentación) | T00→T04 | ESTABLE |
| `backend/app/errores.py` | Jerarquía de excepciones propias (`ErrorVocAccion`, `ErrorProlog`, `ErrorGemini`, `ErrorValidacion`) | T03 | ESTABLE |
| `backend/app/puertos.py` | Protocols (`Extractor`, `Redactor`, `EvaluadorProlog`), `ResultadoEvaluacion` y contenedor `Dependencias` (extractor opcional: por defecto `ExtractorPalabrasClave`) | T03→T04 | ESTABLE |
| `backend/app/log_config.py` | Logging `clave=valor`, sin texto del estudiante | T03→T07 | CREADO |
| `backend/app/main.py` | `crear_app`, lifespan (SQLite + checkpointer estricto), candados por sesión, endpoints `/sesion`, `/mensaje` (chips reales; `resultados` solo al mostrarlos), `/salud`, errores `{"detalle"}` sin eco; sin lógica de negocio | T03→T08 | CREADO |
| `backend/app/prolog_runner.py` | `PrologRunner`: forma de los hechos, `swipl` en `to_thread`, temporal con uuid (fallo de escritura → `ErrorProlog`), parseo D33 | T03 | ESTABLE |
| `backend/app/graph/state.py` | `VocState` (T04: `control`), `Fase`, `Accion` y reductores `merge_dict`, `union` | T03→T04 | ESTABLE |
| `backend/app/graph/build.py` | `build_graph`, registro `AGENTES` (constructores `(deps) -> subgrafo`), nodo `presentacion`, `config_turno` | T03→T04 | ESTABLE |
| `backend/app/graph/entrada.py` | Sanitiza el texto, valida el chip contra los ofrecidos, BIENVENIDA→INTERESES con entrada; `ruta_por_fase` (vacía → integrador) | T03→T04 | ESTABLE |
| `backend/app/graph/agentes/*.py` | Fábrica única `crear_subgrafo` (`extraer → validar → razonar_prolog → proponer`) y `cambia_lo_registrado` en `__init__.py`; cada agente aporta `percibir` (pura) y su conteo de cobertura | T03→T04 | ESTABLE |
| `backend/app/graph/integrador.py` | `decidir()` puro → `Decision`; el nodo solo la aplica; `ruta_por_accion` | T03→T04 | ESTABLE |
| `backend/app/graph/evaluar.py` | Nodo que llama a Prolog; ante fallo deja `resultados=None` (sin cambios en T04) | T03 | ESTABLE |
| `backend/app/graph/presentacion.py` | `presentar()` puro: orden, empates, desacuerdos con `nota`, cobertura, insuficientes y avisos (CONTRATO §6) | T04 | ESTABLE |
| `backend/app/graph/redactor.py` | Nodo redactor: mensaje y chips desde `templates.py` | T03→T06 | CREADO |
| `backend/app/atomos.py` | Fuente única de átomos, `METAS_SIN_DATOS`, movilidad del catálogo y carreras (id → nombre); `test_atomos` lo verifica contra `catalogo.pl` con swipl | T04 | ESTABLE |
| `backend/app/validator.py` | Lista blanca: `sanitizar_texto`, `validar_nivel` (clamp), `validar_extraccion`, `validar_chip` | T04 | ESTABLE |
| `backend/app/extractor_respaldo.py` | `ExtractorPalabrasClave` (`GEMINI_MODE=off`): palabras clave, cláusulas, segmentos (y/e/ni), herencia y negación de marcadores; `analizar`, `es_frase_de_cierre`, `nivel_expresado` (niveles libres) | T04 | ESTABLE |
| `backend/app/templates.py` | Textos de respaldo por acción y fase, nombres visibles, avisos y `chips_disponibles` | T04→T06 | CREADO |
| `backend/app/gemini_client.py` | Extractor y redactor Gemini, breaker, caché, modos | T06 | PLANEADO |
| `backend/tests/` | Tests unitarios, de grafo y de caída (T03: `test_prolog_runner`, `test_grafo`, `test_api`; T04: `test_atomos`, `test_validator`, `test_extractor_respaldo`, `test_decidir`, `test_presentacion`, `test_bdi`, `test_percepcion`) | T03→T07 | CREADO |
| `docs/grafo.md` | Diagrama Mermaid del grafo real (generado por `scripts/exportar_grafo.py`) | T03 | ESTABLE |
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
- D32 · 2026-12-09 · T02 · `evaluar_contexto(+E, ?C, -Dimension, -Valor, -Estado)` reemplaza a `compatible_contexto/5`: meta, formación y movilidad independientes (sin hecho del estudiante no hay línea); estados `coincide`, `no_registrado` y `sin_datos`; con `indistinto` es `coincide` si `movilidad_ok` y se muestra `indistinto` — antes, si faltaba un dato desaparecía todo el contexto.
- D33 · 2026-12-09 · T02 · Formato de salida: `CARRERA|id|nombre`, `VOCACIONAL|id|interes|habilidad|base|ni|nh`, `TRAZA|id|interes|area|valor|peso`, `TRAZA|id|habilidad|hab|valor|-`, `CONTEXTO|id|dimension|valor|estado` y `FUENTE|id_carrera|id_fuente|titulo|url|fecha` (todas las fuentes); en la API, `contexto:[{carrera,dimension,valor,estado}]` y `fuentes:[{carrera,id,titulo,url,fecha}]` — el nombre visible y las fuentes por carrera llegan de Prolog, sin duplicar el catálogo en el backend.
- D34 · 2026-12-09 · T02 · Un error de carga o de ejecución nunca termina con código 0: `swipl --on-error=status --on-warning=status -q -f none -F none -s … -g "ejecutar_evaluacion(e1)" -t halt` (validado con 11.0.2: inexistente y sintaxis rota → 1, objetivo que falla → 1, excepción → 2) — el backend distingue fallo de resultado vacío.
- D35 · 2026-12-09 · T02 · `ing_sistemas` pasa a `[informatica-0.5, gestion-0.35, matematica-0.15]` (habilidades sin cambios), justificado con el objetivo II, la competencia específica a y los cursos de gestión de la fuente; criterio del equipo (D31) — los 7 perfiles dan el ranking esperado.
- D36 · 2026-12-09 · T02 · El orden de los hechos de sesión es libre: los hechos intercalados no causan avisos ni error (cada especialista declara `discontiguous` los 5 predicados de sesión); `--on-warning=status` se mantiene — el estado de LangGraph acumula hechos en el orden de la conversación y un orden válido no es una entrada rota (revisión T02, R1; decisión del COORD).
- D37 · 2026-12-09 · T03 · `prolog_runner` usa `subprocess.run` (lista de argumentos, sin shell, timeout) dentro de `asyncio.to_thread` en lugar de `asyncio.create_subprocess_exec`; un fallo al escribir el temporal también es `ErrorProlog` — en Windows `create_subprocess_exec` exige el bucle Proactor y su cancelación es frágil; `run` mata y recoge el proceso al vencer el tiempo (probado: sin proceso ni temporal huérfano).
- D38 · 2026-12-09 · T03 · Checkpointer `AsyncSqliteSaver` con `JsonPlusSerializer(allowed_msgpack_modules=None)` (msgpack estricto), con test que lo fija — al leer solo deserializa tipos seguros; el estado solo tiene primitivos; sin tocar `os.environ`.
- D39 · 2026-12-09 · T03 · Un `asyncio.Lock` por sesión en `main.py`, solo para sesiones que existen en el checkpointer; la existencia se vuelve a comprobar dentro del candado y `DELETE` lo libera dentro del propio candado — dos turnos simultáneos de la misma sesión leerían el mismo checkpoint y se perdería uno (comprobado); los ids inexistentes no dejan entrada, y como los `session_id` son uuid del servidor nunca reutilizados, liberar no permite turnos simultáneos.
- D40 · 2026-12-09 · T03 · `recursion_limit` configurable (`RECURSION_LIMIT`, defecto 12; un turno usa 6 pasos del grafo padre) y pasado en cada invocación con `config_turno`; `RUTA_SESIONES` configurable y debe terminar en `.sqlite` — límite probado y base fuera del control de versiones.
- D41 · 2026-12-09 · T03 · API: toda respuesta de error es `{"detalle": <texto fijo>}` sin eco de la petición (422 de validación o JSON mal formado, 404 de sesión o ruta, 405, 500); `DELETE` responde 204; un fallo de Prolog es 200 con mensaje amable; `GET /sesion/{id}` devuelve `{session_id, fase, creencias}` (CONTRATO §6) — el estudiante nunca ve una traza ni su propio texto reflejado (revisión T03, R1).
- D42 · 2026-12-09 · T03 · Anclar `langgraph-checkpoint==4.3.2` y `aiosqlite==0.22.1` como dependencias directas — se importan en `main.py` (D15).
- D43 · 2026-12-09 · T04 · La entrada vacía, o un chip inválido o no ofrecido, va directo al integrador en cualquier fase, sin especialista ni swipl; el chip tiene prioridad sobre el texto — A11 y menos llamadas.
- D44 · 2026-12-09 · T04 · Un `pendiente` de nivel también se resuelve con texto que trae un nivel libre de la fase (`nivel_expresado`, acotado por D51); para `actividad_interes`, el texto solo cierra con una actividad del área, una negación (0) o una omisión — completa la regla del diseño para respuestas como "mucho".
- D45 · 2026-12-09 · T04 · Chips: con `actividad_interes` pendiente solo se ofrece `omitir`; en contexto, formación y movilidad desaparecen enteras al elegir un valor y las metas se ocultan una a una — el diseño no lo fijaba.
- D46 · 2026-12-09 · T04 · `chips_disponibles` vive en `templates.py` y lo usan `entrada` (validar) y `redactor` (mostrar) — "chip ofrecido" y "chip válido" son la misma lista.
- D47 · 2026-12-09 · T04 · `MAX_REPREGUNTAS = 2` (repreguntas por fase en `control.intentos[fase]`, solo con entrada no vacía) se separa de `MAX_ACLARACIONES = 2` (intentos del `pendiente`) — son dos contadores distintos del diseño.
- D48 · 2026-12-09 · T04 · La frase de cierre solo confirma si no hay `pendiente` abierto (con `pendiente`, "no" es negación, 0); `omitidos` recibe `habilidades` o `contexto` solo con omisión explícita, e `intereses` también al agotar las repreguntas sin áreas — evita confirmar por error y marcar omisiones no dichas.
- D49 · 2026-12-09 · T04 · `resultados` en la API se serializa con `response_model_exclude_unset`, no con `exclude_none` — `exclude_none` borraría `peso: null` y `nota: null` anidados.
- D50 · 2026-12-09 · T04 · Extractor de respaldo por segmentos (y/e/ni): los marcadores se heredan dentro de la cláusula, la negación antepuesta o pospuesta nunca da 2 o más y un segmento con negación propia no hereda; reglas en CONTRATO §5 — una negación ya no puede registrar un interés alto ni invertir el ranking (R1, R8).
- D51 · 2026-12-09 · T04 · Una aclaración solo se resuelve con un nivel libre (que no acompaña a otra mención) y una mención sin marcador no pisa un nivel registrado (salvo `desconocido`) — sin contagio entre menciones (R2, R6).
- D52 · 2026-12-09 · T04 · La omisión explícita es el mensaje entero; en habilidades la frase de cierre equivale a `continuar` — "paso tiempo pintando" no omite y "eso es todo" avanza (R4, R5).
- D53 · 2026-12-09 · T04 · Corrección extra de R8 y R10 tras la ronda 2, con verificación dirigida del revisor, como excepción autorizada por el COORD al máximo de 2 rondas (FLUJO §3.5) — la negación pospuesta invertía lo que decía el estudiante y el arreglo era local.
- D54 · 2026-12-09 · T04 · Avanzar de habilidades exige 3 niveles numéricos (`MIN_HABILIDADES_AVANCE = 3`), salvo omitir, continuar o 2 repreguntas — con 2 puede no salir ninguna carrera con núcleo vocacional.
- D55 · 2026-12-09 · T04 · Una mención en texto sin intensidad vale 3 (`NIVEL_MENCION_POSITIVA`); el nivel solo se pregunta con chip (área o habilidad sin nivel) o cuando el texto trae exactamente un área genérica (aclaración de actividad) — menos preguntas sin perder la aclaración donde hace falta.
