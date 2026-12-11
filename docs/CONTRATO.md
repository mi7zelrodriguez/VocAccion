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

**Formato del archivo (T02, D36).** Hechos sin variables y en UTF-8. **El orden es libre**: los hechos de distintos predicados pueden ir intercalados (por ejemplo, en el orden de la conversación) sin avisos ni error, porque cada especialista declara `discontiguous` los 5 predicados de sesión (sección 4); `--on-warning=status` se mantiene. Un hecho repetido no cuenta dos veces (sección 4).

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
fuente(ing_sistemas, src_ejemplo_1).            % una carrera puede tener varias fuente/2
fuente(ing_sistemas, src_ejemplo_2).
fuente_doc(src_ejemplo_1, 'Título de la fuente', 'https://...', '2026-12-01').
fuente_doc(src_ejemplo_2, 'Otra fuente', 'https://...', '2026-12-01').

cobertura_minima(2).   % evidencias mínimas por especialista (sección 4)
nivel_maximo(4).       % nivel máximo de interés y habilidad (sección 1)
```

El bloque anterior es **ilustrativo** (formato de los hechos). Los valores reales de cada carrera (por ejemplo, `ing_sistemas` no lleva `extranjero` ni `buen_ingreso`) son los de la tabla resumen de `docs/catalogo/fichas.md`, transcrita literalmente a `prolog/catalogo.pl` (un test lo comprueba campo a campo). El catálogo nunca contiene `indistinto` ni `extranjero` (D23, D27).

Reglas de contenido y ficha: sección 8.

## 4. Reglas (`intereses.pl`, `habilidades.pl`, `contexto.pl`, `integrador.pl`)

Código real de `prolog/` (comentarios de cabecera omitidos), validado con SWI-Prolog 11.0.2 en T02 (Windows y CI Linux) con los 7 perfiles de `prolog/tests/perfiles/`. Los archivos no usan `module/2`: todos se cargan en `user`. **Cada especialista declara `dynamic` los hechos de sesión que usa y `discontiguous` los 5 predicados de sesión** (también los de otros agentes, D36), para poder cargarse solo con `catalogo.pl` y una sesión completa en cualquier orden, sin errores ni avisos. `cobertura_minima/1` y `nivel_maximo/1` viven en `catalogo.pl`.

**Hechos repetidos.** Un hecho de sesión repetido (o dos niveles para la misma área o habilidad) cuenta **una sola vez**: la evidencia se toma con `once/1` por área o habilidad, y el contexto con `distinct/2` por valor.

```prolog
% intereses.pl — AGENTE 1: promedio ponderado solo sobre evidencia conocida (renormaliza pesos)
:- dynamic interes/3.
:- discontiguous interes/3, habilidad/3, meta/2, prefiere_formacion/2, movilidad/2.  % D36

% evidencia_interes(+E, ?C, -Area, -Peso, -V): área del perfil de C con nivel numérico.
evidencia_interes(E, C, Area, Peso, V) :-
    perfil_interes(C, Pares),
    member(Area-Peso, Pares),
    once(( interes(E, Area, V), number(V) )).

% puntaje_interes(+E, ?C, -P, -N)
puntaje_interes(E, C, P, N) :-
    carrera(C),
    findall(Peso-V, evidencia_interes(E, C, _, Peso, V), Ev),
    length(Ev, N), cobertura_minima(Min), N >= Min,
    nivel_maximo(Max),
    findall(Peso, member(Peso-_, Ev), Ps), sum_list(Ps, SP),
    findall(X, ( member(Peso-V, Ev), X is Peso * V / Max ), Xs), sum_list(Xs, SX),
    P is SX / SP.

% habilidades.pl — AGENTE 2: promedio sobre habilidades con nivel conocido; 'desconocido' no cuenta
:- dynamic habilidad/3.
:- discontiguous interes/3, habilidad/3, meta/2, prefiere_formacion/2, movilidad/2.  % D36

% evidencia_habilidad(+E, ?C, -Hab, -V): habilidad del perfil de C con nivel numérico.
evidencia_habilidad(E, C, Hab, V) :-
    perfil_habilidad(C, Hs),
    member(Hab, Hs),
    once(( habilidad(E, Hab, V), number(V) )).

