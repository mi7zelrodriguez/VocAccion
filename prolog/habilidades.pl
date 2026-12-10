:- encoding(utf8).
% habilidades.pl — AGENTE 2: puntaje de habilidad por carrera (CONTRATO §4).
% Promedio simple sobre las habilidades del perfil con nivel numérico;
% 'desconocido' no cuenta (nunca equivale a 0). Requiere catalogo.pl.

:- use_module(library(lists)).

% Hecho de sesión que usa este módulo (declarado aquí para cargar sin los otros).
:- dynamic habilidad/3.

% Orden libre de los hechos de sesión (D36): el backend puede intercalarlos, así que
% se declaran discontiguous los 5 predicados de sesión, también los de otros agentes,
% para cargar sin avisos aunque este especialista se cargue solo con catalogo.pl.
:- discontiguous interes/3, habilidad/3, meta/2, prefiere_formacion/2, movilidad/2.

% evidencia_habilidad(+E, ?C, -Hab, -V): habilidad del perfil de C con nivel numérico.
% once/1: un hecho repetido (o dos niveles para la misma habilidad) cuenta una sola vez.
evidencia_habilidad(E, C, Hab, V) :-
    perfil_habilidad(C, Habilidades),
    member(Hab, Habilidades),
    once(( habilidad(E, Hab, V), number(V) )).

% puntaje_habilidad(+E, ?C, -P, -N): puntaje 0..1 y cobertura N >= cobertura_minima.
puntaje_habilidad(E, C, P, N) :-
    carrera(C),
    findall(V, evidencia_habilidad(E, C, _, V), Niveles),
    length(Niveles, N),
    cobertura_minima(Min),
    N >= Min,
    nivel_maximo(Max),
    sum_list(Niveles, Suma),
    P is Suma / (Max * N).
