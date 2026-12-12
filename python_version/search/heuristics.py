"""Board-evaluation features shared by greedy and tree-search agents."""

from __future__ import annotations

import numpy as np


from python_version.search import configs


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
