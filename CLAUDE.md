# VocAcción — guía para Claude Code

Agente inteligente multiagente de orientación vocacional preuniversitaria (curso Agentes Inteligentes, UNS). **Entrega final con calidad de producción local.** Plazo: 1 semana, una persona, flujo de tres roles (`docs/FLUJO.md`).

## Qué leer

Al empezar: `docs/ESTADO.md` (incluye el Mapa del código), el ticket que te toca en `docs/PLAN.md` y lo que indique tu prompt. Referencias: `docs/ARQUITECTURA.md` (agentes, grafo, BDI, Gemini), `docs/CONTRATO.md` (átomos, Prolog, esquemas, API, catálogo), `docs/FLUJO.md` (proceso y plantillas). El documento original está en `docs/referencia/` solo como historia.
Precedencia si hay conflicto: `FLUJO` manda en el proceso, `ARQUITECTURA` en la arquitectura, `CONTRATO` en datos y formatos, `PLAN` en alcance y orden.

## Tu rol en esta sesión

El primer prompt fija tu rol con `ROL: IMPLEMENTADOR` o `ROL: REVISOR`. Si no aparece, pregunta antes de hacer nada.

**IMPLEMENTADOR**
- Implementa solo el ticket indicado, en la rama `tNN-nombre`. Modo plan primero; tests antes de la lógica.
- Actualiza en la misma rama los documentos afectados (técnico y documental juntos).
- **No recorras el proyecto entero:** usa el Mapa del código de `ESTADO.md` y las rutas de tu prompt (crear, modificar, no tocar, leer). Actualiza las filas del mapa que toques.
- Al terminar: `traspasos/TNN-cierre.md` (plantilla P3 de `docs/FLUJO.md`) y ticket en `EN REVISIÓN` en `docs/ESTADO.md`.
- No hagas merge a `main` ni push sin orden expresa. Si no estás de acuerdo con un hallazgo del revisor, dilo y justifica.
- Cierre final, con orden del usuario tras `APROBADO` (prompt P8): **antes del commit es obligatorio** actualizar `docs/ESTADO.md` (`CERRADO`, ronda, deuda, decisiones, Mapa del código y la marca "Última sincronización") y los documentos estables afectados; muestra el diff de `ESTADO.md`; con el OK del usuario, `git merge --squash` y **un solo commit** técnico y documental (formato en `FLUJO.md`, sección Git). Nunca hagas push.

**REVISOR**
- **No modifiques código, tests ni documentos del proyecto.** Solo puedes crear `traspasos/TNN-revision.md` (plantilla P4).
- Lee el diff (`git diff main...rama`) y los archivos que indique tu prompt, sin recorrer todo el proyecto, y ejecuta comandos. Verifica con evidencia; lee el informe de cierre solo al final.
- Verifica también las convenciones de `docs/ARQUITECTURA.md` (nombres, capas, SOLID).
- `APROBADO` solo con cero BLOQUEANTES y cero IMPORTANTES.

## Principios no negociables

1. **Prolog decide.** Puntajes, orden de carreras y trazas salen solo de SWI-Prolog.
2. **Gemini solo traduce y redacta (NLU/NLG) dentro de los nodos.** Nunca enruta, nunca elige carreras, nunca escribe hechos Prolog directamente.
3. **Todo dato pasa por la lista blanca** (`validator.py`) antes de convertirse en hecho Prolog.
4. **El sistema funciona sin Gemini.** `GEMINI_MODE=off` completa el flujo con chips y plantillas. Se prueba en cada ticket.
5. **Multiagente con LangGraph:** tres especialistas (intereses, habilidades, metas y contexto) como subgrafos, un integrador supervisor determinista (BDI) y un redactor. Supervisor **sin LLM**. No usar `langgraph-supervisor` (sin mantenimiento activo).
6. **Estado serializable a JSON** (`VocState`) y checkpointer SQLite con `thread_id = session_id`.
7. **Cero contaminación entre sesiones:** un proceso `swipl` por evaluación, archivo temporal con uuid generado por el servidor, borrado en `finally`, sin `shell=True`.
8. **No inventar contenido del catálogo.** Cada carrera lleva fuente con fecha. Nada de salarios ni cifras sin fuente.
9. **Privacidad:** no registrar el texto completo del estudiante por defecto; sin trazado externo salvo que se active a propósito.
10. **El contrato manda:** cambios de átomos, esquemas o formato de salida se editan primero en `docs/CONTRATO.md`.

## Plataforma

