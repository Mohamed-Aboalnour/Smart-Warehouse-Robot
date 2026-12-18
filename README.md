# Smart Warehouse Robot

A Logic Programming project that simulates a warehouse robot using automated state-space planning in **SWI-Prolog** and a **PySide6** desktop interface.

[![Tests](https://github.com/Mohamed-Aboalnour/Smart-Warehouse-Robot/actions/workflows/tests.yml/badge.svg)](https://github.com/Mohamed-Aboalnour/Smart-Warehouse-Robot/actions/workflows/tests.yml)

![Warehouse simulator displaying a four-action plan for Product A](docs/warehouse-preview.png)

## Features

- Automatic shortest-action planning with breadth-first search (BFS).
- Three products, five warehouse locations, and bidirectional routes.
- **Sequential delivery** using the robot's state after the previous task.
- Logically validated movement, pickup, and delivery actions.
- Route closures, automatic replanning, and unreachable-goal detection.
- Interactive simulation with step-by-step execution, playback speed, live state, and zoom.

## Getting started

### Requirements

- [SWI-Prolog](https://www.swi-prolog.org/download/stable)
- [Python 3.12 or 3.13 (64-bit)](https://www.python.org/downloads/)

### Windows

Clone the repository or download it as a ZIP.

```powershell
git clone https://github.com/Mohamed-Aboalnour/Smart-Warehouse-Robot.git
cd Smart-Warehouse-Robot
```

Run **`Setup_Warehouse.cmd`** once to create the Python environment and install PySide6.

Then use either launcher:

| Launcher | Purpose |
| --- | --- |
| `Start_Warehouse.cmd` | Open the interactive warehouse simulator |
| `Start_Prolog.cmd` | Open SWI-Prolog with the planning program loaded |

The environment can also be created manually from PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m gui.app
```

With Python and `swipl` on PATH, Linux and macOS users can create a virtual environment with `python3 -m venv .venv`, activate it, install `requirements.txt`, and run `python -m gui.app`.

## Architecture

```text
Smart-Warehouse-Robot/
├── prolog/
│   ├── world.pl          # Warehouse facts and routes
│   ├── state.pl          # Initial state, validation and goal
│   ├── actions.pl        # Preconditions and state transitions
│   ├── planner.pl        # Breadth-first state-space search
│   ├── main.pl           # Interactive queries and examples
│   └── bridge.pl         # JSON interface for Prolog
├── gui/
│   ├── app.py            # PySide6 interface and playback
│   ├── warehouse_view.py # Warehouse map and animation
│   └── prolog_client.py  # SWI-Prolog subprocess client
├── tests/               # Prolog and GUI integration tests
├── docs/                # Arabic explanation and interface preview
├── requirements.txt
├── Setup_Warehouse.cmd
├── Start_Prolog.cmd
└── Start_Warehouse.cmd
```

The Prolog planner generates the action sequence and its verified state transitions. Python displays the returned states and controls playback.

## Prolog example

Open `Start_Prolog.cmd`, or run `swipl -s prolog/main.pl` from the repository root.

```prolog
?- deliver(product_a, Plan).
Plan = [move(shelf_a), pick(product_a), move(shipping), drop(product_a)].
```

Try the three included delivery queries:

```prolog
?- deliver(product_a, Plan).
?- deliver(product_b, Plan).
?- deliver(product_c, Plan).
```

Sequential delivery uses the final state of the first task to plan the next one:

```prolog
?- initial_state(S0),
   plan(S0, product_a, P1),
   execute_plan(S0, P1, S1),
   plan(S1, product_b, P2),
   execute_plan(S1, P2, S2),
   goal(S2, product_a),
   goal(S2, product_b).
```

## Simulation walkthrough

1. Choose a target product and click **Compute plan**.
2. Click **Next step** to execute one action, or **Play** to run the entire plan.
3. Choose another product to continue from the current state.
4. Toggle a route closure to observe replanning. Closing both routes to Shipping demonstrates an unreachable goal.
5. Choose a starting location and click **Reset** to start a new scenario.

## Tests

Run the Prolog tests from the repository root:

```shell
swipl -q -s tests/test_warehouse.pl -g run_tests -t halt
```

Run the GUI integration tests in the configured Python environment:

```shell
python -m unittest discover -s tests -p test_gui.py -v
```

The test suite covers 19 Prolog cases and 3 GUI integration cases, including sequential deliveries, action preconditions, detours, unreachable goals, and resetting the warehouse.

## Arabic study guide

[شرح المشروع والـ Predicates باللغة العربية](docs/PROLOG_GUIDE_AR.md)

يشمل شرح تمثيل الحالة والأفعال والـ BFS والاستعلامات الخاصة بالمناقشة الجامعية، بالإضافة إلى طريقة تشغيل المشروع خطوة بخطوة.

---

Academic project for the Logic Programming course.
