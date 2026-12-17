"""Evaluate legal moves with the original or quantized n-tuple tables."""

from collections.abc import Sequence
from pathlib import Path

import numpy as np

from logic.game import Action, Board, apply_action


class NTupleAgent:
    def __init__(self, path: Path | str):
        with open(path, "rb") as file:
            header = file.read(8)
            if header[:3] not in (b"NT3", b"NT4", b"NT5"):
                raise ValueError("Invalid n-tuple board size")
            self.size = int(header[2:3])
            dtype = {b"x5v1\0": "<f4", b"x5h1\0": "<f2"}.get(header[3:])
            if dtype is None:
                raise ValueError("Unknown n-tuple weight format")
            positions = np.fromfile(file, dtype=np.uint8, count=32 * 5)
            if positions.size != 160 or positions.max() >= self.size**2:
                raise ValueError("Invalid n-tuple positions")
            self.patterns = positions.reshape(32, 5)
            self.weights = np.fromfile(file, dtype=dtype, count=4 * 16**5)
            if self.weights.size != 4 * 16**5 or file.read(1) or not np.isfinite(self.weights).all():
                raise ValueError("Invalid n-tuple weights")
        self.offsets = np.repeat(np.arange(4) * 16**5, 8)
        self.strides = 16 ** np.arange(4, -1, -1)

    def values(self, boards: np.ndarray) -> np.ndarray:
        if boards.shape[1:] != (self.size, self.size):
            raise ValueError(f"The n-tuple model requires {self.size}×{self.size} boards")
        tiles = np.log2(np.maximum(boards.reshape(-1, self.size**2), 1)).clip(max=15).astype(int)
        indices = tiles[:, self.patterns] @ self.strides + self.offsets
        return self.weights[indices].cumsum(axis=1, dtype=np.float32)[:, -1]

    def choose_action(self, board: Board, legal_actions: Sequence[Action]) -> Action:
        if not legal_actions:
            raise ValueError("Cannot choose an action from a terminal board")
        moves = [apply_action(board, action) for action in legal_actions]
        estimates = self.values(np.array([after for after, _, _ in moves]))
        rewards = np.array([points for _, _, points in moves], dtype=np.float32)
        return legal_actions[int(np.argmax(estimates + rewards))]
