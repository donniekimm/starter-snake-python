# MCTS with Decoupled UCT for Battlesnake

## Problem
Battlesnake is a simultaneous-move multi-agent game. Plain UCT is unsound here because
it holds the opponent's move fixed when computing the best response — the "strategy
fusion" bias. DUCT (Decoupled UCT) corrects this by giving each snake independent
UCB1 statistics per node.

## DUCT Overview
Each node stores per-snake UCB1 stats. A joint action is formed by each snake
independently selecting its UCB1-argmax. Opponent moves are chosen adversarially
(minimising our win rate).

## UCB1 Formula
    score(move) = rate + C * sqrt(log(parent_visits) / move_visits)
    Our snake  : rate = wins / visits
    Opponents  : rate = (visits - wins) / visits   (adversarial)
    Unvisited  : score = +inf  (forced exploration)
    C = 1.41 (sqrt(2))

## Node Structure
    visits  : int
    stats   : {snake_id: {move: [wins, visits]}}
    children: {joint_action_key: MCTSNode}
    istate  : internal state dict

## Internal State (converted once at choose_move entry)
    w, h  : int
    food  : frozenset of (x, y)
    snakes: list of {id, health, body: list of (x,y)}
    my_id : str

## Turn Simulation (_step) — no deepcopy
Simultaneous per game_state.md:
1. Move all snakes (add new head; grow if head lands on food, else remove tail)
2. Decrement health; restore to 100 on eating
3. Eliminate: out-of-bounds, health ≤ 0, self-collision, body collision,
   head-to-head (shorter or equal length loses; equal = both die)
4. Remove eaten food
Food spawn is skipped (conservative approximation).

Tail note: non-eating snake's tail is gone next turn; it is excluded from the
occupied set when generating safe moves during rollout.

## Rollout Policy (light playout)
- Depth limit: 40 turns
- Each snake picks a random safe move (instant-death filter only)
- No safe move → random direction (snake eliminated by _step)
- Terminal early: we die → 0.0; sole survivor → 1.0
- Truncated → _eval()

## Evaluation Function (_eval)
Multi-source Voronoi BFS from all snake heads simultaneously.
Returns our_cells / total_claimed_cells ∈ [0, 1].
Occupied walls = body[1:] for all snakes; heads are the BFS seeds.
Uses collections.deque per project convention.

## Performance
Target: 1 000 – 3 000 iterations per 400 ms compute budget in pure Python.
- collections.deque for BFS; no list.pop(0)
- No copy.deepcopy; new state dicts via comprehension in _step
- __slots__ on MCTSNode to reduce per-object overhead
