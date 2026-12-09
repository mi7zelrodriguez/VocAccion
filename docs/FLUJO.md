# Flujo de trabajo

Proceso de principio a fin: quién hace qué, en qué chat, qué se pasa de uno a otro y cómo se mantiene el estado. **Manda en todo lo relativo a cómo se trabaja.** La arquitectura está en `ARQUITECTURA.md`, los datos en `CONTRATO.md` y los tickets en `PLAN.md`.

## 1. Idea central

Tres roles, **un chat nuevo por rol y por ticket**, y el repo como memoria compartida. Los chats no se ven entre sí: lo que deba sobrevivir se escribe en un archivo del repo, y tú eres el puente.

| Rol | Dónde | Hace | No hace |
|---|---|---|---|
| **Coordinador** | Proyecto de Claude, chat `[COORD]` | Analiza, valida alcance, redacta los prompts del implementador y del revisor, arbitra, decide recortes | No escribe el código del proyecto |
| **Implementador** | Claude Code, chat `[IMPL]` | Implementa el ticket, tests, documentación, informe de cierre, correcciones | No se auto-aprueba; no hace merge sin orden |
| **Revisor** | Claude Code, chat `[REV]` (distinto del IMPL) | Revisa con ojos nuevos, ejecuta tests, emite veredicto | **No modifica código**; solo escribe su informe |
| **Tú** | — | Llevas prompts y resúmenes cortos entre chats, ejecutas tests, apruebas, haces el push y sincronizas el Proyecto | — |

## 2. Chats

- Nombres: `[COORD] T03 esqueleto grafo`, `[IMPL] T03`, `[REV] T03`.
- Un ticket a la vez. No se abre el siguiente hasta cerrar el anterior.
- **Un solo chat por ticket y por rol:** `[COORD]` de la apertura al cierre del ticket, y `[IMPL]` y `[REV]` en Claude Code. Las correcciones se hacen **en el mismo chat IMPL** y la re-revisión en el **mismo chat REV**.
- Entre chats solo viajan **prompts y resúmenes cortos**. Los documentos no se pegan: viven en el repo y en el Proyecto de Claude.
- Si un chat se alarga o se pierde, ábrelo de nuevo con la plantilla P6 (retomar).
- Lo que se decide en un chat y no queda en un archivo del repo no existe para el siguiente.

## 3. Ciclo de un ticket

```text
 [COORD] P0 ─▶ P1, P2 ──────────────────────┐        (un solo chat, de apertura a cierre)
    ▲                                         ▼
    │ resúmenes cortos (tú)       [IMPL] ──cierre──▶ [REV]
    │                                ▲   └─ hallazgos ◀─┘
    └─ P7 ─▶ P8 al IMPL: ESTADO.md + commit único ─▶ push ─▶ tú: copias ESTADO.md al Proyecto
```

1. **Apertura (COORD).** Chat nuevo en el Proyecto con el prompt corto P0 ("Abro Tnn"). El coordinador lee `ESTADO.md` del Proyecto y **comprueba la marca "Última sincronización"**: debe decir que el ticket anterior está `CERRADO`; si no, se detiene y te pide re-subir. Luego confirma el alcance (de `PLAN.md`), señala riesgos y te entrega **P1** y **P2** con rutas exactas tomadas del Mapa del código.
2. **Implementación (IMPL).** Chat nuevo de Claude Code en el repo; pegas P1. Crea la rama `tNN-nombre`, planea primero, escribe tests antes de la lógica, implementa y actualiza en la misma rama los documentos afectados. Al terminar escribe `traspasos/TNN-cierre.md` (P3, con su resumen corto para el COORD), actualiza las filas del Mapa del código que tocó y pone el ticket en `EN REVISIÓN` en `ESTADO.md`.
3. **Tu verificación.** Ejecuta tú los tests y prueba lo visible. Si algo está claramente roto, vuelve al IMPL antes de gastar una revisión.
4. **Revisión (REV).** Chat nuevo de Claude Code; pegas P2. Compara el diff con los criterios de aceptación, ejecuta los tests por su cuenta y, **al final**, contrasta con el informe de cierre. Escribe `traspasos/TNN-revision.md` (P4, con su resumen corto para el COORD) con veredicto.
5. **Correcciones.** Con `CAMBIOS_REQUERIDOS`, pegas P5 en el chat IMPL (lee los hallazgos de `traspasos/`), que corrige y actualiza el cierre; luego re-revisión en el chat REV. **Máximo 2 rondas**; si no se resuelve, escala al COORD.
6. **Cierre (COORD).** En el **mismo chat COORD**, con `APROBADO`, pegas P7 con los dos resúmenes cortos (son mensajes, no documentos). El coordinador confirma que el ticket cumple, señala afirmaciones sin evidencia, redacta las decisiones nuevas y el mensaje de commit, y te entrega el prompt **P8** de cierre final.
7. **Cierre final (IMPL).** Pegas P8 en el chat IMPL. **Es obligatorio actualizar `ESTADO.md` antes del commit** (`CERRADO`, ronda, deuda, decisiones, Mapa del código y la marca "Última sincronización"), junto con los documentos estables afectados. El IMPL te muestra el diff de `ESTADO.md`; con tu OK hace `git merge --squash` y **un solo commit**. Tú haces el push.
8. **Sincronizar el Proyecto (tú).** Después del push, copias desde tu repo local al Proyecto de Claude, reemplazando la versión anterior, `ESTADO.md` (siempre) y los documentos estables que hayan cambiado. No abras el siguiente ticket sin hacerlo.

