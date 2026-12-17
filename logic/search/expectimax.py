"""Expectimax search with explicit stochastic tile-spawn outcomes."""

from __future__ import annotations

import random
from collections.abc import Sequence

import numpy as np

from logic.search import configs
from logic.game import Action, apply_action, valid_actions
from logic.search.heuristics import PositionalWeights, evaluate_board, positional_scores


class ExpectimaxAgent:
    def __init__(
        self,
        depth: int = configs.EXPECTIMAX_DEPTH,
        spawn_two_probability: float = configs.SPAWN_TWO_PROBABILITY,
        seed: int | None = None,
        positional: PositionalWeights | None = None,
    ) -> None:
        if depth < 1:
            raise ValueError("depth must be at least 1")
        if not 0.0 <= spawn_two_probability <= 1.0:
            raise ValueError("spawn_two_probability must be between 0 and 1")
        self.positional = positional
        self.depth = depth
        self.spawn_two_probability = spawn_two_probability
        self._random = random.Random(seed)

    def choose_action(
        self, board: np.ndarray, legal_actions: Sequence[Action]
    ) -> Action:
        if not legal_actions:
            raise ValueError("Cannot choose an action from a terminal board")
        scores: dict[Action, float] = {
            action: self._chance_value(
                apply_action(board, action)[0], self.depth - 1
            )
            for action in legal_actions
        }
        best_score = max(scores.values())
        best_actions: list[Action] = [
            action for action, score in scores.items() if score == best_score
        ]
        return self._random.choice(best_actions)

    def _player_value(self, board: np.ndarray, depth: int) -> float:
        legal = valid_actions(board) if depth > 0 else ()
        if not legal:
            if self.positional:
                return float(positional_scores(board[None], self.positional)[0])
            return evaluate_board(board)
        return max(
            self._chance_value(apply_action(board, action)[0], depth - 1)
            for action in legal
        )

    def _chance_value(self, board: np.ndarray, remaining_depth: int) -> float:
        empty_cells = np.argwhere(board == 0)
        if len(empty_cells) == 0:
            return self._player_value(board, remaining_depth)

        probability_two = self.spawn_two_probability
        probability_four = 1.0 - probability_two
        if self.positional and remaining_depth == 0:
            n = len(empty_cells)
            spawned = np.repeat(board[None], 2 * n, axis=0)
            rows, cols = empty_cells.T
            spawned[np.arange(n), rows, cols] = 2
            spawned[np.arange(n) + n, rows, cols] = 4
            two, four = positional_scores(spawned, self.positional).reshape(2, n)
            return float(probability_two * two.mean() + probability_four * four.mean())

        total = 0.0
        for row, column in empty_cells:
            if probability_two:
                spawned = board.copy()
                spawned[row, column] = 2
                total += probability_two * self._player_value(
                    spawned, remaining_depth
                )
            if probability_four:
                spawned = board.copy()
                spawned[row, column] = 4
                total += probability_four * self._player_value(
                    spawned, remaining_depth
                )
        return total / len(empty_cells)

