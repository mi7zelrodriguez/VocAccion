# ESTADO del proyecto

**Fuente de verdad del estado.** Vive en el repo y se actualiza **siempre, antes del commit** de cada ticket. Tras el push se copia a mano al Proyecto de Claude, reemplazando la copia anterior. Regla completa en `FLUJO.md`, sección 4.

**Última sincronización:** T05 CERRADO · 2026-12-10

**Estados:** `PENDIENTE` · `EN CURSO` · `EN REVISIÓN` · `CAMBIOS` · `CERRADO`

| Ticket | Nombre | Estado | Rev | Ronda |
|---|---|---|---|---|
| T00 | Preparación del repo y del entorno | CERRADO | ligera | 1 |
| T01 | Catálogo: 5 carreras con fuentes | CERRADO | ligera + humana | 1 |
| T02 | Núcleo Prolog | CERRADO | completa | 2 |
| T03 | Esqueleto LangGraph, estado y persistencia | CERRADO | ligera | 2 |
| T04 | Agentes especialistas y supervisor (sin Gemini) | CERRADO | completa | 2 |
| T05 | Frontend v1 y Hito 1 | CERRADO | ligera | 2 |
| T06 | Integración con Gemini | PENDIENTE | completa | — |
| T05b | Completar habilidades | PENDIENTE | ligera | — |
| T07 | Robustez, seguridad y observabilidad | PENDIENTE | ligera | — |
| T08 | Frontend final y reinicio | PENDIENTE | ligera + humana | — |
| T09 | Empaquetado y documentación | PENDIENTE | ligera | — |
| T10 | Evaluación y cierre | PENDIENTE | completa | — |

## Ticket actual
Ninguno en curso. Siguiente: T06 (Integración con Gemini), luego T05b (D76).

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
- MENOR · T05b · (T05, hallazgo fuera de alcance) Avance con 2 niveles tras "Sin experiencia": con chips, habilidades avanza con solo 2 niveles numéricos si una se marca "Sin experiencia": la secuencia creatividad → sin experiencia, análisis lógico → 4, programación → 3 pasa a `CONTEXTO` (D54 exige 3 numéricos; avanza por otra condición de `decidir()`, probablemente las repreguntas). T05b lo resuelve al preguntar las 6 habilidades juntas; revisar la regla.
- MENOR · T08 · (T05) La cobertura cuenta trazas con nivel 0 ("basado en 3 áreas" cuando una vale 0) y "Por qué salió así" las muestra con `nivel 0`; el resumen ya las excluye de las columnas. Decidir si `presentacion` debe contarlas.
- MENOR · T08 · (T05) El primer lugar empatado se agrupa por la etiqueta `empate` de carreras consecutivas; con dos pares separados (A–B y C–D) el frontend uniría C al grupo. Exponer grupos de empate desde `presentacion` si llega a pasar.
- MENOR · T08 · (T05 R2 de la revisión) La comprobación «enviar redondo…» de `ajuste.mjs` (script fuera del repo) mide el fondo del botón antes de que acabe su transición de 180 ms y no comprueba el rojo con texto; el comportamiento es correcto. Si se reutiliza, esperar a `transitionend` y comparar con `--rojo`.
- MENOR · T08 · (T05) Navegadores: solo se probó Edge (Chromium); Brave solo en la comprobación del aviso con perfil limpio (el corte que vio el usuario no se reprodujo; arreglo defensivo D75); Firefox y Safari sin probar (en ellos "Cómo lo pensé" abre sin transición).
- MENOR · T07 · (T05) Al recargar la página se crea una sesión nueva; la anterior queda en SQLite hasta la limpieza por TTL de T07.
- MENOR · T07 · (T03 R8) `test_delete_concurrente_con_turnos_no_deja_candado` no fuerza el entrelazado (orden de `asyncio.gather` no determinista); convertir los escenarios con `asyncio.Event` del revisor en tests deterministas.

## Bloqueos
(ninguno)

