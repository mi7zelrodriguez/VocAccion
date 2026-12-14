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

`indistinto` es un valor **solo del estudiante**: nunca aparece en `soporta_movilidad/2` del catálogo (ver sección 4). Los ids de carrera no pueden coincidir con un átomo de área (por eso `comunicacion_social` y no `comunicacion`). Carreras y fuentes del catálogo: `docs/catalogo/evidencias_uns.json` y sus fichas generadas, `docs/catalogo/fichas_uns.md` (D136).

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

El bloque anterior es **ilustrativo** (formato de los hechos). Los valores reales de cada carrera (por ejemplo, `ing_sistemas` no lleva `extranjero` ni `buen_ingreso`) son los de `docs/catalogo/evidencias_uns.json`: `scripts/generar_catalogo.py` genera `prolog/catalogo.pl` desde él (D136; no se edita a mano) y desde `docs/catalogo/contexto_uns.json` (D143, sección 8: `relacion_meta(_, buen_ingreso)` y `soporta_movilidad(_, extranjero)`), y un test falla si difieren, byte a byte y campo a campo. De cada carrera solo se emiten las `fuente/2` que citan sus evidencias, con la fecha de consulta; ningún campo puede llevar «|». El catálogo nunca contiene `indistinto` (D23); contiene `extranjero` desde D143.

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
| `sin_datos` | Ninguna carrera lo registra (por ejemplo, `estabilidad_laboral` o la formación `tecnica`). La presentación no muestra estas filas (§6, D143). |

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

## 5. Esquema del extractor (combinado, T06)

**Una sola llamada por mensaje con texto** extrae a la vez intereses, habilidades y contexto (D77). Nunca hay llamada con texto vacío o con chip. Cada especialista toma **su porción** y la valida con `validator.py`; el de la fase actual además recibe `ambiguedades` y `omitido_explicitamente`. El esquema se genera desde `atomos.py` (`gemini_client.esquema_extractor()`, un test lo compara con este bloque):

```json
{"type":"object","properties":{
  "intereses":{"type":"array","items":{"type":"object","properties":{
    "area":{"type":"string","enum":["matematica","informatica","comunicacion","ciencias_naturales","gestion","arte_diseno"]},
    "nivel":{"type":"integer"},
    "actividad_concreta":{"type":"string"}},
    "required":["area"]}},
  "habilidades":{"type":"array","items":{"type":"object","properties":{
    "habilidad":{"type":"string","enum":["analisis_logico","programacion_tecnica","comunicacion_oral","trabajo_equipo","creatividad","organizacion_liderazgo"]},
    "nivel":{"type":"integer"},
    "sin_experiencia":{"type":"boolean"},
    "evidencia":{"type":"string"}},
    "required":["habilidad","sin_experiencia"]}},
  "contexto":{"type":"object","properties":{
    "metas":{"type":"array","items":{"type":"string","enum":["estabilidad_laboral","emprender","ayudar_personas","investigar","innovar_tecnologia","buen_ingreso"]}},
    "formacion":{"type":"string","enum":["universitaria","tecnica","no_indica"]},
    "movilidad":{"type":"string","enum":["peru","extranjero","indistinto","no_indica"]}},
    "required":["metas","formacion","movilidad"]},
  "ambiguedades":{"type":"array","items":{"type":"string"}},
  "omitido_explicitamente":{"type":"boolean"}},
 "required":["intereses","habilidades","contexto","ambiguedades","omitido_explicitamente"]}
```

**Estilo de tipos (verificado en T06 con `google-genai==3.8.0` instalado, 2026-12-12).** El bloque es JSON Schema estándar con tipos en minúscula y se envía en `GenerateContentConfig.response_json_schema` (acepta el dict tal cual), con `response_mime_type="application/json"`. `response_schema` (`types.Schema`) también acepta `"OBJECT"` y `"object"`, pero no se usa. Se sustituyen los tres bloques por fase de T01–T04 (estilo `"OBJECT"`).

**Porción por fase (forma interna, la que valida `validar_extraccion` y leen los especialistas).** `validator.porcion(fase, combinada, es_de_fase)` la arma así; es la forma de T04, sin cambios:

