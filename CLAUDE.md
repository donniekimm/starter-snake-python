# Battlesnake AI (Python)

Python Battlesnake server. Receives game-state JSON on POST /move and
returns {"move": "up|down|left|right"} within 500 ms.

## Current state
Refactored: main.py is bootstrap only. Routes in src/server/, board logic in src/engine/, strategies in src/strategies/.
Files/dirs marked [TODO] below don't exist yet -- Claude should create them when needed.

## Stack
- Python 3.11, Flask (starter). Add FastAPI, pytest, ruff, mypy when needed.
- Do not add numpy or other heavy deps unless a strategy actually requires it.

## How to run
- `python main.py` -- starts dev server on port 8000
- `pytest` -- run tests (once tests/ exists)
- `battlesnake play -W 11 -H 11 --name me --url http://localhost:8000 -g solo` -- local game

## Target structure (build toward this -- create dirs/files as needed)
- `main.py` -- [EXISTS] bootstrap only (from src.server import app; app.run(...))
- `src/server/` -- [EXISTS] HTTP routes only (/, /start, /move, /end). No game logic here.
- `src/engine/` -- [EXISTS] board utility functions (get_safe_moves). Add GameState dataclass, apply_move() here.
- `src/strategies/` -- [EXISTS] one .py file per strategy, each subclasses Strategy ABC.
- `src/strategies/base.py` -- [EXISTS] Strategy abstract base class. Frozen once written.
- `src/strategies/random.py` -- [EXISTS] RandomStrategy (food-seeking + safe random fallback).
- `tests/` -- [TODO] pytest tests
- `tests/fixtures/states.jsonl` -- real game states saved during play for regression tests
- `scripts/bench.py` -- latency benchmark script; p95 must stay under 400 ms
- `docs/game_state.md` -- Battlesnake API schema (paste from Step 3 of this guide)
- `docs/algorithms/` -- one .md per algorithm added (minimax.md, area_control.md, etc.)

## Conventions (apply these as each piece is built)
- Board coordinates are (x, y) tuples. (0,0) is BOTTOM-LEFT. up = y+1, down = y-1.
- Once GameState exists: use @dataclass(frozen=True, slots=True). Immutable everywhere.
- Strategy methods receive `state: GameState, deadline: float` (time.monotonic() seconds).
- Type hints on every public function. No bare dicts passed between modules.
- Use logging.getLogger(__name__). No print() statements in src/.

## Performance (HARD CONSTRAINT -- enforce from day one)
- /move must respond in under 500 ms total. Target 400 ms compute, 100 ms for network.
- Every search algorithm must use iterative deepening with a time.monotonic() deadline.
- Only commit best_move after a COMPLETE depth iteration finishes -- never a partial one.
- NEVER copy.deepcopy(state). Use engine.apply_move() to get a new GameState.
- Use collections.deque for BFS queues. Never list.pop(0). Use heapq for A*.
- Always compute a safe fallback move before search starts. Return it on any exception.

## Editing rules (always apply these)
- A new strategy = one new file in src/strategies/ + one test file + one registry line. Nothing else.
- Never modify base.py, engine/*.py, or server/*.py without asking first.
- Prefer editing existing files over creating new ones. Surgical changes only.
- Do not add docstrings or type annotations to code you are not changing.
- Do not commit unless I explicitly ask.