% puntaje_habilidad(+E, ?C, -P, -N)
puntaje_habilidad(E, C, P, N) :-
    carrera(C),
    findall(V, evidencia_habilidad(E, C, _, V), Vs),
    length(Vs, N), cobertura_minima(Min), N >= Min,
    nivel_maximo(Max), sum_list(Vs, S),
    P is S / (Max * N).

% contexto.pl — AGENTE 3: contexto por dimensión, separado del núcleo (no altera el puntaje)
:- dynamic meta/2, prefiere_formacion/2, movilidad/2.
:- discontiguous interes/3, habilidad/3, meta/2, prefiere_formacion/2, movilidad/2.  % D36

% movilidad_ok(?M, ?C): 'indistinto' (solo del estudiante) vale para toda carrera con alguna movilidad.
movilidad_ok(M, C) :- M == indistinto, !, carrera(C), once(soporta_movilidad(C, _)).
movilidad_ok(M, C) :- soporta_movilidad(C, M).

% valor_estudiante(+E, ?Dimension, -Valor)
valor_estudiante(E, meta, V)      :- distinct(V, meta(E, V)).
valor_estudiante(E, formacion, V) :- distinct(V, prefiere_formacion(E, V)).
valor_estudiante(E, movilidad, V) :- distinct(V, movilidad(E, V)).

% registra(+Dimension, ?C, +Valor): la carrera C registra ese valor en el catálogo.
registra(meta, C, V)      :- relacion_meta(C, V).
registra(formacion, C, V) :- ruta(C, V).
registra(movilidad, C, V) :- movilidad_ok(V, C).

% estado_contexto(+Dimension, +C, +Valor, -Estado)
estado_contexto(D, C, V, coincide)      :- once(registra(D, C, V)), !.
estado_contexto(D, _, V, no_registrado) :- once(registra(D, _, V)), !.
estado_contexto(_, _, _, sin_datos).

% evaluar_contexto(+E, ?C, -Dimension, -Valor, -Estado)
evaluar_contexto(E, C, Dimension, Valor, Estado) :-
    carrera(C),
    valor_estudiante(E, Dimension, Valor),
    estado_contexto(Dimension, C, Valor, Estado).

% integrador.pl — INTEGRADOR: núcleo vocacional 50/50 y salida para el backend
% base_vocacional(+E, ?C, -Base, -I, -H, -NI, -NH)
base_vocacional(E, C, Base, I, H, NI, NH) :-
    puntaje_interes(E, C, I, NI),
    puntaje_habilidad(E, C, H, NH),
    Base is (I + H) / 2.

% ejecutar_evaluacion(+E): escribe en user_output (UTF-8) el formato de abajo; falla si una
% carrera no tiene nombre o una fuente no tiene documento (código de salida distinto de 0).
ejecutar_evaluacion(E) :-
    set_stream(user_output, encoding(utf8)),
    emitir_carreras, emitir_vocacional(E), emitir_trazas(E), emitir_contexto(E), emitir_fuentes.

emitir_carreras :-
    forall(carrera(C), ( once(nombre_carrera(C, Nombre)),
                         format('CARRERA|~w|~w~n', [C, Nombre]) )).
emitir_vocacional(E) :-
    forall(base_vocacional(E, C, Base, I, H, NI, NH),
           format('VOCACIONAL|~w|~4f|~4f|~4f|~w|~w~n', [C, I, H, Base, NI, NH])).
emitir_trazas(E) :-   % la misma evidencia que los puntajes: 'desconocido' nunca aparece
    forall(evidencia_interes(E, C, Area, Peso, V),
           format('TRAZA|~w|interes|~w|~w|~2f~n', [C, Area, V, Peso])),
    forall(evidencia_habilidad(E, C, Hab, V),
           format('TRAZA|~w|habilidad|~w|~w|-~n', [C, Hab, V])).
emitir_contexto(E) :-
    forall(evaluar_contexto(E, C, Dimension, Valor, Estado),
           format('CONTEXTO|~w|~w|~w|~w~n', [C, Dimension, Valor, Estado])).
emitir_fuentes :-     % todas las fuentes de cada carrera
    forall(( carrera(C), fuente(C, Fid) ),
           ( once(fuente_doc(Fid, Titulo, Url, Fecha)),
             format('FUENTE|~w|~w|~w|~w|~w~n', [C, Fid, Titulo, Url, Fecha]) )).
