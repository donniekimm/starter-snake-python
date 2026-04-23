# Battlesnake API (apiversion "1")

## Endpoints
- GET  /       -> {"apiversion":"1", "author", "color", "head", "tail", "version"}
- POST /start  -> same body as /move (turn=0); your response is ignored
- POST /move   -> return {"move": "up"|"down"|"left"|"right", "shout"?: str}
- POST /end    -> your response is ignored

## Coordinate system
(0,0) is BOTTOM-LEFT. Integer grid. x in [0, width-1], y in [0, height-1].
"up" = y+1, "down" = y-1, "left" = x-1, "right" = x+1.
Standard board is 11x11.

## Request body (same shape for /start, /move, /end)
{
  "game": {
    "id": str,
    "ruleset": {
      "name": "standard"|"solo"|"royale"|"squad"|"constrictor"|"wrapped"|"wrapped-constrictor",
      "version": str,
      "settings": {
        "foodSpawnChance": int,
        "minimumFood": int,
        "hazardDamagePerTurn": int,       <- base -1/turn; stacks with hazard squares
        "royale": {"shrinkEveryNTurns": int},
        "squad": {
          "allowBodyCollisions": bool,
          "sharedElimination": bool,
          "sharedHealth": bool,
          "sharedLength": bool
        }
      }
    },
    "map": str,
    "source": str,
    "timeout": int    <- READ this; do not hard-code 500
  },
  "turn": int,        <- 0 on /start
  "board": {
    "height": int,
    "width": int,
    "food":    [{"x": int, "y": int}, ...],
    "hazards": [{"x": int, "y": int}, ...],  <- may repeat (stacked hazards)
    "snakes":  [Battlesnake, ...]            <- living snakes only, includes you
  },
  "you": Battlesnake  <- same as your entry in board.snakes
}

## Battlesnake object
{
  "id": str,
  "name": str,
  "health": int,                  <- 0 to 100; 0 = dead
  "body": [{"x","y"}, ...],       <- ordered head to tail; body[0] == head
                                  <- IMPORTANT: tail cell appears TWICE after eating
  "head": {"x","y"},              <- same as body[0]
  "length": int,                  <- same as len(body)
  "latency": str,                 <- last turn response time in ms; "0" if timed out
  "shout": str,
  "squad": str,                   <- empty unless squad mode
  "customizations": {"color": str, "head": str, "tail": str}
}

## Turn resolution (SIMULTANEOUS -- this is the most important rule)
All living snakes move at the same time. Engine resolves in this order:
  1. Each snake: add new head, remove tail, health -= 1
  2. If on food: health = 100, tail re-added (snake grows), food removed
  3. Spawn new food based on foodSpawnChance / minimumFood settings
  4. Eliminate snakes: health <= 0, out of bounds, self-collision,
     body collision with another snake, or lost head-to-head (shorter dies;
     equal length = both die)
  5. Remove eliminated snakes

Invalid or late response -> engine repeats previous move (default "up" on turn 0)

## Mode differences
- wrapped / wrapped-constrictor: moves wrap at board edges; no wall deaths
- royale: hazard ring expands inward every shrinkEveryNTurns; hazard damage = 1 + hazardDamagePerTurn
- constrictor: no food ever; health irrelevant; all snakes grow every turn
- squad: you.squad is set; same-squad snakes are allies

## Latency
- game.timeout (usually 500 ms) is wall-clock time INCLUDING network round trip
- Typical network overhead: 50-100 ms. Target compute budget = 400 ms
- Use you.latency from the previous turn as a live signal for budget adjustment