:- module(planner, [plan/3, plan_result/3]).

:- use_module(world).
:- use_module(state).
:- use_module(actions).
:- use_module(library(pairs)).

% Find the shortest plan for a requested product.
plan(State, Product, Plan) :-
    plan_result(State, Product, found(Plan)).

% Distinguish an invalid request from an unreachable goal.
plan_result(State, Product, Result) :-
    ( \+ valid_state(State) ->
        Outcome = invalid_state
    ; \+ (ground(Product), product(Product)) ->
        Outcome = invalid_product
    ; bfs([State-[]], [State], Product, Outcome)
    ),
    Result = Outcome.

% Breadth-first search: an empty queue means no reachable goal exists.
bfs([], _, _, no_path).
bfs([State-ReversedPlan|_], _, Product, found(Plan)) :-
    goal(State, Product),
    reverse(ReversedPlan, Plan), !.
bfs([State-ReversedPlan|Queue], Visited, Product, Result) :-
    % Expand only states that have not already been discovered.
    findall(Next-[Action|ReversedPlan],
        (transition(State, Action, Next), \+ memberchk(Next, Visited)),
        Children),
    pairs_keys(Children, NewStates),
    append(NewStates, Visited, NextVisited),
    append(Queue, Children, NextQueue),
    bfs(NextQueue, NextVisited, Product, Result).
