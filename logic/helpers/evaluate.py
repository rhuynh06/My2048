"""Reproducible evaluation helpers for Python 2048 agents."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from logic.game import Action, Game2048, target_tile


class Agent(Protocol):
    def choose_action(
        self, board: np.ndarray, legal_actions: Sequence[Action]
    ) -> Action: ...


AgentFactory = Callable[[int], Agent]


@dataclass(frozen=True)
class EvaluationFrame:
    board: np.ndarray
    seed: int
    game: int
    score: int
    moves: int
    finished: bool
    action: Action | None


Observer = Callable[[EvaluationFrame], bool]


@dataclass(frozen=True)
class EvaluationResult:
    games: int
    wins: int
    average_score: float
    max_tile_ever: int
    average_max_tile: float
    average_moves: float

    @property
    def win_rate(self) -> float:
        return self.wins / self.games if self.games else 0.0


def evaluate_agent(
    agent_factory: AgentFactory,
    seeds: Iterable[int],
    *,
    size: int = 4,
    observer: Observer | None = None,
) -> EvaluationResult:
    """Evaluate an agent on fixed seeds and aggregate comparable metrics."""
    scores: list[int] = []
    max_tiles: list[int] = []
    move_counts: list[int] = []
    wins = 0

    for seed in seeds:
        env = Game2048(size=size, seed=seed)
        agent = agent_factory(seed)
        moves = 0
        terminated = False
        action = None
        cancelled = False

        while True:
            legal = env.legal_actions()
            finished = terminated or not legal
            if observer is not None and not observer(EvaluationFrame(
                env.board.copy(), seed, len(scores) + 1, env.score,
                moves, finished, action,
            )):
                cancelled = True
                # Exclude an interrupted game from aggregate evaluation metrics.
                if not finished:
                    return _summarize(scores, max_tiles, move_counts, wins)
                break
            if finished:
                break
            action = agent.choose_action(env.board.copy(), legal)
            if action not in legal:
                raise ValueError(f"Agent selected illegal action: {action}")
            _, _, terminated, _ = env.step(action)
            moves += 1

        scores.append(env.score)
        max_tile = int(env.board.max())
        max_tiles.append(max_tile)
        move_counts.append(moves)
        wins += max_tile >= target_tile(size)
        if cancelled:
            break

    return _summarize(scores, max_tiles, move_counts, wins)


def _summarize(scores, max_tiles, move_counts, wins) -> EvaluationResult:
    games = len(scores)
    return EvaluationResult(
        games=games,
        wins=wins,
        average_score=sum(scores) / games if games else 0.0,
        max_tile_ever=max(max_tiles, default=0),
        average_max_tile=sum(max_tiles) / games if games else 0.0,
        average_moves=sum(move_counts) / games if games else 0.0,
    )
