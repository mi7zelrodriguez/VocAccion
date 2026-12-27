# VocAcción

Orientación vocacional preuniversitaria con un sistema multiagente (curso Agentes Inteligentes, UNS). Prolog decide puntajes, orden de carreras y explicaciones; Gemini, si se activa, solo interpreta y redacta. Es una herramienta exploratoria que corre en tu máquina.

## Capturas

Consulta de ejemplo en modo `off`, sin Gemini.

**Conversación.** El sistema anota los intereses mientras escribes y los muestra en «Tu perfil».

![Conversación con los intereses detectados y el panel Tu perfil](docs/capturas/conversacion.png)

**Habilidades.** «Nunca lo probé» no cuenta como cero.

<img src="docs/capturas/habilidades.png" alt="Pantalla para marcar el nivel de las seis habilidades" width="600">

**Resultados.** Las carreras más afines, con su puntaje y los empates señalados.

<img src="docs/capturas/resultados.png" alt="Resumen de resultados con Ingeniería de Sistemas e Informática en primer lugar" width="600">

**Detalle.** Qué datos y pesos produjeron cada puntaje, y las fuentes consultadas.

<img src="docs/capturas/detalle.png" alt="Detalle del puntaje de dos carreras, con sus motivos y fuentes" width="600">

## Requisitos

