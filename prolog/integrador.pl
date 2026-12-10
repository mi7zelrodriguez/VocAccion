:- encoding(utf8).
% integrador.pl — INTEGRADOR: núcleo vocacional 50/50 y salida para el backend.
% Requiere catalogo.pl, intereses.pl, habilidades.pl y contexto.pl.
% Formato de salida (D33) y comando (D34): docs/CONTRATO.md, sección 4.
% No ordena: el backend ordena por base descendente y desempata por nombre.

% base_vocacional(+E, ?C, -Base, -I, -H, -NI, -NH): media de interés y habilidad;
% solo existe si ambos especialistas tienen cobertura suficiente.
base_vocacional(E, C, Base, I, H, NI, NH) :-
    puntaje_interes(E, C, I, NI),
    puntaje_habilidad(E, C, H, NH),
    Base is (I + H) / 2.

% ejecutar_evaluacion(+E): escribe en user_output (UTF-8) las líneas CARRERA,
% VOCACIONAL, TRAZA, CONTEXTO y FUENTE. Falla si una carrera no tiene nombre o
% una fuente no tiene documento, para que swipl termine con código distinto de 0.
ejecutar_evaluacion(E) :-
    set_stream(user_output, encoding(utf8)),
    emitir_carreras,
    emitir_vocacional(E),
    emitir_trazas(E),
    emitir_contexto(E),
    emitir_fuentes.

% emitir_carreras: CARRERA|id|nombre
emitir_carreras :-
    forall(carrera(C),
           ( once(nombre_carrera(C, Nombre)),
             format('CARRERA|~w|~w~n', [C, Nombre]) )).

% emitir_vocacional(+E): VOCACIONAL|id|interes|habilidad|base|ni|nh
emitir_vocacional(E) :-
    forall(base_vocacional(E, C, Base, I, H, NI, NH),
           format('VOCACIONAL|~w|~4f|~4f|~4f|~w|~w~n', [C, I, H, Base, NI, NH])).

% emitir_trazas(+E): TRAZA|id|interes|area|valor|peso y TRAZA|id|habilidad|hab|valor|-
% Usa la misma evidencia que los puntajes: 'desconocido' nunca aparece.
emitir_trazas(E) :-
    forall(evidencia_interes(E, C, Area, Peso, V),
           format('TRAZA|~w|interes|~w|~w|~2f~n', [C, Area, V, Peso])),
    forall(evidencia_habilidad(E, C, Hab, V),
           format('TRAZA|~w|habilidad|~w|~w|-~n', [C, Hab, V])).

% emitir_contexto(+E): CONTEXTO|id|dimension|valor|estado
emitir_contexto(E) :-
    forall(evaluar_contexto(E, C, Dimension, Valor, Estado),
           format('CONTEXTO|~w|~w|~w|~w~n', [C, Dimension, Valor, Estado])).

% emitir_fuentes: FUENTE|id_carrera|id_fuente|titulo|url|fecha (todas las fuentes)
emitir_fuentes :-
    forall(( carrera(C), fuente(C, Fid) ),
           ( once(fuente_doc(Fid, Titulo, Url, Fecha)),
             format('FUENTE|~w|~w|~w|~w|~w~n', [C, Fid, Titulo, Url, Fecha]) )).
