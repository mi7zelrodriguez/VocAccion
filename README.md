# VocAcción

Orientación vocacional preuniversitaria con un sistema multiagente (curso Agentes Inteligentes, UNS). Prolog decide puntajes, orden de carreras y explicaciones; Gemini, si se activa, solo interpreta y redacta. Es una herramienta exploratoria que corre en tu máquina.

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

## Tests y lint

Ejecuta primero el arranque (crea `.venv`) y luego:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

Los tests fuerzan `GEMINI_MODE=off` y no usan la red.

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
- **Puerto ocupado:** cierra el otro programa o cambia el puerto en `.env`, por ejemplo `ORIGENES_CORS=http://localhost:8001,http://127.0.0.1:8001`. El script usa ese puerto.
- **No arranca por el trazado externo:** `LANGSMITH_TRACING` y sus equivalentes (`LANGSMITH_TRACING_V2`, `LANGCHAIN_TRACING_V2`, `LANGCHAIN_TRACING`) solo aceptan un valor booleano. Usa `true` o `false`, o déjalos vacíos. Revisa `.env` y las variables de entorno del sistema. El trazado externo está apagado por defecto, porque activarlo envía las conversaciones a un tercero.

## Limitaciones conocidas

Mediciones y lista completa en [docs/EVALUACION.md](docs/EVALUACION.md).

- Navegadores: solo probado en Chromium (Edge de escritorio y móvil emulado). Sin probar en Firefox ni Safari.
- El catálogo tiene 5 carreras.
- Sin Gemini (`off`), la interpretación del texto es léxica: acierta 11 de 20 frases de referencia y no entiende la negación en contexto. Las opciones en pantalla son la vía fiable.
- Empates: con dos pares empatados por separado (A–B y C–D), la pantalla uniría C al primer grupo.
- En navegadores sin `::details-content`, «Cómo lo pensé» se abre sin transición.
- Tras demasiadas peticiones, la espera indicada (`Retry-After`) es siempre de 60 segundos.
- La guardia que revisa el texto redactado por Gemini es una lista blanca con marcadores: los nombres y puntajes de las carreras los pone el backend, no Gemini. Aun así, una carrera o institución que no esté en sus listas, escrita en minúsculas, podría pasar. Los números y el ranking de los resultados siempre salen de Prolog.
- Lo que escribes después de ver los resultados no los cambia: para corregir un dato, usa «Nueva consulta».
- Solo las dependencias directas tienen versión fija; no hay lockfile de las transitivas.
- Pensado para uso local: sin autenticación ni despliegue.

## Trabajo futuro

Hoja de ruta completa en [docs/PLAN.md](docs/PLAN.md) (sección «Hoja de ruta v1.1+»).

- **T12:** lockfile y tests de `app.js`.
- **T13:** corrección puntual de un dato sin empezar de nuevo.
- **T14:** rendimiento.
- **T15:** catálogo completo de carreras de la UNS.
- **T16:** búsqueda web solo para el contexto, con los hechos marcados «no verificado» y nunca en el núcleo vocacional.
- **T17:** Docker y más navegadores.

## Más documentación

- [Arquitectura](docs/ARQUITECTURA.md)
- [Contrato de datos y API](docs/CONTRATO.md)
- [Decisiones de arquitectura](docs/DECISIONES.md)