| Fase | Porción |
|---|---|
| `INTERESES` | `{intereses_detectados: [{area, nivel, actividad_concreta}], ambiguedades, omitido_explicitamente}` |
| `HABILIDADES` | `{habilidades_detectadas: [{habilidad, nivel, sin_experiencia, evidencia}], ambiguedades, omitido_explicitamente}` |
| `CONTEXTO` | `{metas, formacion, movilidad, ambiguedades, omitido_explicitamente}` |

- **Agente de la fase:** recibe su porción completa y aplica todas las reglas de abajo (aclaraciones, confirmación, omisión).
- **Agente secundario** (otra fase, o cualquier agente con texto en `RESULTADOS`, D77 y D125): recibe `ambiguedades: []` y `omitido_explicitamente: false`, y en intereses y habilidades solo los elementos con **marcador explícito** (`nivel` presente o `sin_experiencia`): «me gusta programar» no es una habilidad; «programo bien» sí. Solo **registra**: nunca abre ni cierra `pendiente`, ni confirma, omite o continúa. Contexto registra metas, formación y movilidad.
- **Salida de Gemini inválida** (no es JSON, falta una clave obligatoria, un tipo no coincide o un `enum` fuera de la lista): cuenta como **fallo del extractor**, sin reintento, y se usa el extractor de respaldo (`ia_estado = "respaldo"`). Lo que sí cumple el esquema pasa igualmente por `validator.py` (clamp 0..4, texto sanitizado).
- **Plazos:** el timeout (6 s extractor, 8 s redactor) lo aplica el backend con `asyncio.wait_for`; **no** se pasa `HttpOptions.timeout` al SDK porque la API lo toma como plazo del servidor y exige al menos 10 s (400 `INVALID_ARGUMENT` con 6 s, comprobado en T06).
- **Prompt:** el mensaje va entre `<mensaje>` y `</mensaje>` (esas etiquetas se quitan del texto del estudiante) y se trata como dato; antes de enviarlo se sustituyen DNI (8 dígitos), correos y teléfonos (celulares, `+51…` y fijos como `01 6195000` o `044-123456`; nunca un nivel ni un año). El prompt incluye la fase y, si hay `pendiente`, sobre qué se pidió la aclaración (nunca texto anterior del estudiante).

