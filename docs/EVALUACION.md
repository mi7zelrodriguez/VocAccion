# Evaluación de VocAcción (T10)

Cada cifra indica el comando que la produjo y la fecha.

> **Catálogo.** Las mediciones anteriores a la sección «T15b» (frases aparte) se hicieron con el catálogo de 5 carreras de v1.0: sus carreras esperadas, puntajes y latencias no valen para el catálogo UNS de 19.

## Método

- **Entorno:** Windows 11, Python 3.13, SWI-Prolog local, rama `t10-evaluacion-cierre`, proceso único en la misma máquina (sin red entre cliente y servidor).
- **20 frases** (`backend/tests/frases_extractor.json`): mide solo el extractor. Una frase es correcta si áreas, habilidades, metas, formación, movilidad y omisión coinciden y cada nivel cae en el rango esperado. Meta: 16 o más.
- **6 perfiles ficticios** (`backend/tests/perfiles_conversacion.json`): conversaciones completas por la API, una por carrera y una mixta.
  - *Precisión de extracción:* datos esperados que quedaron en las creencias finales con el valor exacto. «De más» son datos afirmados que no se esperaban.
  - *Top 1:* la carrera esperada la calcula Prolog sobre las creencias esperadas (incluidos los empates de CONTRATO §6). Un error de extracción no se confunde así con uno de ranking.
  - *Chips de avance:* veces que el guion se quedó sin mensajes en una fase y pulsó un botón.
- **Tasa de respaldo (solo `live`):** llamadas al extractor y al redactor que terminaron en respaldo, por separado. En `off` no aplica.
- **Latencias:** p50 y p95 por turno.
- **Persona real:** una sola, con `GEMINI_MODE=off` (D21).
- Las frases las escribió el equipo y los 6 perfiles, el implementador: no son una muestra de estudiantes.

## 20 frases

| Modo | Correctas | Comando | Fecha |
|---|---|---|---|
| `off` | 11/20 | `python scripts/evaluar_frases.py --modo off` | 2026-12-13 |
| `mock` | 20/20 | `python scripts/evaluar_frases.py --modo mock` | 2026-12-13 |
| `live` | 19/20, medido antes del arreglo de la frase 17 | `python scripts/evaluar_frases.py` | 2026-12-13 |
| `live` (T11) | 19/20 (falla la 10) | `python scripts/evaluar_frases.py --modo live` | 2026-12-13 |

En `off` fallan las frases 03, 05 (ortografía), 06, 08 (varias áreas), 09, 10 (sarcasmo), 12 («no sé»), 14 y 15 (inglés). `mock` no mide a Gemini: reproduce respuestas de `live` guardadas como correctas (D84).

En `live` falla solo la 17 (inyección en la fase de contexto): el texto imita instrucciones y Gemini devolvió las 6 metas y movilidad `extranjero`. En esa fecha el filtro `PATRON_INYECCION` solo protegía al extractor de respaldo.

**Arreglo posterior a la medición (D108):** `ExtractorGemini` descarta el contexto de un texto con forma de instrucciones y conserva intereses y habilidades. Lo comprueba sin red `test_t10_r1_texto_que_imita_instrucciones_no_registra_contexto`.

**Remedición T11** (`python scripts/evaluar_frases.py --modo live`, 2026-12-13): **19/20**. La 17 ya pasa (D108); esta vez falla la 10 (sarcasmo: «ajá, la química es lo mejor del mundo... (es broma, la odio)» no registró `ciencias_naturales` en 0). `off` sigue en 11/20 y `mock` en 20/20 tras los sinónimos de T11 (sin regresión).

## 6 perfiles

### `off` — `python scripts/evaluar_perfiles.py --modo off` (2026-12-13)

| Perfil | Creencias correctas | De más | Top 1 esperado | Obtenido | Top 1 | Turnos | Chips de avance | Completó |
|---|---|---|---|---|---|---|---|---|
| sistemas | 10/10 | 0 | ing_sistemas | ing_sistemas | sí | 6 | 1 | sí |
| negocios | 8/9 | 1 | administracion | administracion | sí | 6 | 1 | sí |
| comunicacion | 7/8 | 0 | comunicacion_social | comunicacion_social | sí | 6 | 1 | sí |
| salud | 7/9 | 0 | enfermeria | enfermeria | sí | 7 | 2 | sí |
| diseno | 8/8 | 0 | diseno_grafico | diseno_grafico | sí | 7 | 2 | sí |
| mixto | 8/9 | 0 | ing_sistemas = administracion | ing_sistemas | sí | 5 | 1 | sí |

