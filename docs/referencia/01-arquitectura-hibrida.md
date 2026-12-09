# Arquitectura Híbrida y Especificación Técnica: VocAcción (Avance Unidad 2)

**Proyecto:** VocAcción — Agente inteligente de orientación vocacional preuniversitaria  
**Curso:** Agentes Inteligentes (VIII Ciclo — Universidad Nacional del Santa, Nuevo Chimbote, Perú)  
**Propósito del documento:** Definir la arquitectura híbrida definitiva (Interfaz Web + Orquestador BDI + Gemini Structured Outputs + SWI-Prolog) para que el equipo de desarrollo implemente una versión beta funcional y libre de errores en la Unidad 3.

---

## 1. Filosofía de Diseño: Pragmatismo y Determinismo

Para cumplir con la exigencia académica de razonamiento simbólico explicable (**Prolog**) y al mismo tiempo garantizar velocidad de desarrollo, fluidez conversacional y estabilidad en la beta de Unidad 3, se adopta una **arquitectura híbrida desacoplada**:

* **SWI-Prolog es el núcleo de decisión (determinista y trazable):** No interactúa directamente con HTML, HTTP ni texto libre. Solo recibe hechos atómicos validados, ejecuta las reglas de los 3 enfoques y devuelve puntajes, compatibilidades y trazas explicables.
* **La API de Gemini actúa como capa de lenguaje acotada (NLU/NLG), nunca como juez:** Traduce las respuestas libres del estudiante a átomos válidos del catálogo mediante *Structured Outputs* (JSON con `enum` cerrados) y redacta preguntas o explicaciones empáticas a partir de los resultados ya calculados por Prolog.
* **El Backend (Orquestador BDI) mantiene el control total:** Gestiona la sesión, aplica la lista blanca de validación antes de invocar Prolog, decide qué preguntar primero y garantiza un modo *fallback* determinista (sin depender de la red) si la API de Gemini falla o tarda.

---

## 2. Arquitectura Multi-Agente Híbrida

Se mantienen **4 agentes lógicos con responsabilidades divididas** (3 especialistas en Prolog + 1 integrador/orquestador en el backend con apoyo de Gemini), evitando crear agentes extra innecesarios para validación.

```text
+-------------------------------------------------------------------------+
|                        FRONTEND (HTML5 + CSS3 + JS)                     |
|   Chat guiado por turnos + sugerencias rápidas + resumen transparente   |
+------------------------------------+------------------------------------+
                                     | HTTP / JSON (session_id + mensaje)
                                     v
+-------------------------------------------------------------------------+
|               AGENTE INTEGRADOR / ORQUESTADOR (Backend BDI)             |
|  1. Gestión de sesión e historial (creencias por session_id)            |
|  2. Llamada Gemini NLU (Structured Outputs -> JSON con enums cerrados)  |
|  3. Validador determinista (lista blanca + sanitización -> hechos .pl)  |
|  4. Control BDI: Prioridad 1 (detectar faltantes/ambigüedad y preguntar) |
|  5. Invocación limpia a SWI-Prolog (sin estado residual entre sesiones) |
|  6. Llamada Gemini NLG (redacción natural sobre resultados de Prolog)   |
+-----------+------------------------+------------------------+-----------+
            |                        |                        |
            v                        v                        v
+-------------------+    +-------------------+    +-------------------+
|     AGENTE 1      |    |     AGENTE 2      |    |     AGENTE 3      |
|    INTERESES      |    |    HABILIDADES    |    | METAS Y CONTEXTO  |
| (Reglas Prolog)   |    | (Reglas Prolog)   |    | (Reglas Prolog)   |
+-------------------+    +-------------------+    +-------------------+
            |                        |                        |
            +------------------------+------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                   MOTOR LÓGICO SWI-PROLOG (Core)                        |
|  - catalogo.pl: carreras, pesos, habilidades, metas, rutas y fuentes    |
|  - reglas.pl: puntaje_interes, puntaje_habilidad, base_vocacional (50/50)|
|               y compatible_contexto (lectura separada con fuentes)      |
+-------------------------------------------------------------------------+
```

### Roles por componente

1. **Agente 1 — Especialista en Intereses (`vocaccion_intereses` en Prolog):**
   * Evalúa afinidad entre cursos/temas disfrutados (escala $0$ a $4$) y áreas académicas ponderadas de cada carrera (`puntaje_interes/3`).
2. **Agente 2 — Especialista en Habilidades (`vocaccion_habilidades` en Prolog):**
   * Evalúa evidencia de habilidades sociales y técnicas (escala $0$ a $4$), diferenciando bajo nivel ($0..1$) de falta de experiencia previa (`desconocido`) mediante `puntaje_habilidad/3`.
