# Plan y tickets

Alcance, orden de trabajo, riesgos y criterios de terminado. El proceso está en `FLUJO.md`.

## Alcance: producción, en local

Se entrega un sistema **robusto, reproducible y verificable**, ejecutado en una máquina local. No se promete escalado, autenticación ni despliegue en la nube. El criterio de terminado está en la sección "Criterios de producción local".

## Orden y tiempos
v1.0 entregada (etiqueta `v1.0-final`, D111). Desde D112 se desarrolla sobre `main` hacia v1.1+, **sin fecha límite**: prima la calidad. Se mantiene un ticket a la vez y el flujo de FLUJO.md. Orden: T11 → T12 → T13 → T15 → T15b → T17 → T18; T14 y T16 aplazados sin fecha (D129, D131).

## Recortes (si el tiempo aprieta, en este orden)

> Desde D113, los recortes 1–3 vuelven como trabajo planificado: paralelismo → T14 y corrección puntual → T13; el recorte 2 se mantiene aplicado (D142). El recorte 4 se levanta en T11.

1. **APLICADO (D18).** Paralelismo en RESULTADOS (no se hace).
2. **APLICADO (D18).** Docker (un script de arranque documentado en su lugar).
3. **REINTEGRADO (T13, D124).** Antes (D18): corrección puntual de datos → "Reiniciar". Desde T13, «Cambiar mis datos» y el texto tras los resultados; «Reiniciar» se mantiene.
4. **LEVANTADO (T11).** Antes parcial (D83): resultados y aviso siempre con plantilla. Desde T11 Gemini redacta también su introducción, con la guardia de lista blanca y marcadores.
5. Extractor Gemini → chips y coincidencia por palabras clave.

**Nunca se recorta:** núcleo Prolog, tres agentes como subgrafos con supervisor, trazas explicables, lista blanca, chips de respaldo, tests de caída. Cortes: si T05 no cierra el viernes 11, se aplica el recorte 4; si T06 no funciona el sábado 12 a las 18:00, se aplica el recorte 5.

## Tareas que solo puede hacer el humano

- Instalar SWI-Prolog (comprobar `swipl --version` y que esté en el PATH de Windows) y crear el repo en GitHub.
- Tras el push de cada ticket, copiar `ESTADO.md` y los documentos estables modificados al Proyecto de Claude.
- Poner la clave de Gemini en `.env` y confirmar el modelo elegido.
- Hacer al docente las preguntas de la sección final, cuanto antes.
- Probar con personas reales cuando un ticket lo pida (T13, T17). Las fuentes del catálogo UNS no las confirma el humano: las valida un segundo Opus en un chat aparte (D130).
- Revisar qué datos se envían a Gemini y el aviso de privacidad.
- Aprobar el plan de cada ticket y el diff de ESTADO.md.
- Tener Node LTS ≥ 22.12 para desarrollar (en la práctica ≥ 22.22.2 en la rama 22, por jsdom; D123); no hace falta para ejecutar la aplicación.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| El catálogo (investigación y fuentes) se atrasa | Empezar con 3 carreras completas y agregar 2 después |
| Curva de LangGraph | T03: grafo completo con nodos vacíos y un turno de punta a punta antes de agregar lógica |
| Gemini cae, se limita o cambia de modelo | Modos, modelo de respaldo, breaker y plantillas (`ARQUITECTURA.md`) |
| SWI-Prolog no instalado en la máquina de la demo | Probado en T00 (verificar_entorno) y documentado en el script de arranque |
| Bucle infinito de aclaraciones o ciclos en el grafo | Máximo 2 aclaraciones por tema y `recursion_limit` con test |
| La demo falla en vivo | `GEMINI_MODE=mock` preparado |
| Demasiado proceso para el tiempo disponible | Revisión completa en los tickets críticos (D113) |
| Una mejora rompe lo entregado | `v1.0-final` es inmutable; revisión completa en tickets críticos; CI verde antes de cada squash |
| La guardia de lista blanca deja pasar invenciones | Marcadores rellenados por el backend; conjunto adversario en los tests; ante la duda, plantilla |
| El catálogo UNS cambia áreas y habilidades | Sin cambio de átomos (D133); validación con un segundo Opus (D130); perfiles parecidos y empates documentados como limitación; en T15b se regeneran perfiles y fixtures |
| La búsqueda web filtra datos o introduce falsedades | Consultas solo con átomos del catálogo, nunca texto del estudiante; hechos marcados «no verificado»; nunca entran al núcleo vocacional |

