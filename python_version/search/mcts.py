"""Monte Carlo tree search with stochastic tile spawns and random rollouts."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from python_version.search import configs
from python_version.game import ACTIONS, Action, apply_action, valid_actions
from python_version.search.heuristics import evaluate_board


@dataclass
class _ActionNode:
    visits: int = 0
    value: float = 0.0
    outcomes: dict[bytes, _Node] = field(default_factory=dict)


@dataclass
class _Node:
    board: np.ndarray
    visits: int = 0
    value: float = 0.0
    children: dict[Action, _ActionNode] = field(default_factory=dict)
    untried_actions: list[Action] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.untried_actions:
            self.untried_actions = list(valid_actions(self.board))


class MCTSAgent:
    def __init__(
        self,
        iterations: int = configs.MCTS_ITERATIONS,
        rollout_depth: int = configs.MCTS_ROLLOUT_DEPTH,
        exploration: float = configs.MCTS_EXPLORATION,
        spawn_two_probability: float = configs.SPAWN_TWO_PROBABILITY,
        seed: int | None = None,
    ) -> None:
        if iterations < 1 or rollout_depth < 1:
            raise ValueError("iterations and rollout_depth must be positive")
        if exploration < 0:
            raise ValueError("exploration must be non-negative")
        if not 0.0 <= spawn_two_probability <= 1.0:
            raise ValueError("spawn_two_probability must be between 0 and 1")
        self.iterations = iterations
        self.rollout_depth = rollout_depth
        self.exploration = exploration
        self.spawn_two_probability = spawn_two_probability
        self._rng = random.Random(seed)

    def choose_action(
        self, board: np.ndarray, legal_actions: Sequence[Action]
    ) -> Action:
        if not legal_actions:
            raise ValueError("Cannot choose an action from a terminal board")

        ordered_legal: list[Action] = [
            action for action in ACTIONS if action in legal_actions
        ]
        root = _Node(board=board.copy(), untried_actions=ordered_legal.copy())
        for _ in range(self.iterations):
            node = root
            path = [node]
            action_path = []
            while node.untried_actions or node.children:
                if node.untried_actions:
                    action = self._rng.choice(node.untried_actions)
                    node.untried_actions.remove(action)
                    node.children[action] = _ActionNode()
                else:
                    action = self._select_child(node)
                edge = node.children[action]
                action_path.append(edge)
                # Resample chance on every traversal, retaining separate states.
                next_board = self._move_and_spawn(node.board, action)
                key = next_board.tobytes()
                is_new = key not in edge.outcomes
                if is_new:
                    edge.outcomes[key] = _Node(board=next_board)
                node = edge.outcomes[key]
                path.append(node)
                if is_new:
                    break

            value = self._rollout(node.board)
            for visited in path + action_path:
                visited.visits += 1
                visited.value += value

        return max(
            ordered_legal,
            key=lambda action: root.children[action].visits
            if action in root.children
            else 0,
        )

    def _select_child(self, node: _Node) -> Action:
        log_parent_visits = math.log(max(node.visits, 1))
        return max(
            node.children,
            key=lambda action: node.children[action].value / node.children[action].visits
            + self.exploration
            * math.sqrt(log_parent_visits / node.children[action].visits),
        )

    def _rollout(self, board: np.ndarray) -> float:
        rollout_board = board.copy()
        for _ in range(self.rollout_depth):
            legal = valid_actions(rollout_board)
            if not legal:
                break
            action = self._rng.choice(legal)
            rollout_board = self._move_and_spawn(rollout_board, action)
        return evaluate_board(rollout_board)

    def _move_and_spawn(self, board: np.ndarray, action: Action) -> np.ndarray:
        moved, changed, _ = apply_action(board, action)
        if not changed:
            return moved
        empty_cells = np.argwhere(moved == 0)
        if len(empty_cells):
            row, column = empty_cells[self._rng.randrange(len(empty_cells))]
            moved[row, column] = (
                2
                if self._rng.random() < self.spawn_two_probability
                else 4
            )
        return moved
