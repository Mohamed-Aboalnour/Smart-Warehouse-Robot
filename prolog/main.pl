:- use_module(world).
:- use_module(state).
:- use_module(actions).
:- use_module(planner).

% Convenient query for the default initial warehouse state.
deliver(Product, Plan) :-
    initial_state(State),
    plan(State, Product, Plan).

% Print the complete plan in execution order.
show_plan(State, Product) :-
    plan_result(State, Product, Result),
    ( Result = found(Plan) ->
        format('Delivery: ~w~n', [Product]),
        print_steps(Plan, 1),
        execute_plan(State, Plan, Final),
        format('Final state: ~w~n~n', [Final])
    ; format('Result: ~w~n~n', [Result])
    ).

print_steps([], _).
print_steps([Action|Rest], Number) :-
    format('~d. ~w~n', [Number, Action]),
    Next is Number + 1,
    print_steps(Rest, Next).

demo :-
    initial_state(State),
    show_plan(State, product_a),
    show_plan(State, product_b),
    show_plan(State, product_c).