## Tickets

Cada ticket es una tarea grande con su propio ciclo. Los criterios de aceptación son verificables: el revisor los comprueba uno por uno. **Rev** = nivel de revisión; **Modelo** = sugerencia.

### T00 — Preparación del repo y del entorno
- **Depende de:** nada · **Rev:** ligera · **Modelo:** Sonnet
- **Entregables:** estructura de carpetas de `CLAUDE.md`; `docs/` con los 5 documentos y `docs/referencia/`; `.gitignore` (incluye `.env`, `*.sqlite`, temporales); `.env.example`; entorno virtual y `requirements.txt` con versiones ancladas; `scripts/verificar_entorno.py`; configuración de `ruff` y `pytest`; workflow de CI que corre ambos; `docs/ESTADO.md` y la carpeta `traspasos/` (ignorada por git).
- **Aceptación:** `python scripts/verificar_entorno.py` informa Python ≥ 3.11, `swipl`, `git`, clave de Gemini presente y modelo configurado disponible; CI en verde con un test trivial; push inicial hecho; scripts y comandos funcionan en Windows (PowerShell, ruta con espacios) y en Linux (CI).
- **Tareas humanas:** instalar SWI-Prolog, crear el repo en GitHub, poner la clave en `.env`.

### T01 — Catálogo: 5 carreras con fuentes
- **Depende de:** T00 · **Rev:** ligera + humana (D19) · **Modelo:** Opus
- **Entregables:** `docs/catalogo/fichas.md` con las 5 fichas (ficha de `CONTRATO.md`, sección 8; reemplazado en T15b por `fichas_uns.md`, D136); lista final de átomos (habilidades, metas) fijada en `CONTRATO.md`.
- **Aceptación:** cada ficha completa; pesos de interés suman 1.0; 3 habilidades por carrera con justificación; cada afirmación con fuente oficial y fecha de consulta; ningún salario ni cifra sin fuente; las áreas están repartidas entre carreras.
- **Tareas humanas:** abrir cada enlace, confirmar pesos y carreras.

### T02 — Núcleo Prolog
- **Depende de:** T01 · **Rev:** completa · **Modelo:** Opus
- **Entregables:** `prolog/catalogo.pl`, `intereses.pl`, `habilidades.pl`, `contexto.pl`, `integrador.pl` según `CONTRATO.md`; 7 perfiles ficticios con ranking esperado; runner de pruebas (script que ejecuta `swipl` y compara contra lo esperado); CI lo ejecuta.
- **Aceptación:** salida con el formato exacto de `CONTRATO.md` (`CARRERA`, `VOCACIONAL`, `TRAZA`, `CONTEXTO`, `FUENTE`); `desconocido` nunca cuenta como 0; carrera con evidencia insuficiente aparece en `CARRERA` y no en `VOCACIONAL`; los 7 perfiles dan el ranking esperado; el código de salida de `swipl` es 0 en éxito y distinto de 0 en error.

### T03 — Esqueleto LangGraph, estado y persistencia
- **Depende de:** T02 · **Rev:** ligera (D19) · **Modelo:** Opus
- **Entregables:** `VocState`, grafo completo con nodos stub y subgrafos vacíos, checkpointer SQLite, `prolog_runner` asíncrono (uuid, timeout, `finally`), `settings.py`, `log_config.py`, `errores.py`, `puertos.py` (Protocols y contenedor `Dependencias`), endpoints `/sesion`, `/mensaje`, `/salud` y `DELETE /sesion/{id}`; `docs/grafo.md` con el diagrama Mermaid del grafo real (exportado del grafo compilado; verificar el método en la versión instalada de LangGraph) que se regenera cada vez que cambia el grafo.
- **Aceptación:** un turno recorre el grafo de punta a punta; dos sesiones concurrentes no se mezclan; reiniciar el servidor conserva la sesión; timeout de `swipl` manejado sin romper la sesión; `recursion_limit` configurado y probado; versiones de LangGraph verificadas en la documentación y ancladas; `docs/grafo.md` coincide con el grafo implementado.

