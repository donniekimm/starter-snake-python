import math
import random
import time
import typing
from collections import deque

from src.engine import get_safe_moves
from src.strategies.base import Strategy

_DIRS: dict[str, tuple[int, int]] = {
    "up": (0, 1),
    "down": (0, -1),
    "left": (-1, 0),
    "right": (1, 0),
}
_C = 1.41
_PLAYOUT_DEPTH = 40


def _to_internal(state: typing.Dict) -> dict:
    return {
        "w": state["board"]["width"],
        "h": state["board"]["height"],
        "food": frozenset((f["x"], f["y"]) for f in state["board"]["food"]),
        "snakes": [
            {
                "id": s["id"],
                "health": s["health"],
                "body": [(seg["x"], seg["y"]) for seg in s["body"]],
            }
            for s in state["board"]["snakes"]
        ],
        "my_id": state["you"]["id"],
    }


def _safe_moves(head: tuple, occupied: set, w: int, h: int) -> list[str]:
    hx, hy = head
    return [
        m
        for m, (dx, dy) in _DIRS.items()
        if 0 <= hx + dx < w and 0 <= hy + dy < h and (hx + dx, hy + dy) not in occupied
    ]


def _step(istate: dict, joint: dict) -> dict:
    w, h, food = istate["w"], istate["h"], istate["food"]

    moved = []
    for snake in istate["snakes"]:
        dx, dy = _DIRS[joint.get(snake["id"], "up")]
        hx, hy = snake["body"][0]
        new_head = (hx + dx, hy + dy)
        if new_head in food:
            new_body = [new_head] + snake["body"]
            new_health = 100
            ate = True
        else:
            new_body = [new_head] + snake["body"][:-1]
            new_health = snake["health"] - 1
            ate = False
        moved.append({"id": snake["id"], "health": new_health, "body": new_body, "ate": ate})

    # body[1:] after the move = all occupied cells except the new head
    non_head: dict[str, set] = {s["id"]: set(s["body"][1:]) for s in moved}
    all_non_head: set = set().union(*non_head.values()) if non_head else set()

    surviving = []
    for snake in moved:
        head = snake["body"][0]
        hx, hy = head
        if not (0 <= hx < w and 0 <= hy < h):
            continue
        if snake["health"] <= 0:
            continue
        if head in non_head[snake["id"]]:
            continue
        other_nh = all_non_head - non_head[snake["id"]]
        if head in other_nh:
            continue
        if any(
            o["id"] != snake["id"]
            and o["body"][0] == head
            and len(snake["body"]) <= len(o["body"])
            for o in moved
        ):
            continue
        surviving.append(snake)

    eaten = {s["body"][0] for s in surviving if s["ate"]}
    return {
        "w": w,
        "h": h,
        "food": frozenset(f for f in food if f not in eaten),
        "snakes": [{"id": s["id"], "health": s["health"], "body": s["body"]} for s in surviving],
        "my_id": istate["my_id"],
    }


def _flood_fill(istate: dict, my_id: str) -> int:
    my_snake = next((s for s in istate["snakes"] if s["id"] == my_id), None)
    if my_snake is None:
        return 0

    w, h = istate["w"], istate["h"]
    cap = 2 * len(my_snake["body"]) + len(istate["food"])

    walls: set = set()
    for s in istate["snakes"]:
        if s["health"] == 100:
            walls.update(s["body"])      # just ate: tail won't vacate
        else:
            walls.update(s["body"][:-1]) # tail vacates next turn

    head = my_snake["body"][0]
    visited: set = {head}
    q: deque = deque([head])
    count = 1

    while q:
        if count >= cap:
            break
        x, y = q.popleft()
        for dx, dy in _DIRS.values():
            nx, ny = x + dx, y + dy
            npos = (nx, ny)
            if (
                0 <= nx < w
                and 0 <= ny < h
                and npos not in walls
                and npos not in visited
            ):
                visited.add(npos)
                q.append(npos)
                count += 1
                if count >= cap:
                    break

    return count


