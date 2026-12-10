# Contrato de datos — VocAcción

Este documento es la **fuente de verdad** de átomos, hechos Prolog, formato de salida, esquemas JSON y API. Si contradice a `docs/referencia/01-arquitectura-hibrida.md`, manda este.

## 0. Correcciones al documento original

| # | Problema en 01 | Corrección |
|---|---|---|
| 1 | `puntaje_interes` y `puntaje_habilidad` exigen todos los valores numéricos: si falta uno o es `desconocido`, la carrera **desaparece sin avisar**. | Promedio solo sobre evidencia conocida, con cobertura mínima (sección 4). El backend informa la cobertura. |
| 2 | Faltan `perfil_interes`, `perfil_habilidad`, `relacion_meta`, `ruta`, `soporta_movilidad`. | Definidos en sección 3. |
| 3 | Los pesos podían no sumar 1. | Se renormaliza por los pesos con evidencia. |
| 4 | Empates (≤ 0.05) y desacuerdos (≥ 0.25) solo descritos. | Se implementan en `presentacion.py`, no en Prolog. |
| 5 | `session_id` del cliente usado en nombre de archivo. | El servidor genera uuid propio para el archivo temporal. |
| 6 | Nombre del modelo Gemini fijado en el texto. | Se lee de variable de entorno y se verifica al arrancar. |
| 7 | `movilidad(e1, indistinto)` nunca casaba con `soporta_movilidad/2`: una persona sin preferencia de movilidad quedaba **sin ninguna carrera compatible** en el bloque de contexto. | `indistinto` es un valor solo del estudiante y nunca aparece en el catálogo; es compatible con toda carrera que tenga al menos un `soporta_movilidad` (cláusula `movilidad_ok/2`, sección 4). |

## 1. Átomos válidos (CONGELADA (T01))

Todo en minúsculas, sin tildes, con guion bajo.

- **Áreas de interés:** `matematica`, `informatica`, `comunicacion`, `ciencias_naturales`, `gestion`, `arte_diseno`
- **Habilidades:** `analisis_logico`, `programacion_tecnica`, `comunicacion_oral`, `trabajo_equipo`, `creatividad`, `organizacion_liderazgo`
- **Metas:** `estabilidad_laboral`, `emprender`, `ayudar_personas`, `investigar`, `innovar_tecnologia`, `buen_ingreso`
- **Formación:** `universitaria`, `tecnica`
- **Movilidad:** `peru`, `extranjero`, `indistinto`
- **Nivel:** entero 0..4 (0 = nada, 4 = mucho). Para habilidades además `desconocido` (nunca se convierte en 0).

`indistinto` es un valor **solo del estudiante**: nunca aparece en `soporta_movilidad/2` del catálogo (ver sección 4). Los ids de carrera no pueden coincidir con un átomo de área (por eso `comunicacion_social` y no `comunicacion`). Carreras y fuentes del catálogo: `docs/catalogo/fichas.md`.

Estos mismos átomos alimentan los `enum` del esquema Gemini, los chips del frontend y el validador. **Una sola lista** (`backend/app/atomos.py`) generada o verificada contra `catalogo.pl`; un test debe fallar si difieren.

## 2. Hechos de sesión (archivo temporal)

El estudiante siempre es el átomo `e1` (cada evaluación es un proceso aparte).

```prolog
interes(e1, matematica, 4).
habilidad(e1, analisis_logico, 3).
habilidad(e1, trabajo_equipo, desconocido).
meta(e1, innovar_tecnologia).
prefiere_formacion(e1, universitaria).
movilidad(e1, peru).
```

Política de datos faltantes:
- **Intereses:** lo no mencionado, **después de que el estudiante confirme su lista** ("¿algo más que te guste?"), se registra con nivel 0. Antes de confirmar, no se escribe nada.
- **Habilidades:** lo no mencionado o sin experiencia se registra como `desconocido`.
- **Contexto:** si falta, no se escribe el hecho; el bloque de contexto muestra "sin datos".

## 3. Catálogo (`catalogo.pl`)

```prolog
carrera(ing_sistemas).
nombre_carrera(ing_sistemas, 'Ingeniería de Sistemas').
perfil_interes(ing_sistemas, [informatica-0.6, matematica-0.4]).   % pesos suman 1.0
perfil_habilidad(ing_sistemas, [analisis_logico, programacion_tecnica, trabajo_equipo]).
relacion_meta(ing_sistemas, innovar_tecnologia).
relacion_meta(ing_sistemas, buen_ingreso).
ruta(ing_sistemas, universitaria).
ruta(ing_sistemas, tecnica).
soporta_movilidad(ing_sistemas, peru).
soporta_movilidad(ing_sistemas, extranjero).
fuente(ing_sistemas, src_ejemplo_1).
fuente_doc(src_ejemplo_1, 'Título de la fuente', 'https://...', '2026-12-01').
```

