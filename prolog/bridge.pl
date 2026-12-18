:- ensure_loaded(main).
:- use_module(library(http/json)).

% The GUI sends one JSON request and receives one JSON response.
serve :-
    json_read_dict(current_input, Request, [value_string_as(atom)]),
    once(dispatch(Request, Response)),
    json_write_dict(current_output, Response),
    nl.

dispatch(Request, Response) :-
    Request.command == map,
    findall(P, place(P), Places),
    findall(P, product(P), Products),
    findall([A, B], route(A, B), Routes),
    initial_state(State),
    state_dict(State, Initial),
    Response = _{places:Places, products:Products, routes:Routes, state:Initial}.

dispatch(Request, Response) :-
    Request.command == reset,
    initial_state(Request.robot, State),
    state_dict(State, Initial),
    Response = _{state:Initial}.

dispatch(Request, Response) :-
    Request.command == plan,
    reset_routes,
    maplist(close_json_route, Request.closed),
    dict_state(Request.state, State),
    plan_result(State, Request.product, Result),
    result_dict(Result, State, Response).

close_json_route([A, B]) :- close_route(A, B).

% Convert domain states to JSON objects and back.
state_dict(state(Robot, Carrying, Locations), Dict) :-
    dict_pairs(Products, locations, Locations),
    Dict = _{robot:Robot, carrying:Carrying, products:Products}.

dict_state(Dict, state(Dict.robot, Dict.carrying, Locations)) :-
    dict_pairs(Dict.products, _, Locations).

% Prolog also produces the complete sequence of states for the animation.
result_dict(found(Plan), State, _{status:found, steps:Steps}) :-
    plan_states(State, Plan, [_|NextStates]),
    maplist(step_dict, Plan, NextStates, Steps).
result_dict(no_path, _, _{status:no_path}).
result_dict(invalid_state, _, _{status:invalid_state}).
result_dict(invalid_product, _, _{status:invalid_product}).

step_dict(Action, State, Dict) :-
    Action =.. [Kind, Target],
    term_to_atom(Action, Term),
    state_dict(State, StateDict),
    Dict = _{kind:Kind, target:Target, term:Term, state:StateDict}.