```

**Contexto por dimensión (D32).** `evaluar_contexto/5` sustituye a `compatible_contexto/5`. Las tres dimensiones (`meta`, `formacion`, `movilidad`) son independientes: si falta un hecho del estudiante, esa dimensión no produce línea y las demás siguen. Una línea por carrera, dimensión y valor del estudiante (varias metas, varias líneas). Estados:

| Estado | Significa |
|---|---|
| `coincide` | La carrera registra ese valor en el catálogo. |
| `no_registrado` | Otra carrera lo registra, esta no. |
| `sin_datos` | Ninguna carrera lo registra (por ejemplo, `buen_ingreso`, `extranjero`). |

Con `movilidad(e1, indistinto)` el estado es `coincide` en toda carrera con `movilidad_ok` y el valor mostrado es `indistinto`. `movilidad_ok/2` usa la guarda `M == indistinto` (no unifica en la cabeza): con `C` libre devuelve cada carrera una vez, y con `M` libre no fuerza `indistinto`.

### Formato de salida (D33)

Una línea por hecho, campos separados por `|`, sin `|` dentro de los campos. Número exacto de campos por tipo:

| Línea | Campos | Ejemplo |
|---|---|---|
| `CARRERA\|id\|nombre` | 3 | `CARRERA\|ing_sistemas\|Ingeniería de Sistemas` |
| `VOCACIONAL\|id\|interes\|habilidad\|base\|ni\|nh` | 7 | `VOCACIONAL\|ing_sistemas\|0.6125\|0.8333\|0.7229\|3\|3` (4 decimales) |
| `TRAZA\|id\|interes\|area\|valor\|peso` | 6 | `TRAZA\|ing_sistemas\|interes\|informatica\|4\|0.50` |
| `TRAZA\|id\|habilidad\|hab\|valor\|-` | 6 | `TRAZA\|ing_sistemas\|habilidad\|analisis_logico\|4\|-` |
| `CONTEXTO\|id\|dimension\|valor\|estado` | 5 | `CONTEXTO\|enfermeria\|meta\|innovar_tecnologia\|no_registrado` |
| `FUENTE\|id_carrera\|id_fuente\|titulo\|url\|fecha` | 6 | una línea por cada `fuente/2` de cada carrera (todas) |

`TRAZA` solo lleva evidencia numérica: `desconocido` nunca aparece. La salida es UTF-8 en Windows y Linux, también con `LC_ALL=C` (lo fuerza `set_stream/2`); en Windows las líneas terminan en `\r\n` y el backend debe usar `splitlines()`.

### Ejecución y códigos de salida (D34)

Comando real, validado con SWI-Prolog 11.0.2 (ejecutar con `cwd` en `prolog/` o pasar rutas absolutas; cada ruta es un argumento aparte, sin `shell`):

```
swipl --on-error=status --on-warning=status -q -f none -F none -s catalogo.pl -s intereses.pl -s habilidades.pl -s contexto.pl -s integrador.pl -s <carpeta_temporal>/<uuid>.pl -g "ejecutar_evaluacion(e1)" -t halt
```

- `-f none -F none`: no carga archivos de inicio del usuario ni del sistema (resultado reproducible).
- `--on-error=status --on-warning=status`: un error o aviso al cargar (sintaxis rota, archivo inexistente) hace que `halt` termine con código distinto de 0.
- Un objetivo `-g` que falla termina con código 1 y uno que lanza una excepción con código 2.
- **Regla:** un error de carga o de ejecución nunca termina con código 0. El backend verifica código de salida y `stderr` (vacío en éxito); timeout 5 s.
- **Con código distinto de 0 el backend descarta TODA la salida** (`stdout` completo), aunque contenga líneas válidas: un error en tiempo de ejecución puede dejar líneas parciales (por ejemplo, `CARRERA`, `VOCACIONAL` y `TRAZA` antes de fallar en el contexto).

El archivo temporal se crea con `tempfile` (nunca una ruta `/tmp` fija: el desarrollo es en Windows). Si falla, el backend responde con un mensaje amable y conserva la sesión.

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
- **Nivel faltante (T04).** Toda salida de un extractor pasa por `validator.py` (descarta lo desconocido, clamp 0..4). Si `nivel` falta:
  - **En texto**, una mención de área o habilidad sin marcador de intensidad cuenta como mención positiva: `NIVEL_MENCION_POSITIVA = 3` (`settings.py`). Excepción: si el mensaje trae **exactamente un área y es genérica** (sin `actividad_concreta`), no se registra aún: se abre `pendiente` `actividad_interes` con `nivel_provisional` = la intensidad expresada (o ninguna) y se pide una actividad concreta.
  - **Por chip** (`interes:<area>` o `habilidad:<h>`), el nivel nunca se supone: se abre `pendiente` `nivel_interes` o `nivel_habilidad` y se pregunta con chips `nivel:0..4` (y `sin_experiencia` en habilidades).
  - Una aclaración agotada (`MAX_ACLARACIONES = 2` intentos) se cierra con `nivel_provisional` o, si no hay, con 3.
- **Re-mención (T04, R6).** Una mención sin marcador explícito no cambia un nivel ya registrado; con marcador o negación sí. `desconocido` siempre se puede sobrescribir. Un área genérica ya registrada no reabre la aclaración, y tampoco un área genérica negada ("no me gusta el arte" registra 0).
- **Aclaración abierta (T04, R2).** Solo la resuelve un nivel **libre**: un marcador que no acompaña a ninguna otra mención ("mucho", "no", o "mucho, pero odio la biología" → 4 para el objetivo). "odio la biología" registra biología en 0 y cuenta un intento más para el objetivo.
- El extractor de respaldo (`extractor_respaldo.py`, `GEMINI_MODE=off`) devuelve exactamente esta forma con `ambiguedades: []`. Reglas (ronda 2 de T04):
  - **Cláusulas** por `. , ; : ! ?`, "pero" y "aunque"; nada cruza una cláusula. **Segmentos** dentro de la cláusula por "y", "e" y "ni".
  - Un segmento con marcador propio lo usa (anterior más cercano y, si no hay, el siguiente); un intensificador pegado se une al marcador ("me gusta mucho" = 4). Un segmento sin marcador lo hereda del vecino de la misma cláusula: del anterior si allí el marcador iba antes de la mención, del siguiente si iba después ("programar y dibujar me encantan" = 4 y 4).
  - **Negación** ("no", "ni", "tampoco", "nunca"): niega el marcador siguiente del segmento; si no hay, la mención siguiente; si no hay nada a su derecha (**pospuesta**: "la matemática no", "exponer tampoco"), la mención anterior del mismo segmento. Un segmento que empieza por "ni" va negado (negación **antepuesta**, que se propaga: "no me gusta ni dibujar ni pintar" = 0). Un segmento con negación propia **nunca hereda** el marcador de un vecino, y la negación pospuesta no sale de su segmento ("me encanta programar y la matemática no" = 4 y 0). Nunca da 2 o más: intereses 0 ("no me gusta"), o 1 si niega "mucho"/"tanto" ("no me gusta mucho"); habilidades 1 ("no soy muy bueno"), y sin experiencia se mantiene. No niegan "no solo" ni "no me cuesta" (= 3).
  - "no sé <actividad>": en intereses no se registra; en habilidades es `sin_experiencia` ("no se me da bien" sí es negación).
  - **Omisión explícita** ("no sé", "paso", "prefiero no decir", "ni idea") solo si es el mensaje entero.
  - "ciencias de la comunicación" → `comunicacion` y "ciencias de la computación" → `informatica`; "ciencias" solo vale `ciencias_naturales` sola o como "ciencias naturales".
  - En habilidades, sin aclaración abierta, una frase de cierre con el mensaje entero ("eso es todo", "nada más", "listo", "no") equivale a `continuar`.

## 6. API REST

| Método | Ruta | Cuerpo | Respuesta |
|---|---|---|---|
| POST | `/sesion` | — | `200 {session_id, mensaje, chips, progreso, pasos}` |
| POST | `/mensaje` | `{session_id, texto?, chip?}` | `200 {accion, mensaje, chips, progreso, pasos, resultados?, ia_estado}` |
| ~~POST~~ | ~~`/corregir`~~ | — | **fuera de alcance (D18)**; Reiniciar = `DELETE /sesion/{id}` y nueva sesión |
| GET | `/sesion/{id}` | — | `200 {session_id, fase, creencias}` (para el panel "lo que entendí") |
| DELETE | `/sesion/{id}` | — | `204` sin cuerpo; borra el hilo del checkpointer |
| GET | `/salud` | — | `200 {swipl: "ok"\|"error", gemini: "live"\|"degradado"\|"off"}` |
| GET | `/etiquetas` | — | `200 {areas, habilidades, metas, formacion, movilidad, carreras}`, cada uno `{atomo o id: nombre visible}` (T05) |
| GET | `/` | — | `200` `frontend/index.html` (`text/html`) (T05) |
| GET | `/static/{ruta}` | — | archivos de `frontend/` (`.js` → `text/javascript`, `.css` → `text/css`, `.woff2` → `font/woff2`, `.svg` → `image/svg+xml`, `.png` → `image/png`, `.webmanifest` → `application/manifest+json`); fuera de `frontend/` o inexistente → `404 {"detalle"}` (T05) |

Tipos y reglas (T03, T04):

- `session_id`: uuid generado por el servidor en `POST /sesion` (igual al `thread_id` del checkpointer).
- `POST /sesion` invoca el grafo con la entrada vacía: la sesión nace en `BIENVENIDA` y la respuesta trae el mensaje de bienvenida.
- Petición de `/mensaje`: `texto` (opcional, máximo 500 caracteres) y `chip` (opcional, el `id` de un chip, máximo 500 caracteres). Campos desconocidos o tipos inválidos → `422`. Sin `texto` ni `chip` (o solo espacios) → `200` sin avanzar de fase (el agente repite la pregunta).
- `chips`: `[{"id": str, "texto": str}]` (T04). Ids válidos (los valida `validator.validar_chip` contra `atomos.py`): `interes:<area>`, `habilidad:<h>`, `nivel:<0..4>`, `sin_experiencia`, `meta:<m>`, `formacion:<f>`, `movilidad:<m>`, `confirmar`, `continuar`, `omitir`. **El chip tiene prioridad sobre el texto.** Un chip inválido o que no se ofreció en el turno anterior se trata como entrada vacía (no avanza ni cuenta). Chips ofrecidos (`templates.chips_disponibles`):
  - `BIENVENIDA` e `INTERESES`: áreas aún no dadas + `omitir` ("Prefiero no decir"). Con la confirmación pedida: `confirmar` ("Eso es todo") + áreas restantes.
  - `HABILIDADES`: habilidades aún no dadas + `omitir` (+ `continuar` si ya hay alguna).
  - Con un nivel pendiente: `nivel:0..4` (Nada, Un poco, Regular, Bastante, Mucho); en habilidades además `sin_experiencia`. Con una actividad pendiente: solo `omitir`.
  - `CONTEXTO`: metas no elegidas, formación y movilidad si aún no se eligieron (cada una es un valor único) + `continuar` ("Ver resultados").
  - `RESULTADOS`: `[]`.
- `progreso`: `{"fase": str, "paso": int, "total": 4}`, con `paso` de 0 (`BIENVENIDA`) a 4 (`RESULTADOS`).
- `accion`: valor de `Accion` (ARQUITECTURA, «Acciones posibles»).
- `resultados`: solo aparece si `accion == MOSTRAR_RESULTADOS` y Prolog respondió; si no, la clave se omite (T04).
- `session_id` inexistente o borrado → `404 {"detalle": "La sesión no existe o fue borrada."}` en `/mensaje`, `GET` y `DELETE`.
- Cuerpo inválido (JSON mal formado, campo desconocido, tipo incorrecto, `texto` o `chip` de más de 500 caracteres, `session_id` ausente o que no es texto) → `422 {"detalle": "La petición no es válida. Revisa los datos enviados."}`.
- **Toda respuesta de error tiene la forma `{"detalle": <texto fijo>}`** (también 404 de ruta y 405) y nunca devuelve contenido de la petición: ni el texto, ni el id, ni `input`, `ctx` o mensajes derivados del valor.
- Error interno → `500 {"detalle": "Algo salió mal de nuestro lado. Intenta de nuevo en un momento."}`; el estudiante nunca ve una traza. Si Prolog falla, `/mensaje` responde `200` con un mensaje amable, la sesión sigue utilizable y el siguiente turno reintenta.
- `/salud`: `swipl` es `ok` si una evaluación vacía termina bien; `gemini` es `off` mientras no exista el cliente (T06).
- Dos turnos simultáneos de la misma sesión se ejecutan uno tras otro (un candado por sesión). Un id inexistente no crea candado y `DELETE` libera el de la sesión borrada.
- Los logs nunca incluyen el texto del mensaje.
- `/etiquetas` (T05): nombres visibles de `templates.py` en el orden de los átomos de `atomos.py` (§1) y `carreras` (id → nombre) de `atomos.CARRERAS`; el frontend no duplica listas de átomos ni de carreras. Ejemplo: `{"areas": {"matematica": "Matemática", …}, "movilidad": {"peru": "En el Perú", …}}`.
- `mensaje` puede traer saltos de línea (la bienvenida tiene 2 líneas como máximo); el frontend los respeta y siempre lo muestra como texto, nunca como HTML.
- `pasos` (T05 ronda 2, `backend/app/pasos.py`, función pura): `[{"agente": str, "texto": str}]` en el orden en que corrieron los nodos del turno (`astream` con `subgraphs=True`). `agente` ∈ `Entrada`, `Agente de intereses`, `Agente de habilidades`, `Agente de metas y contexto`, `Integrador`, `Prolog`, `Presentación`, `Redactor`. Solo describe lo que la actualización del nodo prueba: sin cobertura no se afirma la consulta a Prolog y sin `resultados` no hay paso de Presentación. **Nunca incluye texto del estudiante**: solo nombres visibles de átomos validados, niveles y conteos.

`ia_estado`: `ok`, `degradado` (se usó respaldo) o `off` (siempre `off` hasta T06). El frontend lo muestra de forma discreta.
`resultados` (T04, `graph/presentacion.py`, funciones puras):

```
{nucleo:[{carrera, nombre, interes, habilidad, base, cobertura:{i,h}, etiquetas:[empate|desacuerdo],
          nota: str|null, trazas:[{tipo, atomo, valor, peso|null}]}],
 contexto:[{carrera, dimension, valor, estado}],
 fuentes:[{carrera, id, titulo, url, fecha}],
 insuficientes:[{carrera, nombre, cobertura:{i,h}, falta:["intereses"|"habilidades"]}],
 avisos:[str]}
