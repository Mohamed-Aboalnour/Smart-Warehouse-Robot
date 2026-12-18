:- begin_tests(warehouse).

:- use_module('../prolog/world').
:- use_module('../prolog/state').
:- use_module('../prolog/actions').
:- use_module('../prolog/planner').

test(initial_state, [nondet]) :-
    initial_state(State),
    valid_state(State).

test(bidirectional_route, [nondet]) :-
    connected(start, shelf_a),
    connected(shelf_a, start).

test(product_a_shortest_plan, [nondet]) :-
    initial_state(State),
    plan(State, product_a, Plan),
    assertion(Plan == [move(shelf_a), pick(product_a), move(shipping), drop(product_a)]),
    once(execute_plan(State, Plan, Final)),
    goal(Final, product_a).

test(product_b_indirect_route, [nondet]) :-
    initial_state(State),
    plan(State, product_b, Plan),
    length(Plan, 5),
    once(execute_plan(State, Plan, Final)),
    goal(Final, product_b).

test(product_c_from_another_start, [nondet]) :-
    initial_state(shelf_a, State),
    plan(State, product_c, Plan),
    once(execute_plan(State, Plan, Final)),
    goal(Final, product_c).

test(deliver_two_products, [nondet]) :-
    initial_state(State),
    plan(State, product_a, FirstPlan),
    once(execute_plan(State, FirstPlan, AfterFirst)),
    plan(AfterFirst, product_b, SecondPlan),
    once(execute_plan(AfterFirst, SecondPlan, Final)),
    goal(Final, product_a),
    goal(Final, product_b).

test(already_delivered) :-
    State = state(start, none, [product_a-shipping, product_b-shelf_b, product_c-shelf_c]),
    plan(State, product_a, Plan),
    assertion(Plan == []).

test(already_carrying) :-
    State = state(shelf_a, product_a, [product_a-carried, product_b-shelf_b, product_c-shelf_c]),
    plan(State, product_a, Plan),
    assertion(Plan == [move(shipping), drop(product_a)]).

test(carrying_another_product, [nondet]) :-
    State = state(shelf_a, product_a, [product_a-carried, product_b-shelf_b, product_c-shelf_c]),
    plan(State, product_b, Plan),
    once(execute_plan(State, Plan, Final)),
    goal(Final, product_a),
    goal(Final, product_b).

test(pick_at_wrong_location, [fail]) :-
    initial_state(State),
    pick(product_a, State, _).

test(pick_with_full_hands, [fail]) :-
    State = state(shelf_b, product_a, [product_a-carried, product_b-shelf_b, product_c-shelf_c]),
    pick(product_b, State, _).

test(drop_away_from_shipping, [fail]) :-
    State = state(shelf_a, product_a, [product_a-carried, product_b-shelf_b, product_c-shelf_c]),
    drop(product_a, State, _).

test(drop_without_product, [fail]) :-
    initial_state(shipping, State),
    drop(product_a, State, _).

test(move_without_route, [fail]) :-
    initial_state(State),
    move(shipping, State, _).

test(inconsistent_state) :-
    plan_result(state(start, product_a, [product_a-shelf_a, product_b-shelf_b, product_c-shelf_c]),
                product_a, invalid_state).

test(unknown_product) :-
    initial_state(State),
    plan_result(State, product_x, invalid_product).

test(reachable_goal_cannot_report_no_path, [fail]) :-
    initial_state(State),
    plan_result(State, product_a, no_path).

test(detour, [nondet, setup(reset_routes), cleanup(reset_routes)]) :-
    close_route(shelf_a, shipping),
    initial_state(State),
    plan(State, product_a, Plan),
    length(Plan, 7),
    once(execute_plan(State, Plan, Final)),
    goal(Final, product_a).

test(impossible_goal, [nondet, setup(reset_routes), cleanup(reset_routes)]) :-
    close_route(shelf_a, shipping),
    close_route(shelf_c, shipping),
    initial_state(State),
    plan_result(State, product_a, no_path).

:- end_tests(warehouse).