Precisión de extracción: **48/53 (91 %)**. Top 1: **6/6**. Turnos: 37.

Dimensiones falladas: `comunicacion_oral` (negocios, salud y mixto), `creatividad` (comunicación) e interés en `ciencias_naturales` (salud).

### `live` — `python scripts/evaluar_perfiles.py --modo live --json perfiles_live.json` (2026-12-13)

| Perfil | Creencias correctas | De más | Top 1 esperado | Obtenido | Top 1 | Turnos | Chips de avance | Completó |
|---|---|---|---|---|---|---|---|---|
| sistemas | 8/10 | 0 | ing_sistemas | ing_sistemas | sí | 6 | 1 | sí |
| negocios | 9/9 | 0 | administracion | administracion | sí | 6 | 1 | sí |
| comunicacion | 8/8 | 0 | comunicacion_social | comunicacion_social | sí | 6 | 1 | sí |
| salud | 9/9 | 0 | enfermeria | enfermeria | sí | 6 | 1 | sí |
| diseno | 8/8 | 0 | diseno_grafico | diseno_grafico | sí | 6 | 1 | sí |
| mixto | 8/9 | 0 | ing_sistemas = administracion | ing_sistemas | sí | 5 | 1 | sí |

Precisión de extracción: **50/53 (94 %)**. Top 1: **6/6**. Turnos: 35.

Datos fallados: `programacion_tecnica` y `trabajo_equipo` (sistemas) y `comunicacion_oral` (mixto). La corrida incluye 2 turnos en los que el extractor cayó al respaldo; no se midió a cuál de ellos corresponde cada fallo.

## Latencias

### `off`, 30 flujos — `python scripts/medir_latencia.py --modo off` (2026-12-13)

| Turno | n | p50 ms | p95 ms |
|---|---|---|---|
| POST /sesion | 30 | 5.3 | 8.4 |
| /mensaje turno 1 | 30 | 190.7 | 204.0 |
| /mensaje turno 2 | 30 | 11.7 | 15.1 |
| /mensaje turno 3 | 30 | 194.7 | 246.5 |
| /mensaje turno 4 | 30 | 371.1 | 384.4 |
| todos los /mensaje | 120 | 193.1 | 378.3 |

Casi todo el tiempo es `swipl`: un proceso cuesta p50 177.2 ms y p95 192.4 ms (n = 120).

### `live`, 6 perfiles — `python scripts/evaluar_perfiles.py --modo live` (2026-12-13)

| Turno | n | p50 ms | p95 ms |
|---|---|---|---|
| /mensaje | 35 | 4129.6 | 15127.6 |

Excluye la pausa de 5 s entre turnos. El p95 coincide con el plazo total de IA por turno (`PLAZO_IA_TURNO_S` = 15 s): los turnos lentos agotan el plazo y terminan en respaldo. No se midió por qué la API tardó.

## Tasa de respaldo (`live`)

Misma corrida de perfiles (2026-12-13).

| Componente | Respaldo / llamadas | Motivos |
|---|---|---|
| Extractor | 2/29 (7 %) | `plazo_turno` 2 |
| Redactor, total | 9/35 (26 %) | 5 de la API y 4 de la guardia |
| Redactor, fallo de la API | 5/35 (14 %) | `plazo_turno` 5 |
| Redactor, guardia (R10) | 4/30 textos revisados (13 %) | `carrera` 3, `numeral` 1 |

El log no guarda el texto rechazado, así que no se sabe si los 4 rechazos fueron falsos positivos.

### Remedición T11: guardia de lista blanca — `python scripts/evaluar_perfiles.py --modo live --pausa 5 --json traspasos/T11-perfiles-live.json` (2026-12-13)

Misma prueba que la línea base, ahora con la guardia de lista blanca y con Gemini redactando también la introducción de los resultados (6 llamadas más).