### T04 — Agentes especialistas y supervisor (sin Gemini)
- **Depende de:** T03 · **Rev:** completa · **Modelo:** Opus diseña, Sonnet implementa
- **Entregables:** tres subgrafos (`extraer → validar → razonar_prolog → proponer`), `validator.py` y `atomos.py`, `decidir()` en el nodo integrador, `presentacion` (empates ≤ 0.05, desacuerdos ≥ 0.25, cobertura, evidencia insuficiente), `templates.py`, chips por fase, extractor de respaldo por palabras clave.
- **Aceptación:** pasan las pruebas BDI de `ARQUITECTURA.md`; flujo de 4 turnos completo por API con `GEMINI_MODE=off`; máximo 2 aclaraciones por tema; un test falla si `atomos.py` difiere de `catalogo.pl`; átomos inventados son descartados.

### T05 — Frontend v1 y Hito 1
- **Depende de:** T04 · **Rev:** ligera · **Modelo:** Sonnet
- **Entregables:** `index.html`, `app.js`, `styles.css` servidos por FastAPI; chat con chips; panel de resultados (núcleo vocacional y contexto por separado); prueba del flujo completo por HTTP.
- **Aceptación:** una persona completa el flujo en el navegador con `GEMINI_MODE=off`, sin errores en consola. Etiqueta `hito-1-sin-gemini`.

### T05b — Completar habilidades
- **Depende de:** T06 (D76: se hace después de la integración con Gemini) · **Rev:** ligera · **Modelo:** Sonnet
- **Entregables:** una pantalla que pregunta las 6 habilidades a la vez, cada una con niveles y "Nunca lo probé" (`desconocido`, nunca cero), para que Prolog pueda evaluar todas las carreras.
- **Aceptación:** con la pantalla completa, ninguna carrera queda en `insuficientes` por falta de habilidades; "Nunca lo probé" no cuenta como cero; el flujo sigue completándose solo con chips y con `GEMINI_MODE=off`.

### T06 — Integración con Gemini
- **Depende de:** T05 · **Rev:** completa · **Modelo:** Opus · **Nota:** cada mensaje extrae intereses, habilidades y contexto a la vez, sin repreguntar lo ya dicho (D77)
- **Entregables:** `gemini_client.py` con extractor por agente (salida estructurada), redactor con guardia anti-invención, modelo de respaldo, circuit breaker, caché, modos `live`/`mock`/`off`; `backend/tests/frases_extractor.json` (20 frases con esperado); respuestas guardadas para `mock`; pruebas de caída.
- **Aceptación:** con `live`, ≥ 16 de 20 frases correctas (lo ejecutas tú y pegas el resultado); con clave inválida, red cortada, JSON roto, enum inventado y latencia alta, el flujo continúa sin error visible; la guardia rechaza una carrera inventada; `mock` es determinista; el nombre del modelo se lee del entorno y se valida al arrancar.

### T07 — Robustez, seguridad y observabilidad
- **Depende de:** T05b · **Rev:** ligera (D19) · **Modelo:** Opus
- **Entregables:** logs estructurados (`session_id`, `trace_id`, latencia por nodo, respaldo usado) sin texto completo del estudiante; límites de longitud; CORS restringido; limitación de tasa por sesión; TTL y limpieza; borrado de sesión; pruebas de grafo (rutas, ciclos), de concurrencia y de caída; medición de latencia p50 y p95.
- **Aceptación:** checklist de seguridad, privacidad y observabilidad de la sección «Criterios de producción local» cumplido punto por punto; sin `shell=True`; nombres temporales generados por el servidor.

### T08 — Frontend final y reinicio
- **Depende de:** T07 · **Rev:** ligera + humana · **Modelo:** Sonnet
- **Entregables:** panel "lo que entendí", botón Reiniciar (borra la sesión y empieza de cero), desglose con trazas, fuentes con fecha, aviso exploratorio y de privacidad, mensajes de error amables, indicador discreto de `ia_estado`, diseño responsivo básico. **Adelantados a T05 (D57):** el trazo ("lo que entendí"), las trazas, las fuentes con fecha, el reinicio, los avisos, los errores amables, el indicador de `ia_estado` y el diseño responsivo; T08 queda para ajustar el frontend al texto libre de Gemini, el pulido y la prueba con personas ajenas.
- **Aceptación:** una persona ajena completa el flujo sin ayuda; Reiniciar borra la sesión (`DELETE /sesion/{id}`) y empieza una nueva desde cero; el aviso es visible; sin errores en consola.

