import time

import pytest

from src.strategies.mcts import MCTSStrategy, _eval, _flood_fill


def _make_state(my_body, opp_body=None, food=None):
    my_id = "me"
    snake = {
        "id": my_id,
        "health": 100,
        "body": [{"x": x, "y": y} for x, y in my_body],
        "head": {"x": my_body[0][0], "y": my_body[0][1]},
        "length": len(my_body),
        "latency": "0",
        "shout": "",
        "squad": "",
        "customizations": {"color": "#888888", "head": "default", "tail": "default"},
    }
    snakes = [snake]
    if opp_body:
        opp = {
            "id": "opp",
            "health": 100,
            "body": [{"x": x, "y": y} for x, y in opp_body],
            "head": {"x": opp_body[0][0], "y": opp_body[0][1]},
            "length": len(opp_body),
            "latency": "0",
            "shout": "",
            "squad": "",
            "customizations": {"color": "#ff0000", "head": "default", "tail": "default"},
        }
        snakes.append(opp)
    return {
        "game": {
            "id": "test",
            "timeout": 500,
            "ruleset": {
                "name": "standard",
                "version": "v1",
                "settings": {
                    "foodSpawnChance": 15,
                    "minimumFood": 1,
                    "hazardDamagePerTurn": 0,
                    "royale": {"shrinkEveryNTurns": 0},
                    "squad": {
                        "allowBodyCollisions": False,
                        "sharedElimination": False,
                        "sharedHealth": False,
                        "sharedLength": False,
                    },
                },
            },
            "map": "standard",
            "source": "",
        },
        "turn": 1,
        "board": {
            "height": 11,
            "width": 11,
            "food": [{"x": x, "y": y} for x, y in (food or [(0, 0)])],
            "hazards": [],
            "snakes": snakes,
        },
        "you": snake,
    }


def test_returns_valid_direction():
    state = _make_state([(5, 5), (5, 4), (5, 3)])
    result = MCTSStrategy().choose_move(state, time.monotonic() + 0.1)
    assert result in {"up", "down", "left", "right"}


def test_avoids_wall():
    # Head at (0,5), neck at (0,4) — left is a wall, down is neck
    state = _make_state([(0, 5), (0, 4), (0, 3)])
    result = MCTSStrategy().choose_move(state, time.monotonic() + 0.1)
    assert result in {"up", "right"}


def test_avoids_neck():
    # Head at (5,5), neck at (5,4) — down reverses into neck
    state = _make_state([(5, 5), (5, 4), (5, 3)])
    result = MCTSStrategy().choose_move(state, time.monotonic() + 0.1)
    assert result != "down"


def test_only_safe_move_chosen():
    # Body wraps three sides — only "down" is open
    # Head=(1,5), body blocks right/up/left:
    #   right=(2,5)=body[7], up=(1,6)=body[9], left=(0,5)=neck
    body = [
        (1, 5), (0, 5), (0, 4), (0, 3), (1, 3),
        (2, 3), (2, 4), (2, 5), (2, 6), (1, 6), (0, 6),
    ]
    state = _make_state(body)
    result = MCTSStrategy().choose_move(state, time.monotonic() + 0.1)
    assert result == "down"


def test_prefers_non_suicidal_head_on():
    # Opponent directly above at same length — going "up" causes mutual death
    state = _make_state(
        my_body=[(5, 5), (5, 4), (5, 3)],
        opp_body=[(5, 7), (5, 8), (5, 9)],
    )
    result = MCTSStrategy().choose_move(state, time.monotonic() + 0.3)
    assert result != "up"


def test_fallback_when_no_safe_moves():
    # Snake is fully enclosed — get_safe_moves returns [], expect "down"
    body = [
        (5, 5), (5, 6), (4, 6), (4, 5), (4, 4),
        (5, 4), (6, 4), (6, 5), (6, 6),
    ]
    state = _make_state(body)
    result = MCTSStrategy().choose_move(state, time.monotonic() + 0.1)
    assert result == "down"


def test_deadline_respected():
    state = _make_state([(5, 5), (5, 4), (5, 3)], opp_body=[(2, 2), (2, 1), (2, 0)])
    budget_ms = 150
    deadline = time.monotonic() + budget_ms / 1000
    t0 = time.monotonic()
    MCTSStrategy().choose_move(state, deadline)
    elapsed_ms = (time.monotonic() - t0) * 1000
    assert elapsed_ms <= budget_ms + 50, f"took {elapsed_ms:.1f}ms, limit was {budget_ms + 50}ms"


# --- flood fill unit tests ---

def _make_istate(body, health=80, opp_body=None, food=None):
    snakes = [{"id": "me", "health": health, "body": list(body)}]
    if opp_body:
        snakes.append({"id": "opp", "health": 80, "body": list(opp_body)})
    return {
        "w": 11, "h": 11,
        "food": frozenset(food or []),
        "snakes": snakes,
        "my_id": "me",
    }


def test_flood_fill_open_board():
    # Snake in open center — BFS should reach the cap immediately
    istate = _make_istate(body=[(5, 5), (5, 4), (5, 3)])
    cap = 2 * 3 + 0  # 6, no food
    assert _flood_fill(istate, "me") == cap


def test_flood_fill_enclosed():
    # All four neighbors are body cells (health=100 so tail is also a wall)
    body = [(5, 5), (5, 6), (4, 6), (4, 5), (4, 4), (5, 4), (6, 4), (6, 5), (6, 6)]
    istate = _make_istate(body=body, health=100)
    assert _flood_fill(istate, "me") == 1  # only the head cell itself


def test_eval_penalizes_trap():
    # Open state: snake in center vs distant opponent
    open_istate = _make_istate(
        body=[(5, 5), (5, 4), (5, 3)],
        opp_body=[(9, 9), (9, 8), (9, 7)],
    )
    # Enclosed state: same opponent, but our snake is boxed in (health=100 seals the tail)
    enclosed_body = [(5, 5), (5, 6), (4, 6), (4, 5), (4, 4), (5, 4), (6, 4), (6, 5), (6, 6)]
    enclosed_istate = _make_istate(
        body=enclosed_body,
        health=100,
        opp_body=[(9, 9), (9, 8), (9, 7)],
    )
    assert _eval(open_istate, "me") > _eval(enclosed_istate, "me")