```

- `nucleo`: carreras con línea `VOCACIONAL`, ordenadas por `base` descendente y luego por nombre. `cobertura` = número de trazas de interés (`i`) y de habilidad (`h`).
- `empate`: dos carreras consecutivas con `round(|Δbase|, 4) <= 0.05` (ambas). `desacuerdo`: `round(|interes − habilidad|, 4) >= 0.25`, con `nota` "Te interesa más de lo que hoy muestras en práctica." o "Muestras en práctica más de lo que hoy te interesa."; sin desacuerdo, `nota` es `null`.
- `insuficientes`: carreras sin `VOCACIONAL`; `falta` lista la dimensión con menos de `COBERTURA_MINIMA` trazas.
- `avisos`: (a) cada meta o movilidad con estado `sin_datos` en todas las carreras: "No tengo información respaldada sobre «X», así que no la uso para comparar." (D26, D27; la formación no genera aviso); (b) si `nucleo` está vacío, por qué y que puede reiniciar.
`contexto` y `fuentes` reflejan las líneas `CONTEXTO` y `FUENTE` de la sección 4 (D33): `estado` es `coincide`, `no_registrado` o `sin_datos`; `fuentes` lleva todas las fuentes de cada carrera.

## 7. Estado de sesión (referencia; el estado vigente es `VocState` en `ARQUITECTURA.md`)

```json
{"session_id":"...","creado":"ts","ultimo_uso":"ts","fase":"INTERESES",
 "creencias":{"intereses":{"matematica":4},"habilidades":{"trabajo_equipo":"desconocido"},
              "metas":[],"formacion":null,"movilidad":null,
              "intereses_confirmados":false},
 "pendiente":{"tipo":"actividad_interes","objetivo":"matematica","nivel_provisional":3,"intentos":1},
 "omitidos":["contexto"],
 "control":{"intentos":{"INTERESES":1},"confirmacion_pedida":false,"confirmacion_repetida":false}}
```

TTL de 60 minutos, limpieza al arrancar y cada 10 minutos (T07). Límite de longitud de mensaje: 500 caracteres. No se guarda historial de mensajes.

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
- [ ] 7 perfiles ficticios (`prolog/tests/perfiles/p1..p7.pl`, esperado en `prolog/tests/esperado.json`) producen el ranking esperado por el equipo (T02).