## 4. Regla de estado

**El repo manda y el Proyecto guarda una copia.** `docs/ESTADO.md` se actualiza **siempre, antes del commit de cada ticket**; después del push, tú copias a mano al Proyecto `ESTADO.md` y los documentos estables que hayan cambiado. Los chats solo llevan prompts y resúmenes cortos.

| Cuándo | Quién | Qué actualiza |
|---|---|---|
| Termina la implementación | IMPL | Ticket en `EN REVISIÓN`, 3 líneas en "Última sesión" y las filas tocadas del Mapa del código (en la rama; el Proyecto aún no lo ve) |
| La revisión pide cambios | IMPL | Ticket en `CAMBIOS` y número de ronda |
| Cierre final, antes del commit (**obligatorio**) | IMPL | `CERRADO`, ronda, deuda menor, decisiones nuevas, Mapa del código y "Última sincronización: Tnn CERRADO · fecha"; **dentro del commit único**, junto con los documentos estables afectados |
| Después del push | Tú | Copias `ESTADO.md` y los estables modificados del repo local al Proyecto, reemplazando los anteriores |
| Al abrir el siguiente ticket | COORD | Comprueba la marca "Última sincronización"; si no corresponde, se detiene y pide re-subir |

- Lo que el Proyecto sabe es el estado al cerrar el último ticket. Lo que ocurre dentro del ticket en curso lo conoce el COORD solo por los resúmenes cortos que le pegas.
- La marca "Última sincronización" es la defensa contra una copia vieja en el Proyecto.
- Si un chat muere a mitad de ticket, la rama y `ESTADO.md` del repo bastan para retomar (P6).

## 5. Veredictos y severidad

| Severidad | Significa | Efecto |
|---|---|---|
| **BLOQUEANTE** | No cumple un criterio de aceptación, rompe un principio, falla un test o pierde datos | Impide aprobar |
| **IMPORTANTE** | Riesgo real (seguridad, resiliencia, mantenimiento) o documentación desactualizada | Impide aprobar |
| **MENOR** | Estilo, nombres, mejoras opcionales | No impide aprobar; se anota como deuda en `ESTADO.md` |

`APROBADO` = cero BLOQUEANTES y cero IMPORTANTES. Cada hallazgo lleva número (`R1`, `R2`…), archivo y línea, evidencia y arreglo sugerido.

## 6. Git

- Una rama por ticket: `t03-esqueleto-grafo`. Dentro de la rama se puede hacer commits de trabajo locales.
- **A GitHub sube un solo commit por ticket**, con lo técnico y lo documental juntos, solo tras `APROBADO`:

```bash
git checkout main
git merge --squash t03-esqueleto-grafo
git commit -m "T03: esqueleto LangGraph, estado y checkpointer" -m "Técnico: ...
Docs: ...
Tests: N pasando
Revisión: APROBADO, ronda 1"
git push
git branch -D t03-esqueleto-grafo
```