- Desarrollo en **Windows 11 con PowerShell**. Ruta del repo: `C:\Users\mitze\Documents\ERLETH\Proyectos\UNS\Agentes Inteligentes\vocaccion` (**contiene espacios**). La CI de GitHub corre en Linux: todo debe funcionar en ambos.
- Usa `pathlib`, `tempfile` y `subprocess` o `asyncio.create_subprocess_exec` con **lista de argumentos**. Nunca asumas bash, `/tmp` ni separadores `/`; cita siempre las rutas con espacios.
- Los comandos de ejemplo de los documentos son neutrales. En PowerShell las variables de entorno se fijan con `$env:NOMBRE="valor"`; prefiere `.env` y `conftest.py` a variables en línea.
- `swipl` debe estar en el PATH (lo verifica `scripts/verificar_entorno.py`).

## Stack

- Python 3.11+, FastAPI, Pydantic, `pydantic-settings`, LangGraph 1.x, `google-genai` o `langchain-google-genai`, checkpointer SQLite, pytest, httpx.
- SWI-Prolog por `subprocess.run` (lista de argumentos, sin shell) dentro de `asyncio.to_thread` (timeout 5 s).
- Frontend: HTML + CSS + JS vanilla, sin build.
- Versiones **ancladas** en `requirements.txt`; script de arranque (PowerShell y bash); CI con GitHub Actions.
- Verifica versiones, nombres de paquetes y de modelos en la documentación vigente; no los supongas.

## Estructura

```
vocaccion/
  CLAUDE.md  README.md  .env.example  .gitignore  requirements.txt
  .github/workflows/ci.yml   scripts/verificar_entorno.py  scripts/arrancar.ps1  scripts/arrancar.sh
  prolog/  catalogo.pl intereses.pl habilidades.pl contexto.pl integrador.pl  tests/
  backend/
    app/main.py  settings.py  log_config.py  errores.py  puertos.py
    app/graph/state.py  build.py  entrada.py  integrador.py  redactor.py  evaluar.py  presentacion.py
    app/graph/agentes/intereses.py  habilidades.py  contexto.py
    app/validator.py  atomos.py  prolog_runner.py  templates.py  gemini_client.py
    tests/
  frontend/  index.html  app.js  styles.css
  docs/  ARQUITECTURA.md  CONTRATO.md  PLAN.md  FLUJO.md  ESTADO.md  grafo.md  catalogo/  referencia/
  traspasos/   # cierres y revisiones; ignorado por git
```

## Comandos (ajustar si el repo cambia)

```bash
swipl --on-error=status --on-warning=status -q -f none -F none -s prolog/catalogo.pl -s prolog/intereses.pl -s prolog/habilidades.pl -s prolog/contexto.pl -s prolog/integrador.pl -s prolog/tests/perfiles/p1.pl -g "ejecutar_evaluacion(e1)" -t halt
uvicorn backend.app.main:app --reload
pytest -q   # conftest.py fuerza GEMINI_MODE=off (D85)
python scripts/verificar_entorno.py
```

## Convenciones (resumen; completo en `docs/ARQUITECTURA.md`, sección Convenciones)

- Dominio vocacional en español sin tildes (`creencias`, `puntaje_interes`); mecanismos técnicos en inglés (`settings`, `validator`). `snake_case`, `PascalCase` para clases, constantes en `settings.py`.
- SOLID en cuatro costuras: `Extractor`, `Redactor`, `EvaluadorProlog` y el almacén de sesiones. Dependencias inyectadas con `Dependencias`; sin clientes globales ni `os.environ` fuera de `settings.py`.
- Capas: `main.py` → `graph/` → servicios → `settings` y `errores`. Nada importa hacia arriba. `decidir()` y `presentacion` son funciones puras.
- Excepciones propias (`errores.py`); el estudiante nunca ve una traza. Tipos en las firmas públicas. Sin números mágicos.
- No crear abstracciones sin un segundo uso real.

## Reglas generales

- **Sin esperas (D140):** ningún chat espera la CI ni respuestas externas, ni hace polling o sleep. El push y la CI son del usuario; si la CI falla, él pega el error.
- Nunca subir `.env`, la base SQLite de sesiones, archivos temporales de Prolog ni `traspasos/`.
- Antes de dar algo por terminado: tests ejecutados con salida real, y flujo probado con `GEMINI_MODE=off` y `mock`.
- Si algo no se puede verificar (modelo de Gemini, API de LangGraph, límites), dilo y di cómo comprobarlo.
- Si el tiempo aprieta, no recortes por tu cuenta: avisa al usuario. Los recortes permitidos están en `docs/PLAN.md`. Nunca se recorta núcleo Prolog, trazas, lista blanca, chips de respaldo ni tests de caída.
- Propón las decisiones nuevas en el informe de cierre; se registran en `docs/ESTADO.md` (sección Decisiones).
- En el cierre, indica qué documentos estables (`ARQUITECTURA`, `CONTRATO`, `PLAN`, `FLUJO`) cambiaste.
