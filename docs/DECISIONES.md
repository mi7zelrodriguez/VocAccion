# Decisiones de arquitectura

Resumen de las decisiones que dan forma al sistema. La lista completa, con fecha y ticket, está en [ESTADO.md](ESTADO.md), sección «Decisiones».

## Quién decide

- **D01** · Prolog decide; Gemini solo traduce y redacta. Motivo: trazabilidad y explicabilidad.
- **D04** · El sistema funciona con `GEMINI_MODE=off`. Motivo: respaldo ante fallos de la API.

## Agentes y repositorio

- **D02** · LangGraph multiagente: tres especialistas como subgrafos y un integrador supervisor determinista, sin LLM. Motivo: estabilidad y requisito del curso (pendiente de confirmar con el docente).
- **D03** · Sin `langgraph-supervisor`. Motivo: su repositorio indica que ya no se mantiene activamente.
- **D08** · Un solo repositorio, con backend y frontend desacoplados por la API. Motivo: un equipo y 7 días; dos repositorios duplicarían CI, CORS y versionado.

## Núcleo Prolog

- **D32** · `evaluar_contexto/5` trata meta, formación y movilidad por separado. Motivo: antes, si faltaba un dato desaparecía todo el contexto.
- **D33** · Salida de líneas fijas (`CARRERA`, `VOCACIONAL`, `TRAZA`, `CONTEXTO`, `FUENTE`). Motivo: nombres y fuentes llegan de Prolog, sin duplicar el catálogo en el backend.
- **D34** · Un error de carga o ejecución de `swipl` nunca termina con código 0. Motivo: distinguir un fallo de un resultado vacío.

## Estado y API

- **D38** · Checkpointer SQLite con msgpack estricto. Motivo: al leer solo deserializa tipos seguros.
- **D41** · Toda respuesta de error es `{"detalle": <texto fijo>}`; un fallo de Prolog es 200 con mensaje amable. Motivo: el estudiante nunca ve una traza ni su texto reflejado.

- **D124–D125** · Corrección puntual tras los resultados con `correccion` en `POST /mensaje` («Cambiar mis datos») o por texto (agentes como secundarios), sin fase ni acción nuevas: Prolog recalcula y el mensaje empieza por «Actualicé: …». Motivo: cambiar un dato sin empezar de cero, con la misma lista blanca y el mismo supervisor.

## Lenguaje (Gemini)

- **D79** · Una sola llamada al extractor por mensaje, con esquema combinado; cada especialista valida su porción. Motivo: no repreguntar y cuidar la cuota gratuita.
- **D80** · `decidir()` salta las fases ya cubiertas y solo se pide lo que falta. Motivo: no repetir preguntas.
- **D83** · Resultados y aviso usan siempre plantilla; Gemini redacta solo las preguntas, tras una guardia. Motivo: una lista negra nunca es completa y los resultados no pueden llevar invenciones. *Sustituida en T11:* guardia de lista blanca con marcadores; Gemini redacta también la introducción de resultados y del aviso, y nombres y puntajes los pone el backend.

## Privacidad, seguridad y observabilidad

- **D91** · El checkpoint nunca guarda el texto del estudiante (`durability="exit"`, limpieza antes de escribir y `secure_delete`). Motivo: la durabilidad sola lo guardaba si un nodo fallaba o se cancelaba la petición.
- **D93** · Límites de tamaño y de tasa, UTF-8 validado y CORS solo para localhost. Motivo: criterios de producción local.
- **D94** · Logs `clave=valor` con `trace_id`, sin texto del estudiante; trazado externo apagado por defecto. Motivo: observar sin enviar ni guardar conversaciones.
- **D95** · Plazo total de IA por turno y `swipl` solo si el turno registra algo. Motivo: latencia y cuota.

## Reproducibilidad y pruebas

- **D119** · Locks universales con hashes generados por `uv pip compile` desde `requirements*.txt`, instalados con `pip --require-hashes` en el arranque y en la CI. Motivo: una instalación limpia da siempre las mismas versiones en Windows y Linux.
- **D120** · `app.js`, `api.js` y `dom.js` se prueban en CI con Vitest y jsdom, sin red, contra respuestas de ejemplo generadas desde el backend (D122). Motivo: el comportamiento del frontend (errores, reintentos, reinicio, resultados) queda vigilado sin navegador real.

## Catálogo UNS (T15b)

- **D136** · `evidencias_uns.json` es la fuente del catálogo; `scripts/generar_catalogo.py` genera `catalogo.pl` y un test falla si difieren. Motivo: una sola fuente, con cita de cada dato.
- **D137** · Con 19 carreras, el mensaje nombra como máximo 3 y el resumen muestra 5 y «Ver las demás»; el JSON de resultados no cambia. Motivo: que la respuesta se pueda leer.
- **D138** · Si ninguna carrera cubre la formación elegida, se avisa «sin datos», igual que con metas y movilidad. Motivo: no comparar en silencio con un dato que nadie cubre.