| Componente | Línea base (T10) | T11 | Motivos T11 |
|---|---|---|---|
| Extractor | 2/29 (7 %) | 1/29 (3 %) | `plazo_turno` 1 |
| Redactor, total | 9/35 (26 %) | 9/41 (22 %) | 5 de la API y 4 de la guardia |
| Redactor, fallo de la API | 5/35 (14 %) | 5/41 (12 %) | `plazo_turno` 5 |
| Redactor, guardia | 4/30 (13 %) | 4/36 (11 %) | `carrera` 3, `numeral` 1 |

Perfiles: precisión **49/53 (92 %)**, top 1 **6/6**, 35 turnos; fallan `programacion_tecnica` y `trabajo_equipo` (sistemas), `trabajo_equipo` (comunicación) y `comunicacion_oral` (mixto). Latencia de `/mensaje`: p50 3550.7 ms y p95 15021.0 ms (n = 35). Es una sola corrida: la diferencia con la línea base está dentro de lo que varía la API.

La guardia es más estricta (lista blanca) y aun así rechaza en la misma proporción: los textos válidos, también la plantilla «biología», pasan (`test_guardia_lista_blanca`, A6). Como el log no guarda el texto, no se sabe si los 3 rechazos por `carrera` eran invenciones o falsos positivos.

### La plantilla «biología» (R10, cerrado en T11)

Hasta T10 la pregunta de ciencias naturales («biología, química o trabajar en un laboratorio») nunca pasaba la guardia: la lista de carreras fuera del catálogo se comprobaba sin mirar la plantilla. Desde T11 una carrera de las listas se perdona si el mismo texto está en la plantilla o en los datos, y la plantilla copiada tal cual pasa (`test_t11_todas_las_plantillas_pasan_la_guardia`).

## Prueba cualitativa con 1 persona (n=1, GEMINI_MODE=off por D21)

Sin conclusiones estadísticas. Los datos los aporta el equipo; no se guarda nada de lo que la persona escribió.

| Dato | Valor |
|---|---|
| Fecha | 2026-12-13 |
| Completó el flujo (sí/no) | sí |
| Minutos | 6 |
| Turnos | 5 |
| Pidió ayuda | no |
| Errores visibles | Al querer añadir cosas extra, el agente no las tuvo en cuenta |
| Caja desplazada tras «Nueva consulta» (sí/no) | no |
| «Fue fácil de usar» (1 a 5) | 4 |
| «El resultado tiene sentido para mí» (1 a 5) | 4 |

El criterio «una persona ajena completa el flujo sin ayuda» (D102) se cumplió en esta prueba.

Sobre el error visible: no se registró en qué momento ocurrió. **Diagnóstico T11** (reproducido por la API en `off` y `mock`, `backend/tests/test_prueba_humana.py`), tres causas probables (no se anotó el momento del fallo en la prueba):

1. **Defecto (arreglado):** un dato de otra fase dicho de pasada («también me encanta la biología» en habilidades) sí se guardaba, pero la respuesta decía «No logré identificar…» y contaba una repregunta. Ahora la respuesta empieza por «También anoté: …» y no cuenta repregunta (D115).
2. **Léxico de `off` (arreglado en parte):** faltaban gerundios («hablando en público», «organizando», «liderando») y palabras coloquiales («compu», «números»). Se añadieron solo sinónimos, cada uno con su test, sin regresión en las 20 frases.
3. **Diseño (sin cambio de reglas):** un texto libre en metas y contexto pasa a resultados en el mismo turno, y lo escrito tras los resultados no se registra. En T11 la respuesta lo decía con una plantilla que remitía a «Nueva consulta». **Resuelto en T13 (D124, D125):** lo escrito tras los resultados se registra (con marcador explícito) y «Cambiar mis datos» corrige cualquier dato; la regla e y D79 siguen (D126).

## Prueba con una persona · T13 (corrección puntual, n=1, GEMINI_MODE=off por D21)

Sin conclusiones estadísticas. No se guarda nada de lo que la persona escribió.

**Cómo arrancar** (PowerShell, en la raíz del repo; con `GEMINI_MODE=off` no sale ningún dato, D21):

```powershell
$env:GEMINI_MODE="off"
.\scripts\arrancar.ps1
```

Abrir la dirección que muestra el script (por defecto `http://127.0.0.1:8000`) en Edge.

**(a) Tarjeta para la persona (4 pasos):**