### T09 — Empaquetado y documentación
- **Depende de:** T08 · **Rev:** ligera · **Modelo:** Sonnet
- **Entregables:** `README` con instalación y uso; script de arranque obligatorio (PowerShell y bash) que comprueba SWI-Prolog; `Dockerfile` fuera de alcance (D18); CI completo; diagrama del grafo; una página de decisiones de arquitectura; limitaciones conocidas.
- **Aceptación:** tú clonas el repo en una carpeta limpia, sigues solo el README y la aplicación arranca y completa el flujo.

### T10 — Evaluación y cierre
- **Depende de:** T09 · **Rev:** completa (auditoría final) · **Modelo:** Opus
- **Entregables:** informe de evaluación (6 perfiles ficticios y 3 o 4 personas reales: precisión de extracción, tasa de respaldo, p50 y p95); correcciones; congelamiento; video de respaldo; etiqueta `v1.0-final`.
- **Aceptación:** checklist de «Criterios de producción local» (más abajo) completa y verificada por el REV punto por punto; ningún BLOQUEANTE ni IMPORTANTE abierto; convenciones y principios de diseño de `ARQUITECTURA.md` auditados.
- **Tareas humanas:** pruebas con personas, grabar el video, preguntas del docente respondidas.

## Hoja de ruta v1.1+ (D113)

### T11 — Correcciones v1.1
- **Depende de:** T10 · **Rev:** completa · **Modelo:** Opus
- **Entregables:** diagnóstico y arreglo de los datos que no se tuvieron en cuenta en la prueba humana; la burbuja del mensaje se queda visible y atenuada tras un 429 o un fallo de red, y el texto se recupera tras un 404; guardia del redactor por lista blanca con marcadores, con Gemini redactando también la introducción de resultados y del aviso (levanta el recorte 4; el JSON de resultados no cambia).
- **Aceptación:** causa raíz con evidencia y un test que falla antes del arreglo; conjunto adversario rechazado al 100 % y textos válidos (también «biología») aceptados; rechazo de la guardia en `live` medido contra la línea base (4/30); flujo completo con `off`; sin regresiones.
- **Riesgos:** si la causa es de diseño, el arreglo completo pasa a T13; en texto libre una lista blanca pura no existe, por eso se usan marcadores.

### T12 — Red de pruebas: lockfile y tests de `app.js`
- **Depende de:** T11 · **Rev:** ligera · **Modelo:** Sonnet
- **Entregables:** lockfile de las dependencias transitivas (herramienta verificada) usado por CI y por los scripts de arranque; tests automáticos de `app.js`, `api.js` y `dom.js` en CI; cierra D107 y D63.
- **Aceptación:** instalación reproducible desde el lockfile en CI y en Windows; tests JS que cubren 404, 429, red, reinicio y resultados; CI verde.
- **Riesgos:** añade Node a la CI; ruta con espacios en Windows.

### T13 — Corrección puntual de datos
- **Depende de:** T12 · **Rev:** completa · **Modelo:** Opus
- **Entregables:** el estudiante cambia un dato (interés, habilidad o contexto) después de ver los resultados sin empezar de cero, y Prolog recalcula; primero se edita CONTRATO (endpoint o acción, fase y reglas de `decidir()`).
- **Aceptación:** el cambio recalcula el ranking y la traza lo refleja; no se pierden las demás creencias; lista blanca aplicada; Reiniciar sigue funcionando; prueba con una persona.
- **Riesgos:** cambio de contrato y de grafo; ciclos (tests de rutas y `recursion_limit`).
- **Nota (T13):** se resolvió sin endpoint nuevo, fase `CORRECCION` ni `APLICAR_CORRECCION`: `correccion` en `POST /mensaje` y texto en `RESULTADOS` con los agentes como secundarios (D124–D128). Una corrección de tres dimensiones cuesta 4 `swipl`; se reduce en T14.