## Última sesión
2026-12-10 · T05 · CERRADO (revisión APROBADO, ronda 2; más ajuste visual, corrección de paneles y pulido final autorizados por el COORD, D78). Interfaz de chat servida por FastAPI: marco fijo a la ventana con barra lateral, conversación, caja con botón enviar y panel "Tu perfil"; claro y oscuro recordados (contraste ≥ 4.5 medido en todos los pares texto/fondo); historial local; "Cómo lo pensé" con los pasos reales (`pasos.py`); resumen, detalle y PDF; instalable. `GET /etiquetas` con `carreras` y `pasos` en `/sesion` y `/mensaje`.
Verificado: pytest 519 passed, ruff limpio, CI de la rama en verde; Edge con playwright-core: `ronda2.mjs` 72/72, `ajuste.mjs` 74/74 y `aviso.mjs` (Edge y Brave), con `GEMINI_MODE=off` y `mock`; capturas en `traspasos/T05-capturas/`.
Documentos: CONTRATO §6, ARQUITECTURA (Frontend, `pasos.py`; R1 corregido), PLAN (orden T06 → T05b) y ESTADO. Decisiones D56–D78. Etiqueta `hito-1-sin-gemini`. Siguiente: T06, luego T05b.

## Mapa del código

Una fila por archivo o carpeta. El implementador actualiza las filas que toca en cada ticket; el coordinador la usa para dar rutas exactas en el prompt P1; el revisor comprueba que el diff coincide con el mapa. Así nadie recorre el proyecto entero. Estados: `PLANEADO` · `CREADO` · `ESTABLE`. En "Ticket", `T03→T04` significa creado como esqueleto en T03 y completado en T04.