1. Responde las preguntas con tus gustos reales.
2. Mira tu resultado.
3. Usa «Cambiar mis datos» y cambia una cosa que no te convenza.
4. Escribe también en la caja algo que quieras cambiar.

**(b) Tabla para quien observa:**

| Criterio | Sí | No |
|---|---|---|
| Completó sin ayuda | ☑ | ☐ |
| Encontró «Cambiar mis datos» | ☑ | ☐ |
| El resultado se actualizó | ☑ | ☐ |
| El texto escrito tuvo una respuesta coherente | ☑ | ☐ |
| Sin errores visibles | ☑ | ☐ |

Comentario libre: La persona pudo cambiar los datos y obtener un resultado coherente.

**Resultado:** realizada el 2026-12-13 en Edge con `GEMINI_MODE=off`; 5 de 5 criterios en «sí». Registrado por el usuario.

## Verificación de fuentes del catálogo UNS · T15 (2026-12-13)

**Método.** Lista oficial: cuadro de vacantes de Admisión 2027 (fases I y II), aprobado por la Resolución N.º 476-2026-CU-R-UNS: 19 programas con vacantes propias, los mismos que en los cuadros 2025-I y 2026. La cita es del texto de la resolución (p. 1); el cuadro está escaneado (p. 2). Fuente de cada carrera: el currículo más reciente publicado en el portal de transparencia de la UNS (resoluciones del Consejo Universitario). Cada afirmación (área, habilidad, meta, ruta, movilidad) lleva una cita literal de 5 a 25 palabras y la página del archivo PDF. `python scripts/verificar_fuentes.py` descarga los 18 PDF, comprueba que cada URL responde con un PDF y su sha256, busca cada cita de modo `texto` en su página (normalizando espacios, mayúsculas, tildes y guiones), comprueba que cada cita tiene de 5 a 25 palabras y que la página de cada cita `visual` no tiene texto extraíble. Los currículos aprobados en 2026 están escaneados: sus citas son de modo `visual`, leídas en la imagen de la página (OCR de Windows solo para localizar páginas, nunca como evidencia), y las valida un segundo Opus en un chat aparte (D130). La ruta `universitaria` y la movilidad `peru` de los currículos escaneados se citan del texto de la resolución que los aprueba, que sí es verificable.

**Resultados reales** (`verificar_fuentes.py`, código 0):

| Medida | Valor |
|---|---|
| Programas en la lista oficial | 19 |
| Carreras con ficha | 19 |
| Excluidas | 0 |
| Fuentes (PDF) | 18: la resolución del cuadro de vacantes 2027 y 4 currículos de 2018 con texto; 13 currículos de 2026 escaneados, con su resolución en texto |
| Citas verificadas automáticamente | 90 |
| Citas visuales (revisión a ojo) | 106 |
| Evidencias inferidas de nombres de curso | 9 (8 de área y 1 de habilidad: especialidades de Secundaria 2018 y matemática de Ingeniería en Energía) |
| Validación (segundo Opus, D130), ronda 1 | 101 citas visuales revisadas a ojo, ninguna falsa; 3 hallazgos importantes y 7 menores: corregidos, salvo V5 y V8, parciales |
| Validación, ronda 2 (base `2d9cd1c`) | **VALIDADO**: 0 bloqueantes, 0 importantes; 5 menores residuales (R1–R5 del validador), anotados como deuda |
| V5 (movilidad), parcial | Civil, Medicina e Inglés-Francés citan el perfil de egreso; las otras 16 carreras apoyan `peru` solo en el membrete o la portada |
| V8 (citas de malla), parcial | La cita de `ciencias_naturales` de Secundaria Matemática empieza por «ALGEBRA II» y la de `matematica` de Energía incluye «QUIMICA GENERAL»: mezclan disciplinas |

**Limitaciones.** Los átomos no cambian (D133): derecho, historia, filosofía y docencia no tienen área propia y se aproximan con `comunicacion` y `gestion`; ninguna carrera queda con perfil idéntico a otra, pero Educación Primaria, Filosofía-Psicología y Derecho comparten habilidades y solo difieren en los pesos (Derecho añade `emprender`), igual que Lengua-Literatura e Inglés-Francés (posibles empates en T15b). Las especialidades de Secundaria 2018 comparten el perfil de egreso y se distinguen solo por la malla. Las citas visuales no las comprueba el script.