### T14 — Rendimiento
**APLAZADO sin fecha (D129).**
- **Depende de:** T13 · **Rev:** completa · **Modelo:** Opus
- **Entregables:** un solo `swipl` por turno; paralelismo donde el grafo lo permita (agentes secundarios y RESULTADOS); p50 y p95 en `off` y `live` con `medir_latencia.py` y `evaluar_perfiles.py`.
- **Aceptación:** ≤ 1 `swipl` por turno (test); resultados idénticos antes y después; p95 en `live` por debajo de 15,1 s con el mismo método; tests de concurrencia verdes.
- **Riesgos:** reductores con ramas paralelas; la cola del p95 la marca el plazo de Gemini.

### T15 — Catálogo UNS: fuentes y fichas
- **Depende de:** T13 · **Rev:** completa · **Modelo:** Opus (uno propone, otro valida en un chat aparte y otro revisa; D130)
- **Entregables:** `scripts/verificar_fuentes.py` (descarga a `fuentes_pdf/`, URL con PDF y sha256, cada cita de 5 a 25 palabras en su página del archivo PDF, `--generar-fichas`); `docs/catalogo/evidencias_uns.json` (lista oficial, fuentes, carreras y excluidas; D134); `docs/catalogo/fichas_uns.md` generado; `backend/tests/test_evidencias.py`; `pypdf` solo de desarrollo; sin cambiar el comportamiento de la aplicación (la integración es T15b). Incluye la deuda de fuentes de T01.
- **Aceptación:** A1 cada programa de la lista oficial está en «carreras» o en «excluidas» con motivo, y la lista tiene su fuente citada; A2 cada carrera con 2–3 áreas que suman 1.0, 3 habilidades, átomos válidos e id único sin colisión (test); A3 cada área, habilidad, meta, ruta y movilidad con al menos una evidencia con fuente, página y cita (test); A4 `verificar_fuentes.py` termina con código 0 y lista las evidencias visuales; A5 `fichas_uns.md` se genera desde el JSON y un test detecta si difieren; A6 el validador (segundo Opus) emite VALIDADO; A7 el diff no toca `prolog/`, `backend/app/` ni `frontend/`, y pytest, ruff, npm test y CI en verde sin red en los tests nuevos; A8 locks coherentes y ningún PDF en git; A9 documentos al día.
- **Riesgos:** currículos 2026 escaneados (revisión visual); cuota (lotes de 3 carreras con commit local, D131).

### T15b — Catálogo UNS: integración
- **Depende de:** T15 · **Rev:** completa · **Modelo:** Opus
- **Entregables:** `catalogo.pl` (generado), `atomos.py`, `fichas_uns.md` (`fichas.md` se elimina, D136), perfiles Prolog y de conversación, fixtures, `ALIAS_CARRERAS` y listas de la guardia desde `evidencias_uns.json`; bienvenida sin lista de carreras; lista plegable en la barra; resumen con 5 carreras y «Ver las demás»; aviso cuando la formación elegida no la cubre ninguna carrera; consultas guardadas antiguas sin romperse; medición de latencia en `off` antes y después. Frases y dorados solo si algún test lo exige. Administración y Diseño gráfico salen salvo que figuren en la oferta oficial (D132).
- **Aceptación:** `test_atomos` verde; perfiles con el ranking esperado; flujo completo en `off` y `mock`. La prueba con una persona pasa a T17 (D139).
- **Riesgos:** cambia la discriminación y el coste de Prolog; perfiles parecidos y empates (D133).

### T16 — Búsqueda web para el contexto
**APLAZADO sin fecha (D129).**
- **Depende de:** T15 · **Rev:** completa · **Modelo:** Opus
- **Entregables:** búsqueda web solo para el contexto (metas, formación, movilidad), con hechos marcados «no verificado», fuente y fecha; nunca en el núcleo vocacional; apagada por defecto; funciona sin red.
- **Aceptación:** consultas construidas solo con átomos (test); sin red o sin clave el flujo sigue igual; ranking idéntico con y sin búsqueda; el frontend distingue lo verificado de lo que no.
- **Riesgos:** privacidad, coste y términos del proveedor (verificarlos); aislamiento del núcleo («Prolog decide»).