- Python 3.13 recomendado (es el de la CI); mínimo 3.11 ([python.org](https://www.python.org/downloads/))
- **SWI-Prolog 11.x** ([descarga](https://www.swi-prolog.org/download/stable)), con su carpeta `bin` en el PATH
- **git**
- Conexión a internet la primera vez, para instalar las dependencias

Comprueba en PowerShell:

```powershell
py -3.13 --version
swipl --version
git --version
```

## Instalación y arranque

Los comandos son de Windows PowerShell. La ruta puede llevar espacios si va entre comillas.

```powershell
git clone https://github.com/mi7zelrodriguez/VocAccion.git "C:\Mis Proyectos\vocaccion"
Set-Location "C:\Mis Proyectos\vocaccion"
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\arrancar.ps1
```

`Set-ExecutionPolicy -Scope Process Bypass` permite ejecutar el script solo en esa ventana.

El script comprueba SWI-Prolog, crea `.venv`, instala `requirements.txt`, crea `.env` si no existe, verifica el entorno y arranca el servidor. Abre la URL que imprime (por defecto `http://127.0.0.1:8000`). `Ctrl+C` lo detiene.

Para revisar la instalación sin arrancar el servidor:

```powershell
.\scripts\arrancar.ps1 -SoloComprobar
```

### Linux y macOS

```bash
bash scripts/arrancar.sh                   # arranca
bash scripts/arrancar.sh --solo-comprobar  # solo comprueba
```

La CI ejecuta la comprobación en Ubuntu. En macOS no se ha probado.

## Uso

La consulta pasa por cuatro fases:

1. **Intereses:** escribe lo que te gusta o usa las opciones que aparecen.
2. **Habilidades:** marca tu nivel en la pantalla de habilidades.
3. **Metas y contexto:** qué buscas y dónde podrías estudiar.
4. **Resultados:** carreras ordenadas, con su explicación y sus fuentes.

- **Cambiar un dato:** en los resultados, «Cambiar mis datos» abre un formulario con tus intereses, habilidades, metas, formación y movilidad ya marcados; cambia lo que quieras y pulsa «Aplicar cambios»: Prolog vuelve a calcular sin empezar de cero y «Mis consultas» guarda la versión nueva. También puedes escribirlo en la caja («ya no me gusta el arte»).
- **Reiniciar:** el botón «＋ Nueva consulta» borra la consulta actual, previa confirmación.
- **Mis consultas:** las consultas con resultados quedan guardadas en tu navegador (máximo 20) y se abren en solo lectura.
- **Guardar como PDF:** en los resultados; abre el diálogo de impresión del navegador.

No escribas datos personales. Una sesión sin actividad se borra a los 60 minutos.

## Modos de Gemini

Se eligen con `GEMINI_MODE` en `.env`. Reinicia el servidor después de cambiarlo.

| Modo | Qué hace | Necesita clave |
|---|---|---|
| `off` (por defecto) | Opciones en pantalla, palabras clave y plantillas | No |
| `mock` | Respuestas guardadas de Gemini, para pruebas | No |
| `live` | API real de Gemini | Sí |

Para `live`, completa en `.env`:

```text
GEMINI_MODE=live
GEMINI_API_KEY=tu_clave
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_MODEL_FALLBACK=gemini-3.1-flash-lite
```

La clave va **solo en `.env`**, que git ignora. **Privacidad:** el nivel gratuito permite a Google usar los datos enviados para mejorar sus productos. En `live` usa solo perfiles ficticios.

Si Gemini falla, el sistema sigue con las plantillas y las palabras clave.

## Desarrollo

Para usar la aplicación no hace falta nada de esta sección: el arranque instala lo necesario desde `requirements.lock.txt`.

### Tests y lint (Python)

Ejecuta primero el arranque (crea `.venv`) y luego:

```powershell
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-dev.lock.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

Los tests fuerzan `GEMINI_MODE=off` y no usan la red.

### Tests del frontend (Node)

`app.js`, `api.js` y `dom.js` se prueban con Vitest y jsdom, sin navegador y sin red (`tests/frontend/`). Hace falta **Node LTS** (22.22.2 o posterior en la rama 22, 24.15 o posterior, o 26; la CI usa la versión de `.nvmrc`). Node solo se usa para estos tests, no para ejecutar la aplicación.

```powershell
npm ci
npm test
```

Si cambia la forma de las respuestas de la API, `pytest` falla en `test_fixtures_frontend.py`; regenera las respuestas de ejemplo que usan estos tests:

```powershell
.\.venv\Scripts\python.exe scripts\generar_fixtures_frontend.py
```

### Fuentes del catálogo UNS (T15)

`docs/catalogo/evidencias_uns.json` guarda, para cada carrera de la UNS, la fuente oficial (PDF de uns.edu.pe), la página del archivo PDF y una cita literal de cada afirmación. `scripts/verificar_fuentes.py` lo comprueba (necesita red y `pypdf`, que va en `requirements-dev.lock.txt`):

```powershell
.\.venv\Scripts\python.exe scripts\verificar_fuentes.py                  # descarga los PDF a fuentes_pdf\ y verifica URL, sha256 y citas
.\.venv\Scripts\python.exe scripts\verificar_fuentes.py --sin-descarga    # usa los PDF ya descargados
.\.venv\Scripts\python.exe scripts\verificar_fuentes.py --generar-fichas  # regenera docs\catalogo\fichas_uns.md desde el JSON
```

Termina con código 0 si todo cuadra y lista las evidencias «visuales» (currículos escaneados, a revisar a ojo con `--imagen ID --paginas N`). `fuentes_pdf\` está ignorada por git: los PDF no se suben. Si una descarga falla tras reintentar, el script escribe `fuentes_pdf\pendientes.html` con el enlace de cada PDF y el nombre con el que guardarlo; no escribe fuera de `fuentes_pdf\` (salvo `--generar-fichas`). Las opciones con ID (`--descargar`, `--buscar`, `--extraer`, `--imagen`) solo aceptan ids de `fuentes` del JSON. Si cambias el JSON, regenera las fichas; si no, `pytest` falla en `test_evidencias.py`. La CI no ejecuta este script (necesita red): córrelo a mano cuando cambie el JSON; si el portal de la UNS retira o cambia un PDF, fallará sin que cambie el repo.

`prolog\catalogo.pl` también sale del JSON (no se edita a mano; `pytest` falla si difieren):

```powershell
.\.venv\Scripts\python.exe scripts\generar_catalogo.py
```

### Dependencias y lockfiles

`requirements.txt` (ejecución) y `requirements-dev.txt` (tests y CI) son la entrada: solo dependencias directas, con `==`. Lo que se instala sale de los locks, con todas las versiones exactas y sus hashes: `requirements.lock.txt` (arranque) y `requirements-dev.lock.txt` (CI). Sirven para Windows, Linux y macOS y para Python 3.11 o posterior.

Regenera los dos locks cuando cambies una versión en `requirements.txt` o `requirements-dev.txt` (si no, `test_lockfile.py` falla), siempre en este orden y desde la raíz del repo:

```powershell
.\.venv\Scripts\uv.exe pip compile --universal --generate-hashes --python-version 3.11 --custom-compile-command "uv pip compile --universal --generate-hashes --python-version 3.11 requirements.txt -o requirements.lock.txt" requirements.txt -o requirements.lock.txt
.\.venv\Scripts\uv.exe pip compile --universal --generate-hashes --python-version 3.11 --custom-compile-command "uv pip compile --universal --generate-hashes --python-version 3.11 requirements-dev.txt -c requirements.lock.txt -o requirements-dev.lock.txt" requirements-dev.txt -c requirements.lock.txt -o requirements-dev.lock.txt
```

`uv` viene en `requirements-dev.txt` solo para esto; el arranque usa `pip`. El segundo comando usa el primer lock como restricción, así las versiones de ejecución son las mismas en los dos.

## Grafo de agentes

El diagrama está en [docs/grafo.md](docs/grafo.md) y se regenera desde el grafo compilado:

```powershell
.\.venv\Scripts\python.exe scripts\exportar_grafo.py
```

## Estructura

```text
backend/app/    API FastAPI, grafo LangGraph, validador, Prolog y Gemini
backend/tests/  tests del backend
prolog/         catálogo y reglas (aquí se decide)
frontend/       HTML, CSS y JavaScript sin paso de compilación
scripts/        arranque, verificación del entorno y utilidades
docs/           arquitectura, contrato, decisiones y catálogo
```

## Problemas frecuentes

- **No se encontró `swipl`:** instala SWI-Prolog, agrega `...\swipl\bin` al PATH (por ejemplo `C:\Program Files\swipl\bin`) y abre una terminal nueva.
- **«La ejecución de scripts está deshabilitada» (ExecutionPolicy):** ejecuta `Set-ExecutionPolicy -Scope Process Bypass` en la misma ventana y repite.
- **`npm` no se puede cargar porque la ejecución de scripts está deshabilitada (`npm.ps1`):** usa `npm.cmd ci` y `npm.cmd test`, o `Set-ExecutionPolicy -Scope Process Bypass` en esa ventana.
- **Error de hashes al instalar (`THESE PACKAGES DO NOT MATCH THE HASHES`):** suele ser una descarga cortada o una caché de pip dañada. Repite con `--no-cache-dir`. Si editaste `requirements.txt`, regenera los locks (sección «Desarrollo»). No quites `--require-hashes`.
- **Puerto ocupado:** cierra el otro programa o cambia el puerto en `.env`, por ejemplo `ORIGENES_CORS=http://localhost:8001,http://127.0.0.1:8001`. El script usa ese puerto.
- **No arranca por el trazado externo:** `LANGSMITH_TRACING` y sus equivalentes (`LANGSMITH_TRACING_V2`, `LANGCHAIN_TRACING_V2`, `LANGCHAIN_TRACING`) solo aceptan un valor booleano. Usa `true` o `false`, o déjalos vacíos. Revisa `.env` y las variables de entorno del sistema. El trazado externo está apagado por defecto, porque activarlo envía las conversaciones a un tercero.

## Limitaciones conocidas

Mediciones y lista completa en [docs/EVALUACION.md](docs/EVALUACION.md).

- Navegadores: solo probado en Chromium (Edge de escritorio y móvil emulado). Los demás motores no se han probado y no hay prueba prevista.
- El catálogo tiene las 19 carreras de pregrado de la UNS, todas universitarias y en el Perú.
- Con 19 carreras y los mismos 6 intereses y 6 habilidades, los empates son frecuentes (humanidades, docencia y salud se parecen): el resumen marca «empate» y conviene mirar el detalle.
- Sin Gemini (`off`), la interpretación del texto es léxica: acierta 11 de 20 frases de referencia y no entiende la negación en contexto. Las opciones en pantalla son la vía fiable.
- Empates: con dos pares empatados por separado (A–B y C–D), la pantalla uniría C al primer grupo.
- En navegadores sin `::details-content`, «Cómo lo pensé» se abre sin transición.
- Tras demasiadas peticiones, la espera indicada (`Retry-After`) es siempre de 60 segundos.
- La guardia que revisa el texto redactado por Gemini es una lista blanca con marcadores: los nombres y puntajes de las carreras los pone el backend, no Gemini. Aun así, una carrera o institución que no esté en sus listas, escrita en minúsculas, podría pasar. Los números y el ranking de los resultados siempre salen de Prolog.
- Lo que escribes después de ver los resultados solo cambia intereses y habilidades si dices el nivel («ya no me gusta el arte», «programo muy bien»); las metas escritas solo se añaden y la formación y la movilidad no se pueden borrar. Para todo lo demás, usa «Cambiar mis datos».
- Lo escrito en metas y contexto pasa a resultados en el mismo turno, y un interés mencionado en otra fase sin decir cuánto te gusta no se anota: se corrige después con «Cambiar mis datos».
- SWI-Prolog no va incluido: se instala aparte. No hay imagen de contenedor; el script de arranque comprueba que esté.
- Los tests del frontend usan jsdom, que no maqueta: el aspecto (CSS, desplazamiento, móvil) se comprueba a mano.
- Pensado para uso local: sin autenticación ni despliegue.

## Trabajo futuro

Hoja de ruta completa en [docs/PLAN.md](docs/PLAN.md) (sección «Hoja de ruta v1.1+»).

- **T14 (rendimiento) y T16 (búsqueda web solo para el contexto):** aplazados sin fecha (D129).

## Más documentación

- [Arquitectura](docs/ARQUITECTURA.md)
- [Contrato de datos y API](docs/CONTRATO.md)
- [Decisiones de arquitectura](docs/DECISIONES.md)
