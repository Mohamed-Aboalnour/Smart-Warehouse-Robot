:- module(state, [initial_state/1, initial_state/2, valid_state/1, goal/2]).

:- use_module(world).
:- use_module(library(pairs)).

% state(RobotLocation, Carrying, ProductLocations)
% A product at shipping is delivered. A carried product has location carried.
initial_state(State) :-
    initial_state(start, State).

initial_state(Robot, state(Robot, none, Locations)) :-
    place(Robot),
    findall(P-L, storage(P, L), Locations).

% Keep the product list in a fixed order to compare states reliably.
valid_state(state(Robot, Carrying, Locations)) :-
    ground(state(Robot, Carrying, Locations)),
    place(Robot),
    is_list(Locations),
    findall(P, product(P), Products),
    pairs_keys(Locations, Products),
    maplist(valid_position, Locations),
    findall(P, member(P-carried, Locations), CarriedProducts),
    valid_carrying(Carrying, CarriedProducts).

valid_position(_-carried).
valid_position(_-Location) :- place(Location).

valid_carrying(none, []).
valid_carrying(Product, [Product]) :- product(Product).

% The requested product must be at the shipping area.
goal(State, Product) :-
    valid_state(State),
    State = state(_, _, Locations),
    member(Product-shipping, Locations).
