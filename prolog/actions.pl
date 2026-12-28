:- module(actions, [
    move/3, pick/3, drop/3,
    transition/3, execute_plan/3, plan_states/3
]).

:- use_module(world).
:- use_module(state).


move(To, state(From, Carrying, Locations), state(To, Carrying, Locations)) :-
    valid_state(state(From, Carrying, Locations)),
    connected(From, To).


pick(Product, state(Robot, none, Locations), state(Robot, Product, Updated)) :-
    valid_state(state(Robot, none, Locations)),
    Robot \= shipping,
    member(Product-Robot, Locations),
    replace_location(Product, carried, Locations, Updated).


drop(Product, state(shipping, Product, Locations), state(shipping, none, Updated)) :-
    valid_state(state(shipping, Product, Locations)),
    product(Product),
    replace_location(Product, shipping, Locations, Updated).


replace_location(Product, New, [Product-_|Rest], [Product-New|Rest]).
replace_location(Product, New, [Other-Old|Rest], [Other-Old|Updated]) :-
    Product \= Other,
    replace_location(Product, New, Rest, Updated).


transition(State, move(To), Next) :- move(To, State, Next).
transition(State, pick(Product), Next) :- pick(Product, State, Next).
transition(State, drop(Product), Next) :- drop(Product, State, Next).


execute_plan(State, [], State) :- valid_state(State).
execute_plan(State, [Action|Rest], Final) :-
    transition(State, Action, Next),
    execute_plan(Next, Rest, Final).


plan_states(State, [], [State]) :- valid_state(State).
plan_states(State, [Action|Rest], [State|States]) :-
    transition(State, Action, Next),
    plan_states(Next, Rest, States).
