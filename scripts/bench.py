import argparse
import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))


def _make_state(my_x, my_y, opp_x, opp_y):
    my_id = "me"
    my_body = [{"x": my_x, "y": my_y}, {"x": my_x, "y": my_y - 1}, {"x": my_x, "y": my_y - 2}]
    opp_body = [{"x": opp_x, "y": opp_y}, {"x": opp_x, "y": opp_y - 1}, {"x": opp_x, "y": opp_y - 2}]
    snake = {
        "id": my_id, "health": 100, "body": my_body, "head": my_body[0],
        "length": 3, "latency": "0", "shout": "", "squad": "",
        "customizations": {"color": "#888888", "head": "default", "tail": "default"},
    }
    opp = {
        "id": "opp", "health": 100, "body": opp_body, "head": opp_body[0],
        "length": 3, "latency": "0", "shout": "", "squad": "",
        "customizations": {"color": "#ff0000", "head": "default", "tail": "default"},
    }
    return {
        "game": {
            "id": "bench", "timeout": 500,
            "ruleset": {
                "name": "standard", "version": "v1",
                "settings": {
                    "foodSpawnChance": 15, "minimumFood": 1, "hazardDamagePerTurn": 0,
                    "royale": {"shrinkEveryNTurns": 0},
                    "squad": {"allowBodyCollisions": False, "sharedElimination": False,
                              "sharedHealth": False, "sharedLength": False},
                },
            },
            "map": "standard", "source": "",
        },
        "turn": random.randint(1, 100),
        "board": {
            "height": 11, "width": 11,
            "food": [{"x": random.randint(0, 10), "y": random.randint(0, 10)}],
            "hazards": [],
            "snakes": [snake, opp],
        },
        "you": snake,
    }


def main():
    parser = argparse.ArgumentParser(description="Latency benchmark for Battlesnake strategies")
    parser.add_argument("--strategy", default="mcts")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--budget", type=float, default=0.4, help="compute budget in seconds")
    args = parser.parse_args()

    name = args.strategy.lower()
    if name == "mcts":
        from src.strategies.mcts import MCTSStrategy
        strategy = MCTSStrategy()
    else:
        print(f"Unknown strategy: {args.strategy}", file=sys.stderr)
        sys.exit(1)

    latencies = []
    for _ in range(args.n):
        my_x, my_y = random.randint(2, 4), random.randint(3, 8)
        opp_x, opp_y = random.randint(6, 9), random.randint(3, 8)
        state = _make_state(my_x, my_y, opp_x, opp_y)
        deadline = time.monotonic() + args.budget
        t0 = time.monotonic()
        strategy.choose_move(state, deadline)
        latencies.append((time.monotonic() - t0) * 1000)

    latencies.sort()
    p50 = latencies[len(latencies) // 2]
    p95 = latencies[int(len(latencies) * 0.95)]
    print(f"strategy={args.strategy}  n={args.n}  p50={p50:.1f}ms  p95={p95:.1f}ms")

    if p95 >= 400:
        print(f"FAIL: p95 {p95:.1f}ms >= 400ms budget", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