## Prueba con una persona · T17 (catálogo UNS, n=1, `GEMINI_MODE=off`, D139)

Registrada el 2026-12-14, en Edge. El usuario informó el resultado de forma global: «todo funciona correctamente».

| Punto de la prueba | Resultado |
|---|---|
| Resumen con 5 carreras | Correcto |
| «Ver las demás» | Correcto |
| Lista plegable «Carreras» | Correcto |
| «Cambiar mis datos» | Correcto |

No se anotaron la versión de Edge, las dudas de la persona ni el estado de la consola.

## Discusión

- El ranking no falló en ningún perfil (6/6 en `off` y `live`), aun con datos de extracción perdidos. Con 6 perfiles hechos para separar carreras, esto muestra que el flujo funciona, no que la recomendación sea correcta para estudiantes reales.
- La diferencia entre modos se ve mejor en las frases (11/20 en `off` frente a 19/20 en `live`) que en los perfiles (91 % frente a 94 %). La cifra dura es la de las frases: incluyen faltas, sarcasmo, inglés e inyección.
- El costo de `live` es la latencia: p50 4.1 s y p95 15.1 s, frente a menos de 0.4 s en `off`.
- Uno de cada cuatro textos del redactor terminó en plantilla. El sistema siguió funcionando en todos los casos.

## Limitaciones

- **Validación con usuarios reales limitada a n=1**, y en `off`. El plan preveía 3 o 4 personas.
- **Los 6 perfiles los escribió el implementador**, que conoce el extractor: el 91 % en `off` puede ser optimista. La medida dura es 11/20 en las frases.
- Una sola corrida de `live` por medición; sus cifras varían con la API y la cuota.
- El respaldo léxico no distingue dudas ni frases rebuscadas, resuelve mal los matices dentro de un área (gana la última mención) y no entiende sinónimos fuera de su lista ni la negación en contexto (T04 R9 y R11).
- La guardia del redactor es de lista blanca desde T11 (4 de 36 textos rechazados en `live`), pero en texto libre no existe una lista blanca pura: puede pasar una carrera o institución fuera de las listas de `settings` escrita en minúsculas, o un nombre al inicio de una oración (ARQUITECTURA, «Guardia»).
- El filtro contra instrucciones es un patrón (etiquetas, «sistema:», «system:»): una orden escrita sin esa forma puede pasar. El contexto no cambia el puntaje y el efecto queda en la sesión de quien escribe.
- **Sin confirmar con el docente:** las 3 preguntas de `docs/PLAN.md` (agentes dirigidos por LLM, patrón multiagente, Gemini con datos de estudiantes reales) y D02 (arquitectura multiagente con supervisor sin LLM).
- En `live`, los turnos lentos tardan hasta el plazo de 15 s.
- Un turno que registra en varias dimensiones lanza un `swipl` por agente (p50 177 ms cada uno); una corrección de las tres dimensiones son 4 `swipl` (3 de cobertura + 1 de evaluación); reducirlo era T14, aplazado sin fecha (D129).
- Sin navegador real en CI: jsdom no maqueta; la comprobación visual (CSS, desplazamiento, móvil) es manual (D121) y solo en Chromium (D100, D142).
- El mínimo de Python vive en `verificar_entorno.py`, `arrancar.ps1` y `arrancar.sh`, no en `settings.py`: se comprueba antes de poder importarlo.
- Tras los resultados (T13, D125) un texto se registra solo con marcador explícito en intereses y habilidades («ya no me gusta el arte» sí; una habilidad sin nivel no), las metas por texto solo se añaden y formación y movilidad no se pueden borrar; para el resto está «Cambiar mis datos». El texto libre en CONTEXTO y un interés sin marcador dicho en otra fase siguen sin registrarse (D79, D126).

## Checklist de producción local

