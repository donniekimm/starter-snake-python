import time

from flask import Flask, request

from src.strategies.mcts import MCTSStrategy

app = Flask("Battlesnake")
_strategy = MCTSStrategy()


@app.get("/")
def on_info():
    print("INFO")
    return {
        "apiversion": "1",
        "author": "",
        "color": "#888888",
        "head": "default",
        "tail": "default",
    }


@app.post("/start")
def on_start():
    print("GAME START")
    return "ok"


@app.post("/move")
def on_move():
    game_state = request.get_json()
    deadline = time.monotonic() + 0.4
    return {"move": _strategy.choose_move(game_state, deadline)}


@app.post("/end")
def on_end():
    print("GAME OVER\n")
    return "ok"


@app.after_request
def identify_server(response):
    response.headers.set("server", "battlesnake/github/starter-snake-python")
    return response