3. **Agente 3 — Especialista en Metas y Contexto (`vocaccion_contexto` en Prolog):**
   * Evalúa propósito personal, preferencia de formación (`universitaria` / `tecnica`), disposición de movilidad (`peru` / `extranjero` / `indistinto`) y vincula fuentes documentadas (`compatible_contexto/5`). **No altera el puntaje vocacional base.**
4. **Agente Integrador (`vocaccion_integrador` en Backend + Gemini):**
   * **Prioridad 1 (BDI / Conversacional):** Identifica datos faltantes o respuestas ambiguas antes de recomendar; mantiene activa la `intencion_pendiente` hasta que el estudiante responda, aclare u omita.
   * **Prioridad 2 (Fusión y Presentación):** Ejecuta la integración $50\%$ Intereses + $50\%$ Habilidades (`base_vocacional/5`) y presenta la lectura de Metas y Contexto en un bloque separado, manejando empates ($\le 0.05$) y desacuerdos ($\ge 0.25$).

---

## 3. Detalles Técnicos Clave para la Implementación

Para que el desarrollo sea limpio y sin errores de integración, se establecen tres reglas técnicas obligatorias:

### 3.1 Uso de `Structured Outputs` en Gemini (NLU Acotado)

No se debe depender de pedir *"responde en formato JSON"* únicamente en el texto del prompt. Se debe configurar `response_mime_type="application/json"` y `response_schema` usando `enum` estrictos con los **átomos exactos definidos en Prolog**.

* **Ejemplo de esquema de extracción (Enfoque 1 - Intereses):**
  ```json
  {
    "type": "OBJECT",
    "properties": {
      "intereses_detectados": {
        "type": "ARRAY",
        "items": {
          "type": "OBJECT",
          "properties": {
            "area": {
              "type": "STRING",
              "enum": ["matematica", "informatica", "comunicacion", "ciencias_naturales", "gestion", "arte_diseno"]
            },
            "nivel": { "type": "INTEGER", "minimum": 0, "maximum": 4 },
            "actividad_concreta": { "type": "STRING" }
          },
          "required": ["area", "nivel"]
        }
      },
      "ambiguedades": {
        "type": "ARRAY",
        "items": { "type": "STRING" }
      },
      "omitido_explicitamente": { "type": "BOOLEAN" }
    },
    "required": ["intereses_detectados", "ambiguedades", "omitido_explicitamente"]
  }
  ```
* **Regla de seguridad:** El backend vuelve a validar cada `area`, `habilidad` o `meta` contra un diccionario local antes de escribir hechos Prolog. Si Gemini devuelve algo inesperado o falla la conexión, el frontend ofrece **chips/botones rápidos** con las opciones del catálogo para que el flujo nunca se detenga.

### 3.2 Separación estricta de Prompts (Extractor vs. Redactor)

Nunca mezclar la extracción de datos con la generación de respuesta en una sola llamada a Gemini:

1. **Llamada 1 — Extractor (`gemini-2.5-flash`, `temperature=0.0`):**
   * *Entrada:* Mensaje del estudiante + fase actual + lista blanca de átomos válidos de Prolog.
   * *Salida:* JSON estructurado (`extracciones`, `ambiguedades`, `omitido_explicitamente`).
2. **Paso Intermedio — Backend + SWI-Prolog (Determinista):**
   * Actualiza creencias de sesión, consulta SWI-Prolog y determina la siguiente acción BDI (`PREGUNTAR_ACLARACION`, `SIGUIENTE_FASE`, `MOSTRAR_RESULTADOS`).
3. **Llamada 2 — Redactor (`gemini-2.5-flash`, `temperature=0.4`):**
   * *Entrada:* Acción BDI decidida por el backend + resultados numéricos/trazas exactas devueltas por Prolog + instrucciones de tono (cercano, claro, sin inventar salarios ni carreras fuera del JSON recibido).
   * *Salida:* Mensaje conversacional natural para mostrar en el chat.

### 3.3 Ejecución Limpia de SWI-Prolog (Sin Estado Residual)

Para evitar que dos sesiones o pruebas consecutivas mezclen hechos en memoria:

* **Opción recomendada (Ejecución aislada por consulta):** El backend genera un archivo temporal de sesión (ej. `/tmp/sesion_123.pl`) con los hechos confirmados del estudiante (`interes(e1, matematica, 4).`, etc.) y ejecuta SWI-Prolog en modo batch:
  ```bash
  swipl -q -s catalogo.pl -s reglas.pl -s /tmp/sesion_123.pl -g "ejecutar_evaluacion(e1), halt."
  ```
* Prolog imprime en `stdout` una estructura determinista (ej. líneas delimitadas o JSON simple) con los puntajes, carreras ordenadas y trazas activadas, y termina su proceso limpiamente. Cero fugas de memoria y cero contaminación entre estudiantes.

---

## 4. Flujo Conversacional por Turnos