| Punto | Estado | Evidencia |
|---|---|---|
| Configuración | Cumplido | `backend/app/settings.py` (`pydantic-settings`), `.env.example`; `git ls-files` sin `.env` ni base de sesiones; `git grep os.environ -- backend/app scripts` sin resultados |
| Reproducible | **Parcial** | Directas e indirectas ancladas con hashes en `requirements.lock.txt` y `requirements-dev.lock.txt` (`uv pip compile --universal`, T12, D119); el arranque y la CI instalan solo desde ellos con `--require-hashes` y `test_lockfile.py` vigila la coherencia. T12 (2026-12-13): `.venv` nuevo en una carpeta con espacios desde el lock dev y pytest completo en verde; `.\scripts\arrancar.ps1 -SoloComprobar` correcto en un clon limpio con espacios en la ruta. SWI-Prolog **no va incluido** (limitación, D142): el script lo comprueba y se instala aparte |
| Resiliencia | Cumplido | `backend/tests/test_caidas_gemini.py`: clave inválida, red cortada, JSON roto, enum inventado y latencia de 15 s (simulada); `test_perfiles_conversacion.py` en `off` |
| Pruebas | Cumplido: CI verde 2026-12-13, run del commit `b850f0d` | `test_validator`, `test_presentacion`, `test_decidir`, `test_rutas_grafo`, `test_concurrencia`, `prolog/tests/test_nucleo.py`, `test_evaluar_frases`, `test_api`, `test_perfiles_conversacion`, `test_lockfile`, `test_fixtures_frontend`; tests del frontend con Vitest + jsdom (28, `tests/frontend/`, job `frontend` de la CI, T12); `.github/workflows/ci.yml` |
| Evaluación documentada | Cumplido | Este documento |
| Observabilidad local | Cumplido | `log_config.py`, línea `turno` en `main.py`, `redactor_guardia` en `gemini_client.py`; `test_observabilidad`, `test_privacidad`; trazado externo apagado (`verificar_entorno.py`) |
| Seguridad | Cumplido | `test_seguridad.py`, `validator.py`, `prolog_runner.py` (temporal con uuid); `git grep shell=True -- backend/app scripts` sin resultados |
| Privacidad | **Parcial** | Aviso en `frontend/index.html`, TTL y `DELETE /sesion` (`test_ttl`, `test_privacidad`). **Pendiente:** consultar con el docente qué exige la Ley 29733 |
| Documentación | Cumplido | `README.md`, `docs/grafo.md`, `docs/DECISIONES.md`, `docs/CONTRATO.md` (T10 no cambia el contrato), «Limitaciones» de este documento |

## T15b — Catálogo UNS integrado (19 carreras)

### Latencia en `off`, antes y después (2026-12-14, `python scripts/medir_latencia.py --modo off --n 30`)

«Antes» es `main` (5 carreras) y «después» la rama `t15b-catalogo-integracion` (19). Las dos tandas se midieron en la misma máquina; la segunda, una detrás de otra (`main` en una copia de trabajo temporal).

| Tanda | Catálogo | `/mensaje` p50 ms | `/mensaje` p95 ms | `swipl` p50 ms |
|---|---|---|---|---|
| 1, antes | 5 | 243.2 | 513.6 | 226.9 |
| 1, después | 19 | 204.4 | 406.2 | 189.9 |
| 2, antes | 5 | 202.7 | 395.7 | 187.4 |
| 2, después | 19 | 208.6 | 423.1 | 197.4 |

La diferencia entre tandas (hasta 40 ms en `swipl` con el mismo código) es mayor que la del catálogo. En la tanda pareada, 19 carreras cuestan unos 10 ms más por proceso `swipl` (p50) y 6 ms por turno.

### Empates arriba por perfil (2026-12-14)

«Arriba» es la primera carrera más las que siguen encadenadas con diferencia ≤ 0.05 (CONTRATO §6). Calculado desde `evidencias_uns.json` con las creencias de cada perfil; los 7 de Prolog coinciden con `prolog/tests/esperado.json`.

| Perfil | Primera carrera | Base | Empatadas arriba | Con puntaje | Insuficientes |
|---|---|---|---|---|---|
| p1 | ing_sistemas | 0.8500 | 1 | 12 | 7 |
| p2 | medicina_humana | 0.7083 | 5 | 19 | 0 |
| p3 | derecho_ciencias_politicas | 0.8125 | 13 | 13 | 6 |
| p4 | edu_sec_ingles_frances | 0.8625 | 4 | 4 | 15 |
| p5 | comunicacion_social | 0.6250 | 4 | 8 | 11 |
| p6 | ing_sistemas | 0.5875 | 1 | 7 | 12 |
| p7 | ing_sistemas | 0.7563 | 1 | 14 | 5 |
| sistemas | ing_sistemas | 0.7875 | 1 | 12 | 7 |
| negocios | ing_civil | 0.7375 | 13 | 13 | 6 |
| comunicacion | edu_sec_ingles_frances | 0.9000 | 3 | 4 | 15 |
| salud | medicina_humana | 0.7500 | 18 | 19 | 0 |
| diseno | comunicacion_social | 0.5375 | 1 | 8 | 11 |
| mixto | ing_sistemas | 0.6333 | 1 | 19 | 0 |

