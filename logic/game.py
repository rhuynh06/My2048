"""Seedable 2048 environment shared by search and reinforcement-learning agents."""

from __future__ import annotations

import random
from typing import Literal

import numpy as np
from numpy.typing import NDArray

Action = Literal["up", "left", "down", "right"]
Board = NDArray[np.int64]
ACTIONS: tuple[Action, ...] = ("up", "left", "down", "right")
STATE_CHANNELS = 17


def target_tile(size: int) -> int:
    return 512 if size == 3 else 2048


def apply_action(board: NDArray[np.integer], action: Action) -> tuple[Board, bool, int]:
    """Return the moved board, whether it changed, and the score gained."""
    if action not in ACTIONS:
        raise ValueError(f"Unsupported action: {action}")
    if board.ndim != 2 or board.shape[0] != board.shape[1]:
        raise ValueError("Board must be a square 2D array")

    moved = np.zeros(board.shape, dtype=np.int64)
    score = 0
    size = board.shape[0]
    vertical = action in ("up", "down")
    reverse = action in ("down", "right")

    for index in range(size):
        source = board[:, index] if vertical else board[index, :]
        values = [int(value) for value in source if value != 0]
        if reverse:
            values.reverse()

        result: list[int] = []
        cursor = 0
        while cursor < len(values):
            if cursor + 1 < len(values) and values[cursor] == values[cursor + 1]:
                merged = values[cursor] * 2
                result.append(merged)
                score += merged
                cursor += 2
            else:
                result.append(values[cursor])
                cursor += 1

        result.extend([0] * (size - len(result)))
        if reverse:
            result.reverse()
        if vertical:
            moved[:, index] = result
        else:
            moved[index, :] = result

    return moved, not np.array_equal(board, moved), score


def valid_actions(board: NDArray[np.integer]) -> tuple[Action, ...]:
    """Return legal moves in a stable order."""
    return tuple(action for action in ACTIONS if apply_action(board, action)[1])


def is_game_over(board: NDArray[np.integer]) -> bool:
    return not valid_actions(board)


def encode_board(board: NDArray[np.integer]) -> NDArray[np.float32]:
    """Encode tiles as one-hot exponents, saturating the highest tile bucket."""
    if board.ndim != 2 or board.shape[0] != board.shape[1]:
        raise ValueError("Board must be a square 2D array")
    if np.any(board < 0):
        raise ValueError("Tile values cannot be negative")

    state = np.zeros((*board.shape, STATE_CHANNELS), dtype=np.float32)
    occupied = board > 0
    if np.any(occupied):
        values = board[occupied]
        exponents = np.log2(values)
        if np.any(exponents != np.floor(exponents)):
            raise ValueError("Non-empty tile values must be powers of two")
        buckets = np.minimum(exponents, STATE_CHANNELS - 1).astype(np.int64)
        state[occupied, buckets] = 1.0
    return state.reshape(-1)


class Game2048:
    """Single-player 2048 with stochastic tile spawns and a reproducible RNG."""

    def __init__(
        self,
        size: int = 4,
        spawn_two_probability: float = 0.9,
        seed: int | None = None,
    ) -> None:
        if size < 2:
            raise ValueError("Board size must be at least 2")
        if not 0.0 <= spawn_two_probability <= 1.0:
            raise ValueError("spawn_two_probability must be between 0 and 1")
        self.size = size
        self.spawn_two_probability = spawn_two_probability
        self._rng = random.Random(seed)
        self.board = np.zeros((size, size), dtype=np.int64)
        self.score = 0
        self.reset()

    def reset(self, seed: int | None = None) -> Board:
        if seed is not None:
            self._rng.seed(seed)
        self.board = np.zeros((self.size, self.size), dtype=np.int64)
        self.score = 0
        self._spawn_tile()
        self._spawn_tile()
        return self.board.copy()

    def step(self, action: Action) -> tuple[Board, int, bool, dict[str, int | bool]]:
        moved_board, moved, score_gained = apply_action(self.board, action)
        if moved:
            self.board = moved_board
            self.score += score_gained
            self._spawn_tile()
        terminated = is_game_over(self.board)
        info: dict[str, int | bool] = {
            "moved": moved,
            "score_gained": score_gained if moved else 0,
            "max_tile": int(self.board.max()),
        }
        return self.board.copy(), score_gained if moved else -1, terminated, info

    def legal_actions(self) -> tuple[Action, ...]:
        return valid_actions(self.board)

    def _spawn_tile(self) -> None:
        empty_cells = np.argwhere(self.board == 0)
        if len(empty_cells) == 0:
            return
        row, column = empty_cells[self._rng.randrange(len(empty_cells))]
        self.board[row, column] = (
            2 if self._rng.random() < self.spawn_two_probability else 4
        )
