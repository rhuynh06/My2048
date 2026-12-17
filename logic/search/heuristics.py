"""Board-evaluation features shared by greedy and tree-search agents."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np


from logic.search import configs


def evaluate_board(board: np.ndarray) -> float:
    """Score open space, large tiles, smooth neighbors, and monotonic lines."""
    occupied = board > 0

    empty_count = int(np.count_nonzero(~occupied))
    max_tile = int(board.max())
    smoothness = 0.0
    monotonicity = 0.0

    for line in (*board, *board.T):
        nonzero = [int(value) for value in line if value > 0]
        exponents = [float(np.log2(value)) for value in nonzero]
        smoothness -= sum(
            abs(left - right) for left, right in zip(exponents, exponents[1:])
        )
        increasing = sum(
            min(0.0, right - left)
            for left, right in zip(exponents, exponents[1:])
        )
        decreasing = sum(
            min(0.0, left - right)
            for left, right in zip(exponents, exponents[1:])
        )
        monotonicity += max(increasing, decreasing)

    return (
        configs.HEURISTIC_WEIGHTS["empty_count"] * empty_count
        + configs.HEURISTIC_WEIGHTS["max_tile"] * max_tile
        + configs.HEURISTIC_WEIGHTS["smoothness"] * smoothness
        + configs.HEURISTIC_WEIGHTS["monotonicity"] * monotonicity
    )


@dataclass(frozen=True)
class PositionalWeights:
    decay: float = 0.8
    corner: float = 0.1
    empty: float = 4
    pairs: float = 2


@lru_cache(maxsize=None)
def snake_paths(size: int, decay: float) -> np.ndarray:
    weights = (decay ** np.arange(size * size)).reshape(size, size)
    weights[1::2] = weights[1::2, ::-1]
    return np.array([np.rot90(view, k).ravel()
                     for view in (weights, weights.T) for k in range(4)])


def positional_scores(boards: np.ndarray, weights: PositionalWeights) -> np.ndarray:
    """Score a batch of possible spawns, choosing the best snake orientation per board."""
    size = boards.shape[1]
    flat = boards.reshape(len(boards), -1)
    snake = (flat @ snake_paths(size, weights.decay).T).max(axis=1)
    peak = flat.max(axis=1)
    corner = boards[:, ::(size - 1), ::(size - 1)].max(axis=(1, 2)) == peak
    empty = (flat == 0).sum(axis=1)
    pairs = np.zeros(len(boards), dtype=int)
    for lines in (boards, boards.transpose(0, 2, 1)):
        left = lines[:, :, :-1]
        pairs += ((left != 0) & (left == lines[:, :, 1:])).sum(axis=(1, 2))
    terminal = (empty == 0) & (pairs == 0)
    return (snake + weights.corner * peak * corner + weights.empty * empty
            + weights.pairs * pairs - 1e9 * terminal)