1. **Bienvenida y alcance:** Explica brevemente que es una herramienta exploratoria y qué carreras incluye el catálogo actual.
2. **Turno 1 — Enfoque 1 (Intereses):** Pide cursos y actividades disfrutadas mostrando 3–4 ejemplos breves. Si la respuesta es muy genérica (ej. *"me gusta matemática"* sin actividad), el Integrador BDI mantiene la intención de aclaración antes de avanzar.
3. **Turno 2 — Enfoque 2 (Habilidades):** Pide ejemplos de tareas resueltas o trabajo en equipo con ideas guía. Si no tiene experiencia previa, se registra como `desconocido` (nunca como `0`).
4. **Turno 3 — Enfoque 3 (Metas y Contexto):** Pregunta metas personales, preferencia de formación (universitaria/técnica) y proyección geográfica (estudiar en Perú/Nuevo Chimbote o posibilidades en el extranjero). Cruza internamente con fuentes documentadas.
5. **Turno 4 — Consolidación Explicable:** Muestra por separado:
   * **Núcleo Vocacional ($50\%$ Intereses + $50\%$ Habilidades):** Puntajes desglosados y razones basadas en reglas.
   * **Lectura de Metas y Contexto:** Rutas formativas, movilidad y fuente documentada con fecha.
   * **Opción de edición:** Permite corregir cualquier dato y recalcular al instante.

---

## 5. Código Base de Referencia en Prolog (`reglas.pl`)

```prolog
:- dynamic interes/3.            % interes(Estudiante, Area, Nivel0a4)
:- dynamic habilidad/3.          % habilidad(Estudiante, Habilidad, Nivel0a4_o_desconocido)
:- dynamic meta/2.               % meta(Estudiante, MetaId)
:- dynamic prefiere_formacion/2. % prefiere_formacion(Estudiante, universitaria|tecnica)
:- dynamic movilidad/2.          % movilidad(Estudiante, peru|extranjero|indistinto)

% --- AGENTE 1: INTERESES ---
puntaje_interes(E, C, P) :-
    perfil_interes(C, Area1, Peso1, Area2, Peso2),
    interes(E, Area1, V1), number(V1),
    interes(E, Area2, V2), number(V2),
    P is ((V1 / 4.0) * Peso1) + ((V2 / 4.0) * Peso2).

% --- AGENTE 2: HABILIDADES ---
puntaje_habilidad(E, C, P) :-
    perfil_habilidad(C, Hab1, Hab2, Hab3),
    habilidad(E, Hab1, V1), number(V1),
    habilidad(E, Hab2, V2), number(V2),
    habilidad(E, Hab3, V3), number(V3),
    P is (V1 + V2 + V3) / 12.0.

% --- AGENTE INTEGRADOR: NUCLEO VOCACIONAL (50/50) ---
base_vocacional(E, C, Base, I, H) :-
    puntaje_interes(E, C, I),
    puntaje_habilidad(E, C, H),
    Base is (0.5 * I) + (0.5 * H).

% --- AGENTE 3: METAS Y CONTEXTO (SEPARADO) ---
compatible_contexto(E, C, Meta, Formacion, Movilidad) :-
    meta(E, Meta),
    relacion_meta(C, Meta),
    prefiere_formacion(E, Formacion),
    ruta(C, Formacion),
    movilidad(E, Movilidad),
    soporta_movilidad(C, Movilidad).

% --- SALIDA ESTRUCTURADA PARA EL BACKEND ---
ejecutar_evaluacion(E) :-
    forall(
        base_vocacional(E, C, Base, I, H),
        format('VOCACIONAL|~w|~4f|~4f|~4f~n', [C, I, H, Base])
    ),
    forall(
        compatible_contexto(E, C, Meta, Form, Mov),
        format('CONTEXTO|~w|~w|~w|~w~n', [C, Meta, Form, Mov])
    ).
```

---

## 6. Plan de Trabajo hacia la Beta (Unidad 3)

| Fase | Entregable técnico | Criterio de validación |
| :--- | :--- | :--- |
| **1. Núcleo Prolog** | `catalogo.pl` (5 carreras documentadas) + `reglas.pl` | Ejecución por consola `swipl` devuelve salidas `VOCACIONAL` y `CONTEXTO` limpias y trazables. |
| **2. Backend + BDI** | API REST (Python FastAPI o Node Express) + estado de sesión | Maneja turnos, datos faltantes, empates ($\le 0.05$) y correcciones sin mezclar sesiones. |
| **3. Integración Gemini** | Extractor JSON (`Structured Outputs`) + Redactor NLG + *Fallback* | Mapea texto libre solo a átomos válidos del catálogo; si falla la API, opera con botones rápidos. |
| **4. Frontend Web** | `index.html` (Chat + panel de desglose vocacional y contextual) | Beta funcional libre de errores lista para pruebas piloto con perfiles ficticios y estudiantes. |