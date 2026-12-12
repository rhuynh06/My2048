"""One-ply greedy agent using the shared board heuristic."""

from __future__ import annotations

import random
from collections.abc import Sequence

import numpy as np

from python_version.game import Action, apply_action
from python_version.search.heuristics import evaluate_board


class GreedyAgent:
    def __init__(self, seed: int | None = None) -> None:
        self._random = random.Random(seed)

    def choose_action(
        self, board: np.ndarray, legal_actions: Sequence[Action]
    ) -> Action:
        if not legal_actions:
            raise ValueError("Cannot choose an action from a terminal board")
        scores: dict[Action, float] = {
            action: evaluate_board(apply_action(board, action)[0])
            for action in legal_actions
        }
        best_score = max(scores.values())
        best_actions: list[Action] = [
            action for action, score in scores.items() if score == best_score
        ]
        return self._random.choice(best_actions)
