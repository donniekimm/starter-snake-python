import random
import typing

from src.engine import get_safe_moves
from src.strategies.base import Strategy


class RandomStrategy(Strategy):
    def choose_move(self, state: typing.Dict, deadline: float) -> str:
        safe_moves = get_safe_moves(state)

        if not safe_moves:
            print(f"MOVE {state['turn']}: No safe moves detected! Moving down")
            return "down"

        my_head = state["you"]["body"][0]
        food = state["board"]["food"]

        if food:
            nearest_food = min(
                food,
                key=lambda f: abs(f["x"] - my_head["x"]) + abs(f["y"] - my_head["y"]),
            )
            dx = nearest_food["x"] - my_head["x"]
            dy = nearest_food["y"] - my_head["y"]

            preferred = []
            if dx < 0 and "left" in safe_moves:
                preferred.append("left")
            elif dx > 0 and "right" in safe_moves:
                preferred.append("right")
            if dy < 0 and "down" in safe_moves:
                preferred.append("down")
            elif dy > 0 and "up" in safe_moves:
                preferred.append("up")

            next_move = random.choice(preferred) if preferred else random.choice(safe_moves)
        else:
            next_move = random.choice(safe_moves)

        print(f"MOVE {state['turn']}: {next_move}")
        return next_move