def _eval(istate: dict, my_id: str) -> float:
    snakes = istate["snakes"]
    if not any(s["id"] == my_id for s in snakes):
        return 0.0
    if all(s["id"] == my_id for s in snakes):
        return 1.0

    w, h = istate["w"], istate["h"]
    walls: set = set()
    for s in snakes:
        walls.update(s["body"][1:])

    # Round-by-round frontier: cell -> (owner_id or None, owner_length)
    # None = CONTESTED (equal-length tie); contested cells don't expand.
    frontier: dict = {}
    for s in snakes:
        head, slen = s["body"][0], len(s["body"])
        if head in frontier:
            ex_sid, ex_slen = frontier[head]
            if ex_sid is None or slen == ex_slen:
                frontier[head] = (None, 0)
            elif slen > ex_slen:
                frontier[head] = (s["id"], slen)
        else:
            frontier[head] = (s["id"], slen)

    visited: dict = {}

    while frontier:
        for cell, (sid, _) in frontier.items():
            visited[cell] = sid

        next_frontier: dict = {}
        for cell, (sid, slen) in frontier.items():
            if sid is None:
                continue
            x, y = cell
            for dx, dy in _DIRS.values():
                nx, ny = x + dx, y + dy
                npos = (nx, ny)
                if not (0 <= nx < w and 0 <= ny < h) or npos in walls or npos in visited:
                    continue
                if npos in next_frontier:
                    ex_sid, ex_slen = next_frontier[npos]
                    if ex_sid is None or ex_sid == sid:
                        pass
                    elif slen > ex_slen:
                        next_frontier[npos] = (sid, slen)
                    elif slen < ex_slen:
                        pass
                    else:
                        next_frontier[npos] = (None, 0)
                else:
                    next_frontier[npos] = (sid, slen)
        frontier = next_frontier

    areas: dict = {}
    for sid in visited.values():
        if sid is not None:
            areas[sid] = areas.get(sid, 0) + 1
    total = sum(areas.values()) or 1
    voronoi = areas.get(my_id, 0) / total

    my_snake = next(s for s in snakes if s["id"] == my_id)
    cap = max(2 * len(my_snake["body"]) + len(istate["food"]), 1)
    ff_score = min(_flood_fill(istate, my_id), cap) / cap

    return 0.5 * voronoi + 0.5 * ff_score


def _rollout(istate: dict, my_id: str) -> float:
    for _ in range(_PLAYOUT_DEPTH):
        alive = {s["id"] for s in istate["snakes"]}
        if my_id not in alive:
            return 0.0
        if alive == {my_id}:
            return 1.0

        w, h = istate["w"], istate["h"]
        # Exclude tails: non-eating snake's tail vacates this turn
        occupied: set = set()
        for s in istate["snakes"]:
            occupied.update(s["body"][:-1])

        joint: dict = {}
        for snake in istate["snakes"]:
            safe = _safe_moves(snake["body"][0], occupied, w, h)
            joint[snake["id"]] = random.choice(safe) if safe else random.choice(list(_DIRS))

        istate = _step(istate, joint)

    return _eval(istate, my_id)


class MCTSNode:
    __slots__ = ("istate", "visits", "children", "stats")

    def __init__(self, istate: dict) -> None:
        self.istate = istate
        self.visits = 0
        self.children: dict = {}
        self.stats: dict = {
            s["id"]: {m: [0, 0] for m in _DIRS}
            for s in istate["snakes"]
        }

    def is_terminal(self) -> bool:
        alive = {s["id"] for s in self.istate["snakes"]}
        my_id = self.istate["my_id"]
        return my_id not in alive or alive == {my_id}

    def ucb_select(self, snake_id: str, my_id: str) -> str:
        is_me = snake_id == my_id
        log_n = math.log(max(self.visits, 1))
        best_move, best_score = "up", -math.inf
        for move, (wins, visits) in self.stats.get(snake_id, {}).items():
            if visits == 0:
                return move
            rate = wins / visits if is_me else (visits - wins) / visits
            score = rate + _C * math.sqrt(log_n / visits)
            if score > best_score:
                best_score, best_move = score, move
        return best_move


class MCTSStrategy(Strategy):
    def choose_move(self, state: typing.Dict, deadline: float) -> str:
        safe = get_safe_moves(state)
        fallback = safe[0] if safe else "down"
        if not safe:
            return fallback

        try:
            istate = _to_internal(state)
            my_id = istate["my_id"]
            root = MCTSNode(istate)

            while time.monotonic() + 0.005 < deadline:
                self._iterate(root, my_id)

            my_stats = root.stats.get(my_id, {})
            safe_set = set(safe)
            best = max(
                (m for m in safe_set if my_stats.get(m, [0, 0])[1] > 0),
                key=lambda m: my_stats[m][1],
                default=fallback,
            )
            return best
        except Exception:
            return fallback

    def _iterate(self, root: "MCTSNode", my_id: str) -> None:
        path: list = [root]
        joints: list = []
        node = root

        while not node.is_terminal():
            joint = {s["id"]: node.ucb_select(s["id"], my_id) for s in node.istate["snakes"]}
            key = tuple(sorted(joint.items()))

            if key not in node.children:
                child = MCTSNode(_step(node.istate, joint))
                node.children[key] = child
                joints.append(joint)
                path.append(child)
                node = child
                break

            joints.append(joint)
            node = node.children[key]
            path.append(node)

        score = _rollout(node.istate, my_id)

        for i, n in enumerate(path):
            n.visits += 1
            if i < len(joints):
                for sid, move in joints[i].items():
                    if sid in n.stats:
                        n.stats[sid][move][0] += score
                        n.stats[sid][move][1] += 1