### T17 — Cierre: prueba con una persona y documentos
- **Depende de:** T15b · **Rev:** sin revisor (un solo chat, D142) · **Modelo:** Sonnet
- **Entregables:** prueba con una persona del catálogo UNS en Edge (resumen con 5, «Ver las demás», lista plegable y «Cambiar mis datos»), en `off`, **obligatoria antes de cerrar T17 y de etiquetar su versión** (D139); documentos al día. Sin contenedor ni más navegadores (D142): queda el script de arranque y solo se prueba Chromium (D100).
- **Aceptación:** prueba con una persona registrada en `docs/EVALUACION.md` (D139); ningún texto vigente promete lo que D142 quita.
- **Riesgos:** con pocos datos, «Ver las demás» no aparece porque hay 5 carreras o menos.

### T18 — Datos de contexto: ingresos, extranjero y técnica (D143)
- **Depende de:** T17 · **Modelo:** Opus o Sonnet
- **Entregables:** fase 1, investigación de fuentes; fase 2, `docs/catalogo/contexto_uns.json`, catálogo generado con `buen_ingreso` y `extranjero`, institutos técnicos informativos, sin cuadros de aviso ni lista de información insuficiente, `estabilidad_laboral` sin botón.
- **Aceptación:** cada cifra con URL, fecha y cita; `catalogo.pl` igual a los datos; elegir buen ingreso, extranjero o técnica no muestra «no tengo información»; ranking idéntico al anterior; `pytest`, `ruff` y `npm test` en verde.

## Criterios de producción local

Evidencia por punto en `docs/EVALUACION.md` (T10).

- [x] **Configuración** por variables de entorno (`pydantic-settings`), `.env.example`, ningún secreto en el repo.
- [ ] **Reproducible:** versiones ancladas, script de arranque con SWI-Prolog incluido, README con pasos de instalación probados en una máquina limpia. Versiones directas e indirectas ancladas con hashes (`requirements.lock.txt` y `requirements-dev.lock.txt`; T12, D119). **Parcial:** SWI-Prolog no va incluido y queda como limitación (D142); el script de arranque lo comprueba.
- [x] **Resiliencia:** funciona con `GEMINI_MODE=off`; pruebas con clave inválida, red cortada, JSON roto, enum inventado y latencia alta.
- [x] **Pruebas:** unitarias (validador, presentación, `decidir`), de grafo (rutas, límite de recursión, concurrencia), de Prolog (perfiles ficticios con ranking esperado), de extractor (20 frases) y de punta a punta. Tests del frontend (Vitest + jsdom: `app.js`, `api.js`, `dom.js`) en CI (T12). Todas en CI de GitHub Actions. CI verde 2026-12-13, run del commit `b850f0d` (T10).
- [x] **Evaluación documentada:** tabla con precisión de extracción, tasa de fallback y tiempos de respuesta (p50 y p95) medidos.
- [x] **Observabilidad local:** logs estructurados con `session_id` y `trace_id`, latencia por nodo, modelo usado y si hubo respaldo. Por defecto **no** registrar el texto completo del estudiante. Si se usa LangSmith u otro trazado externo, dejarlo apagado por defecto, porque enviaría conversaciones a un tercero.
- [x] **Seguridad:** límite de longitud, validación por lista blanca, sin `shell=True`, nombres de archivo temporal generados por el servidor, CORS restringido a localhost, limitación de tasa simple por sesión.
- [ ] **Privacidad:** aviso de uso exploratorio y de datos, no pedir datos personales, TTL y borrado de sesión. Revisar con el docente qué exige la normativa peruana de protección de datos personales (Ley 29733) para un trabajo con posibles menores. **Parcial (T10):** falta consultar la Ley 29733 con el docente.
- [x] **Documentación:** README, diagrama del grafo, decisiones de arquitectura (una página), `CONTRATO.md` al día, limitaciones conocidas.

## Preguntas para el docente

1. ¿Se espera que los agentes sean **dirigidos por LLM** (por ejemplo, agentes ReAct con herramientas) o basta un grafo de agentes especialistas con razonamiento simbólico y supervisor determinista?
2. ¿Qué patrón multiagente de LangGraph piden (supervisor, jerárquico, red)? Si piden "supervisor", el nodo `integrador` lo cumple.
3. ¿Está permitido usar la API de Gemini con datos de estudiantes reales, o solo con perfiles ficticios?
