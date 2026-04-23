# Battlesnake Python Starter Project

An official Battlesnake template written in Python. Get started at [play.battlesnake.com](https://play.battlesnake.com).

![Battlesnake Logo](https://media.battlesnake.com/social/StarterSnakeGitHubRepos_Python.png)

This project is a great starting point for anyone wanting to program their first Battlesnake in Python. It can be run locally or easily deployed to a cloud provider of your choosing. See the [Battlesnake API Docs](https://docs.battlesnake.com/api) for more detail. 

[![Run on Replit](https://repl.it/badge/github/BattlesnakeOfficial/starter-snake-python)](https://replit.com/@Battlesnake/starter-snake-python)

## Technologies Used

This project uses [Python 3](https://www.python.org/) and [Flask](https://flask.palletsprojects.com/). It also comes with an optional [Dockerfile](https://docs.docker.com/engine/reference/builder/) to help with deployment.

## Run Your Battlesnake

Install dependencies using pip

```sh
pip install -r requirements.txt
```

Start your Battlesnake

```sh
python main.py
```

You should see the following output once it is running

```sh
Running your Battlesnake at http://0.0.0.0:8000
 * Serving Flask app 'My Battlesnake'
 * Debug mode: off
```

Open [localhost:8000](http://localhost:8000) in your browser and you should see

```json
{"apiversion":"1","author":"","color":"#888888","head":"default","tail":"default"}
```

## Play a Game Locally

Install the [Battlesnake CLI](https://github.com/BattlesnakeOfficial/rules/tree/main/cli)
* You can [download compiled binaries here](https://github.com/BattlesnakeOfficial/rules/releases)
* or [install as a go package](https://github.com/BattlesnakeOfficial/rules/tree/main/cli#installation) (requires Go 1.18 or higher)

Command to run a local game

```sh
battlesnake play -W 11 -H 11 --name 'Python Starter Project' --url http://localhost:8000 -g solo --browser
```

## Next Steps

Continue with the [Battlesnake Quickstart Guide](https://docs.battlesnake.com/quickstart) to customize and improve your Battlesnake's behavior.

**Note:** To play games on [play.battlesnake.com](https://play.battlesnake.com) you'll need to deploy your Battlesnake to a live web server OR use a port forwarding tool like [ngrok](https://ngrok.com/) to access your server locally.


# For My Own Use: Step 7

Read CLAUDE.md first. Then read:
- @src/strategies/base.py     <- Strategy interface to subclass
- @src/strategies/random.py   <- existing strategy to model structure from
- @docs/game_state.md         <- Battlesnake API reference
- @docs/algorithms/MCTS.md    <- algorithm spec (create this file first if needed)

TASK: Create src/strategies/MCTS.py implementing MCTSStrategy.

Requirements:
- Subclass Strategy with the same constructor and choose_move(state, deadline) -> str.
- [paste relevant algorithm rules from Step 6 here]
- [paste the time budget block from Step 5 here]
- Register "MCTS" in src/strategies/__init__.py (one line only).

Off-limits (do not modify):
- src/strategies/base.py
- src/strategies/random.py
- src/engine/*.py
- src/server/*.py
Do not add new dependencies. Do not deepcopy GameState. Do not create extra helper files.
Do not add docstrings or type hints to code you are not changing.

Verification (run these and report results before finishing):
1. Write tests/strategies/test_MCTS.py with:
   - 5+ tests checking move ordering logic (not exact eval values)
   - One deadline test: choose_move() must return within deadline_ms + 50 ms
2. pytest tests/strategies/test_MCTS.py -v
3. python scripts/bench.py --strategy MCTS --n 100
   Report p50 and p95. p95 must be under 400 ms.
   If over budget, profile and optimize before finishing.

Before writing any code, outline your plan and wait for my approval.


# Step 5 Performance Constraint Block

## Time budget (HARD -- enforce this in every search function)

Total: 500 ms wall clock including network. Compute target: 400 ms.

Required pattern for every search:
  1. Top of choose_move():
       deadline = time.monotonic() + (budget_ms / 1000.0)
       best_move = safe_fallback(state)   <- flood-fill best neighbor
  2. Iterative deepening loop:
       try:
           for depth in range(1, MAX_DEPTH + 1):
               value, move = search(state, depth, -INF, INF, True, deadline)
               best_move = move   <- only update after COMPLETE depth
       except TimeoutError:
           pass
       return best_move
  3. First line inside every search/rollout function:
       if time.monotonic() > deadline: raise TimeoutError
  4. Use time.monotonic() only -- never time.time()
  5. Never return None. Never let exceptions escape choose_move(). Always return fallback.

Allocation rules (big performance impact in Python):
- NEVER copy.deepcopy(state) -- use engine.apply_move() -> new frozen GameState
- BFS: collections.deque only, never list.pop(0)
- A*: heapq with (f, counter, node) tuples -- counter prevents TypeError on equal f
- Transposition table: dict keyed by a 64-bit Zobrist int, not nested tuples
- Bind hot-loop methods to locals: q_pop = q.popleft; seen_add = seen.add
- Precompute NEIGHBORS[(x,y)] once at startup for the board size