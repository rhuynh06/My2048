"""Uniform and prioritized replay buffers for value-based agents."""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Transition:
    state: np.ndarray
    action: int
    reward: float
    next_state: np.ndarray
    done: bool
    next_action_mask: np.ndarray


class ReplayBuffer:
    def __init__(self, capacity: int = 20_000, seed: int | None = None) -> None:
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._random = random.Random(seed)
        self._items: list[Transition] = []
        self._next_index = 0

    def __len__(self) -> int:
        return len(self._items)

    def add(self, transition: Transition) -> int:
        if len(self._items) < self.capacity:
            self._items.append(transition)
            index = len(self._items) - 1
        else:
            index = self._next_index
            self._items[index] = transition
        self._next_index = (index + 1) % self.capacity
        return index

    def sample(
        self, batch_size: int, beta: float = 0.4
    ) -> tuple[list[Transition], np.ndarray, np.ndarray]:
        if not 0.0 <= beta <= 1.0:
            raise ValueError("beta must be between 0 and 1")
        if not 0 < batch_size <= len(self._items):
            raise ValueError("batch_size must be between 1 and buffer length")
        indices = self._random.sample(range(len(self._items)), batch_size)
        weights = np.ones(batch_size, dtype=np.float32)
        return [self._items[index] for index in indices], weights, np.asarray(indices)

    def update_priorities(self, indices: np.ndarray, priorities: np.ndarray) -> None:
        del indices, priorities


class PrioritizedReplayBuffer(ReplayBuffer):
    def __init__(
        self,
        capacity: int = 20_000,
        alpha: float = 0.6,
        epsilon: float = 1e-5,
        seed: int | None = None,
    ) -> None:
        if alpha < 0:
            raise ValueError("alpha must be non-negative")
        if epsilon <= 0:
            raise ValueError("epsilon must be positive")
        super().__init__(capacity=capacity, seed=seed)
        self.alpha = alpha
        self.epsilon = epsilon
        self._priorities = np.zeros(capacity, dtype=np.float64)

    def add(self, transition: Transition) -> int:
        index = super().add(transition)
        current_max = float(self._priorities[: len(self._items)].max(initial=1.0))
        self._priorities[index] = current_max
        return index

    def sample(
        self, batch_size: int, beta: float = 0.4
    ) -> tuple[list[Transition], np.ndarray, np.ndarray]:
        if not 0 < batch_size <= len(self._items):
            raise ValueError("batch_size must be between 1 and buffer length")
        if not 0.0 <= beta <= 1.0:
            raise ValueError("beta must be between 0 and 1")
        priorities = self._priorities[: len(self._items)]
        scaled = np.power(priorities, self.alpha)
        probabilities = scaled / scaled.sum()
        indices = self._random.choices(
            range(len(self._items)), weights=probabilities.tolist(), k=batch_size
        )
        sampled_probabilities = probabilities[indices]
        weights = np.power(len(self._items) * sampled_probabilities, -beta)
        weights /= weights.max()
        return (
            [self._items[index] for index in indices],
            weights.astype(np.float32),
            np.asarray(indices, dtype=np.int64),
        )

    def update_priorities(self, indices: np.ndarray, priorities: np.ndarray) -> None:
        if len(indices) != len(priorities):
            raise ValueError("indices and priorities must have the same length")
        for index, priority in zip(indices, priorities):
            if not 0 <= index < len(self._items):
                raise IndexError("replay index is out of range")
            self._priorities[index] = abs(float(priority)) + self.epsilon
