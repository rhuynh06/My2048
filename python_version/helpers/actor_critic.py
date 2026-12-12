"""Shared masked actor-critic network and rollout records."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from collections.abc import Sequence

import numpy as np
import torch
from torch import nn
from torch.distributions import Categorical

from python_version.game import ACTIONS, STATE_CHANNELS, Action, encode_board


class ActorCriticNetwork(nn.Module):
    def __init__(self, board_size: int = 4) -> None:
        super().__init__()
        state_size = board_size * board_size * STATE_CHANNELS
        self.shared = nn.Sequential(
            nn.Linear(state_size, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
        )
        self.policy = nn.Linear(128, len(ACTIONS))
        self.value = nn.Linear(128, 1)

    def forward(self, state: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        features = self.shared(state)
        return self.policy(features), self.value(features).squeeze(-1)


@dataclass(frozen=True)
class PolicyTransition:
    state: np.ndarray
    action: int
    reward: float
    done: bool
    legal_mask: np.ndarray
    old_log_probability: float
    old_value: float


class ActorCriticAgent(ABC):
    def __init__(
        self,
        *,
        board_size: int = 4,
        gamma: float = 0.99,
        learning_rate: float = 3e-4,
        entropy_coefficient: float = 0.01,
        value_coefficient: float = 0.5,
        seed: int | None = None,
    ) -> None:
        if seed is not None:
            torch.manual_seed(seed)
        self.board_size = board_size
        self.gamma = gamma
        self.entropy_coefficient = entropy_coefficient
        self.value_coefficient = value_coefficient
        self.network = ActorCriticNetwork(board_size)
        self.optimizer = torch.optim.Adam(
            self.network.parameters(), lr=learning_rate
        )

    def sample_action(
        self, board: np.ndarray, legal_actions: Sequence[Action]
    ) -> tuple[Action, PolicyTransition]:
        if not legal_actions:
            raise ValueError("Cannot choose an action from a terminal board")
        state = encode_board(board)
        mask = np.zeros(len(ACTIONS), dtype=np.bool_)
        for action in legal_actions:
            mask[ACTIONS.index(action)] = True
        state_tensor = torch.as_tensor(state).unsqueeze(0)
        legal_mask = torch.as_tensor(mask).unsqueeze(0)
        logits, value = self.network(state_tensor)
        distribution = Categorical(logits=logits.masked_fill(~legal_mask, -1e9))
        action_index = int(distribution.sample().item())
        transition = PolicyTransition(
            state=state,
            action=action_index,
            reward=0.0,
            done=False,
            legal_mask=mask,
            old_log_probability=float(
                distribution.log_prob(torch.tensor(action_index)).item()
            ),
            old_value=float(value.item()),
        )
        return ACTIONS[action_index], transition

    def choose_action(
        self, board: np.ndarray, legal_actions: Sequence[Action]
    ) -> Action:
        if not legal_actions:
            raise ValueError("Cannot choose an action from a terminal board")
        state_tensor = torch.as_tensor(encode_board(board)).unsqueeze(0)
        mask = torch.zeros((1, len(ACTIONS)), dtype=torch.bool)
        mask[0, [ACTIONS.index(action) for action in legal_actions]] = True
        with torch.no_grad():
            logits, _ = self.network(state_tensor)
            return ACTIONS[
                int(logits.masked_fill(~mask, -1e9).argmax(dim=1).item())
            ]

    def _rollout_tensors(
        self, trajectory: Sequence[PolicyTransition]
    ) -> tuple[torch.Tensor, ...]:
        if not trajectory:
            raise ValueError("Cannot update from an empty trajectory")
        states = torch.as_tensor(np.stack([step.state for step in trajectory]))
        actions = torch.tensor([step.action for step in trajectory], dtype=torch.long)
        rewards = torch.tensor([step.reward for step in trajectory])
        dones = torch.tensor([step.done for step in trajectory], dtype=torch.float32)
        masks = torch.as_tensor(np.stack([step.legal_mask for step in trajectory]))
        old_log_probabilities = torch.tensor(
            [step.old_log_probability for step in trajectory]
        )
        old_values = torch.tensor([step.old_value for step in trajectory])
        returns = torch.zeros_like(rewards)
        running_return = 0.0
        for index in reversed(range(len(trajectory))):
            running_return = (
                rewards[index].item()
                + self.gamma * running_return * (1.0 - dones[index].item())
            )
            returns[index] = running_return
        advantages = returns - old_values
        if len(advantages) > 1:
            advantages = (advantages - advantages.mean()) / (
                advantages.std(unbiased=False) + 1e-8
            )
        return (
            states,
            actions,
            returns,
            advantages,
            masks,
            old_log_probabilities,
        )

    @abstractmethod
    def update(self, trajectory: Sequence[PolicyTransition]) -> float:
        """Update the policy from a completed on-policy trajectory."""

    def save(self, path: str) -> None:
        torch.save(self.network.state_dict(), path)

    def load(self, path: str) -> None:
        self.network.load_state_dict(
            torch.load(path, map_location="cpu", weights_only=True)
        )