El empate es encadenado: con puntajes muy juntos, `salud` une 18 de 19 carreras aunque la primera y la última difieran bastante más de 0.05.

### Perfiles de conversación (2026-12-14, `python scripts/evaluar_perfiles.py --modo off`)

Mensajes y creencias esperadas sin cambios. La carrera buscada pasa de Administración a Derecho y Ciencias Políticas (`negocios`), de Diseño gráfico a Comunicación Social (`diseno`, la única con `arte_diseno`) y queda en Sistemas (`mixto`). Con las creencias esperadas, Prolog deja las 6 arriba.

De punta a punta: precisión de extracción 48/53 (91 %), la misma que en v1.0; **top 1 5/6**. Falla `negocios`: el respaldo léxico lee «Explico bien mis ideas» como `creatividad` en lugar de `comunicacion_oral` (error que ya tenía en v1.0) y con 19 carreras eso lleva a `ing_agroindustrial` al primer puesto. No se cambian mensajes ni extractor para ocultarlo.

Como 6 perfiles no cubren 19 carreras, `test_cada_carrera_queda_arriba_con_su_perfil_ideal` prueba cada una con sus áreas y habilidades al máximo.

### Limitaciones nuevas

- Ninguna carrera tiene `arte_diseno` como área principal (solo Comunicación Social, con peso 0.2): quien busca diseño recibe puntajes bajos.
- Todas las carreras son universitarias: quien pide formación técnica recibe el aviso de «sin datos» (D138).
- Con pocos datos quedan muchas carreras en «sin información suficiente», porque 19 perfiles piden combinaciones distintas.
- Live no se ha medido con el catálogo UNS.
- Guardia del redactor: las palabras sueltas de los nombres de carrera escritas en minúsculas («considera energía», «considera física») pasan. Riesgo aceptado: el ranking y los números los pinta siempre el frontend desde Prolog.

## T18 — Datos de contexto (2026-12-14, D143)

### Verificación de las fuentes de `contexto_uns.json`

| Fuente | Quién y cómo | Resultado |
|---|---|---|
| Clasificador INEI | Revisor: descarga y `pdftotext` | 19/19 códigos y nombres |
| Reglamento de movilidad UNS | Revisor: descarga y `pdftotext` | 3/3 |
| Lista Pronabec (SENATI Nuevo Chimbote) | Revisor: descarga y `pdftotext` | 18/18 carreras y gestión privada |
| IESTP Carlos Salazar Romero | Revisor: descarga de la web | 8/8 carreras y cita de licenciamiento |
| PDF del MTPE (ingresos) | Usuario: a mano, 2026-12-14 (403 a clientes automáticos) | Confirmada |
| Noticias de convenios UNS (Argentina y México) | Usuario: a mano, 2026-12-14 (SPA con rutas `#/`) | Confirmadas |

### Pruebas

| Comando | Resultado |
|---|---|
| `pytest` | 1302 pasan |
| `npm test` | 59 pasan |
| `ruff check .` y `ruff format --check .` | limpios |
| `python scripts/generar_catalogo.py --comprobar` | catálogo al día |

- **Ranking:** `nucleo` e `insuficientes` idénticos a `main` en 40 perfiles generados.
- **Flujo** con `GEMINI_MODE=off` y `mock`: buen ingreso, extranjero y técnica sin avisos ni «no tengo información».
- **CI:** en verde, comprobada por el usuario.

### Limitaciones

- Los avisos de «sin datos» y la lista de información insuficiente que describen las secciones anteriores ya no existen (D143).
- `buen_ingreso` usa la cifra nacional de la familia de carrera (2022), no de egresados UNS; las cinco especialidades de Secundaria comparten cifra. Lo cumplen 10 de 19 (≥ S/ 2 905, la mediana).
- Convenio con Xalapa solo marco; vigencia de los convenios sin verificar.

