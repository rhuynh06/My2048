"""Shared defaults for search agents, CLI evaluation and notebook runs."""

import math

EXPECTIMAX_DEPTH = 1
MCTS_ITERATIONS = 12
MCTS_ROLLOUT_DEPTH = 5
MCTS_EXPLORATION = math.sqrt(2.0)

# Search model of the environment's 90/10 tile distribution.
SPAWN_TWO_PROBABILITY = 0.9

HEURISTIC_WEIGHTS = {
    "empty_count": 270.0,
    "max_tile": 5.0,
    "smoothness": 0.1,
    "monotonicity": 47.0,
}
