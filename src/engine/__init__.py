import typing


def get_safe_moves(game_state: typing.Dict) -> list[str]:
    is_move_safe = {"up": True, "down": True, "left": True, "right": True}

    my_head = game_state["you"]["body"][0]
    my_neck = game_state["you"]["body"][1]

    if my_neck["x"] < my_head["x"]:
        is_move_safe["left"] = False
    elif my_neck["x"] > my_head["x"]:
        is_move_safe["right"] = False
    elif my_neck["y"] < my_head["y"]:
        is_move_safe["down"] = False
    elif my_neck["y"] > my_head["y"]:
        is_move_safe["up"] = False

    board_width = game_state["board"]["width"]
    board_height = game_state["board"]["height"]

    if my_head["x"] == 0:
        is_move_safe["left"] = False
    if my_head["x"] == board_width - 1:
        is_move_safe["right"] = False
    if my_head["y"] == 0:
        is_move_safe["down"] = False
    if my_head["y"] == board_height - 1:
        is_move_safe["up"] = False

    my_body = game_state["you"]["body"]
    body_set = {(s["x"], s["y"]) for s in my_body}

    if (my_head["x"] - 1, my_head["y"]) in body_set:
        is_move_safe["left"] = False
    if (my_head["x"] + 1, my_head["y"]) in body_set:
        is_move_safe["right"] = False
    if (my_head["x"], my_head["y"] - 1) in body_set:
        is_move_safe["down"] = False
    if (my_head["x"], my_head["y"] + 1) in body_set:
        is_move_safe["up"] = False

    opponents = game_state["board"]["snakes"]
    opponent_bodies = {
        (s["x"], s["y"])
        for snake in opponents
        for s in snake["body"]
        if snake["id"] != game_state["you"]["id"]
    }

    if (my_head["x"] - 1, my_head["y"]) in opponent_bodies:
        is_move_safe["left"] = False
    if (my_head["x"] + 1, my_head["y"]) in opponent_bodies:
        is_move_safe["right"] = False
    if (my_head["x"], my_head["y"] - 1) in opponent_bodies:
        is_move_safe["down"] = False
    if (my_head["x"], my_head["y"] + 1) in opponent_bodies:
        is_move_safe["up"] = False

    return [m for m, safe in is_move_safe.items() if safe]