- Se permite `git push` de la rama del ticket solo para correr CI; tras el squash se borra la rama remota (`git push origin --delete tNN-...`).
- Nunca subir `.env`, la base SQLite de sesiones, archivos temporales de Prolog ni `traspasos/` (ya están en `.gitignore`).
- Etiquetas: `hito-1-sin-gemini` al cerrar T05; `v1.0-final` al cerrar T10. Antes de un ticket grande, `git tag antes-tNN` local.

## 7. Qué archivos existen

| Archivo | Para qué | ¿Se sube al Proyecto? |
|---|---|---|
| `CLAUDE.md` (raíz del repo) | Reglas para Claude Code | No |
| `docs/ARQUITECTURA.md` | Cómo está construido | Sí |
| `docs/CONTRATO.md` | Átomos, Prolog, esquemas, API, catálogo | Sí |
| `docs/PLAN.md` | Tickets, riesgos, criterios de producción | Sí |
| `docs/FLUJO.md` | Este documento y las plantillas | Sí |
| `docs/ESTADO.md` | Tablero, decisiones y mapa del código (vivo) | **Sí; se reemplaza tras cada commit y push** |
| `traspasos/` | Cierres y revisiones de cada ticket (temporales, ignorados por git) | No |

Los traspasos son locales: los lee el revisor desde el mismo disco. Si algún día usas Claude Code en la nube, no se verían entre chats; en ese caso quita `traspasos/` de `.gitignore` y súbelos en la rama.

## 8. Niveles de revisión

- **Completa:** chat REV con el modelo más capaz; diff, tests, principios y documentación. Para T02, T04, T06 y T10 (D19).
- **Ligera:** tú revisas el diff y ejecutas el flujo; un REV corto es opcional. Para T00, T03, T05, T07, T08 y T09 (D19).
- **Ligera + humana:** T01. Tú abres cada fuente y confirmas pesos; un REV corto de consistencia con el contrato es opcional (D19).

## 9. Modelos y reglas anti-desastre

- **Modelo más capaz:** plan de cada ticket, diseño del grafo y del estado, Prolog, y revisión de lo crítico (validador, `prolog_runner`, resiliencia de Gemini, `decidir()`).
- **Modelo más rápido:** implementar con especificación clara, tests, frontend, CI, README. No cambiar de modelo a mitad de una tarea larga sin pedir antes un resumen.
- Commit antes de cada tarea grande. Si el IMPL falla dos veces en lo mismo: volver a modo plan, resumir el problema o cambiar de modelo.
- Prohibido cambiar átomos, esquemas o formato de salida sin editar primero `CONTRATO.md`.
- Pedir siempre salida real de `pytest` o `swipl`; nunca aceptar "funciona" sin ella.
- La clave de Gemini va solo en `.env`; no se pega en prompts.

## 10. Cuándo se rompe el flujo

- **Cambio de alcance o de contrato:** se decide en el COORD, se anota en `ESTADO.md` (Decisiones), se actualiza el documento y se re-sube al Proyecto antes de continuar.
- **Choque entre IMPL y REV:** decide el COORD.
- **Un ticket se pasa de tiempo:** el COORD propone recortes según `PLAN.md` (sección Recortes).

## 11. Lista rápida por ticket

- [ ] `[COORD]` P0 enviado, marca de sincronización verificada, P1 y P2 recibidos
- [ ] `[IMPL]` rama, plan aprobado, tests primero, implementación, docs, cierre escrito, ticket `EN REVISIÓN`
- [ ] Tú: tests ejecutados y flujo probado
- [ ] `[REV]` veredicto escrito
- [ ] Correcciones (máx. 2 rondas)
- [ ] `[COORD]` cierre confirmado (P7): decisiones, mensaje de commit y P8
- [ ] `[IMPL]` cierre final (P8): `ESTADO.md` actualizado y diff revisado, squash, commit único; tú: push
- [ ] Tú: `ESTADO.md` y estables modificados copiados al Proyecto

## Plantillas de traspaso

Copia y pega. Las partes entre `[corchetes]` se rellenan. P1 y P2 las redacta el coordinador a partir de `PLAN.md`; el resto lo escriben el implementador y el revisor.

### P0 — Apertura de un chat `[COORD]` (la pegas tú; un chat por ticket)

