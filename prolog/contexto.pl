:- encoding(utf8).
% contexto.pl — AGENTE 3: lectura de contexto por dimensión (CONTRATO §4, D32).
% No altera el puntaje vocacional. Dimensiones independientes: meta, formacion
% y movilidad; sin hecho del estudiante no hay línea. Requiere catalogo.pl.

:- use_module(library(solution_sequences)).

% Hechos de sesión que usa este módulo (declarados aquí para cargar sin los otros).
:- dynamic meta/2, prefiere_formacion/2, movilidad/2.

% Orden libre de los hechos de sesión (D36): el backend puede intercalarlos, así que
% se declaran discontiguous los 5 predicados de sesión, también los de otros agentes,
% para cargar sin avisos aunque este especialista se cargue solo con catalogo.pl.
:- discontiguous interes/3, habilidad/3, meta/2, prefiere_formacion/2, movilidad/2.

% movilidad_ok(?M, ?C): la carrera C admite la movilidad M del estudiante.
% 'indistinto' es solo del estudiante (D23): vale para toda carrera con alguna
% movilidad. Guarda con ==/2 (sin unificar en la cabeza): con M libre no se
% fuerza 'indistinto'; con C libre cada carrera sale una sola vez.
movilidad_ok(M, C) :-
    M == indistinto,
    !,
    carrera(C),
    once(soporta_movilidad(C, _)).
movilidad_ok(M, C) :-
    soporta_movilidad(C, M).

% valor_estudiante(+E, ?Dimension, -Valor): valores distintos del estudiante.
valor_estudiante(E, meta, Valor) :-
    distinct(Valor, meta(E, Valor)).
valor_estudiante(E, formacion, Valor) :-
    distinct(Valor, prefiere_formacion(E, Valor)).
valor_estudiante(E, movilidad, Valor) :-
    distinct(Valor, movilidad(E, Valor)).

% registra(+Dimension, ?C, +Valor): el catálogo de C registra ese valor.
registra(meta, C, Valor) :-
    relacion_meta(C, Valor).
registra(formacion, C, Valor) :-
    ruta(C, Valor).
registra(movilidad, C, Valor) :-
    movilidad_ok(Valor, C).

% estado_contexto(+Dimension, +C, +Valor, -Estado)
% coincide: C lo registra; no_registrado: otra carrera sí; sin_datos: ninguna.
estado_contexto(Dimension, C, Valor, coincide) :-
    once(registra(Dimension, C, Valor)),
    !.
estado_contexto(Dimension, _, Valor, no_registrado) :-
    once(registra(Dimension, _, Valor)),
    !.
estado_contexto(_, _, _, sin_datos).

% evaluar_contexto(+E, ?C, -Dimension, -Valor, -Estado): una solución por
% carrera, dimensión y valor del estudiante.
evaluar_contexto(E, C, Dimension, Valor, Estado) :-
    carrera(C),
    valor_estudiante(E, Dimension, Valor),
    estado_contexto(Dimension, C, Valor, Estado).