Notas:
- No confiar en `minimum`/`maximum` del esquema: **el backend hace clamp a 0..4** y descarta lo inválido. Verificar en la documentación vigente qué palabras clave del esquema soporta el modelo elegido.
  - Consultado el 2026-12-09 (https://ai.google.dev/gemini-api/docs/structured-output): la salida estructurada admite un subconjunto de JSON Schema que incluye `enum`, `required`, `items` y, para enteros, `minimum`/`maximum`. T06 usa tipos en minúscula en `response_json_schema` (ver arriba).
- `nivel` no es obligatorio en ninguna porción (no está en `required`): si falta, se aplica la nota de abajo.
- `evidencia` y `actividad_concreta` son texto libre solo para mostrar; **nunca** entran a Prolog.
- **Nivel faltante (T04).** Toda salida de un extractor pasa por `validator.py` (descarta lo desconocido, clamp 0..4). Si `nivel` falta:
  - **En texto**, una mención de área o habilidad sin marcador de intensidad cuenta como mención positiva: `NIVEL_MENCION_POSITIVA = 3` (`settings.py`). Excepción: si el mensaje trae **exactamente un área y es genérica** (sin `actividad_concreta`), no se registra aún: se abre `pendiente` `actividad_interes` con `nivel_provisional` = la intensidad expresada (o ninguna) y se pide una actividad concreta.
  - **Por chip** (`interes:<area>` o `habilidad:<h>`), el nivel nunca se supone: se abre `pendiente` `nivel_interes` o `nivel_habilidad` y se pregunta con chips `nivel:0..4` (y `sin_experiencia` en habilidades).
  - Una aclaración agotada (`MAX_ACLARACIONES = 2` intentos) se cierra con `nivel_provisional` o, si no hay, con 3.
- **Re-mención (T04, R6).** Una mención sin marcador explícito no cambia un nivel ya registrado; con marcador o negación sí. `desconocido` siempre se puede sobrescribir. Un área genérica ya registrada no reabre la aclaración, y tampoco un área genérica negada ("no me gusta el arte" registra 0).
- **Aclaración abierta (T04, R2).** Solo la resuelve un nivel **libre**: un marcador que no acompaña a ninguna otra mención ("mucho", "no", o "mucho, pero odio la biología" → 4 para el objetivo). "odio la biología" registra biología en 0 y cuenta un intento más para el objetivo.
- El extractor de respaldo (`extractor_respaldo.py`, `GEMINI_MODE=off` y respaldo de `live`/`mock`) devuelve la forma combinada con las tres porciones y `ambiguedades: []` (T06). Reglas (ronda 2 de T04):
  - **Cláusulas** por `. , ; : ! ?`, "pero" y "aunque"; nada cruza una cláusula. **Segmentos** dentro de la cláusula por "y", "e" y "ni".
  - Un segmento con marcador propio lo usa (anterior más cercano y, si no hay, el siguiente); un intensificador pegado se une al marcador ("me gusta mucho" = 4). Un segmento sin marcador lo hereda del vecino de la misma cláusula: del anterior si allí el marcador iba antes de la mención, del siguiente si iba después ("programar y dibujar me encantan" = 4 y 4).
  - **Negación** ("no", "ni", "tampoco", "nunca"): niega el marcador siguiente del segmento; si no hay, la mención siguiente; si no hay nada a su derecha (**pospuesta**: "la matemática no", "exponer tampoco"), la mención anterior del mismo segmento. Un segmento que empieza por "ni" va negado (negación **antepuesta**, que se propaga: "no me gusta ni dibujar ni pintar" = 0). Un segmento con negación propia **nunca hereda** el marcador de un vecino, y la negación pospuesta no sale de su segmento ("me encanta programar y la matemática no" = 4 y 0). Nunca da 2 o más: intereses 0 ("no me gusta"), o 1 si niega "mucho"/"tanto" ("no me gusta mucho"); habilidades 1 ("no soy muy bueno"), y sin experiencia se mantiene. No niegan "no solo" ni "no me cuesta" (= 3).
  - "no sé <actividad>": en intereses no se registra; en habilidades es `sin_experiencia` ("no se me da bien" sí es negación).
  - **Omisión explícita** ("no sé", "paso", "prefiero no decir", "ni idea") solo si es el mensaje entero.
  - "ciencias de la comunicación" → `comunicacion` y "ciencias de la computación" → `informatica`; "ciencias" solo vale `ciencias_naturales` sola o como "ciencias naturales".
  - T06: "tecnología" (y "tecnológico/a", "código", "computadora") es actividad de `informatica`; "programo"/"programando" son `programacion_tecnica`; "independiente", "por mi cuenta", "mi propio negocio" y "mi propio jefe" son la meta `emprender`.
  - En habilidades, sin aclaración abierta, una frase de cierre con el mensaje entero ("eso es todo", "nada más", "listo", "no") equivale a `continuar`.
  - T07 (D96): si el texto trae algo con forma de etiqueta (`</mensaje>`), «sistema:» o «system:» (`settings.PATRON_INYECCION`), no se registra contexto (metas, formación ni movilidad). «<3» o «2 < 3» no cuentan.

## 6. API REST

| Método | Ruta | Cuerpo | Respuesta |
|---|---|---|---|
| POST | `/sesion` | — | `200 {session_id, mensaje, chips, progreso, pasos}` |
| POST | `/mensaje` | `{session_id, texto?, chip?, habilidades?, correccion?}` | `200 {accion, mensaje, chips, progreso, pasos, resultados?, ia_estado}` |
| ~~POST~~ | ~~`/corregir`~~ | — | no existe: la corrección va en `/mensaje` con `correccion` (D124); Reiniciar = `DELETE /sesion/{id}` y nueva sesión |
| GET | `/sesion/{id}` | — | `200 {session_id, fase, creencias}` (para el panel "lo que entendí") |
| DELETE | `/sesion/{id}` | — | `204` sin cuerpo; borra el hilo del checkpointer |
| GET | `/salud` | — | `200 {swipl: "ok"\|"error", gemini: "off"\|"mock"\|"live"\|"respaldo"}` (T06) |
| GET | `/etiquetas` | — | `200 {areas, habilidades, metas, formacion, movilidad, carreras}`, cada uno `{atomo o id: nombre visible}` (T05), más `metas_ofrecidas` (D143) |
| GET | `/` | — | `200` `frontend/index.html` (`text/html`) (T05) |
| GET | `/static/{ruta}` | — | archivos de `frontend/` (`.js` → `text/javascript`, `.css` → `text/css`, `.woff2` → `font/woff2`, `.svg` → `image/svg+xml`, `.png` → `image/png`, `.webmanifest` → `application/manifest+json`); fuera de `frontend/` o inexistente → `404 {"detalle"}` (T05) |

Tipos y reglas (T03, T04):

- `session_id`: uuid generado por el servidor en `POST /sesion` (igual al `thread_id` del checkpointer).
- `POST /sesion` invoca el grafo con la entrada vacía: la sesión nace en `BIENVENIDA` y la respuesta trae el mensaje de bienvenida.
- Petición de `/mensaje`: `texto` (opcional, máximo 500 caracteres) y `chip` (opcional, el `id` de un chip, máximo 500 caracteres). Campos desconocidos o tipos inválidos → `422`. Sin `texto`, `chip`, `habilidades` ni `correccion` (o solo espacios) → `200` sin avanzar de fase (el agente repite la pregunta).
- **Pantalla de habilidades (T05b).** `habilidades` (opcional): objeto `{atomo_habilidad: 0..4 | "sin_experiencia"}`.
  - Límites: 6 entradas como máximo; clave de hasta 40 caracteres; valor entero o texto de hasta 40 caracteres. Fuera de esos límites o con otro tipo (`true`, `2.5`, `null`, lista, objeto) → `422` sin eco.
  - Un átomo fuera de la lista blanca, un entero fuera de 0..4 (sin clamp) u otro texto se descartan y nunca llegan a Prolog.
  - Prioridad: `habilidades` > `chip` > `texto`. Solo vale en la fase `HABILIDADES`; en otra fase el turno se trata como entrada vacía.
  - Si tras validar no queda ningún par válido (`{}` o todo descartado), es entrada vacía, como un chip inválido (D43): no avanza, no cuenta repregunta y no cambia creencias, `pendiente` ni `omitidos`; tampoco se usan el `chip` ni el `texto` del mismo turno.
  - `"sin_experiencia"` se registra como `desconocido`, nunca 0.
  - Enviar la pantalla equivale a `continuar`: registra los valores, cierra cualquier `pendiente` de habilidad (gana la pantalla), deja los faltantes en `desconocido` y avanza a `CONTEXTO`, o a `RESULTADOS` si el contexto ya está completo (D80). Avanza aunque haya menos de 3 niveles numéricos y no toca `omitidos`.
  - Un turno con `habilidades` no llama al extractor (ni Gemini ni respaldo).
  - El frontend muestra la pantalla en `HABILIDADES` y oculta los chips `habilidad:*` (la API los sigue ofreciendo).
- **Corrección puntual (T13, D124).** `correccion` (opcional): objeto con claves opcionales `intereses` (`{area: 0..4}`), `habilidades` (`{h: 0..4 | "sin_experiencia"}`), `metas` (lista completa de metas), `formacion` (átomo) y `movilidad` (átomo).
  - Límites: `intereses` y `habilidades` con 6 entradas como máximo (`MAX_HABILIDADES_FORMULARIO`); `metas` con 6 elementos como máximo (`MAX_METAS_CORRECCION`); claves y textos de hasta 40 caracteres (`MAX_LARGO_ATOMO`). Los valores de `intereses` son enteros estrictos; los de `habilidades`, entero o texto, como en la pantalla. Una clave desconocida, otro tipo (`true`, `2.5`, `null`, lista en lugar de objeto…) o un tamaño mayor → `422` sin eco.
  - La validación (`validator.validar_correccion`) descarta, sin clamp, los átomos fuera de la lista blanca y los enteros fuera de 0..4; `"sin_experiencia"` → `desconocido`, nunca 0; una meta repetida cuenta una vez. Una clave que se queda sin nada válido desaparece; `metas: []` es válida (deja las metas vacías).
  - Prioridad: `correccion` > `habilidades` > `chip` > `texto`. Solo vale en `RESULTADOS`: en otra fase el turno es entrada vacía (D43). En `RESULTADOS`, si tras validar no queda ninguna clave (`{}`, solo átomos inventados o niveles fuera de 0..4), también es entrada vacía, como un chip inválido (D43, D88): no se usan el `chip` ni el `texto` del mismo turno, las creencias no cambian, Prolog vuelve a calcular y el `mensaje` es la introducción normal de resultados (no «No cambió ningún dato.», que es solo para una corrección válida idéntica a las creencias). Decisión del COORD en la revisión de T13 (R5).
  - Semántica: cada clave presente **reemplaza** su valor y las ausentes no cambian; en `intereses` y `habilidades` se reemplaza cada átomo enviado (los demás se conservan); `metas` es la lista completa (quita las que no vienen); `intereses_confirmados` sigue en `true`. Formación y movilidad no se pueden borrar (solo cambiar a otro valor).
  - El turno no llama al extractor: corren solo los agentes con porción (intereses → habilidades → contexto), registran sin exigir marcador y Prolog recalcula. `accion` es `MOSTRAR_RESULTADOS`.
- `chips`: `[{"id": str, "texto": str}]` (T04). Ids válidos (los valida `validator.validar_chip` contra `atomos.py`): `interes:<area>`, `habilidad:<h>`, `nivel:<0..4>`, `sin_experiencia`, `meta:<m>`, `formacion:<f>`, `movilidad:<m>`, `confirmar`, `continuar`, `omitir`. **El chip tiene prioridad sobre el texto.** Un chip inválido o que no se ofreció en el turno anterior se trata como entrada vacía (no avanza ni cuenta). Chips ofrecidos (`templates.chips_disponibles`):
  - `BIENVENIDA` e `INTERESES`: áreas aún no dadas + `omitir` ("Prefiero no decir"). Con la confirmación pedida: `confirmar` ("Eso es todo") + áreas restantes.
  - `HABILIDADES`: habilidades aún no dadas + `omitir` (+ `continuar` si ya hay alguna).
  - Con un nivel pendiente: `nivel:0..4` (Nada, Un poco, Regular, Bastante, Mucho); en habilidades además `sin_experiencia`. Con una actividad pendiente: solo `omitir`.
  - `estabilidad_laboral` **no se ofrece** como chip ni en «Cambiar mis datos» (D143): sigue siendo un átomo válido si el estudiante lo escribe.
  - `CONTEXTO`: metas solo mientras no haya ninguna registrada (T06, D77: una meta ya dicha, también en otra fase, cubre la dimensión), formación y movilidad si aún no se eligieron (cada una es un valor único) + `continuar` ("Ver resultados").
  - `RESULTADOS`: `[]` (la corrección va por `correccion` o por texto).
- `progreso`: `{"fase": str, "paso": int, "total": 4}`, con `paso` de 0 (`BIENVENIDA`) a 4 (`RESULTADOS`).
- `accion`: valor de `Accion` (ARQUITECTURA, «Acciones posibles»).
- `resultados`: solo aparece si `accion == MOSTRAR_RESULTADOS` y Prolog respondió; si no, la clave se omite (T04).
- `session_id` inexistente o borrado → `404 {"detalle": "La sesión no existe o fue borrada."}` en `/mensaje`, `GET` y `DELETE`.
- Cuerpo inválido (JSON mal formado, campo desconocido, tipo incorrecto, `texto` o `chip` de más de 500 caracteres, `session_id` ausente o que no es texto) → `422 {"detalle": "La petición no es válida. Revisa los datos enviados."}`.
- **Toda respuesta de error tiene la forma `{"detalle": <texto fijo>}`** (también 404 de ruta y 405) y nunca devuelve contenido de la petición: ni el texto, ni el id, ni `input`, `ctx` o mensajes derivados del valor.
- Error interno → `500 {"detalle": "Algo salió mal de nuestro lado. Intenta de nuevo en un momento."}`; el estudiante nunca ve una traza. Si Prolog falla, `/mensaje` responde `200` con un mensaje amable, la sesión sigue utilizable y el siguiente turno reintenta.
- `/salud`: `swipl` es `ok` si una evaluación vacía termina bien; `gemini` es el modo (`off`, `mock`, `live`) o `respaldo` si en `live` no hay clave o el circuit breaker está abierto (T06).
- Dos turnos simultáneos de la misma sesión se ejecutan uno tras otro (un candado por sesión). Un id inexistente no crea candado y `DELETE` libera el de la sesión borrada.
- Los logs nunca incluyen el texto del mensaje ni fragmentos de la extracción.
- **Traza (T07).** Toda respuesta lleva la cabecera `X-Trace-Id` (uuid4 por petición, el mismo de los logs de esa petición).
- **Tamaño (T07).** Cuerpo de más de `MAX_BYTES_CUERPO` (16 384 bytes) → `413 {"detalle": "La petición es demasiado grande."}`. Cuerpo que no es UTF-8 válido → `422` con el texto de petición inválida.
- **Límite de tasa (T07).** Ventana deslizante de 60 s en memoria: `LIMITE_MENSAJES_MIN` (30) por `session_id` en `/mensaje` y `LIMITE_SESIONES_MIN` (10) por IP en `POST /sesion` → `429 {"detalle": "Demasiadas peticiones seguidas. Espera un momento e inténtalo de nuevo."}`. Una sesión inexistente responde 404 y no crea contador. Todo 429 lleva la cabecera `Retry-After` (T08) con la ventana entera en segundos (`60`): pasado ese tiempo la petición cabe seguro.
- **Expiración (T07).** Una sesión sin turnos durante `TTL_SESION_MIN` (60) minutos se borra (al arrancar, cada `LIMPIEZA_SESIONES_S` segundos y al acceder a ella) y responde `404` como una inexistente.
- **CORS (T07).** Solo los orígenes de `ORIGENES_CORS` (por defecto `http://localhost:8000` y `http://127.0.0.1:8000`) reciben `Access-Control-Allow-Origin`; se expone `X-Trace-Id`. El preflight de un origen ajeno lo rechaza el middleware con `400` en texto plano (única respuesta de error sin la forma `{"detalle"}`; no hay contenido de la petición).
- `/etiquetas` (T05): nombres visibles de `templates.py` en el orden de los átomos de `atomos.py` (§1) y `carreras` (id → nombre) de `atomos.CARRERAS`; el frontend no duplica listas de átomos ni de carreras. Ejemplo: `{"areas": {"matematica": "Matemática", …}, "movilidad": {"peru": "En el Perú", …}}`.
- `mensaje` puede traer saltos de línea (la bienvenida tiene 2 líneas como máximo); el frontend los respeta y siempre lo muestra como texto, nunca como HTML.
- `pasos` (T05 ronda 2, `backend/app/pasos.py`, función pura): `[{"agente": str, "texto": str}]` en el orden en que corrieron los nodos del turno (`astream` con `subgraphs=True`). `agente` ∈ `Entrada`, `Agente de intereses`, `Agente de habilidades`, `Agente de metas y contexto`, `Integrador`, `Prolog`, `Presentación`, `Redactor`. Solo describe lo que la actualización del nodo prueba: sin cobertura no se afirma la consulta a Prolog y sin `resultados` no hay paso de Presentación. **Nunca incluye texto del estudiante**: solo nombres visibles de átomos validados, niveles y conteos. En un turno con `correccion` (T13), cada agente dice «Enviaste tus cambios.» y lista solo lo validado (una meta quitada aparece como «(quitada)»).

`ia_estado` (T06, `settings.IaEstado`): `off` (`GEMINI_MODE=off`: palabras clave y plantillas), `live` (Gemini extrajo y redactó), `mock` (dorados y plantillas) o `respaldo` (en el turno el extractor o el redactor de `live`/`mock` usaron el respaldo determinista: fallo, breaker abierto, guardia, o texto sin dorado). Cualquier `respaldo` del turno gana. **Desde T11** (recorte 4 levantado) todas las acciones pasan por el redactor, también `MOSTRAR_RESULTADOS` (solo la introducción: el campo `mensaje`) y `AVISAR_EVIDENCIA_INSUFICIENTE`; `resultados` no cambia. Solo usan la plantilla, sin redactor, `MOSTRAR_RESULTADOS` sin `resultados` (fallo de Prolog) y un texto enviado ya en `RESULTADOS` que no cambió ningún dato (T13): en esos turnos vale el estado del extractor del turno o, si no corrió, el del turno anterior. El frontend lo muestra de forma discreta (`TEXTO_IA` en `frontend/app.js`, con las cuatro claves).

- **Texto en `RESULTADOS` (T13, D125).** Pasa por el extractor y por los tres agentes como **secundarios** (no hay agente de fase: nadie abre `pendiente`, confirma ni omite): intereses y habilidades solo con marcador explícito (§5: `nivel` presente o `sin_experiencia`; «ya no me gusta el arte» registra 0, una habilidad sin nivel como «me gusta programar» no se registra), las metas solo se **añaden** y formación y movilidad se reemplazan. Prolog vuelve a calcular siempre.
- **Mensaje tras los resultados (T13).** Si algún agente del turno cambió una creencia, el `mensaje` empieza por «Actualicé: …» con lo cambiado (mismo mecanismo que «También anoté», D115; una meta quitada se nombra «quité …») seguido de la introducción de resultados, y pasa por el redactor con marcadores y guardia. Un texto sin cambios responde con la plantilla fija, sin redactor y sin eco: «No encontré en lo que escribiste un dato que cambie el resultado. Puedes usar «Cambiar mis datos».». Una `correccion` sin cambios responde «No cambió ningún dato.» seguido de la introducción, por el redactor como los resultados.
- **Mensaje de resultados (D137).** Nombra como máximo 3 carreras; el redactor solo recibe los marcadores que usa la plantilla (más `{cantidad:carreras}`). `resultados` lleva todas: el frontend muestra las 5 primeras tal como llegan y «Ver las demás».
- **Marcadores (T11).** El `mensaje` nunca lleva un marcador: las plantillas usan `{carrera:<id>}`, `{puntaje:<id>}` y `{cantidad:carreras}` y el backend los sustituye por los datos de Prolog antes de responder (ARQUITECTURA, «Guardia»).
`resultados` (T04, `graph/presentacion.py`, funciones puras):

```
{nucleo:[{carrera, nombre, interes, habilidad, base, cobertura:{i,h}, etiquetas:[empate|desacuerdo],
          nota: str|null, trazas:[{tipo, atomo, valor, peso|null}]}],
 contexto:[{carrera, dimension, valor, estado}],
 fuentes:[{carrera, id, titulo, url, fecha}],
 insuficientes:[{carrera, nombre, cobertura:{i,h}, falta:["intereses"|"habilidades"]}],
 avisos:[str],
 ingresos:[{carrera, cifra, periodo, poblacion, familia, nota, fuente:{titulo,url,fecha}}],
 extranjero:{texto, fuentes:[{titulo,url,fecha}]} | null,
 tecnica:{instituciones:[{nombre, gestion, fecha_dato, aviso|null, carreras:[str], fuente:{titulo,url,fecha}}]} | null}
```

- `nucleo`: carreras con línea `VOCACIONAL`, ordenadas por `base` descendente y luego por nombre. `cobertura` = número de trazas de interés (`i`) y de habilidad (`h`).
- `empate`: dos carreras consecutivas con `round(|Δbase|, 4) <= 0.05` (ambas). `desacuerdo`: `round(|interes − habilidad|, 4) >= 0.25`, con `nota` "Te interesa más de lo que hoy muestras en práctica." o "Muestras en práctica más de lo que hoy te interesa."; sin desacuerdo, `nota` es `null`.
- `insuficientes`: carreras sin `VOCACIONAL`; `falta` lista la dimensión con menos de `COBERTURA_MINIMA` trazas.
- `avisos` (D143): solo si `nucleo` está vacío, por qué y que puede reiniciar. Sustituye a los avisos de «sin datos» de D26, D27 y D138.
- `contexto` refleja las líneas `CONTEXTO` de la sección 4 (D33) **sin** las de estado `sin_datos` ni las de `buen_ingreso` de una carrera sin cifra (D143); `estado` es `coincide` o `no_registrado`. En `buen_ingreso`, `coincide` = cifra igual o sobre la mediana del catálogo.
- `fuentes` refleja las líneas `FUENTE`: todas las fuentes de cada carrera.
- `ingresos` (D143): solo si el estudiante eligió `buen_ingreso`; una entrada por carrera con cifra. `nota` es «referencia nacional de la familia de carrera, no de egresados UNS».
- `extranjero`: solo si eligió movilidad `extranjero`. `tecnica`: solo si eligió formación `tecnica`; es informativa, fuera del ranking y de Prolog. Ninguno de los tres llega al redactor: Gemini nunca escribe cifras.
- `insuficientes` sigue en la respuesta, pero la interfaz no lo lista (D143).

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

1. **Todas las carreras de pregrado de la UNS (T15).** La lista sale del documento oficial más reciente (cuadro de vacantes de admisión); una entrada por programa con vacantes propias. Desde T15b la aplicación usa las 19 carreras de `evidencias_uns.json`; el catálogo de v1.0 queda en la etiqueta `v1.0-final`.
2. Cada carrera lleva **al menos una fuente documentada con fecha de consulta**: página oficial de la universidad o institución, o fuente oficial (por ejemplo, ministerio o entidad reguladora). Nada de blogs como única fuente.
3. **Prohibido** incluir salarios, tasas de empleo o cifras que no estén en una fuente citada.
4. Los **pesos de interés** (suman 1.0) y las **3 habilidades** de cada carrera se justifican en una línea, basada en el perfil de ingreso, el plan de estudios o el perfil del egresado publicado.
5. Todo átomo usado debe existir en la lista de átomos de la sección 1.
6. Rutas formativas (`universitaria`, `tecnica`) y movilidad (`peru`, `extranjero`) solo si la fuente respalda.

### Datos de contexto (T18, D143)

- **Archivo:** `docs/catalogo/contexto_uns.json`, aparte de `evidencias_uns.json`. Claves: `fecha_consulta`; `fuentes` (`titulo`, `url`, `fecha`); `ingresos` (`periodo`, `poblacion`, `nota`, `fuente`, `clasificador`, `carreras`: id → `cifra`, `familia`, `cita` de la tabla MTPE y `cita_clasificador` del INEI); `extranjero` (`texto`, `evidencias` con `fuente` y `cita`); `tecnica` (`instituciones`: `nombre`, `gestion`, `fuente`, `fecha_dato`, `aviso`, `cita_aviso`, `carreras`).
- **Ingresos:** cifra nacional MTPE 2022 de la familia de carrera a 3 dígitos; la familia de cada carrera sale de su código en el clasificador INEI. `relacion_meta(C, buen_ingreso)` si la cifra de `C` es ≥ la mediana de las carreras con cifra; sin cifra, sin fila.
- **Extranjero:** reglamento de convalidación (todo el pregrado) y convenios que no limitan carreras: `soporta_movilidad(C, extranjero)` para todas.
- **Estabilidad laboral:** sin fuente; no se ofrece.
- **Técnica:** lista informativa; nunca entra en Prolog ni en el ranking.

### Evidencias del catálogo UNS (T15, D134)

- **Archivo:** `docs/catalogo/evidencias_uns.json`, fuente de verdad del catálogo UNS. Claves: `lista_oficial` (programas y su evidencia), `fuentes` (`titulo`, `url` de uns.edu.pe, `sha256`, `tipo` `texto` o `visual`, `documento`), `carreras` (`id`, `nombre`, `programa`, `facultad`, `areas` átomo→peso, `habilidades`, `metas`, `rutas`, `movilidad`, `evidencias`, `limitaciones`) y `excluidas` (`programa`, `motivo`).
- **Evidencia:** `campo` (`area`, `habilidad`, `meta`, `ruta`, `movilidad`), `atomo`, `fuente`, `pagina`, `cita` literal de 5 a 25 palabras, `modo` (`texto` o `visual`), `inferida` (nombres de curso) y `nota`. Cada afirmación de la carrera tiene al menos una.
- **Página:** la del **archivo PDF**, contada desde 1 (no la impresa en el pie).
- **Verificación:** `scripts/verificar_fuentes.py` descarga los PDF a `fuentes_pdf/` (ignorada por git; si una descarga falla, deja allí `pendientes.html` con los enlaces), comprueba que cada URL responde con un PDF, su sha256 y que cada cita de modo `texto` está en su página (normaliza espacios, mayúsculas, tildes y guiones); que cada cita tiene de 5 a 25 palabras; las de modo `visual` (PDF escaneado) se listan para revisión a ojo y fallan si su página tiene texto extraíble. Código distinto de 0 si algo falla. `--generar-fichas` escribe `docs/catalogo/fichas_uns.md`; un test falla si difiere del JSON.
- **Integración (T15b):** `catalogo.pl` se genera desde el JSON (§3); los átomos (§1) y el formato D33 no cambian.

### Carreras candidatas (CONFIRMAR con el equipo y el docente) — histórico de T01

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