```
[COORD · Apertura de ticket]
Abro el ticket [Tnn — nombre].
1. Lee ESTADO.md del Proyecto. Comprueba que "Última sincronización" indique que [T(nn-1)] está CERRADO. Si no, detente y dime qué re-subir.
2. Confirma el alcance de [Tnn] según PLAN.md y señala riesgos, dependencias o cambios recomendados.
3. Entrégame, listos para pegar, el prompt P1 (implementador) y el P2 (revisor), con rutas exactas según el Mapa del código.
```

### P1 — Prompt del IMPLEMENTADOR (lo redacta el COORD)

```
ROL: IMPLEMENTADOR
TICKET: [Tnn — nombre]
Lee primero: CLAUDE.md, docs/ESTADO.md (decisiones y Mapa del código) y [documentos relevantes: docs/CONTRATO.md, docs/ARQUITECTURA.md, ...]. No recorras el resto del proyecto.

OBJETIVO
[1 a 3 frases]

ALCANCE
Sí: [lista]
No (fuera de este ticket): [lista]

ARCHIVOS (rutas exactas, tomadas del Mapa del código de ESTADO.md)
Crear: [rutas]
Modificar: [rutas]
No tocar: [rutas o carpetas]
Leer (solo estos): [rutas]

ENTREGABLES
[lista concreta de comportamientos]

CRITERIOS DE ACEPTACIÓN (el revisor los comprobará uno por uno)
[lista numerada A1, A2...]

RESTRICCIONES
- Principios de CLAUDE.md. Contrato en docs/CONTRATO.md. Cambios al contrato: primero se edita el documento.
- Verifica en la documentación vigente cualquier API o nombre de paquete antes de usarlo.
- [otras específicas del ticket]

PROCESO
1. Crea la rama [tnn-nombre]. Entra en modo plan y muéstrame el plan antes de escribir código.
2. Tests primero para la lógica. Implementa. Ejecuta los tests y muestra la salida real.
3. Actualiza en la misma rama los documentos afectados (CONTRATO, ARQUITECTURA, PLAN, README, etc.) y lista en el cierre cuáles son estables.
4. Escribe traspasos/Tnn-cierre.md con la plantilla P3 y pon el ticket en EN REVISIÓN en docs/ESTADO.md.
5. No hagas merge a main ni push. Detente y avísame.
```

### P2 — Prompt del REVISOR (lo redacta el COORD)

```
ROL: REVISOR (chat nuevo, sin acceso al razonamiento del implementador)
TICKET: [Tnn — nombre] · Rama: [tnn-nombre] · Nivel: [completa|ligera]
Lee: CLAUDE.md, docs/PLAN.md (ticket Tnn), docs/CONTRATO.md y [otros relevantes].

REGLAS
- NO modifiques código, tests ni documentos del proyecto. Solo puedes crear traspasos/Tnn-revision.md.
- Puedes ejecutar comandos (tests, swipl, linters) y leer cualquier archivo.

PROCESO
1. Lista los criterios de aceptación del ticket: [A1..An].
2. Revisa el diff completo: git diff main...[rama]. Lee solo los archivos del diff y los que indique este prompt; no recorras el resto del proyecto.
3. Ejecuta los tests por tu cuenta y registra la salida.
4. Comprueba cada criterio con evidencia (comando, archivo y línea).
5. Verifica: principios de CLAUDE.md, contrato (docs/CONTRATO.md), seguridad (sin shell=True, lista blanca, archivos temporales), resiliencia, documentación actualizada, Mapa del código al día y convenciones de docs/ARQUITECTURA.md (nombres, capas, SOLID, dependencias inyectadas).
6. SOLO AL FINAL lee traspasos/Tnn-cierre.md y contrasta lo que afirma con lo que encontraste.
7. Escribe traspasos/Tnn-revision.md con la plantilla P4.

PUNTOS DE ATENCIÓN ESPECÍFICOS DE ESTE TICKET
[lista que añade el COORD]
```

### P3 — Informe de cierre (`traspasos/Tnn-cierre.md`, lo escribe el IMPL)

