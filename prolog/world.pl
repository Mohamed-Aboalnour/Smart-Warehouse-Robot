:- module(world, [
    place/1, product/1, storage/2, route/2, connected/2,
    close_route/2, reset_routes/0
]).

:- dynamic closed_route/2.

% Warehouse locations and the products stored there initially.
place(start).
place(shelf_a).
place(shelf_b).
place(shelf_c).
place(shipping).

product(product_a).
product(product_b).
product(product_c).

storage(product_a, shelf_a).
storage(product_b, shelf_b).
storage(product_c, shelf_c).

% Each route is stored once, but can be used in both directions.
route(start, shelf_a).
route(start, shelf_b).
route(shelf_a, shipping).
route(shelf_b, shelf_c).
route(shelf_c, shipping).

link(A, B) :- route(A, B).
link(A, B) :- route(B, A).

connected(A, B) :-
    link(A, B),
    \+ closed_route(A, B),
    \+ closed_route(B, A).

% Temporarily close a route to simulate an obstacle.
close_route(A, B) :-
    ground(A-B),
    connected(A, B),
    assertz(closed_route(A, B)).

reset_routes :-
    retractall(closed_route(_, _)).