El bloque anterior es **ilustrativo** (formato de los hechos). Los valores reales de cada carrera (por ejemplo, `ing_sistemas` no lleva `extranjero` ni `buen_ingreso`) son los de la tabla resumen de `docs/catalogo/fichas.md`.

Reglas de contenido y ficha: sección 8.

## 4. Reglas (`reglas.pl`) — versión corregida

> Aviso: escrito sin poder ejecutar SWI-Prolog. **Validar el día 1** con `swipl` y los perfiles de prueba antes de construir encima.

```prolog
:- dynamic interes/3, habilidad/3, meta/2, prefiere_formacion/2, movilidad/2.

cobertura_minima(2).

% AGENTE 1: promedio ponderado solo sobre evidencia conocida (renormaliza pesos)
puntaje_interes(E, C, P, N) :-
    perfil_interes(C, Pares),
    findall(Peso-V, (member(Area-Peso, Pares), interes(E, Area, V), number(V)), Ev),
    length(Ev, N), cobertura_minima(Min), N >= Min,
    findall(Peso, member(Peso-_, Ev), Ps), sum_list(Ps, SP),
    findall(X, (member(Peso-V, Ev), X is Peso * V / 4.0), Xs), sum_list(Xs, SX),
    P is SX / SP.

% AGENTE 2: promedio sobre habilidades con nivel conocido; 'desconocido' no cuenta
puntaje_habilidad(E, C, P, N) :-
    perfil_habilidad(C, Hs),
    findall(V, (member(Hab, Hs), habilidad(E, Hab, V), number(V)), Vs),
    length(Vs, N), cobertura_minima(Min), N >= Min,
    sum_list(Vs, S),
    P is S / (4.0 * N).

% INTEGRADOR: núcleo vocacional 50/50
base_vocacional(E, C, Base, I, H, NI, NH) :-
    puntaje_interes(E, C, I, NI),
    puntaje_habilidad(E, C, H, NH),
    Base is 0.5 * I + 0.5 * H.

% AGENTE 3: contexto, separado del núcleo (no altera el puntaje)
compatible_contexto(E, C, Meta, Formacion, Movilidad) :-
    meta(E, Meta),            relacion_meta(C, Meta),
    prefiere_formacion(E, Formacion), ruta(C, Formacion),
    movilidad(E, Movilidad),  soporta_movilidad(C, Movilidad).
    % T02 sustituye la última línea por: movilidad(E, Movilidad), movilidad_ok(Movilidad, C).

% SALIDA para el backend
ejecutar_evaluacion(E) :-
    forall(carrera(C), format('CARRERA|~w~n', [C])),
    forall(base_vocacional(E, C, Base, I, H, NI, NH),
           format('VOCACIONAL|~w|~4f|~4f|~4f|~w|~w~n', [C, I, H, Base, NI, NH])),
    forall(( perfil_interes(C, Pares), member(Area-Peso, Pares),
             interes(E, Area, V), number(V) ),
           format('TRAZA|~w|interes|~w|~w|~2f~n', [C, Area, V, Peso])),
    forall(( perfil_habilidad(C, Hs), member(Hab, Hs),
             habilidad(E, Hab, V), number(V) ),
           format('TRAZA|~w|habilidad|~w|~w|-~n', [C, Hab, V])),
    forall(compatible_contexto(E, C, M, F, Mo),
           ( ( fuente(C, Fid) -> true ; Fid = sin_fuente ),
             format('CONTEXTO|~w|~w|~w|~w|~w~n', [C, M, F, Mo, Fid]) )),
    forall(fuente_doc(Id, T, U, Fe),
           format('FUENTE|~w|~w|~w|~w~n', [Id, T, U, Fe])).
```

**Movilidad `indistinto` (T01).** `indistinto` es un valor solo del estudiante y **nunca** aparece en el catálogo. Una persona con `movilidad(e1, indistinto)` es compatible con cualquier carrera que tenga al menos un `soporta_movilidad/2`. Boceto de la cláusula, **sin ejecutar; T02 la valida con swipl**:

```prolog
movilidad_ok(indistinto, C) :- !, once(soporta_movilidad(C, _)).
movilidad_ok(M, C) :- soporta_movilidad(C, M).
```