```
# Cierre Tnn — [nombre]
Rama: [tnn-nombre] · Fecha: [AAAA-MM-DD] · Modelo(s): [Opus/Sonnet]

## Qué se hizo (5 a 10 líneas)
## Archivos creados o modificados
## Criterios de aceptación: estado y evidencia
| ID | Cumple | Evidencia (comando o archivo) |
## Salida real de los tests
[pegar]
## Desviaciones respecto al plan y por qué
## Decisiones nuevas (para la sección Decisiones de ESTADO.md)
## Deuda técnica conocida
## Mapa del código: filas actualizadas
## Documentos actualizados
(marca los estables —ARQUITECTURA, CONTRATO, PLAN, FLUJO—: el coordinador pedirá re-subirlos al Proyecto)
## Cómo probar a mano (pasos)
## Resumen para el COORD (máx. 10 líneas, listo para copiar: qué se hizo, criterios cumplidos, desviaciones, decisiones propuestas, documentos estables cambiados)
```

### P4 — Informe de revisión (`traspasos/Tnn-revision.md`, lo escribe el REV)

```
# Revisión Tnn — ronda [1|2]
Revisor: [modelo] · Fecha: [AAAA-MM-DD] · Rama/commit revisado: [...]

## Veredicto: APROBADO | CAMBIOS_REQUERIDOS

## Criterios de aceptación
| ID | Resultado (OK/FALLA) | Evidencia |

## Hallazgos
| # | Severidad | Archivo:línea | Problema | Evidencia | Arreglo sugerido |
(R1, R2... con BLOQUEANTE / IMPORTANTE / MENOR)

## Contraste con el informe de cierre
[afirmaciones del implementador que no se sostienen, o "coincide"]

## Tests ejecutados por el revisor
[comandos y resultado]

## Riesgos no cubiertos por el ticket
## Resumen para el COORD (máx. 10 líneas, listo para copiar: veredicto, hallazgos abiertos por severidad, número de ronda)
```

### P5 — Correcciones (la pegas tú en el chat IMPL) y re-revisión (en el chat REV)

```
[IMPL · Correcciones ronda N]
El revisor emitió CAMBIOS_REQUERIDOS. Corrige los hallazgos [R1, R2, ...] del informe traspasos/Tnn-revision.md (léelo del disco).
Si no estás de acuerdo con alguno, dilo y justifica; no lo ignores en silencio.
Actualiza traspasos/Tnn-cierre.md y los documentos afectados. Muestra los tests en verde.
```

```
[REV · Re-revisión ronda N]
El implementador declara corregidos [R1, R2, ...]. Verifica cada hallazgo con evidencia nueva, revisa que no haya regresiones y actualiza traspasos/Tnn-revision.md (ronda N).
```

### P6 — Retomar un chat que se alargó o se perdió

```
[Retomar · ROL: IMPL|REV|COORD · Ticket Tnn]
Lee CLAUDE.md, docs/ESTADO.md, docs/PLAN.md (Tnn) y, si existen, traspasos/Tnn-cierre.md y traspasos/Tnn-revision.md.
Resumen de dónde estábamos: [3 a 5 líneas]
Siguiente paso: [...]
```

### P7 — Cierre en el `[COORD]` (la pegas tú, en el mismo chat del ticket)

```
[COORD · Cierre de Tnn]
El revisor aprobó. Resúmenes cortos:
IMPL: [pega el bloque "Resumen para el COORD" de traspasos/Tnn-cierre.md]
REV: [pega el bloque "Resumen para el COORD" de traspasos/Tnn-revision.md]
Tareas:
1. Confirma si el ticket cumple sus criterios de aceptación y señala cualquier afirmación sin evidencia.
2. Redacta las decisiones nuevas para ESTADO.md (sección Decisiones) y el mensaje de commit único (técnico + documental).
3. Entrégame el prompt P8 de cierre final para el implementador.
4. Dime qué documentos estables cambiaron y debo copiar al Proyecto tras el push (siempre ESTADO.md).
```

### P8 — Cierre final del IMPL (lo redacta el COORD; lo pegas en el chat IMPL)

```
[IMPL · Cierre final de Tnn]
El revisor aprobó. Antes del commit, de forma obligatoria:
1. Actualiza docs/ESTADO.md: Tnn en CERRADO (ronda N), deuda menor, decisiones nuevas [texto], filas del Mapa del código y "Última sincronización: Tnn CERRADO · AAAA-MM-DD".
2. Actualiza los documentos estables afectados: [lista] y confirma que están al día.
3. Muéstrame el diff de docs/ESTADO.md y espera mi OK.
Con mi OK: git checkout main; git merge --squash [rama]; git commit con este mensaje: [mensaje]. No hagas push; lo hago yo.
```
