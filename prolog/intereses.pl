:- encoding(utf8).
% intereses.pl — AGENTE 1: puntaje de interés por carrera (CONTRATO §4).
% Promedio ponderado solo sobre la evidencia numérica conocida; los pesos se
% renormalizan sobre las áreas con evidencia. Requiere catalogo.pl.

:- use_module(library(lists)).

% Hecho de sesión que usa este módulo (declarado aquí para cargar sin los otros).
:- dynamic interes/3.

% Orden libre de los hechos de sesión (D36): el backend puede intercalarlos, así que
% se declaran discontiguous los 5 predicados de sesión, también los de otros agentes,
% para cargar sin avisos aunque este especialista se cargue solo con catalogo.pl.
:- discontiguous interes/3, habilidad/3, meta/2, prefiere_formacion/2, movilidad/2.

% evidencia_interes(+E, ?C, -Area, -Peso, -V): área del perfil de C con nivel numérico.
% once/1: un hecho repetido (o dos niveles para la misma área) cuenta una sola vez.
evidencia_interes(E, C, Area, Peso, V) :-
    perfil_interes(C, Pares),
    member(Area-Peso, Pares),
    once(( interes(E, Area, V), number(V) )).

% puntaje_interes(+E, ?C, -P, -N): puntaje 0..1 y cobertura N >= cobertura_minima.
puntaje_interes(E, C, P, N) :-
    carrera(C),
    findall(Peso-V, evidencia_interes(E, C, _, Peso, V), Evidencia),
    length(Evidencia, N),
    cobertura_minima(Min),
    N >= Min,
    nivel_maximo(Max),
    findall(Peso, member(Peso-_, Evidencia), Pesos),
    sum_list(Pesos, SumaPesos),
    findall(X, ( member(Peso-V, Evidencia), X is Peso * V / Max ), Aportes),
    sum_list(Aportes, SumaAportes),
    P is SumaAportes / SumaPesos.