Nota (revisión T01, R3): el boceto solo es correcto con `C` y `M` ligadas, como ocurre dentro de `compatible_contexto`. **T02: ligar C con carrera(C) y añadir un test** (por ejemplo, `movilidad_ok(indistinto, C) :- !, carrera(C), once(soporta_movilidad(C, _)).`).

En `CONTEXTO|...` la columna de movilidad muestra el valor del estudiante (`indistinto`).

Ejecución: `swipl -q -s catalogo.pl -s reglas.pl -s <carpeta_temporal>/<uuid>.pl -g "ejecutar_evaluacion(e1)" -t halt`. El archivo temporal se crea con `tempfile` (nunca una ruta `/tmp` fija: el desarrollo es en Windows). Verificar **código de salida** y `stderr`; timeout 5 s. Si falla, el backend responde con un mensaje amable y conserva la sesión.

Interpretación en backend: una carrera en `CARRERA` y no en `VOCACIONAL` = "evidencia insuficiente" (se informa, no se oculta). Ordenar por `Base` descendente, desempatar por nombre.

## 5. Esquemas del extractor Gemini (uno por fase)

Uno por fase (intereses transcrito en T01 desde `docs/referencia/01-arquitectura-hibrida.md`, §3.1, ajustado a la sección 1 y al estilo de las otras dos fases):

```json
// FASE intereses
{"type":"OBJECT","properties":{
  "intereses_detectados":{"type":"ARRAY","items":{"type":"OBJECT","properties":{
    "area":{"type":"STRING","enum":["matematica","informatica","comunicacion","ciencias_naturales","gestion","arte_diseno"]},
    "nivel":{"type":"INTEGER"},
    "actividad_concreta":{"type":"STRING"}},
    "required":["area"]}},
  "ambiguedades":{"type":"ARRAY","items":{"type":"STRING"}},
  "omitido_explicitamente":{"type":"BOOLEAN"}},
 "required":["intereses_detectados","ambiguedades","omitido_explicitamente"]}

// FASE habilidades
{"type":"OBJECT","properties":{
  "habilidades_detectadas":{"type":"ARRAY","items":{"type":"OBJECT","properties":{
    "habilidad":{"type":"STRING","enum":["analisis_logico","programacion_tecnica","comunicacion_oral","trabajo_equipo","creatividad","organizacion_liderazgo"]},
    "nivel":{"type":"INTEGER"},
    "sin_experiencia":{"type":"BOOLEAN"},
    "evidencia":{"type":"STRING"}},
    "required":["habilidad","sin_experiencia"]}},
  "ambiguedades":{"type":"ARRAY","items":{"type":"STRING"}},
  "omitido_explicitamente":{"type":"BOOLEAN"}},
 "required":["habilidades_detectadas","ambiguedades","omitido_explicitamente"]}

// FASE contexto
{"type":"OBJECT","properties":{
  "metas":{"type":"ARRAY","items":{"type":"STRING","enum":["estabilidad_laboral","emprender","ayudar_personas","investigar","innovar_tecnologia","buen_ingreso"]}},
  "formacion":{"type":"STRING","enum":["universitaria","tecnica","no_indica"]},
  "movilidad":{"type":"STRING","enum":["peru","extranjero","indistinto","no_indica"]},
  "ambiguedades":{"type":"ARRAY","items":{"type":"STRING"}},
  "omitido_explicitamente":{"type":"BOOLEAN"}},
 "required":["metas","formacion","movilidad","ambiguedades","omitido_explicitamente"]}
```