| Ruta | Responsabilidad | Ticket | Estado |
|---|---|---|---|
| `scripts/verificar_entorno.py` | Comprueba Python, swipl, git, clave y modelo | T00 | ESTABLE |
| `.github/workflows/ci.yml` | Corre `ruff`, `pytest` y `verificar_entorno.py --sin-red` (Python 3.13, SWI-Prolog por PPA) | T00 | ESTABLE |
| `requirements.txt`, `.env.example` | Dependencias ancladas (T03: `langgraph-checkpoint`, `aiosqlite`) y variables de entorno (T03: `RUTA_SESIONES`, `RECURSION_LIMIT`) | T00, T03 | ESTABLE |
| `requirements-dev.txt` | Dependencias de desarrollo y CI ancladas (`pytest`, `pytest-asyncio`, `ruff`) | T00 | ESTABLE |
| `pyproject.toml` | Configuración de `ruff` y `pytest` (imports `backend.app.*` desde la raíz; `testpaths` incluye `prolog/tests`) | T00, T02 | ESTABLE |
| `.gitignore`, `.gitattributes` | Archivos ignorados (secretos, SQLite, temporales, `traspasos/`) y finales de línea LF (T05: `*.woff2 binary`; `*.sqlite-wal` y `*.sqlite-shm` ignorados) | T00, T05 | ESTABLE |
| `backend/tests/test_humo.py` | Humo: imports, estructura de carpetas, `.env.example`, versiones exactas | T00 | ESTABLE |
| `scripts/exportar_grafo.py` | Regenera `docs/grafo.md` desde el grafo compilado (`get_graph(xray=True)`) | T03 | ESTABLE |
| `docs/catalogo/fichas.md` | Fichas de las 5 carreras con fuentes (pesos de `ing_sistemas` ajustados en T02, D35) | T01, T02 | ESTABLE |
| `prolog/catalogo.pl` | Datos: carreras, perfiles, metas, rutas, movilidad, fuentes, `cobertura_minima/1`, `nivel_maximo/1` | T02 | ESTABLE |
| `prolog/intereses.pl` | `evidencia_interes/5`, `puntaje_interes/4` | T02 | ESTABLE |
| `prolog/habilidades.pl` | `evidencia_habilidad/4`, `puntaje_habilidad/4` | T02 | ESTABLE |
| `prolog/contexto.pl` | `movilidad_ok/2`, `evaluar_contexto/5` (meta, formacion, movilidad) | T02 | ESTABLE |
| `prolog/integrador.pl` | `base_vocacional/7` y `ejecutar_evaluacion/1` (salida D33 en UTF-8) | T02 | ESTABLE |
| `prolog/tests/` | `perfiles/p1..p7.pl`, `esperado.json` y `test_nucleo.py` (pytest lanza `swipl` con el comando D34) | T02 | ESTABLE |
| `backend/app/settings.py` | Configuración desde entorno y constantes (Prolog, API, grafo, textos de error; `ruta_sesiones`, `recursion_limit`; T04: constantes BDI y de presentación; T05: `DIR_FRONTEND`, `TIPOS_MIME_FRONTEND` con `.svg`, `.png` y `.webmanifest`) | T00→T05 | ESTABLE |
| `backend/app/errores.py` | Jerarquía de excepciones propias (`ErrorVocAccion`, `ErrorProlog`, `ErrorGemini`, `ErrorValidacion`) | T03 | ESTABLE |
| `backend/app/puertos.py` | Protocols (`Extractor`, `Redactor`, `EvaluadorProlog`), `ResultadoEvaluacion` y contenedor `Dependencias` (extractor opcional: por defecto `ExtractorPalabrasClave`) | T03→T04 | ESTABLE |
| `backend/app/log_config.py` | Logging `clave=valor`, sin texto del estudiante | T03→T07 | CREADO |
| `backend/app/main.py` | `crear_app`, lifespan (SQLite + checkpointer estricto), candados por sesión, endpoints `/sesion`, `/mensaje` (chips reales; `resultados` solo al mostrarlos), `/salud`, errores `{"detalle"}` sin eco; T05: `GET /`, `/static` (tipos MIME registrados), `/etiquetas` y `pasos` del turno (recorrido con `astream(subgraphs=True)`); sin lógica de negocio | T03→T08 | CREADO |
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
| `backend/app/templates.py` | Textos de respaldo por acción y fase, nombres visibles, avisos y `chips_disponibles`; T05: `etiquetas()` con `carreras`, bienvenida de 2 líneas y textos breves | T04→T06 | CREADO |
| `backend/app/gemini_client.py` | Extractor y redactor Gemini, breaker, caché, modos | T06 | PLANEADO |
| `backend/tests/` | Tests unitarios, de grafo y de caída (T03: `test_prolog_runner`, `test_grafo`, `test_api`; T04: `test_atomos`, `test_validator`, `test_extractor_respaldo`, `test_decidir`, `test_presentacion`, `test_bdi`, `test_percepcion`; T05: `test_frontend`, `test_pasos`) | T03→T07 | CREADO |
| `docs/grafo.md` | Diagrama Mermaid del grafo real (generado por `scripts/exportar_grafo.py`) | T03 | ESTABLE |
| `backend/app/pasos.py` | Función pura `construir_pasos(recorrido, pedido)`: pasos `{agente, texto}` del turno desde los nodos que corrieron, sin texto del estudiante y sin afirmar lo no verificable | T05 | CREADO |
| `frontend/index.html` | Marco fijo a la ventana (áreas de rejilla explícitas; lista de la barra desplazable con pie fijo): barra lateral, cabecera con hilo de pasos, conversación, caja con botón enviar redondo, panel "Tu perfil", velo móvil; enlaza `css/` y el manifiesto | T05→T08 | CREADO |
| `frontend/css/` | Estilos por responsabilidad (tokens suaves, base 14px, bordes de 1px, animaciones de 180–320 ms sin movimiento reducido): `tokens`, `base`, `layout`, `chat`, `proceso`, `perfil`, `historial`, `resultados`, `movimiento`, `impresion` | T05→T08 | CREADO |
| `frontend/app.js` | Orquesta conversación (baja hasta cada respuesta), chips, botón enviar, "Pensando…", errores con reintento, resultados, historial en solo lectura y nueva consulta con confirmación | T05→T08 | CREADO |
| `frontend/api.js`, `frontend/dom.js` | Cliente de la API con errores tipados; construcción segura del DOM (`textContent`, SVG, enlaces http(s), foco) | T05 | CREADO |
| `frontend/tema.js`, `frontend/paneles.js` | Modo claro/oscuro antes de pintar (localStorage con try/catch); barra y perfil plegables, menú y hoja inferior en móvil | T05 | CREADO |
| `frontend/proceso.js`, `frontend/historial.js` | "Cómo lo pensé · N pasos" (`<details>`); "Mis consultas" en localStorage (máx. 20, solo resultados y creencias, tolera datos dañados) | T05 | CREADO |
| `frontend/trazo.js` | Panel "Tu perfil": dos hilos con nudos por nivel, "Sin información" para `desconocido`, metas y contexto; dibujo fijo para consultas guardadas | T05 | CREADO |
| `frontend/resultados.js` | Vistas Resumen y Detalle de `resultados` (sin calcular nada), "Guardar como PDF" e impresión con los desplegables abiertos | T05 | CREADO |
| `frontend/fonts/`, `frontend/favicon.svg`, `frontend/iconos/`, `frontend/manifest.webmanifest` | Unbounded y Manrope (woff2 variables latin, OFL con su licencia), icono y manifiesto de instalación (colores del ajuste visual) | T05 | ESTABLE |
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
- D56 · 2026-12-10 · T05 · Diseño "Dos hilos" aprobado por el usuario: resultados en vista Resumen (dos columnas, "● Te gusta" y "■ Ya haces", que se unen en un rombo con la carrera y "puntaje N de 100") y vista Detalle (barras, trazas, contexto, insuficientes y fuentes en `<details>`); `--gusto` es `#C92A52` — identidad propia, el color nunca va solo. *Paleta y marco sustituidos por D64–D65 (ronda 2); se mantienen Resumen/Detalle.*
- D57 · 2026-12-10 · T05 · Se adelantan de T08 el trazo ("lo que entendí"), las trazas, las fuentes con fecha, el reinicio con confirmación en la página, los errores amables y el indicador de `ia_estado` — el hito 1 ya es usable por una persona; T08 queda para Gemini, pulido y prueba con personas.
- D58 · 2026-12-10 · T05 · `GET /etiquetas` sirve los nombres visibles de `templates.py` en el orden de `atomos.py`; `/static` con `StaticFiles` (no sale de `frontend/`, probado con rutas codificadas) y tipos `.js`, `.css` y `.woff2` registrados con `mimetypes` — el frontend no duplica átomos y Windows no sirve el `.js` como texto.
- D59 · 2026-12-10 · T05 · Tipografías autoalojadas con licencia OFL 1.1 verificada: Bricolage Grotesque (variable `wght`) y Atkinson Hyperlegible (400 y 700), subconjunto latin de Fontsource, con su `OFL.txt` de google/fonts; respaldo `system-ui` — todo funciona sin internet. *Sustituida por D66.*
- D60 · 2026-12-10 · T05 · La bienvenida separa sus párrafos con `\n\n` (CONTRATO §6) y el frontend respeta los saltos; los mensajes de más de 280 caracteres se muestran más pequeños — el texto no cambia, solo su forma. *Sustituida por D67.*
- D61 · 2026-12-10 · T05 · `frontend/dom.js`, no previsto en el prompt, reúne la construcción segura del DOM (`crear`, `crearSvg`, `enlace` con `new URL(...).protocol`, `enfocar`) — lo usan `app.js`, `trazo.js` y `resultados.js` (segundo uso real).
- D62 · 2026-12-10 · T05 · "paso n de 4" muestra `max(paso, 1)` — la bienvenida (paso 0) ya pregunta por los intereses.
- D63 · 2026-12-10 · T05 · La prueba de navegador (A1–A13) usa `playwright-core` con el Edge del sistema desde un directorio temporal, fuera del repo y de `requirements` — la CI sigue con `pytest`; las capturas quedan en `traspasos/T05-capturas/` (ignorado por git).
- D64 · 2026-12-10 · T05 R2 · Rediseño pedido por el usuario (el de la ronda 1 era un muro de texto con la caja fuera de pantalla): marco a 100dvh donde solo la conversación se desplaza; barra lateral y panel "Tu perfil" fijos y plegables (menú ☰ y hoja inferior bajo 64rem); pregunta actual en tarjeta destacada, respuestas en burbujas a la derecha, turnos previos compactos; caja flotante fija con los chips encima.
- D65 · 2026-12-10 · T05 R2 · Paleta roja en dos modos (claro `#FFF6F6`/`#1A0A0D`/`#C8102E`; oscuro `#0C0A0B`/`#FFF3F4`/`#FF3B52`), contraste ≥ 4.5 medido en ambos; sigue `prefers-color-scheme` y el botón de modo se recuerda en localStorage; `tema.js` clásico en `<head>` lo aplica antes de pintar. Relieve con bordes de 2px y sombras sólidas desplazadas, sin degradados (la barra "Combinado" termina en un rombo). *Colores y relieve sustituidos por D72; se mantienen los dos modos, su persistencia y `tema.js`.*
- D66 · 2026-12-10 · T05 R2 · Unbounded (títulos y preguntas) y Manrope (cuerpo y controles), woff2 variables autoalojados con OFL 1.1 verificada; se quitan Bricolage y Atkinson.
- D67 · 2026-12-10 · T05 R2 · Bienvenida de 2 líneas como máximo (probado) y textos de `templates.py` más breves con el mismo sentido; el aviso exploratorio y de datos personales vive en una línea bajo la caja (se elimina `AVISO_EXPLORATORIO`).
- D68 · 2026-12-10 · T05 R2 · `pasos` en `/sesion` y `/mensaje` desde `backend/app/pasos.py` (función pura): `main.py` recoge los nodos que corrieron con `astream(stream_mode="updates", subgraphs=True)` sin tocar `graph/`; solo se usan las actualizaciones del turno; "Consulté a Prolog" solo con `cobertura` no vacía; nunca texto del estudiante. Los nombres de nodo se duplican como constantes y un test comprueba que coinciden con el grafo.
- D69 · 2026-12-10 · T05 R2 · "Mis consultas" en localStorage (`vocaccion.consultas.v1`, máx. 20, la más reciente primero): se guarda una vez por sesión al llegar resultados, solo `resultados` y las claves de `creencias` permitidas, nunca texto; datos dañados se ignoran; se abre en solo lectura sin enviar nada al servidor.
- D70 · 2026-12-10 · T05 R2 · Instalable con `manifest.webmanifest` e iconos PNG 192/512 (maskable) generados desde un SVG propio; sin service worker (Edge no lo exige para instalar, comprobado con `Page.getInstallabilityErrors`; así ninguna respuesta de la API queda en caché).
- D71 · 2026-12-10 · T05 R2 · "Guardar como PDF" usa `window.print` con `impresion.css`: modo claro forzado, sin barras ni caja, resumen y detalle con los desplegables abiertos y la URL de cada fuente impresa.
- D72 · 2026-12-10 · T05 ajuste · Ronda extra autorizada por el COORD (solo frontend): identidad compacta tipo app de chat. Raíz de 14px; pregunta y título ≤ 1.75rem; controles de ~34px; barra 240px, perfil 260px, cabecera 48px, caja de 48px que crece hasta 4 líneas sin barra visible, centro ≤ 720px. Colores suaves (claro `#FAF8F8`/`#2B2224`/`#8E2433`; oscuro `#151213`/`#E6DFE0`, relleno `#8E2433` y rojo de texto `#D4727E`), contraste ≥ 4.5 medido; bordes de 1px en color de línea, sin sombras desplazadas (solo una suave en la caja); rojo solo en la acción principal, el paso actual y las marcas de gusto; título de un color; radios de 8–12px.
- D73 · 2026-12-10 · T05 ajuste · El inicio se centra en vertical (dos filas flexibles iguales) y oculta "Cómo lo pensé"; por debajo de 1400px el perfil empieza plegado (`paneles.js` añade `perfil-plegado` al cargar; "Tu perfil" lo abre) — a 1280×720 el inicio cabe entero.
- D74 · 2026-12-10 · T05 corrección · Rejilla con áreas con nombre (`barra centro perfil`; dentro del centro `cabecera`, `conversacion`, `caja` y, en el inicio, `relleno`) en lugar de la colocación automática — un panel con `display: none` desplazaba el centro a la columna de 0px. En la barra solo se desplaza `.barra-lista`; la cabeza, "Nueva consulta" y el pie quedan siempre visibles.
- D75 · 2026-12-10 · T05 pulido · Animaciones solo en CSS salvo dos ganchos mínimos en JS (retardo de 30 ms por chip y clase `saliendo` mientras espera); "Cómo lo pensé" y los desplegables usan `::details-content` con `interpolate-size` (en navegadores sin soporte abren al instante). En escritorio, plegar barra o perfil anima `grid-template-columns` y el panel de ancho fijo se desliza fuera del marco, que lo recorta; queda `visibility: hidden` al terminar. `.marco` pasa a `position: fixed; inset: 0` en lugar de `100dvh` para que la caja y su aviso nunca queden bajo el borde.
- D76 · 2026-12-10 · T05 cierre · T06 (Integración con Gemini) va antes de T05b (Completar habilidades); PLAN actualizado (T05b depende de T06 y T07 de T05b).
- D77 · 2026-12-10 · T05 cierre · En T06 cada mensaje extrae intereses, habilidades y contexto a la vez y no se repregunta lo que el estudiante ya dijo.
- D78 · 2026-12-10 · T05 cierre · Las rondas visuales extra de T05 (ajuste visual, corrección de paneles y pulido final) fueron autorizadas por el COORD fuera del ciclo de revisión; el revisor las verificó en la ronda 2 (APROBADO).