Notas:
- No confiar en `minimum`/`maximum` del esquema: **el backend hace clamp a 0..4** y descarta lo inválido. Verificar en la documentación vigente qué palabras clave del esquema soporta el modelo elegido.
  - Consultado el 2026-12-09 (https://ai.google.dev/gemini-api/docs/structured-output): la salida estructurada admite un subconjunto de JSON Schema que incluye `enum`, `required`, `items` y, para enteros, `minimum`/`maximum`. Los ejemplos vigentes usan tipos en minúscula (`"object"`, `"string"`) en el campo de esquema JSON; los bloques de arriba usan el estilo en mayúscula (`"OBJECT"`). T06 confirma qué estilo acepta el SDK elegido y adapta los bloques sin cambiar su contenido.
- `nivel` no es obligatorio en ninguna fase (no está en `required`): si falta, se aplica la nota de abajo.
- `evidencia` y `actividad_concreta` son texto libre solo para mostrar; **nunca** entran a Prolog.
- Si `nivel` falta pero hay mención positiva, el backend pregunta nivel con chips (0..4) en vez de inventarlo.

## 6. API REST

| Método | Ruta | Cuerpo | Respuesta |
|---|---|---|---|
| POST | `/sesion` | — | `{session_id, mensaje, chips, progreso}` |
| POST | `/mensaje` | `{session_id, texto?, chip?}` | `{accion, mensaje, chips[], progreso, resultados?, ia_estado}` |
| ~~POST~~ | ~~`/corregir`~~ | — | **fuera de alcance (D18)**; Reiniciar = `DELETE /sesion/{id}` y nueva sesión |
| GET | `/sesion/{id}` | — | creencias actuales (para el panel "lo que entendí") |
| DELETE | `/sesion/{id}` | — | borra la sesión |
| GET | `/salud` | — | `{swipl: ok/error, gemini: live/degradado/off}` |

`ia_estado`: `ok`, `degradado` (se usó respaldo) o `off`. El frontend lo muestra de forma discreta.
`resultados`: `{nucleo:[{carrera, nombre, interes, habilidad, base, cobertura:{i,h}, etiquetas:[empate|desacuerdo], trazas:[...]}], contexto:[...], fuentes:[...], insuficientes:[...]}`.

## 7. Estado de sesión (referencia; el estado vigente es `VocState` en `ARQUITECTURA.md`)

```json
{"session_id":"...","creado":"ts","ultimo_uso":"ts","fase":"INTERESES",
 "creencias":{"intereses":{"matematica":4},"habilidades":{"trabajo_equipo":"desconocido"},
              "metas":[],"formacion":null,"movilidad":null,
              "intereses_confirmados":false},
 "pendiente":{"tipo":"aclaracion_interes","objetivo":"matematica","intentos":1},
 "omitidos":["contexto"],"historial":[{"rol":"est","texto":"..."}]}
```

TTL de 60 minutos, limpieza al arrancar y cada 10 minutos. Límite de longitud de mensaje (500 caracteres) y de historial.

## 8. Catálogo: reglas de contenido y ficha

El catálogo es el mayor riesgo del proyecto: es **investigación**, no código. Empezar el día 1 y repartirlo.

### Reglas de contenido

1. **5 carreras** (si el tiempo aprieta, 3 completas el día 1 y 2 más el día 3).
2. Cada carrera lleva **al menos una fuente documentada con fecha de consulta**: página oficial de la universidad o institución, o fuente oficial (por ejemplo, ministerio o entidad reguladora). Nada de blogs como única fuente.
3. **Prohibido** incluir salarios, tasas de empleo o cifras que no estén en una fuente citada.
4. Los **pesos de interés** (suman 1.0) y las **3 habilidades** de cada carrera se justifican en una línea, basada en el perfil de ingreso, el plan de estudios o el perfil del egresado publicado.
5. Todo átomo usado debe existir en la lista de átomos de la sección 1.
6. Rutas formativas (`universitaria`, `tecnica`) y movilidad (`peru`, `extranjero`) solo si la fuente respalda.

### Carreras candidatas (CONFIRMAR con el equipo y el docente)

Elegir 5 que cubran distintas áreas, para que el ranking varíe según el perfil. Una combinación posible:

| Candidata | Áreas que cubre |
|---|---|
| Ingeniería de Sistemas / Informática | informatica, matematica |
| Administración | gestion, comunicacion |
| Comunicación / Psicología | comunicacion, ayudar_personas |
| Enfermería / Biología | ciencias_naturales |
| Diseño gráfico / Arquitectura | arte_diseno |

Priorizar las carreras que existan en la UNS u otras instituciones de Nuevo Chimbote, para que la lectura de contexto sea realmente útil.

### Ficha por carrera (copiar y llenar)

```
Carrera (id Prolog):           ej. ing_sistemas
Nombre visible:
Institución(es) / ciudad:
Intereses y pesos:             area1-0.6, area2-0.4     Justificación (1 línea):
Habilidades (3):               h1, h2, h3               Justificación (1 línea):
Metas relacionadas:            m1, m2
Rutas formativas:              universitaria / tecnica
Movilidad:                     peru / extranjero        Respaldo:
Fuente 1:                      título | URL | fecha de consulta (AAAA-MM-DD)
Fuente 2 (opcional):
Responsable de la ficha:
Revisado por:
```

### Lista de verificación antes de pasar a Prolog

- [ ] Los pesos de cada carrera suman 1.0.
- [ ] Ningún átomo fuera de la lista congelada.
- [ ] Cada carrera tiene `fuente/2` y su `fuente_doc/4`.
- [ ] Las áreas están repartidas: ningún área domina todas las carreras.
- [ ] 6 perfiles ficticios (uno por cada carrera más uno "mixto") producen el ranking esperado por el equipo.
